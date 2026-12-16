"""Standard-library-only audit of catalogs against the immutable manual oracle.

Does not import the generator or extract expected requirements from the schemas.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "mini-experiment"


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def pointer(document: dict, location: str) -> object:
    node = document
    for part in location.split("/")[1:] if location else []:
        token = part.replace("~1", "/").replace("~0", "~")
        node = node[int(token)] if isinstance(node, list) else node[token]
    return node


def main() -> None:
    provenance = read(HERE / "provenance.json")
    for name, digest in provenance["generator_files_sha256"].items():
        assert hashlib.sha256((HERE.parents[1] / name).read_bytes()).hexdigest() == digest, name
    assert (
        hashlib.sha256((HERE / "expected-additions.json").read_bytes()).hexdigest()
        == provenance["reporting_expectations_sha256"]
    )
    assert (
        hashlib.sha256((OLD / "expected-requirements.json").read_bytes()).hexdigest()
        == provenance["original_oracle_sha256"]
    )
    before = read(OLD / "actual/catalog.json")
    after = read(HERE / "actual/catalog.json")
    oracle = read(OLD / "expected-requirements.json")
    additions = read(HERE / "expected-additions.json")
    document = read(OLD / "input/openapi.original.json")
    counts = []
    comparison = []
    pointers_checked = 0
    metadata_equal = True
    ids_equal = True
    legacy_equal = True
    all_ids = []
    for criterion, manual_rows in oracle["requirements"].items():
        expected = {canonical([row[1], row[2], row[3]]): row for row in manual_rows}
        actual = {
            canonical([row["path"], row["method"], row["target"]]): row
            for row in after["requirements"][criterion]
        }
        assert len(actual) == len(after["requirements"][criterion])
        old_rows = before["requirements"][criterion]
        old_by_target = {canonical([r["path"], r["method"], r["target"]]): r for r in old_rows}
        matches = sorted(set(expected) & set(actual))
        comparison.append(
            {
                "criterion": criterion,
                "expected": len(expected),
                "actual": len(actual),
                "matched": len(matches),
                "extra": sorted(set(actual) - set(expected)),
                "missing": sorted(set(expected) - set(actual)),
            }
        )
        kinds = after["counts_by_kind"][criterion]
        counts.append(
            [
                criterion,
                len(expected),
                before["counts"][criterion],
                len(actual),
                kinds["concrete"],
                kinds["symbolic"],
            ]
        )
        for key, row in actual.items():
            old = old_by_target.get(key)
            ids_equal &= old is not None and row["id"] == old["id"]
            metadata_equal &= old is not None and row["metadata"] == old["metadata"]
            legacy_equal &= old is not None and {k: row[k] for k in old} == old
            identity = {
                "policy_version": oracle["policy_version"],
                "criterion": criterion,
                "path": row["path"],
                "method": row["method"],
                "target": row["target"],
            }
            digest = hashlib.sha256(canonical(identity).encode()).hexdigest()
            assert row["id"] == f"tr:{criterion}:{digest}"
            all_ids.append(row["id"])
            for location in row["sources"]:
                pointer(document, location)
                pointers_checked += 1
            if key in expected:
                assert set(expected[key][4]) <= set(row["sources"])
        for kind in ["concrete", "symbolic"]:
            partition = after["requirement_ids_by_kind"][kind][criterion]
            assert partition == [
                r["id"] for r in after["requirements"][criterion] if r["kind"] == kind
            ]
            assert kinds[kind] == len(partition)
    assert len(set(all_ids)) == len(all_ids)

    generic = [
        d for d in after["diagnostics"] if d["code"] == "response_object_properties_undetermined"
    ]
    generic_contexts = [
        [
            d["context"]["operation"]["method"],
            d["context"]["operation"]["path"],
            d["context"]["response"],
            d["context"]["media_type"],
        ]
        for d in generic
    ]
    assert sorted(generic_contexts) == sorted(additions["generic_response_scopes"])
    for diagnostic in generic:
        assert pointer(document, diagnostic["source"]) == {"type": "object"}
        assert diagnostic["context"]["instance_path"] == []
        assert diagnostic["affects_completeness"] is True
    cycle = next(d for d in after["diagnostics"] if d["code"] == "circular_schema_reference")
    assert cycle["context"] == additions["cycle_context"]
    assert pointer(document, cycle["context"]["reference_source"]) == "#/components/schemas/Problem"
    errors = [d for d in after["diagnostics"] if d["code"] == "error_response_undocumented"]
    assert len(errors) == 9
    assert all(
        d["context"]["runtime_error_possibility"] == "unknown"
        and d["context"]["documented_response_selectors"] == ["200"]
        for d in errors
    )
    symbolic = [
        r for rows in after["requirements"].values() for r in rows if r["kind"] == "symbolic"
    ]
    assert all(
        r["criterion"] == "output_content_type" and r["symbolic_reasons"] == ["wildcard_media_type"]
        for r in symbolic
    )
    assert sorted(
        [[r["method"], r["path"], r["target"]["media_type"]] for r in symbolic]
    ) == sorted(additions["symbolic_output_media_targets"])
    assert dict(Counter(d["code"] for d in after["diagnostics"])) == additions["diagnostic_counts"]
    assert (
        sorted(c for c, complete in after["completeness"]["by_criterion"].items() if not complete)
        == additions["incomplete_criteria"]
    )
    assert before["completeness"]["by_criterion"] == after["completeness"]["by_criterion"]

    # Every old diagnostic survives; ten additionally carry contextual evidence.
    enriched = []
    for old in before["diagnostics"]:
        matches = [d for d in after["diagnostics"] if {k: d[k] for k in old} == old]
        assert len(matches) == 1
        if "context" in matches[0]:
            enriched.append(
                {"code": old["code"], "source": old["source"], "context": matches[0]["context"]}
            )
    for diagnostic in after["diagnostics"]:
        pointer(document, diagnostic["source"])
    equal_repeat = (HERE / "actual/catalog.json").read_bytes() == (
        HERE / "actual/catalog.repeat.json"
    ).read_bytes()
    equal_summary = (HERE / "actual/summary.txt").read_bytes() == (
        HERE / "actual/summary.repeat.txt"
    ).read_bytes()
    yaml_catalog = read(HERE / "actual/catalog.yaml.json")
    yaml_equivalent = {k: v for k, v in yaml_catalog.items() if k != "input_sha256"} == {
        k: v for k, v in after.items() if k != "input_sha256"
    }
    differences = {
        k: {"before": before.get(k), "after": value}
        for k, value in after.items()
        if k not in {"requirements", "diagnostics", "requirement_ids_by_kind"}
        and before.get(k) != value
    }
    output = {
        "scope": "catalog evidence comparison; no executed-test evaluation",
        "original_oracle_reused_unchanged": True,
        "input_sha256": after["input_sha256"],
        "criteria": comparison,
        "legacy_requirement_records_identical": legacy_equal,
        "ids_identical": ids_equal,
        "existing_metadata_identical": metadata_equal,
        "source_pointer_occurrences_verified": pointers_checked,
        "old_requirement_fields": [
            "id",
            "criterion",
            "path",
            "method",
            "target",
            "sources",
            "metadata",
        ],
        "new_requirement_fields": ["kind", "symbolic_reasons"],
        "top_level_changes": differences,
        "diagnostics": {
            "before_count": len(before["diagnostics"]),
            "after_count": len(after["diagnostics"]),
            "old_diagnostics_preserved": True,
            "context_enriched_count": len(enriched),
            "context_enriched": enriched,
            "added": generic,
        },
        "completeness_values_unchanged": before["completeness"]["by_criterion"]
        == after["completeness"]["by_criterion"],
        "catalog_repeat_byte_identical": equal_repeat,
        "summary_repeat_byte_identical": equal_summary,
        "yaml_serialization_control_equivalent_except_byte_hash": yaml_equivalent,
        "human_review_completed": False,
    }
    (HERE / "comparison.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
    with (HERE / "counts.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["criterion", "frozen_expected", "before", "after", "concrete", "symbolic"])
        writer.writerows(counts)
    assert all(not c["extra"] and not c["missing"] for c in comparison)
    assert legacy_equal and ids_equal and metadata_equal
    assert after["total_requirements"] == additions["nominal_total"]
    assert after["completeness"]["status"] == additions["completeness_status"]
    assert after["completeness"]["runtime_behavior_assessed"] is False
    assert after["totals_by_kind"] == {"concrete": 61, "symbolic": 4}
    assert after["input_sha256"] == additions["input_sha256"]
    assert equal_repeat and equal_summary and yaml_equivalent
    print("65 exact oracle matches; all legacy fields preserved; 61 concrete + 4 symbolic.")
    print("23 diagnostics: 14 preserved (10 contextualized) + 9 explicit generic-object gaps.")


if __name__ == "__main__":
    main()
