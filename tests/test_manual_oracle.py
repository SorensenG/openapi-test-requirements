"""Independent, hand-enumerated semantic requirements, committed before extraction code."""

import json
from pathlib import Path

import pytest

from tr_generator import generate_file

FIXTURES = Path(__file__).parent / "fixtures"
EXPECTED = json.loads((FIXTURES / "core.expected.json").read_text())


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


@pytest.mark.parametrize("criterion", EXPECTED)
def test_exact_manual_requirement_sets(criterion: str) -> None:
    catalog = generate_file(FIXTURES / "core.yaml")
    actual = catalog["requirements"][criterion]
    assert {canonical([r["path"], r["method"], r["target"]]) for r in actual} == {
        canonical(row) for row in EXPECTED[criterion]
    }
    assert len(actual) == len(EXPECTED[criterion])


def test_core_catalog_complete_and_counts() -> None:
    catalog = generate_file(FIXTURES / "core.yaml")
    assert catalog["completeness"]["status"] == "complete"
    assert catalog["counts"] == {key: len(rows) for key, rows in EXPECTED.items()}
    assert catalog["total_requirements"] == 38
