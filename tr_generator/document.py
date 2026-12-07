"""Strict input decoding, offline OpenAPI structural validation, and schema locations."""

from __future__ import annotations

import json
import math
import re
from collections.abc import Iterator
from functools import cache
from importlib.resources import files

import yaml
from jsonschema import Draft4Validator, Draft202012Validator
from jsonschema.exceptions import SchemaError
from referencing import Registry
from referencing.exceptions import NoSuchResource
from referencing.jsonschema import DRAFT4, DRAFT202012

from .models import JSON, METHODS, Diagnostics, canonical, pointer
from .references import View


class InputError(ValueError):
    pass


class StrictLoader(yaml.SafeLoader):
    """YAML 1.2 boolean spelling, unique string keys and no merge-key surprises."""


StrictLoader.yaml_implicit_resolvers = {
    key: [
        (tag, regex)
        for tag, regex in values
        if tag not in {"tag:yaml.org,2002:bool", "tag:yaml.org,2002:timestamp"}
    ]
    for key, values in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
StrictLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", re.compile(r"^(?:true|false|True|False|TRUE|FALSE)$"), list("tTfF")
)


def _mapping(loader: StrictLoader, node: yaml.MappingNode) -> dict:
    result: dict = {}
    for key_node, value_node in node.value:
        if key_node.tag == "tag:yaml.org,2002:merge":
            raise InputError("YAML merge keys are unsupported; write explicit mappings.")
        key = loader.construct_object(key_node, deep=True)
        if not isinstance(key, str):
            raise InputError("All mapping keys must be strings; quote YAML response status codes.")
        if key in result:
            raise InputError(f"Duplicate mapping key: {key}")
        result[key] = loader.construct_object(value_node, deep=True)
    return result


StrictLoader.add_constructor("tag:yaml.org,2002:map", _mapping)


