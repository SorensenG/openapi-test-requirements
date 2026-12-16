"""Finite whole-parameter domains and syntactic response-property traversal."""

from __future__ import annotations

import copy
from dataclasses import dataclass
from urllib.parse import quote

from jsonschema import Draft4Validator, Draft202012Validator
from jsonschema.exceptions import _WrappedReferencingError
from referencing import Registry
from referencing.jsonschema import DRAFT4, DRAFT202012

from .context import Context, Operation
from .document import deny_retrieval, schema_children, schema_roots
from .models import JSON, Criterion, canonical, pointer
from .references import View
from .response_shapes import ResponseShapes

SUPPORTED_DIALECTS = {
    "https://spec.openapis.org/oas/3.1/dialect/base",
    "https://json-schema.org/draft/2020-12/schema",
}
KNOWN_KEYWORDS = set(
    """
type enum const properties items allOf oneOf anyOf required additionalProperties
title description default examples example deprecated readOnly writeOnly
format minimum maximum exclusiveMinimum exclusiveMaximum multipleOf
minLength maxLength pattern minItems maxItems uniqueItems minProperties maxProperties
nullable discriminator xml externalDocs $ref $schema $id $anchor $dynamicAnchor $dynamicRef
$defs definitions $comment not if then else patternProperties dependentSchemas
dependentRequired contains minContains maxContains prefixItems propertyNames
unevaluatedProperties unevaluatedItems additionalItems
contentEncoding contentMediaType contentSchema
""".split()
)
UNSUPPORTED_APPLICATORS = {
    "not",
    "if",
    "then",
    "else",
    "patternProperties",
    "dependentSchemas",
    "contains",
    "prefixItems",
    "propertyNames",
    "unevaluatedProperties",
    "unevaluatedItems",
    "additionalItems",
    "contentSchema",
    "$dynamicRef",
    "$dynamicAnchor",
    "$anchor",
}


