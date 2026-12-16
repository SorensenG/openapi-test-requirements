"""Investigate the unchanged document with the fresh official OpenAPI schema.

Never patches the source, bypasses generator validation or runs an API request.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from inspect_specification import resolve, walk_json
from jsonschema import Draft202012Validator
from referencing import Registry
from referencing.exceptions import NoSuchResource
from referencing.jsonschema import DRAFT202012

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def pointer(parts) -> str:
    return "".join("/" + str(part).replace("~", "~0").replace("/", "~1") for part in parts)


def lookup(doc: dict, location: str) -> object:
    node = doc
    for part in location.split("/")[1:] if location else []:
        token = part.replace("~1", "/").replace("~0", "~")
        node = node[int(token)] if isinstance(node, list) else node[token]
    return node


def deny(uri: str) -> None:
    raise NoSuchResource(ref=uri)


def audit_schema_graph(doc: dict) -> None:
    schemas = doc["components"]["schemas"]
    graph = {name: set() for name in schemas}
    for name, schema in schemas.items():
        for _, node in walk_json(schema):
            if isinstance(node, dict) and "$ref" in node:
                _, target = resolve(doc, node["$ref"])
                graph[name].add(target.split("/")[3])
    cycles = []

    def visit(name: str, active: tuple[str, ...]) -> None:
        if name in active:
            cycles.append([*active, name])
            return
        for target in sorted(graph[name]):
            visit(target, (*active, name))

    for name in schemas:
        visit(name, ())
    profile = json.loads((HERE / "specification-profile.json").read_text())
    scopes = json.loads((HERE / "response-scopes.json").read_text())
    for reference in profile["references"]:
        resolve(doc, reference["target"])
    baseline_path = ROOT / "validation/mini-experiment/input/openapi.original.json"
    baseline = json.loads(baseline_path.read_bytes())
    result = {
        "local_reference_occurrences_verified": len(profile["references"]),
        "unique_local_reference_targets": len({r["target"] for r in profile["references"]}),
        "component_schema_count": len(schemas),
        "component_graph_edges": sum(map(len, graph.values())),
        "component_graph": {name: sorted(refs) for name, refs in graph.items()},
        "component_cycles": cycles,
        "component_cycles_found": bool(cycles),
        "open_map_source": "/components/schemas/ProblemDetail/properties/properties",
        "open_map_value": schemas["ProblemDetail"]["properties"]["properties"],
        "response_scopes_reusing_open_map": sum(bool(u["opaque"]) for u in scopes),
        "actual_generic_map_diagnostics_emitted": 0,
        "actual_symbolic_diagnostics_emitted": 0,
        "reason_not_emitted": "OpenAPI structural validation rejected the complete document "
        "before extraction.",
        "response_schemas_with_required": sum(u["required_names"] > 0 for u in scopes),
        "previous_input_profile": {
            "bytes": len(baseline_path.read_bytes()),
            "openapi_version": baseline["openapi"],
            "paths": len(baseline["paths"]),
            "component_schemas": len(baseline["components"]["schemas"]),
            "schema_names": list(baseline["components"]["schemas"]),
        },
    }
    (HERE / "schema-graph-audit.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )


def main() -> None:
    doc = json.loads((HERE / "input/openapi.original.json").read_bytes())
    actual = json.loads((HERE / "actual/catalog.json").read_text())
    official_path = HERE / "diagnostics/official-oas31.schema.json"
    official = json.loads(official_path.read_bytes())
    vendored = json.loads((ROOT / "tr_generator/validation_schemas/oas31.json").read_bytes())
    registry = Registry(retrieve=deny)
    validator = Draft202012Validator(official, registry=registry)
    errors = sorted(
        validator.iter_errors(doc), key=lambda e: (pointer(e.absolute_path), e.validator)
    )
    independent_errors = [
        {
            "source": pointer(e.absolute_path),
            "validator": e.validator,
            "message": e.message,
            "schema_path": pointer(e.absolute_schema_path),
            "suberrors": [
                {"validator": c.validator, "message": c.message, "source": pointer(c.absolute_path)}
                for c in e.context
            ],
        }
        for e in errors
    ]
    assert {(e["source"], e["validator"]) for e in independent_errors} == {
        (d["source"], d["message"].split("(")[-1].rstrip(").")) for d in actual["diagnostics"]
    }
    audit = []
    for i, diagnostic in enumerate(actual["diagnostics"], 1):
        value = lookup(doc, diagnostic["source"])
        assert value == {"description": "public, max-age=3600", "style": "simple"}
        assert "schema" not in value and "content" not in value
        primary = "oneOf" in diagnostic["message"]
        audit.append(
            {
                "audit_id": f"D{i:02}",
                "diagnostic": diagnostic,
                "source_value": value,
                "cause": "specification_structural_error",
                "primary_or_cascade": "primary" if primary else "cascade",
                "assessment": "Missing exactly one of schema/content in Header Object."
                if primary
                else "style is evaluated only in the schema branch; "
                "missing schema also leaves style unevaluated.",
                "normative_basis": [
                    "OAS 3.1.0 section 4.8.21 Header Object",
                    "OAS 3.1.0 section 4.8.12.2 Parameter Object",
                ],
                "generator_false_positive_supported": False,
            }
        )

    # Separate documentary consistency checks. No new TRs or repaired input.
    reference_registry = registry.with_resource("urn:rtc:source", DRAFT202012.create_resource(doc))
    enum_checks = []
    for field in ["opSimpNac", "regApIBSCBSSN"]:
        location = "/components/schemas/BaseCalculoUnificadaNfseInput/properties/" + field
        declaration = lookup(doc, location)
        target = lookup(doc, declaration["$ref"][1:])
        check = Draft202012Validator(
            {"$ref": "urn:rtc:source#" + location}, registry=reference_registry
        )
        candidates = [*target["enum"], *declaration["enum"]]
        results = [{"value": value, "valid": check.is_valid(value)} for value in candidates]
        assert all(not row["valid"] for row in results)
        enum_checks.append(
            {
                "source": location,
                "source_value": declaration,
                "referenced_schema": target,
                "tested_finite_candidates": results,
                "assessment": "Conjunctive integer enum and string enum have no common JSON value.",
                "generator_diagnostic_emitted": False,
                "scope": "documentary inconsistency; no API execution or additional criterion",
            }
        )
    output = {
        "official_schema_url": official["$id"],
        "official_schema_sha256": hashlib.sha256(official_path.read_bytes()).hexdigest(),
        "official_and_vendored_parsed_schema_identical": official == vendored,
        "independent_tool_limit": "Separate invocation and freshly downloaded official schema; "
        "same jsonschema library, not independent validation technology or human review.",
        "official_schema_errors": independent_errors,
        "diagnostic_audit": audit,
        "root_causes": 2,
        "emitted_diagnostics": len(audit),
        "additional_documentary_findings": enum_checks,
        "extractors_reached": False,
        "input_modified": False,
        "algorithm_observations": [
            "Correct strict rejection is supported by the official Header Object rules.",
            "Messages expose validator keywords, but omit the missing-field explanation "
            "and group/cascade relationship.",
            "Global rejection prevents validating the nine extractors on this source, "
            "including criteria not involving response headers.",
            "No conclusion about extraction accuracy, property recursion or symbolic matching "
            "can be drawn from zero requirements.",
        ],
    }
    (HERE / "diagnostic-audit.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n"
    )
    audit_schema_graph(doc)
    print(f"Confirmed {len(errors)} official-schema errors at two unmodified Header Objects.")
    print(
        "Two additional enum/ref inconsistencies confirmed offline; no specification was corrected."
    )


if __name__ == "__main__":
    main()
