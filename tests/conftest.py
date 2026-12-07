"""Small documents assembled independently of generator code."""

from copy import deepcopy

import pytest


@pytest.fixture
def document() -> dict:
    return {
        "openapi": "3.1.1",
        "info": {"title": "Manual fixture", "version": "1.0"},
        "paths": {"/items": {"get": {"responses": {"200": {"description": "OK"}}}}},
    }


def response_document(schema: dict | bool, version: str = "3.1.1") -> dict:
    return {
        "openapi": version,
        "info": {"title": "Schema fixture", "version": "1.0"},
        "paths": {
            "/items": {
                "get": {
                    "responses": {
                        "200": {
                            "description": "OK",
                            "content": {"application/json": {"schema": deepcopy(schema)}},
                        }
                    }
                }
            }
        },
    }