class SchemaProcessor:
    def __init__(self, context: Context) -> None:
        self.ctx = context
        self.base_uri = "urn:tr-generator:input"
        validation_doc = copy.deepcopy(context.document)
        if not context.is_31:

            def convert(view: View) -> None:
                if not isinstance(view.data, dict):
                    return
                if "$ref" in view.data:
                    ref = view.data["$ref"]
                    view.data.clear()
                    view.data["$ref"] = ref
                    return
                if view.data.get("nullable") and isinstance(view.data.get("type"), str):
                    view.data["type"] = [view.data["type"], "null"]
                for child in schema_children(view):
                    convert(child)

            for root in schema_roots(validation_doc):
                convert(root)
        specification = DRAFT202012 if context.is_31 else DRAFT4
        self.registry = Registry(retrieve=deny_retrieval).with_resource(
            self.base_uri, specification.create_resource(validation_doc)
        )

    def inspect(self, view: View, criterion: Criterion) -> bool:
        """Report unsupported semantics; return whether this starts a rebased resource."""
        if not isinstance(view.data, dict):
            return False
        data = view.data
        for key in sorted(data):
            source = pointer(view.pointer, key)
            if key == "$id":
                self.ctx.diagnostics.add(
                    "unsupported_schema_id",
                    source,
                    "Resource rebasing is unsupported; references below $id are not followed.",
                    (criterion,),
                    incomplete=True,
                )
            elif key in UNSUPPORTED_APPLICATORS:
                # Boolean closed-object annotations do not introduce unnamed schemas.
                if key in {"unevaluatedProperties", "unevaluatedItems"} and isinstance(
                    data[key], bool
                ):
                    continue
                self.ctx.diagnostics.add(
                    "unsupported_schema_construct",
                    source,
                    f"Schema keyword {key} is not traversed by this extraction policy.",
                    (criterion,),
                    incomplete=True,
                )
            elif key == "additionalProperties" and isinstance(data[key], dict):
                self.ctx.diagnostics.add(
                    "unsupported_schema_construct",
                    source,
                    "Schema-valued additionalProperties has no fixed named-property universe.",
                    (criterion,),
                    incomplete=True,
                )
            elif key not in KNOWN_KEYWORDS and not key.startswith("x-"):
                self.ctx.diagnostics.add(
                    "unknown_schema_keyword",
                    source,
                    f"Unknown schema keyword {key} may alter extraction semantics.",
                    (criterion,),
                    incomplete=True,
                )
        dialect = data.get("$schema", self.ctx.document.get("jsonSchemaDialect"))
        if dialect and dialect.rstrip("#") not in SUPPORTED_DIALECTS:
            self.ctx.diagnostics.add(
                "unsupported_schema_dialect",
                view.pointer,
                "Only the OpenAPI 3.1 base dialect and JSON Schema 2020-12 are interpreted.",
                (criterion,),
                incomplete=True,
            )
        return "$id" in data

    def _schema_target(self, view: View, criterion: Criterion, rebased: bool) -> View | None:
        if rebased:
            self.ctx.diagnostics.add(
                "reference_under_schema_id",
                pointer(view.pointer, "$ref"),
                "Cannot resolve this reference safely under an unsupported $id resource.",
                (criterion,),
                incomplete=True,
            )
            return None
        target = self.ctx.resolver.target(view, (criterion,))
        if target is not None and not (
            isinstance(target.data, dict) or (self.ctx.is_31 and isinstance(target.data, bool))
        ):
            self.ctx.diagnostics.error(
                "reference_target_type",
                target.pointer,
                "A schema reference must target a Schema Object (or a 3.1 boolean schema).",
            )
            return None
        return target

    def _limit(
        self,
        view: View,
        criterion: Criterion,
        depth: int,
        active: tuple[str, ...],
        context: dict[str, JSON] | None = None,
    ) -> bool:
        if view.pointer in active:
            if context is not None:
                context = {
                    **context,
                    "schema_target": view.pointer,
                    "reference_source": view.trail[-1] if view.trail else None,
                }
            self.ctx.diagnostics.add(
                "circular_schema_reference",
                view.pointer,
                "Recursive schema edge was cut; unbounded instance paths are not fully enumerated.",
                (criterion,),
                incomplete=True,
                context=context,
            )
            return True
        if depth >= self.ctx.max_schema_depth:
            self.ctx.diagnostics.add(
                "schema_depth_limit",
                view.pointer,
                "Configured schema traversal depth was reached.",
                (criterion,),
                incomplete=True,
                context=context,
            )
            return True
        return False

    def finite_values(self, view: View) -> list[tuple[JSON, tuple[str, ...]]]:
        candidates, bounded = self._candidates(view, (), 0, False)
        if not bounded:
            if candidates:
                self.ctx.diagnostics.add(
                    "unbounded_parameter_composition",
                    view.pointer,
                    "Finite branches do not bound the domain; its finite universe is unknown.",
                    (Criterion.PARAMETER_VALUE,),
                    incomplete=True,
                )
            return []
        validator_type = Draft202012Validator if self.ctx.is_31 else Draft4Validator
        validator = validator_type(
            {"$ref": self.base_uri + "#" + quote(view.pointer, safe="/~")}, registry=self.registry
        )
        values: list[tuple[JSON, tuple[str, ...]]] = []
        try:
            for key in sorted(candidates):
                value, sources = candidates[key]
                if validator.is_valid(value):
                    values.append((value, tuple(sorted(sources))))
        except (_WrappedReferencingError, RecursionError, ValueError, TypeError):
            self.ctx.diagnostics.add(
                "parameter_domain_validation_incomplete",
                view.pointer,
                "Whole-parameter candidate validation could not be completed offline.",
                (Criterion.PARAMETER_VALUE,),
                incomplete=True,
            )
            return []
        if candidates and not values:
            self.ctx.diagnostics.add(
                "empty_parameter_domain",
                view.pointer,
                "No documented finite candidate satisfies the whole parameter schema.",
            )
        return values

    def _candidates(
        self,
        view: View,
        active: tuple[str, ...],
        depth: int,
        rebased: bool,
    ) -> tuple[dict[str, tuple[JSON, set[str]]], bool]:
        criterion = Criterion.PARAMETER_VALUE
        if self._limit(view, criterion, depth, active):
            return {}, False
        if not isinstance(view.data, dict):
            return {}, view.data is False
        data = view.data
        if self.ctx.is_31 or "$ref" not in data:
            rebased = self.inspect(view, criterion) or rebased
        values: dict[str, tuple[JSON, set[str]]] = {}
        bounded = False

        def merge(other: dict[str, tuple[JSON, set[str]]]) -> None:
            for key, (value, sources) in other.items():
                if key in values:
                    values[key][1].update(sources)
                else:
                    values[key] = (value, set(sources))

        next_active = (*active, view.pointer)
        if "$ref" in data:
            target = self._schema_target(view, criterion, rebased)
            if target is not None:
                found, bound = self._candidates(target, next_active, depth + 1, rebased)
                merge(found)
                bounded |= bound
            if not self.ctx.is_31:
                if len(data) > 1:
                    self.ctx.diagnostics.add(
                        "ignored_schema_ref_siblings",
                        view.pointer,
                        "OpenAPI 3.0 schema $ref siblings are ignored.",
                    )
                return values, bounded
        if "enum" in data:
            bounded = True
            for i, value in enumerate(data["enum"]):
                source = pointer(pointer(view.pointer, "enum"), i)
                merge({canonical(value): (value, {*view.sources, source})})
        declared_type = data.get("type")
        types = set(declared_type) if isinstance(declared_type, list) else {declared_type}
        if "boolean" in types:
            for value in (False, True):
                merge({canonical(value): (value, {*view.sources, pointer(view.pointer, "type")})})
            bounded |= types <= {"boolean", "null"}
        for keyword in ("allOf", "oneOf", "anyOf"):
            branches = data.get(keyword, [])
            bounds: list[bool] = []
            for i in range(len(branches)):
                found, bound = self._candidates(
                    view.child(keyword).child(i), next_active, depth + 1, rebased
                )
                merge(found)
                bounds.append(bound)
            if bounds:
                bounded |= any(bounds) if keyword == "allOf" else all(bounds)
        # Inspect nested schemas for unsupported features, without creating nested value TRs.
        for child in schema_children(view):
            if any(
                child.pointer.startswith(pointer(view.pointer, k) + "/")
                for k in ("allOf", "oneOf", "anyOf")
            ):
                continue
            self._inspect_nested_parameter(child, depth + 1)
        return values, bounded

    def _inspect_nested_parameter(self, view: View, depth: int) -> None:
        if depth >= self.ctx.max_schema_depth or not isinstance(view.data, dict):
            return
        self.inspect(view, Criterion.PARAMETER_VALUE)
        if "enum" in view.data or view.data.get("type") == "boolean":
            self.ctx.diagnostics.add(
                "nested_parameter_values_out_of_scope",
                view.pointer,
                "Nested fields/items are not separate whole-parameter enum or boolean obligations.",
            )
        for child in schema_children(view):
            self._inspect_nested_parameter(child, depth + 1)

    def write_only(
        self,
        view: View,
        active: tuple[str, ...] = (),
        rebased: bool = False,
    ) -> bool:
        if not isinstance(view.data, dict) or view.pointer in active:
            return False
        if view.data.get("writeOnly") is True and (self.ctx.is_31 or "$ref" not in view.data):
            return True
        if "$ref" in view.data:
            target = self._schema_target(
                view,
                Criterion.RESPONSE_BODY_PROPERTY,
                rebased or (self.ctx.is_31 and "$id" in view.data),
            )
            inherited = bool(target and self.write_only(target, (*active, view.pointer), rebased))
            if not self.ctx.is_31:
                return inherited
            if inherited:
                return True
        for i in range(len(view.data.get("allOf", []))):
            if self.write_only(view.child("allOf").child(i), (*active, view.pointer), rebased):
                return True
        for keyword in ("oneOf", "anyOf"):
            if any(
                self.write_only(view.child(keyword).child(i), (*active, view.pointer), rebased)
                for i in range(len(view.data.get(keyword, [])))
            ):
                self.ctx.diagnostics.add(
                    "conditional_write_only_annotation",
                    view.pointer,
                    "Alternative branches have conditional visibility; the property is retained.",
                    (Criterion.RESPONSE_BODY_PROPERTY,),
                    incomplete=True,
                )
        return False

    def response_properties(
        self, operation: Operation, status: str, media_type: str, view: View
    ) -> None:
        scope = PropertyScope(operation, status, media_type)
        ResponseShapes(self.ctx, self.write_only).inspect(view, scope.context([]), 0, False)
        self._properties(scope, view, [], (), 0, False)

    def _properties(
        self,
        scope: PropertyScope,
        view: View,
        path: list[dict[str, str]],
        active: tuple[str, ...],
        depth: int,
        rebased: bool,
    ) -> None:
        criterion = Criterion.RESPONSE_BODY_PROPERTY
        if self._limit(view, criterion, depth, active, scope.context(path)):
            return
        if isinstance(view.data, bool):
            if view.data is False:
                self.ctx.diagnostics.add(
                    "false_response_schema",
                    view.pointer,
                    "A false schema permits no instance; no feasibility claim can be made.",
                    (criterion,),
                    incomplete=True,
                    context=scope.context(path),
                )
            return
        if not isinstance(view.data, dict):
            self.ctx.diagnostics.error("invalid_schema", view.pointer, "Expected a schema object.")
            return
        data = view.data
        if self.ctx.is_31 or "$ref" not in data:
            rebased = self.inspect(view, criterion) or rebased
        next_active = (*active, view.pointer)
        if "$ref" in data:
            target = self._schema_target(view, criterion, rebased)
            if target is not None:
                self._properties(scope, target, path, next_active, depth + 1, rebased)
            if not self.ctx.is_31:
                if len(data) > 1:
                    self.ctx.diagnostics.add(
                        "ignored_schema_ref_siblings",
                        view.pointer,
                        "OpenAPI 3.0 schema $ref siblings are ignored.",
                    )
                return
        for name in sorted(data.get("properties", {})):
            child = view.child("properties").child(name)
            if self.write_only(child, rebased=rebased):
                self.ctx.diagnostics.add(
                    "write_only_response_property",
                    child.pointer,
                    "Write-only property is excluded from response obligations by policy.",
                )
                continue
            child_path = [*path, {"kind": "property", "name": name}]
            required = name in data.get("required", [])
            sources = set(child.sources)
            if required:
                sources.add(
                    pointer(pointer(view.pointer, "required"), data["required"].index(name))
                )
            self.ctx.requirements.add(
                criterion,
                scope.operation.path,
                scope.operation.method,
                {
                    "response": scope.status,
                    "media_type": scope.media_type,
                    "property_path": child_path,
                },
                sorted(sources),
                {"declarations": [{"source": child.pointer, "required": required}]},
            )
            self._properties(scope, child, child_path, next_active, depth + 1, rebased)
        if "items" in data:
            if isinstance(data["items"], list):
                self.ctx.diagnostics.add(
                    "unsupported_tuple_items",
                    pointer(view.pointer, "items"),
                    "Tuple item schemas are not traversed.",
                    (criterion,),
                    incomplete=True,
                )
            else:
                self._properties(
                    scope,
                    view.child("items"),
                    [*path, {"kind": "items"}],
                    next_active,
                    depth + 1,
                    rebased,
                )
        for keyword in ("allOf", "oneOf", "anyOf"):
            for i in range(len(data.get(keyword, []))):
                self._properties(
                    scope,
                    view.child(keyword).child(i),
                    path,
                    next_active,
                    depth + 1,
                    rebased,
                )


@dataclass(frozen=True)
class PropertyScope:
    operation: Operation
    status: str
    media_type: str

    def context(self, path: list[dict[str, str]]) -> dict[str, JSON]:
        return {
            "operation": {"path": self.operation.path, "method": self.operation.method},
            "response": self.status,
            "media_type": self.media_type,
            "instance_path": copy.deepcopy(path),
        }
