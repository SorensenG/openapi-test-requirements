from pathlib import Path

import pytest

from tr_generator import generate_file


@pytest.mark.parametrize(
    "name,counts,status",
    [
        ("oai-petstore.yaml", [2, 3, 3, 0, 1, 3, 6, 12, 3], "incomplete"),
        ("oai-petstore-expanded.yaml", [2, 4, 5, 0, 1, 4, 8, 17, 4], "incomplete"),
        ("oai-3.1-mega.yaml", [2, 1, 0, 0, 0, 1, 0, 0, 0], "incomplete"),
        ("restats-petstore.json", [0] * 9, "invalid"),
    ],
)
def test_published_specification_counts(name: str, counts: list[int], status: str) -> None:
    # These counts were manually checked against the public source declarations.
    catalog = generate_file(Path("examples/public") / name)
    assert list(catalog["counts"].values()) == counts
    assert catalog["completeness"]["status"] == status


def test_visible_mymusic_facts_only() -> None:
    catalog = generate_file(Path(__file__).parent / "fixtures/mymusic-visible-projection.yaml")
    assert {r["target"]["value"] for r in catalog["requirements"]["parameter_value"]} == {
        "all",
        "original",
        "cover",
        "remix",
    }
    assert {r["target"]["status"] for r in catalog["requirements"]["status_code"]} == {
        "200",
        "400",
        "404",
    }
    assert {r["target"]["media_type"] for r in catalog["requirements"]["output_content_type"]} == {
        "application/json",
        "application/xml",
    }
    # The paper's hidden Song definition must never be reconstructed by the tool.
    assert catalog["requirements"]["response_body_property"] == []


def test_static_restats_overlap_manual_counts() -> None:
    catalog = generate_file(Path(__file__).parent / "fixtures/restats-overlap.yaml")
    assert list(catalog["counts"].values()) == [1, 2, 5, 8, 2, 3, 4, 5, 3]
    assert {
        (r["method"], r["target"]["in"], r["target"]["name"])
        for r in catalog["requirements"]["parameter"]
    } == {
        ("GET", "path", "id"),
        ("GET", "query", "mode"),
        ("GET", "query", "enabled"),
        ("POST", "path", "id"),
        ("POST", "body", "$body"),
    }
