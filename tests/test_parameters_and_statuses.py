from copy import deepcopy

import pytest

from tr_generator import generate_document


def targets(catalog: dict, criterion: str) -> list[dict]:
    return [r["target"] for r in catalog["requirements"][criterion]]


@pytest.mark.parametrize(
    "method", ["get", "put", "post", "delete", "options", "head", "patch", "trace"]
)
def test_all_eight_http_methods(document: dict, method: str) -> None:
    document["paths"]["/items"] = {method: {"responses": {"204": {"description": "OK"}}}}
    catalog = generate_document(document)
    assert [(r["path"], r["method"]) for r in catalog["requirements"]["operation"]] == [
        ("/items", method.upper())
    ]


def test_get_body_retained_but_semantics_are_explicitly_incomplete(document: dict) -> None:
    document["paths"]["/items"]["get"]["requestBody"] = {
        "content": {"application/json": {"schema": {"type": "boolean"}}}
    }
    catalog = generate_document(document)
    assert targets(catalog, "parameter") == [{"in": "body", "name": "$body"}]
    assert catalog["completeness"]["by_criterion"]["input_content_type"] is False


@pytest.mark.parametrize(
    "schema,expected",
    [
        ({"type": "boolean"}, [False, True]),
        ({"type": "boolean", "enum": [True]}, [True]),
        ({"enum": [True, 1, "1", None]}, [True, 1, "1", None]),
        ({"allOf": [{"enum": ["a", "b"]}, {"enum": ["b", "c"]}]}, ["b"]),
        ({"oneOf": [{"enum": ["a", "b"]}, {"enum": ["b", "c"]}]}, ["a", "c"]),
        ({"anyOf": [{"enum": ["a", "b"]}, {"enum": ["b", "c"]}]}, ["a", "b", "c"]),
        ({"type": ["boolean", "null"]}, [False, True]),
        ({"type": "string", "const": "a"}, []),
        ({"type": "array", "items": {"type": "string", "enum": ["a", "b"]}}, []),
    ],
)
def test_exact_whole_parameter_values(document: dict, schema: dict, expected: list) -> None:
    document["paths"]["/items"]["get"]["parameters"] = [
        {"in": "query", "name": "p", "schema": schema}
    ]
    catalog = generate_document(document)
    import json

    assert sorted(json.dumps(t["value"]) for t in targets(catalog, "parameter_value")) == sorted(
        json.dumps(v) for v in expected
    )


def test_one_body_parameter_with_root_values_across_media_types(document: dict) -> None:
    document["paths"]["/items"] = {
        "post": {
            "requestBody": {
                "content": {
                    "application/json": {"schema": {"type": "boolean"}},
                    "text/plain": {"schema": {"type": "boolean"}},
                }
            },
            "responses": {"201": {"description": "OK"}},
        }
    }
    catalog = generate_document(document)
    assert targets(catalog, "parameter") == [{"in": "body", "name": "$body"}]
    assert sorted(t["value"] for t in targets(catalog, "parameter_value")) == [False, True]
    assert len(targets(catalog, "input_content_type")) == 2


def test_primitive_body_and_same_named_locations(document: dict) -> None:
    document["paths"]["/items"]["get"]["parameters"] = [
        {"in": loc, "name": "p", "schema": {"enum": [loc]}} for loc in ["query", "header", "cookie"]
    ]
    catalog = generate_document(document)
    assert {t["in"] for t in targets(catalog, "parameter")} == {"query", "header", "cookie"}


def test_parameter_content_schema(document: dict) -> None:
    document["paths"]["/items"]["get"]["parameters"] = [
        {
            "in": "query",
            "name": "p",
            "content": {"application/json": {"schema": {"enum": ["a", "b"]}}},
        }
    ]
    assert {t["value"] for t in targets(generate_document(document), "parameter_value")} == {
        "a",
        "b",
    }


def test_unbounded_composed_parameter_diagnosed(document: dict) -> None:
    document["paths"]["/items"]["get"]["parameters"] = [
        {"in": "query", "name": "p", "schema": {"anyOf": [{"enum": ["a"]}, {"type": "string"}]}}
    ]
    catalog = generate_document(document)
    assert catalog["completeness"]["by_criterion"]["parameter_value"] is False
    assert targets(catalog, "parameter_value") == []


@pytest.mark.parametrize(
    "responses,classes,basis",
    [
        ({"200": {}, "400": {}, "500": {}}, {"successful", "erroneous"}, "documented"),
        ({"204": {}}, {"successful"}, "documented"),
        ({"404": {}}, {"successful", "erroneous"}, "assumed"),
        ({"302": {}}, {"successful"}, "assumed"),
        ({"default": {}}, {"successful"}, "assumed"),
        ({"2XX": {}, "4XX": {}, "5XX": {}}, {"successful", "erroneous"}, "documented"),
    ],
)
def test_success_error_universe(document: dict, responses: dict, classes: set, basis: str) -> None:
    document["paths"]["/items"]["get"]["responses"] = {
        k: {"description": "Response", **v} for k, v in responses.items()
    }
    catalog = generate_document(document)
    assert {t["class"] for t in targets(catalog, "status_code_class")} == classes
    successful = next(
        r
        for r in catalog["requirements"]["status_code_class"]
        if r["target"]["class"] == "successful"
    )
    assert successful["metadata"]["basis"] == basis
    assert {t["status"] for t in targets(catalog, "status_code")} == set(responses)


def test_ranges_default_and_wildcards_are_symbolic_and_incomplete(document: dict) -> None:
    op = document["paths"]["/items"]["get"]
    op["responses"] = {
        "2XX": {"description": "OK", "content": {"*/*": {}}},
        "default": {"description": "Other"},
    }
    catalog = generate_document(document)
    assert targets(catalog, "output_content_type") == [{"media_type": "*/*"}]
    assert catalog["completeness"]["status"] == "incomplete"
    assert catalog["completeness"]["by_criterion"]["status_code"] is False
    assert catalog["completeness"]["by_criterion"]["status_code_class"] is False
    assert catalog["completeness"]["by_criterion"]["output_content_type"] is False


def test_inherited_referenced_parameter_override(document: dict) -> None:
    document["components"] = {
        "parameters": {"P": {"in": "query", "name": "p", "schema": {"enum": ["old"]}}}
    }
    document["paths"]["/items"]["parameters"] = [{"$ref": "#/components/parameters/P"}]
    document["paths"]["/items"]["get"]["parameters"] = [
        {"in": "query", "name": "p", "schema": {"enum": ["new"]}}
    ]
    document["paths"]["/items"]["post"] = deepcopy(document["paths"]["/items"]["get"])
    del document["paths"]["/items"]["post"]["parameters"]
    catalog = generate_document(document)
    assert {
        (r["method"], r["target"]["value"]) for r in catalog["requirements"]["parameter_value"]
    } == {("GET", "new"), ("POST", "old")}
    inherited = next(r for r in catalog["requirements"]["parameter"] if r["method"] == "POST")
    assert "/components/parameters/P" in inherited["sources"]
    assert "/paths/~1items/parameters/0" in inherited["sources"]
