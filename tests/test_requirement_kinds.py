"""Exact independent partitions; no patterns are expanded into invented values."""

import json
from pathlib import Path

from tr_generator import generate_document, generate_file


def test_concrete_symbolic_partition_and_ambiguous_property_scopes() -> None:
    obj = {"type": "object", "properties": {"id": {"type": "string"}}}
    document = {
        "openapi": "3.1.1",
        "info": {"title": "Partition oracle", "version": "1.0"},
        "paths": {
            "/items": {
                "post": {
                    "requestBody": {
                        "content": {
                            "application/json": {"schema": {"type": "string"}},
                            "*/*": {"schema": {"type": "string"}},
                        }
                    },
                    "responses": {
                        "200": {
                            "description": "OK",
                            "content": {
                                "application/json": {"schema": obj},
                                "*/*": {"schema": obj},
                            },
                        },
                        "2XX": {
                            "description": "Success",
                            "content": {
                                "application/json": {"schema": obj},
                                "*/*": {"schema": obj},
                            },
                        },
                        "default": {
                            "description": "Other",
                            "content": {"application/problem+json": {"schema": obj}},
                        },
                        "500": {
                            "description": "Failure",
                            "content": {"text/plain": {"schema": {"type": "string"}}},
                        },
                    },
                }
            }
        },
    }
    catalog = generate_document(document)
    assert catalog["counts_by_kind"] == {
        "path": {"concrete": 1, "symbolic": 0},
        "operation": {"concrete": 1, "symbolic": 0},
        "parameter": {"concrete": 1, "symbolic": 0},
        "parameter_value": {"concrete": 0, "symbolic": 0},
        "input_content_type": {"concrete": 1, "symbolic": 1},
        "status_code_class": {"concrete": 2, "symbolic": 0},
        "status_code": {"concrete": 2, "symbolic": 2},
        "response_body_property": {"concrete": 1, "symbolic": 4},
        "output_content_type": {"concrete": 3, "symbolic": 1},
    }
    assert catalog["totals_by_kind"] == {"concrete": 12, "symbolic": 8}
    assert catalog["total_requirements"] == 20
    scopes = {
        (r["target"]["response"], r["target"]["media_type"]): r
        for r in catalog["requirements"]["response_body_property"]
    }
    assert scopes[("2XX", "*/*")]["symbolic_reasons"] == ["status_range", "wildcard_media_type"]
    assert scopes[("default", "application/problem+json")]["symbolic_reasons"] == [
        "default_response"
    ]
    assert scopes[("200", "application/json")]["kind"] == "concrete"
    assert (
        len(
            next(
                r
                for r in catalog["requirements"]["output_content_type"]
                if r["target"]["media_type"] == "*/*"
            )["sources"]
        )
        == 2
    )
    partition = catalog["requirement_ids_by_kind"]
    for criterion, rows in catalog["requirements"].items():
        for kind in ["concrete", "symbolic"]:
            assert partition[kind][criterion] == [r["id"] for r in rows if r["kind"] == kind]


def test_all_historical_mini_requirements_ids_and_sources_stay_intact() -> None:
    root = Path("validation/mini-experiment")
    before = json.loads((root / "actual/catalog.json").read_text())
    after = generate_file(root / "input/openapi.original.json")
    assert after["requirement_identity_policy_version"] == "1.0.0"
    assert after["extraction_policy_version"] == "1.1.0"
    assert after["generator_version"] == "0.2.0"
    assert after["counts"] == before["counts"]
    assert after["total_requirements"] == 65
    assert after["totals_by_kind"] == {"concrete": 61, "symbolic": 4}
    for criterion, old_rows in before["requirements"].items():
        new_rows = after["requirements"][criterion]
        assert (
            [{k: row[k] for k in old_rows[0]} for row in new_rows] == old_rows
            if old_rows
            else new_rows == []
        )
    generic = [
        d for d in after["diagnostics"] if d["code"] == "response_object_properties_undetermined"
    ]
    assert len(generic) == 9
    cycle = next(d for d in after["diagnostics"] if d["code"] == "circular_schema_reference")
    assert cycle["context"] == {
        "operation": {"path": "/api/problem/{code}", "method": "GET"},
        "response": "200",
        "media_type": "application/json",
        "instance_path": [
            {"kind": "items"},
            {"kind": "property", "name": "project"},
            {"kind": "property", "name": "problem"},
            {"kind": "items"},
        ],
        "reference_source": "/components/schemas/Project/properties/problem/items/$ref",
        "schema_target": "/components/schemas/Problem",
    }
