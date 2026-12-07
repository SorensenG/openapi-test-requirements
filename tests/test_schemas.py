from copy import deepcopy

import pytest

from tr_generator import generate_document

from .conftest import response_document


def properties(catalog: dict) -> list[list[dict]]:
    return [r["target"]["property_path"] for r in catalog["requirements"]["response_body_property"]]


def prop(name: str) -> dict:
    return {"kind": "property", "name": name}


def codes(catalog: dict) -> set[str]:
    return {d["code"] for d in catalog["diagnostics"]}


@pytest.mark.parametrize("composition", ["allOf", "oneOf", "anyOf"])
def test_composition_exact_property_paths_and_duplicate_merging(composition: str) -> None:
    schema = {
        composition: [
            {
                "type": "object",
                "required": ["shared"],
                "properties": {"shared": {"type": "string"}, "a": {"type": "boolean"}},
            },
            {
                "type": "object",
                "properties": {"shared": {"type": "string"}, "b": {"type": "integer"}},
            },
        ]
    }
    catalog = generate_document(response_document(schema))
    assert sorted(properties(catalog), key=str) == sorted(
        [[prop("shared")], [prop("a")], [prop("b")]], key=str
    )
    shared = next(
        r
        for r in catalog["requirements"]["response_body_property"]
        if r["target"]["property_path"] == [prop("shared")]
    )
    assert len(shared["metadata"]["declarations"]) == 2
    assert {d["required"] for d in shared["metadata"]["declarations"]} == {True, False}
    assert catalog["completeness"]["status"] == "complete"


def test_array_root_and_literal_array_marker_do_not_collide() -> None:
    catalog = generate_document(
        response_document(
            {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"[]": {"type": "string"}, "*": {"type": "string"}},
                },
            }
        )
    )
    assert sorted(properties(catalog), key=str) == sorted(
        [[{"kind": "items"}, prop("[]")], [{"kind": "items"}, prop("*")]], key=str
    )


def test_reused_and_recursive_schema_has_branch_local_cycle_detection() -> None:
    doc = response_document(
        {
            "type": "object",
            "properties": {
                "left": {"$ref": "#/components/schemas/Node"},
                "right": {"$ref": "#/components/schemas/Node"},
            },
        }
    )
    doc["components"] = {
        "schemas": {
            "Node": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "next": {"$ref": "#/components/schemas/Node"},
                },
            }
        }
    }
    catalog = generate_document(doc)
    assert sorted(properties(catalog), key=str) == sorted(
        [
            [prop("left")],
            [prop("left"), prop("value")],
            [prop("left"), prop("next")],
            [prop("right")],
            [prop("right"), prop("value")],
            [prop("right"), prop("next")],
        ],
        key=str,
    )
    assert "circular_schema_reference" in codes(catalog)
    assert catalog["completeness"]["by_criterion"]["response_body_property"] is False
    assert catalog["completeness"]["by_criterion"]["operation"] is True


@pytest.mark.parametrize("version, expected", [("3.0.3", {"base"}), ("3.1.1", {"base", "sibling"})])
def test_ref_sibling_semantics(version: str, expected: set[str]) -> None:
    doc = response_document(
        {"$ref": "#/components/schemas/Base", "properties": {"sibling": {"type": "string"}}},
        version,
    )
    doc["components"] = {
        "schemas": {"Base": {"type": "object", "properties": {"base": {"type": "string"}}}}
    }
    catalog = generate_document(doc)
    assert {p[-1]["name"] for p in properties(catalog)} == expected


def test_optional_required_and_write_only_properties() -> None:
    doc = response_document(
        {
            "type": "object",
            "required": ["id"],
            "properties": {
                "id": {"type": "string", "readOnly": True},
                "note": {"type": "string"},
                "password": {"$ref": "#/components/schemas/Secret"},
            },
        }
    )
    doc["components"] = {"schemas": {"Secret": {"type": "string", "writeOnly": True}}}
    catalog = generate_document(doc)
    assert sorted(properties(catalog), key=str) == sorted([[prop("id")], [prop("note")]], key=str)
    assert "write_only_response_property" in codes(catalog)


@pytest.mark.parametrize(
    "schema", [True, {"type": "string"}, {"type": "array", "items": {"type": "string"}}]
)
def test_schemas_without_named_properties(schema: dict | bool) -> None:
    assert properties(generate_document(response_document(schema))) == []


@pytest.mark.parametrize(
    "keyword,value",
    [
        ("if", {"properties": {"flag": {"const": True}}}),
        ("patternProperties", {"^x": {"type": "object", "properties": {"a": {"type": "string"}}}}),
        ("additionalProperties", {"type": "object"}),
        ("prefixItems", [{"type": "string"}]),
        ("$dynamicRef", "#node"),
        ("$id", "https://example.test/schema"),
        ("customApplicator", {"type": "string"}),
    ],
)
def test_unsupported_schema_constructs_are_never_silent(keyword: str, value: object) -> None:
    schema = {"type": "object", "properties": {"known": {"type": "string"}}, keyword: value}
    catalog = generate_document(response_document(schema))
    assert catalog["completeness"]["status"] == "incomplete"
    assert properties(catalog) == [[prop("known")]]
    assert any(d["affects_completeness"] for d in catalog["diagnostics"])


def test_depth_limit_reports_incomplete() -> None:
    schema = {
        "type": "object",
        "properties": {"a": {"type": "object", "properties": {"b": {"type": "string"}}}},
    }
    catalog = generate_document(response_document(schema), max_schema_depth=1)
    assert "schema_depth_limit" in codes(catalog)
    assert catalog["completeness"]["status"] == "incomplete"


def test_generator_does_not_mutate_document() -> None:
    doc = response_document({"allOf": [{"properties": {"a": {"type": "string"}}}]})
    before = deepcopy(doc)
    generate_document(doc)
    assert doc == before


def test_oas30_ignored_ref_siblings_cannot_rebase_or_hide_property() -> None:
    doc = response_document(
        {
            "properties": {
                "a": {
                    "$ref": "#/components/schemas/Value",
                    "$id": "https://ignored.invalid/schema",
                    "allOf": [{"writeOnly": True}],
                }
            }
        },
        "3.0.3",
    )
    doc["components"] = {
        "schemas": {"Value": {"type": "object", "properties": {"nested": {"type": "string"}}}}
    }
    catalog = generate_document(doc)
    assert sorted(properties(catalog), key=str) == sorted(
        [[prop("a")], [prop("a"), prop("nested")]], key=str
    )
    assert catalog["completeness"]["status"] == "complete"


def test_conditional_write_only_property_annotation_reported() -> None:
    doc = response_document(
        {
            "properties": {
                "a": {"oneOf": [{"type": "string", "writeOnly": True}, {"type": "integer"}]}
            }
        }
    )
    catalog = generate_document(doc)
    assert catalog["completeness"]["by_criterion"]["response_body_property"] is False
    assert properties(catalog) == [[prop("a")]]


def test_false_response_schema_reported() -> None:
    catalog = generate_document(response_document(False))
    assert properties(catalog) == []
    assert "false_response_schema" in codes(catalog)
    assert catalog["completeness"]["by_criterion"]["response_body_property"] is False
