"""Specification-only inventory and preregistered selection, without TR Generator.

Counts support complexity/selection, not proof of the property's TR denominator.
No extracted catalog is read. Manual property expectations live in a separate file.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}


def dump(name: str, value: object) -> None:
    (HERE / name).write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def ptr(parent: str, key: str | int) -> str:
    return parent + "/" + str(key).replace("~", "~0").replace("/", "~1")


def resolve(document: dict, ref: str) -> tuple[dict, str]:
    assert ref.startswith("#/"), ref
    location = ref[1:]
    node = document
    for part in location.split("/")[1:]:
        token = part.replace("~1", "/").replace("~0", "~")
        node = node[int(token)] if isinstance(node, list) else node[token]
    return node, location


def walk_json(value: object, location: str = ""):
    yield location, value
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk_json(child, ptr(location, key))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from walk_json(child, ptr(location, i))


def profile_schema(document: dict, schema: object, source: str) -> dict:
    result = {
        "cycles": [],
        "composition": [],
        "opaque": [],
        "property_declarations": 0,
        "max_property_depth": 0,
        "max_reference_depth": 0,
        "arrays": 0,
        "object_arrays": 0,
        "booleans": 0,
        "enums": 0,
        "required_names": 0,
        "write_only": 0,
    }

    def visit(node: object, location: str, active: tuple[str, ...], depth: int, refs: int) -> None:
        if location in active:
            result["cycles"].append({"target": location, "active": list(active)})
            return
        if len(active) > 128:
            raise RuntimeError("Inventory traversal limit; revise protocol before extraction")
        if node is True:
            result["opaque"].append(location)
            return
        if not isinstance(node, dict):
            return
        result["max_reference_depth"] = max(result["max_reference_depth"], refs)
        result["max_property_depth"] = max(result["max_property_depth"], depth)
        result["booleans"] += node.get("type") == "boolean"
        result["enums"] += "enum" in node
        result["required_names"] += len(node.get("required", []))
        result["write_only"] += node.get("writeOnly") is True
        active = (*active, location)
        if "$ref" in node:
            target, target_location = resolve(document, node["$ref"])
            visit(target, target_location, active, depth, refs + 1)
        if (
            node.get("type") == "object"
            and not node.get("properties")
            and not (node.get("additionalProperties") is False or node.get("maxProperties") == 0)
        ):
            result["opaque"].append(location)
        if node == {} or isinstance(node.get("additionalProperties"), dict):
            result["opaque"].append(location)
        for name, child in node.get("properties", {}).items():
            result["property_declarations"] += 1
            visit(child, ptr(ptr(location, "properties"), name), active, depth + 1, refs)
        if "items" in node:
            result["arrays"] += 1
            item = node["items"]
            if isinstance(item, dict) and (
                "$ref" in item or item.get("type") == "object" or "properties" in item
            ):
                result["object_arrays"] += 1
            visit(node["items"], ptr(location, "items"), active, depth, refs)
        for keyword in ("allOf", "oneOf", "anyOf"):
            for i, child in enumerate(node.get(keyword, [])):
                result["composition"].append(ptr(ptr(location, keyword), i))
                visit(child, ptr(ptr(location, keyword), i), active, depth, refs)

    if schema is None:
        result["opaque"].append(source)
    else:
        visit(schema, source, (), 0, 0)
    if result["cycles"]:
        stratum = "1_recursive"
    elif result["composition"]:
        stratum = "2_composed"
    elif result["opaque"]:
        stratum = "3_indeterminate"
    elif result["max_property_depth"] > 1:
        stratum = "4_nested"
    elif result["object_arrays"]:
        stratum = "5_array"
    elif result["property_declarations"]:
        stratum = "6_simple_object"
    else:
        stratum = "7_primitive"
    return {**result, "stratum": stratum}


def main() -> None:
    raw = (HERE / "input/openapi.original.json").read_bytes()
    document = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    tokens = list(walk_json(document))
    refs = [
        {"source": p, "target": value["$ref"]}
        for p, value in tokens
        if isinstance(value, dict) and "$ref" in value
    ]
    enums = [
        {"source": p, "values": value["enum"]}
        for p, value in tokens
        if isinstance(value, dict) and "enum" in value
    ]
    booleans = [
        p for p, value in tokens if isinstance(value, dict) and value.get("type") == "boolean"
    ]
    compositions = [
        {"source": p, "keyword": key}
        for p, value in tokens
        if isinstance(value, dict)
        for key in ["allOf", "oneOf", "anyOf"]
        if key in value
    ]
    operations = []
    scopes = []
    schemas = document.get("components", {}).get("schemas", {})
    for path, item in sorted(document.get("paths", {}).items()):
        for method in sorted(set(item) & METHODS):
            operation = item[method]
            location = ptr(ptr("/paths", path), method)
            assert "$ref" not in item and not item.get("parameters"), "Unexpected inheritance"
            assert all("$ref" not in p for p in operation.get("parameters", []))
            operations.append(
                {
                    "path": path,
                    "method": method.upper(),
                    "source": location,
                    "parameters": operation.get("parameters", []),
                    "request_body": operation.get("requestBody"),
                    "responses": operation["responses"],
                }
            )
            for status, response in sorted(operation["responses"].items()):
                assert "$ref" not in response
                for media, data in sorted(response.get("content", {}).items()):
                    source = ptr(ptr(ptr(ptr(location, "responses"), status), "content"), media)
                    profile = profile_schema(document, data.get("schema"), ptr(source, "schema"))
                    scopes.append(
                        {
                            "path": path,
                            "method": method.upper(),
                            "response": status,
                            "media_type": media,
                            "source": source,
                            **profile,
                        }
                    )
    groups = defaultdict(list)
    for unit in scopes:
        groups[unit["stratum"]].append(unit)

    def key(unit: dict, factor: str) -> str:
        identity = [
            "rtc-validation-v1",
            digest,
            factor,
            unit["path"],
            unit["method"],
            unit["response"],
            unit["media_type"],
        ]
        encoded = json.dumps(identity, ensure_ascii=False, separators=(",", ":")).encode()
        return hashlib.sha256(encoded).hexdigest()

    selected = {}

    def select(units: list, factor: str) -> None:
        available = [unit for unit in units if unit["source"] not in selected]
        for unit in sorted(available, key=lambda u: key(u, factor))[:3]:
            selected[unit["source"]] = {
                **unit,
                "selection_factor": factor,
                "selection_hash": key(unit, factor),
            }

    estimated = sum(unit["property_declarations"] for unit in scopes)
    if estimated <= 200:
        selected = {
            u["source"]: {**u, "selection_factor": "census", "selection_hash": key(u, "census")}
            for u in scopes
        }
    else:
        for stratum, units in sorted(groups.items()):
            select(units, stratum)
        factors = {
            "wildcard": lambda u: "*" in u["media_type"],
            "range_default": lambda u: "X" in u["response"] or u["response"] == "default",
            "write_only": lambda u: u["write_only"] > 0,
            "required_optional": lambda u: u["required_names"] > 0,
            "boolean": lambda u: u["booleans"] > 0,
            "enum": lambda u: u["enums"] > 0,
            "maximum_depth": lambda u: u["max_property_depth"]
            == max(x["max_property_depth"] for x in scopes),
        }
        for factor, predicate in factors.items():
            candidates = [u for u in scopes if predicate(u)]
            if candidates and not any(predicate(u) for u in selected.values()):
                select(candidates, factor)
    dump("operations-inventory.json", operations)
    dump("response-scopes.json", scopes)
    dump(
        "sampling-plan.json",
        {
            "input_sha256": digest,
            "seed": "rtc-validation-v1",
            "estimated_property_occurrences": estimated,
            "population_scopes": len(scopes),
            "selected_scopes": len(selected),
            "strata": dict(Counter(u["stratum"] for u in scopes)),
            "units": sorted(selected.values(), key=lambda u: u["source"]),
        },
    )
    dump(
        "specification-profile.json",
        {
            "input_sha256": digest,
            "bytes": len(raw),
            "openapi_version": document["openapi"],
            "document_info": document["info"],
            "paths": len(document["paths"]),
            "operations": len(operations),
            "methods": dict(Counter(op["method"] for op in operations)),
            "component_schemas": len(schemas),
            "references": refs,
            "enum_occurrences": enums,
            "boolean_schema_locations": booleans,
            "compositions": compositions,
            "property_declarations_in_document": sum(
                len(v["properties"])
                for _, v in tokens
                if isinstance(v, dict)
                and isinstance(v.get("properties"), dict)
                and all(isinstance(s, dict | bool) for s in v["properties"].values())
            ),
            "component_direct_property_declarations": sum(
                len(s.get("properties", {})) for s in schemas.values()
            ),
            "array_items_occurrences": sum("items" in v for _, v in tokens if isinstance(v, dict)),
            "required_schema_arrays": [
                {"source": p, "names": v["required"]}
                for p, v in tokens
                if isinstance(v, dict) and isinstance(v.get("required"), list)
            ],
            "inheritance_occurrences": 0,
            "parameter_overrides": 0,
            "max_response_property_depth": max(u["max_property_depth"] for u in scopes),
            "max_response_reference_depth": max(u["max_reference_depth"] for u in scopes),
            "response_cycles": [u for u in scopes if u["cycles"]],
            "response_scope_strata": dict(Counter(u["stratum"] for u in scopes)),
            "response_selectors": dict(Counter(s for op in operations for s in op["responses"])),
        },
    )
    with (HERE / "operations.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["method", "path", "parameters", "body", "responses"])
        for op in operations:
            writer.writerow(
                [
                    op["method"],
                    op["path"],
                    len(op["parameters"]),
                    bool(op["request_body"]),
                    " ".join(op["responses"]),
                ]
            )
    print(f"Inventory: {len(operations)} operations, {len(scopes)} response/media scopes.")
    print(f"Selected {len(selected)} scopes before generation; estimated properties: {estimated}.")


if __name__ == "__main__":
    main()
