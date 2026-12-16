"""Hand-written shape judgments, independent of the diagnostic implementation."""

from copy import deepcopy

import pytest

from tr_generator import generate_document

from .conftest import response_document


def diagnostics(catalog: dict, code: str) -> list[dict]:
    return [d for d in catalog["diagnostics"] if d["code"] == code]


@pytest.mark.parametrize("version", ["3.0.3", "3.1.1"])
@pytest.mark.parametrize(
    "schema",
    [
        {"type": "object"},
        {"type": "object", "properties": {}},
        {"type": "object", "additionalProperties": True},
        {},
    ],
)
def test_generic_response_is_unknown_not_empty(version: str, schema: dict) -> None:
    catalog = generate_document(response_document(schema, version))
    gaps = diagnostics(catalog, "response_object_properties_undetermined")
    assert len(gaps) == 1
    assert gaps[0]["affects_completeness"] is True
    assert gaps[0]["context"] == {
        "operation": {"path": "/items", "method": "GET"},
        "response": "200",
        "media_type": "application/json",
        "instance_path": [],
    }
    assert catalog["requirements"]["response_body_property"] == []
    assert catalog["completeness"]["by_criterion"]["response_body_property"] is False
    assert not diagnostics(catalog, "response_object_restricted_empty")


@pytest.mark.parametrize("version", ["3.0.3", "3.1.1"])
@pytest.mark.parametrize(
    "schema",
    [
        {"type": "object", "additionalProperties": False},
        {"type": "object", "properties": {}, "additionalProperties": False},
        {"type": "object", "maxProperties": 0},
        {"allOf": [{"type": "object"}, {"additionalProperties": False}]},
    ],
)
def test_object_provably_restricted_to_no_properties(version: str, schema: dict) -> None:
    catalog = generate_document(response_document(schema, version))
    restricted = diagnostics(catalog, "response_object_restricted_empty")
    assert len(restricted) == 1
    assert restricted[0]["severity"] == "info"
    assert restricted[0]["affects_completeness"] is False
    assert catalog["completeness"]["by_criterion"]["response_body_property"] is True
    assert not diagnostics(catalog, "response_object_properties_undetermined")


@pytest.mark.parametrize(
    "schema",
    [
        {"type": "object", "additionalProperties": False, "required": ["missing"]},
        {"type": "object", "maxProperties": 0, "minProperties": 1},
        {"type": "object", "maxProperties": 0, "required": ["missing"]},
    ],
)
def test_empty_restriction_conflicts_are_not_claimed_satisfiable(schema: dict) -> None:
    catalog = generate_document(response_document(schema))
    assert diagnostics(catalog, "response_object_constraints_conflict")
    assert catalog["completeness"]["by_criterion"]["response_body_property"] is False
    assert not diagnostics(catalog, "response_object_restricted_empty")


def test_empty_restriction_does_not_delete_previously_documented_targets() -> None:
    catalog = generate_document(
        response_document(
            {"type": "object", "maxProperties": 0, "properties": {"a": {"type": "string"}}}
        )
    )
    assert [
        r["target"]["property_path"] for r in catalog["requirements"]["response_body_property"]
    ] == [[{"kind": "property", "name": "a"}]]
    assert diagnostics(catalog, "response_declared_properties_unobtainable")
    assert catalog["completeness"]["by_criterion"]["response_body_property"] is False


def test_boolean_true_unknown_false_inhabits_nothing() -> None:
    open_catalog = generate_document(response_document(True))
    assert diagnostics(open_catalog, "response_object_properties_undetermined")
    false_catalog = generate_document(response_document(False))
    assert diagnostics(false_catalog, "false_response_schema")
    assert not diagnostics(false_catalog, "response_object_restricted_empty")


@pytest.mark.parametrize("schema", [{"type": "string"}, {"type": "integer"}, {"type": "null"}])
def test_primitive_responses_have_no_unknown_object_properties(schema: dict) -> None:
    catalog = generate_document(response_document(schema))
    assert not diagnostics(catalog, "response_object_properties_undetermined")
    assert catalog["completeness"]["by_criterion"]["response_body_property"] is True


def test_allof_inherits_named_declarations_without_false_generic_warning() -> None:
    catalog = generate_document(
        response_document(
            {"allOf": [{"type": "object"}, {"properties": {"id": {"type": "integer"}}}]}
        )
    )
    assert not diagnostics(catalog, "response_object_properties_undetermined")
    assert catalog["completeness"]["by_criterion"]["response_body_property"] is True


def test_opaque_alternative_is_reported_but_named_alternative_is_retained() -> None:
    catalog = generate_document(
        response_document(
            {
                "anyOf": [
                    {"type": "object"},
                    {"type": "object", "properties": {"id": {"type": "integer"}}},
                ]
            }
        )
    )
    gaps = diagnostics(catalog, "response_object_properties_undetermined")
    assert len(gaps) == 1
    assert gaps[0]["source"].endswith("/anyOf/0")
    assert len(catalog["requirements"]["response_body_property"]) == 1


def test_missing_response_schema_is_a_completeness_gap(document: dict) -> None:
    document["paths"]["/items"]["get"]["responses"]["200"]["content"] = {"application/json": {}}
    catalog = generate_document(document)
    missing = diagnostics(catalog, "response_schema_missing")
    assert missing[0]["affects_completeness"] is True
    assert missing[0]["context"]["response"] == "200"


def test_generic_nested_array_items_identify_interrupted_instance_path() -> None:
    catalog = generate_document(
        response_document(
            {
                "type": "object",
                "properties": {"rows": {"type": "array", "items": {"type": "object"}}},
            }
        )
    )
    assert diagnostics(catalog, "response_object_properties_undetermined")[0]["context"][
        "instance_path"
    ] == [{"kind": "property", "name": "rows"}, {"kind": "items"}]


def test_shared_generic_definition_keeps_distinct_response_contexts(document: dict) -> None:
    document["components"] = {"schemas": {"Opaque": {"type": "object"}}}
    op = document["paths"]["/items"]["get"]
    op["responses"] = {
        status: {
            "description": "Response",
            "content": {
                media: {"schema": {"$ref": "#/components/schemas/Opaque"}}
                for media in ["application/json", "application/xml"]
            },
        }
        for status in ["200", "400"]
    }
    document["paths"]["/items"]["post"] = deepcopy(op)
    gaps = diagnostics(generate_document(document), "response_object_properties_undetermined")
    assert len(gaps) == 8
    assert {
        (d["context"]["operation"]["method"], d["context"]["response"], d["context"]["media_type"])
        for d in gaps
    } == {
        (m, s, t)
        for m in ["GET", "POST"]
        for s in ["200", "400"]
        for t in ["application/json", "application/xml"]
    }
