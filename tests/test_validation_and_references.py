import json
import socket

import pytest

from tr_generator import generate_bytes, generate_document

from .conftest import response_document


@pytest.mark.parametrize(
    "raw,input_format",
    [
        (b"{", "json"),
        (b"[]", "json"),
        (b"null", "json"),
        (b'{"openapi":"3.1.1","openapi":"3.0.3"}', "json"),
        (b"a: 1\na: 2\n", "yaml"),
        (b"a: .nan", "yaml"),
        (b"a: &a [*a]", "yaml"),
        (b"a: !!python/object/apply:os.system ['echo fail']", "yaml"),
        (b"a: {<<: {b: 2}}", "yaml"),
        (b"a: {200: {}}", "yaml"),
    ],
)
def test_invalid_inputs_emit_invalid_catalog(raw: bytes, input_format: str) -> None:
    catalog = generate_bytes(raw, input_format=input_format)
    assert catalog["completeness"]["status"] == "invalid"
    assert catalog["total_requirements"] == 0
    assert any(d["severity"] == "error" for d in catalog["diagnostics"])


@pytest.mark.parametrize(
    "change",
    [
        {"openapi": "2.0"},
        {"openapi": "3.2.0"},
        {"info": {}},
        {"paths": []},
        {"paths": {"/items": {"get": {"responses": {"600": {"description": "Bad"}}}}}},
        {"paths": {"/items": {"get": {"responses": {"200": {}}}}}},
    ],
)
def test_invalid_openapi_documents(document: dict, change: dict) -> None:
    document.update(change)
    assert generate_document(document)["completeness"]["status"] == "invalid"


@pytest.mark.parametrize("version", ["3.0.3", "3.1.1"])
def test_invalid_schema_type(version: str) -> None:
    catalog = generate_document(response_document({"type": "invalid"}, version))
    assert catalog["completeness"]["status"] == "invalid"


def test_semantic_duplicate_parameters_and_operation_ids(document: dict) -> None:
    op = document["paths"]["/items"]["get"]
    op["parameters"] = [{"in": "query", "name": "p", "schema": {"type": "string"}}] * 2
    assert generate_document(document)["completeness"]["status"] == "invalid"
    del op["parameters"]
    op["operationId"] = "same"
    document["paths"]["/items"]["post"] = {
        "operationId": "same",
        "responses": {"200": {"description": "OK"}},
    }
    assert generate_document(document)["completeness"]["status"] == "invalid"


def test_missing_path_parameter_invalid(document: dict) -> None:
    document["paths"]["/items/{id}"] = document["paths"].pop("/items")
    assert generate_document(document)["completeness"]["status"] == "invalid"


def test_dangling_schema_reference_invalid() -> None:
    catalog = generate_document(response_document({"$ref": "#/components/schemas/Missing"}))
    assert catalog["completeness"]["status"] == "invalid"
    assert "unresolved_local_reference" in {d["code"] for d in catalog["diagnostics"]}


def test_reference_object_cycle_incomplete(document: dict) -> None:
    document["components"] = {
        "parameters": {
            "A": {"$ref": "#/components/parameters/B"},
            "B": {"$ref": "#/components/parameters/A"},
        }
    }
    document["paths"]["/items"]["get"]["parameters"] = [{"$ref": "#/components/parameters/A"}]
    catalog = generate_document(document)
    assert catalog["completeness"]["status"] == "incomplete"
    assert "circular_object_reference" in {d["code"] for d in catalog["diagnostics"]}