def _pairs(pairs: list[tuple[str, JSON]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"Duplicate mapping key: {key}")
        result[key] = value
    return result


def _check_json(value: JSON, active: set[int] | None = None) -> None:
    active = active or set()
    if isinstance(value, float) and not math.isfinite(value):
        raise InputError("Nonfinite numbers are not JSON values.")
    if isinstance(value, (dict, list)):
        if id(value) in active:
            raise InputError("Cyclic YAML aliases are unsupported; use schema $ref instead.")
        active.add(id(value))
        if isinstance(value, dict) and any(not isinstance(k, str) for k in value):
            raise InputError("All mapping keys must be strings.")
        for child in value.values() if isinstance(value, dict) else value:
            _check_json(child, active)
        active.remove(id(value))
    elif value is not None and not isinstance(value, (str, int, float, bool)):
        raise InputError("Input contains a value that cannot be represented in JSON.")


def parse_bytes(raw: bytes, input_format: str = "yaml") -> dict:
    try:
        text = raw.decode("utf-8-sig")
        if input_format == "json":
            data = json.loads(text, object_pairs_hook=_pairs)
        elif input_format == "yaml":
            data = yaml.load(text, Loader=StrictLoader)
        else:
            raise InputError("Input format must be json or yaml.")
        _check_json(data)
        if not isinstance(data, dict):
            raise InputError("The OpenAPI document must be an object.")
        return data
    except (ValueError, yaml.YAMLError, UnicodeError, RecursionError) as exc:
        # Do not include parser snippets, file paths or environment-dependent exceptions.
        if isinstance(exc, InputError):
            raise
        raise InputError("Cannot decode input as a finite UTF-8 JSON/YAML document.") from exc


def deny_retrieval(uri: str) -> None:
    raise NoSuchResource(ref=uri)


@cache
def oas_validator(is_31: bool, role: str | None = None) -> Draft4Validator | Draft202012Validator:
    name = "oas31.json" if is_31 else "oas30.json"
    schema = json.loads(files("tr_generator.validation_schemas").joinpath(name).read_text())
    validator_type = Draft202012Validator if is_31 else Draft4Validator
    registry = Registry(retrieve=deny_retrieval)
    if role:
        names = {
            "parameter": ("Parameter", "parameter"),
            "request_body": ("RequestBody", "request-body"),
            "response": ("Response", "response"),
            "path_item": ("PathItem", "path-item"),
        }
        identifier = schema["$id" if is_31 else "id"]
        specification = DRAFT202012 if is_31 else DRAFT4
        registry = registry.with_resource(identifier, specification.create_resource(schema))
        definition = names[role][1 if is_31 else 0]
        schema = {"$ref": identifier + ("#/$defs/" if is_31 else "#/definitions/") + definition}
    return validator_type(schema, registry=registry)


def valid_object_role(data: dict, kind: str, is_31: bool) -> bool:
    return oas_validator(is_31, kind).is_valid(data)


def schema_roots(document: dict) -> Iterator[View]:
    """Visit OpenAPI object roles, never `$ref` strings inside examples or enum data."""

    def parameter(view: View) -> Iterator[View]:
        if not isinstance(view.data, dict):
            return
        if "schema" in view.data:
            yield view.child("schema")
        yield from content(view)

    def content(view: View) -> Iterator[View]:
        for key in view.data.get("content", {}):
            media = view.child("content").child(key)
            if isinstance(media.data, dict) and "schema" in media.data:
                yield media.child("schema")
            for header in media.data.get("encoding", {}).values():
                # Encoding headers are annotations for our extraction; checked structurally.
                del header

    def response(view: View) -> Iterator[View]:
        if not isinstance(view.data, dict):
            return
        yield from content(view)
        for key in view.data.get("headers", {}):
            yield from parameter(view.child("headers").child(key))

    def path_item(view: View) -> Iterator[View]:
        if not isinstance(view.data, dict):
            return
        for i in range(len(view.data.get("parameters", []))):
            yield from parameter(view.child("parameters").child(i))
        for method in METHODS:
            if method not in view.data:
                continue
            op = view.child(method)
            for i in range(len(op.data.get("parameters", []))):
                yield from parameter(op.child("parameters").child(i))
            if "requestBody" in op.data:
                yield from content(op.child("requestBody"))
            for key in op.data.get("responses", {}):
                if not key.startswith("x-"):
                    yield from response(op.child("responses").child(key))
            for key in op.data.get("callbacks", {}):
                callback = op.child("callbacks").child(key)
                for expression in callback.data:
                    if expression != "$ref" and not expression.startswith("x-"):
                        yield from path_item(callback.child(expression))

    root = View(document, "")
    for section in ("paths", "webhooks"):
        for key in document.get(section, {}):
            if not key.startswith("x-"):
                yield from path_item(root.child(section).child(key))
    components = root.child("components") if "components" in document else View({}, "")
    for key in components.data.get("schemas", {}):
        yield components.child("schemas").child(key)
    for section, walker in (
        ("parameters", parameter),
        ("headers", parameter),
        ("requestBodies", content),
        ("responses", response),
        ("pathItems", path_item),
    ):
        for key in components.data.get(section, {}):
            yield from walker(components.child(section).child(key))


def schema_children(view: View) -> Iterator[View]:
    if not isinstance(view.data, dict):
        return
    for key in ("properties", "patternProperties", "$defs", "definitions", "dependentSchemas"):
        value = view.data.get(key)
        if isinstance(value, dict):
            for name in sorted(value):
                yield view.child(key).child(name)
    for key in ("allOf", "oneOf", "anyOf", "prefixItems"):
        if isinstance(view.data.get(key), list):
            for i in range(len(view.data[key])):
                yield view.child(key).child(i)
    for key in (
        "items",
        "additionalProperties",
        "additionalItems",
        "not",
        "if",
        "then",
        "else",
        "contains",
        "unevaluatedProperties",
        "unevaluatedItems",
        "propertyNames",
        "contentSchema",
    ):
        if key in view.data:
            if key == "items" and isinstance(view.data[key], list):
                for i in range(len(view.data[key])):
                    yield view.child(key).child(i)
            else:
                yield view.child(key)


def validate_document(document: dict, diagnostics: Diagnostics) -> bool:
    version = document.get("openapi")
    if not isinstance(version, str) or not re.fullmatch(r"3\.[01]\.\d+", version):
        diagnostics.error(
            "unsupported_openapi_version",
            "/openapi" if "openapi" in document else "",
            "Only OpenAPI 3.0.x and 3.1.x release versions are supported.",
        )
        return False
    is_31 = version.startswith("3.1.")
    validator = oas_validator(is_31)
    errors = sorted(validator.iter_errors(document), key=lambda e: canonical(list(e.absolute_path)))
    for error in errors:
        source = ""
        for part in error.absolute_path:
            source = pointer(source, part)
        diagnostics.error(
            "invalid_openapi", source, f"OpenAPI structural validation failed ({error.validator})."
        )
    if errors:
        return False
    if is_31:
        for root in schema_roots(document):
            try:
                Draft202012Validator.check_schema(root.data)
            except SchemaError as exc:
                source = root.pointer
                for part in exc.path:
                    source = pointer(source, part)
                diagnostics.error(
                    "invalid_schema", source, "Invalid JSON Schema 2020-12 keyword value."
                )
    return not diagnostics.invalid
