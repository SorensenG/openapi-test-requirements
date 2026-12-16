"""Compare frozen review sets with the actual, invalid catalog without hiding the gate.

An empty catalog after input rejection is not counted as extractor false negatives
or as successful agreement for sampled primitive responses.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(name: str) -> dict:
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def key(path: str, method: str | None, target: dict) -> str:
    return json.dumps(
        [path, method, target], sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )


def lookup(document: dict, location: str) -> object:
    node = document
    for part in location.split("/")[1:] if location else []:
        token = part.replace("~1", "/").replace("~0", "~")
        node = node[int(token)] if isinstance(node, list) else node[token]
    return node


def main() -> None:
    freeze = read("oracle-freeze.json")
    provenance = read("provenance.json")
    for name, digest in freeze["files_sha256"].items():
        assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest, name
    for name, digest in provenance["preserved_generator_tests_configuration_sha256"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    expected = read("expected-requirements.json")
    actual = read("actual/catalog.json")
    execution = read("execution.json")
    document = read("input/openapi.original.json")
    assert actual["validation"]["status"] == actual["completeness"]["status"] == "invalid"
    assert actual["total_requirements"] == 0
    assert actual["input_sha256"] == expected["input_sha256"] == provenance["input_sha256"]
    assert [r["exit_code"] for r in execution["checks"][:2]] == [2, 2]
    assert execution["catalog_repeat_byte_identical"] and execution["summary_repeat_byte_identical"]
    matrix = []
    criterion_comparison = []
    verified_sources = 0
    for criterion, rows in expected["census"].items():
        actual_keys = {
            key(r["path"], r["method"], r["target"]) for r in actual["requirements"][criterion]
        }
        assert len({key(r["path"], r["method"], r["target"]) for r in rows}) == len(rows)
        for row in rows:
            for source in row["expected_sources"]:
                lookup(document, source)
                verified_sources += 1
            matrix.append(
                [
                    criterion,
                    row["method"],
                    row["path"],
                    json.dumps(row["target"], ensure_ascii=False),
                    "blocked_by_input_validation",
                    None,
                ]
            )
        criterion_comparison.append(
            {
                "criterion": criterion,
                "review_scope": "census",
                "pre_registered_expected": len(rows),
                "extracted": len(actual_keys),
                "set_accuracy_assessed": False,
                "status": "blocked_by_input_validation",
            }
        )
    scope_comparison = []
    for unit in expected["property_sample"]:
        matching = [
            r
            for r in actual["requirements"]["response_body_property"]
            if r["path"] == unit["path"]
            and r["method"] == unit["method"]
            and r["target"]["response"] == unit["response"]
            and r["target"]["media_type"] == unit["media_type"]
        ]
        for row in unit["expected"]:
            lookup(document, row["declaration_source"])
            verified_sources += 1
            target = {
                "response": unit["response"],
                "media_type": unit["media_type"],
                "property_path": row["property_path"],
            }
            matrix.append(
                [
                    "response_body_property",
                    unit["method"],
                    unit["path"],
                    json.dumps(target, ensure_ascii=False),
                    "blocked_by_input_validation",
                    None,
                ]
            )
        scope_comparison.append(
            {k: unit[k] for k in ["path", "method", "response", "media_type"]}
            | {
                "pre_registered_expected": len(unit["expected"]),
                "extracted": len(matching),
                "set_accuracy_assessed": False,
                "status": "blocked_by_input_validation",
            }
        )
    for criterion, rows in actual["requirements"].items():
        assert rows == []
        assert actual["counts_by_kind"][criterion] == {"concrete": 0, "symbolic": 0}
        for kind in ["concrete", "symbolic"]:
            assert actual["requirement_ids_by_kind"][kind][criterion] == []
    for diagnostic in actual["diagnostics"]:
        lookup(document, diagnostic["source"])
        assert diagnostic["affects_completeness"] and diagnostic["severity"] == "error"
    baseline = json.loads((ROOT / "validation/diagnostics-0.2.0/actual/catalog.json").read_text())
    output = {
        "comparison_status": "blocked_by_invalid_input",
        "generator_version": actual["generator_version"],
        "source_validation": actual["validation"],
        "extraction_accuracy_assessed": False,
        "false_positive_false_negative_classification": (
            "not_applicable; extractors were not reached"
        ),
        "oracle_freeze_commit": "310c6db",
        "oracle_unchanged": True,
        "census": criterion_comparison,
        "property_sample": scope_comparison,
        "census_expected_targets": 598,
        "sample_expected_property_targets": 268,
        "reviewed_expectation_source_occurrences_verified": verified_sources,
        "actual_total": actual["total_requirements"],
        "actual_counts_by_kind": actual["counts_by_kind"],
        "actual_diagnostic_count": len(actual["diagnostics"]),
        "reproducibility": {
            "catalog_byte_identical": execution["catalog_repeat_byte_identical"],
            "summary_byte_identical": execution["summary_repeat_byte_identical"],
        },
        "previous_validation": {
            "generator_version": baseline["generator_version"],
            "total": baseline["total_requirements"],
            "kinds": baseline["totals_by_kind"],
            "validation": baseline["validation"],
            "completeness": baseline["completeness"],
            "diagnostics": len(baseline["diagnostics"]),
        },
        "conclusion": "Input rejection is supported independently. No accuracy claim is possible "
        "for the nine extractors on this document. Frozen source expectations remain intact, "
        "including empty primitive scopes.",
    }
    (HERE / "comparison.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    with (HERE / "review-matrix.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            ["criterion", "method", "path", "expected_target", "assessment", "accuracy_match"]
        )
        writer.writerows(matrix)
    with (HERE / "counts.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "criterion",
                "frozen_census_expected",
                "actual",
                "actual_concrete",
                "actual_symbolic",
                "assessment",
            ]
        )
        for criterion in actual["counts"]:
            writer.writerow(
                [
                    criterion,
                    expected["census_counts"].get(criterion, "sample only:268"),
                    0,
                    0,
                    0,
                    "blocked_by_input_validation",
                ]
            )
    print("Evidence integrity verified; source comparison remains BLOCKED by invalid input.")
    print(
        "598 census expectations and 268 sampled property expectations preserved; "
        "extractor accuracy NOT assessed."
    )


if __name__ == "__main__":
    main()