@pytest.mark.parametrize(
    "ref", ["https://example.invalid/schema.json", "models.yaml#/Node", "#node"]
)
def test_no_network_reference_resolution(ref: str, monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("The extractor attempted network access")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    catalog = generate_document(response_document({"$ref": ref}))
    assert catalog["completeness"]["status"] == "incomplete"


def test_finite_candidate_validation_cannot_retrieve_external_schema(
    document: dict,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("The JSON Schema candidate validator attempted network access")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    document["paths"]["/items"]["get"]["parameters"] = [
        {
            "in": "query",
            "name": "p",
            "schema": {"$ref": "https://example.invalid/schema", "enum": [True]},
        }
    ]
    catalog = generate_document(document)
    assert catalog["completeness"]["status"] == "incomplete"
    assert catalog["requirements"]["parameter_value"] == []


def test_literal_refs_in_example_and_enum_data_are_not_references(document: dict) -> None:
    document["paths"]["/items"]["get"]["parameters"] = [
        {
            "in": "query",
            "name": "p",
            "schema": {"type": "object", "enum": [{"$ref": "literal-value"}]},
            "example": {"$ref": "also-literal"},
        }
    ]
    catalog = generate_document(document)
    assert catalog["completeness"]["status"] == "complete"
    assert catalog["requirements"]["parameter_value"][0]["target"]["value"] == {
        "$ref": "literal-value"
    }


def test_escaped_and_percent_encoded_json_pointer() -> None:
    doc = response_document({"$ref": "#/components/schemas/Holder/$defs/a~1b~0c%20name"})
    doc["components"] = {
        "schemas": {
            "Holder": {
                "$defs": {
                    "a/b~c name": {"type": "object", "properties": {"a/b~c": {"type": "string"}}}
                }
            }
        }
    }
    catalog = generate_document(doc)
    req = catalog["requirements"]["response_body_property"][0]
    assert "/components/schemas/Holder/$defs/a~1b~0c name/properties/a~1b~0c" in req["sources"]
    assert req["target"]["property_path"] == [{"kind": "property", "name": "a/b~c"}]


def test_external_path_parameter_is_unknown_not_proven_invalid(document: dict) -> None:
    document["paths"]["/items/{id}"] = document["paths"].pop("/items")
    document["paths"]["/items/{id}"]["parameters"] = [{"$ref": "params.yaml#/id"}]
    catalog = generate_document(document)
    assert catalog["validation"]["status"] == "valid"
    assert catalog["completeness"]["status"] == "incomplete"


def test_referenced_wrong_object_role_invalid(document: dict) -> None:
    document["components"] = {
        "schemas": {"NotResponse": {"description": "Schema", "content": "invalid"}}
    }
    document["paths"]["/items"]["get"]["responses"]["200"] = {
        "$ref": "#/components/schemas/NotResponse"
    }
    catalog = generate_document(document)
    assert catalog["completeness"]["status"] == "invalid"


def test_path_item_reference_merge_and_conflict(document: dict) -> None:
    document["components"] = {"pathItems": {"Shared": document["paths"]["/items"]}}
    document["paths"]["/items"] = {
        "$ref": "#/components/pathItems/Shared",
        "post": {"responses": {"201": {"description": "OK"}}},
    }
    catalog = generate_document(document)
    assert catalog["counts"]["operation"] == 2
    assert catalog["completeness"]["status"] == "complete"
    document["paths"]["/items"]["get"] = {"responses": {"204": {"description": "Local"}}}
    catalog = generate_document(document)
    assert catalog["completeness"]["status"] == "incomplete"
    assert {r["target"]["status"] for r in catalog["requirements"]["status_code"]} == {"204", "201"}


def test_default_cannot_add_class_when_both_already_known(document: dict) -> None:
    document["paths"]["/items"]["get"]["responses"] = {
        s: {"description": "Response"} for s in ["200", "400", "default"]
    }
    catalog = generate_document(document)
    assert catalog["completeness"]["by_criterion"]["status_code_class"] is True
    assert catalog["completeness"]["by_criterion"]["status_code"] is False


def test_oas30_nullable_boolean_parameter(document: dict) -> None:
    document["openapi"] = "3.0.3"
    document["paths"]["/items"]["get"]["parameters"] = [
        {
            "in": "query",
            "name": "b",
            "schema": {"type": "boolean", "nullable": True, "enum": [True, None]},
        }
    ]
    catalog = generate_document(document)
    assert {
        json.dumps(r["target"]["value"]) for r in catalog["requirements"]["parameter_value"]
    } == {"true", "null"}
