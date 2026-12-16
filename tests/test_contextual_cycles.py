from copy import deepcopy

from tr_generator import generate_document

from .conftest import response_document


def test_cycle_diagnostics_distinguish_methods_statuses_media_and_instance_paths() -> None:
    document = response_document(
        {
            "type": "object",
            "properties": {
                "left": {"$ref": "#/components/schemas/Node"},
                "right": {"$ref": "#/components/schemas/Node"},
            },
        }
    )
    document["components"] = {
        "schemas": {
            "Node": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "child": {"$ref": "#/components/schemas/Node"},
                },
            }
        }
    }
    op = document["paths"]["/items"]["get"]
    schema = op["responses"]["200"]["content"]["application/json"]["schema"]
    op["responses"] = {
        s: {
            "description": "Response",
            "content": {
                media: {"schema": deepcopy(schema)}
                for media in ["application/json", "application/xml"]
            },
        }
        for s in ["200", "400"]
    }
    document["paths"]["/items"]["post"] = deepcopy(op)
    catalog = generate_document(document)
    cycles = [d for d in catalog["diagnostics"] if d["code"] == "circular_schema_reference"]
    assert len(cycles) == 16
    assert {
        (
            d["context"]["operation"]["method"],
            d["context"]["response"],
            d["context"]["media_type"],
            d["context"]["instance_path"][0]["name"],
        )
        for d in cycles
    } == {
        (m, s, t, p)
        for m in ["GET", "POST"]
        for s in ["200", "400"]
        for t in ["application/json", "application/xml"]
        for p in ["left", "right"]
    }
    assert all(
        d["context"]["reference_source"] == "/components/schemas/Node/properties/child/$ref"
        for d in cycles
    )
    # Current instance-path policy: six named targets per response scope, not four declarations.
    assert catalog["counts"]["response_body_property"] == 48
    assert catalog["completeness"]["by_criterion"]["response_body_property"] is False


def test_missing_error_documentation_never_proves_runtime_error_absence(document: dict) -> None:
    catalog = generate_document(document)
    diagnostic = next(
        d for d in catalog["diagnostics"] if d["code"] == "error_response_undocumented"
    )
    assert diagnostic["context"]["runtime_error_possibility"] == "unknown"
    assert diagnostic["context"]["documented_response_selectors"] == ["200"]
    assert catalog["counts"]["status_code_class"] == 1
    assert catalog["requirements"]["status_code_class"][0]["target"] == {"class": "successful"}
    assert catalog["completeness"]["runtime_behavior_assessed"] is False


def test_depth_truncation_has_response_context() -> None:
    catalog = generate_document(
        response_document(
            {
                "type": "object",
                "properties": {
                    "nested": {
                        "type": "object",
                        "properties": {"id": {"type": "integer"}},
                    }
                },
            }
        ),
        max_schema_depth=1,
    )
    gap = next(d for d in catalog["diagnostics"] if d["code"] == "schema_depth_limit")
    assert gap["context"] == {
        "operation": {"path": "/items", "method": "GET"},
        "response": "200",
        "media_type": "application/json",
        "instance_path": [{"kind": "property", "name": "nested"}],
    }
