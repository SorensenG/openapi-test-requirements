"""Audit only this frozen catalog and its pre-registered manual oracle.

Standard-library-only evidence comparison. This script does not import the
generator, enumerate expected TRs from schemas, run tests against an API, or
evaluate an executed/generated test suite. It never edits production files.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPOSITORY = ROOT.parent.parent


def read_json(relative: str) -> dict:
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def write_json(relative: str, value: object) -> None:
    (ROOT / relative).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def semantic(criterion: str, path: str, method: str | None, target: dict) -> str:
    return canonical([criterion, path, method, target])


def resolve(document: dict, source: str) -> object:
    node = document
    for part in source.split("/")[1:] if source else []:
        token = part.replace("~1", "/").replace("~0", "~")
        node = node[int(token)] if isinstance(node, list) else node[token]
    return node


def op_pointer(path: str, method: str) -> str:
    escaped = path.replace("~", "~0").replace("/", "~1")
    return f"/paths/{escaped}/{method.lower()}"


def main() -> None:
    freeze = read_json("oracle-freeze.json")
    provenance = read_json("provenance.json")
    oracle = read_json("expected-requirements.json")
    expected_counts = read_json("expected-counts.json")
    actual = read_json("actual/catalog.json")
    execution = read_json("execution.json")
    document = read_json("input/openapi.original.json")

    for name, digest in freeze["oracle_files_sha256"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    for name, digest in provenance["generator_file_sha256"].items():
        assert hashlib.sha256((REPOSITORY / name).read_bytes()).hexdigest() == digest, name
    assert actual["input_sha256"] == provenance["sha256"] == oracle["source_sha256"]
    assert actual["generator_version"] == provenance["generator_version"]
    assert actual["extraction_policy_version"] == oracle["policy_version"]
    assert actual["configuration"] == provenance["configuration"]
    assert actual["validation"]["status"] == "valid"
    assert set(actual["requirements"]) == set(oracle["requirements"])

    records = []
    counts = []
    matrix = []
    all_actual_ids: list[str] = []
    original_pointer_checks = 0
    oracle_pointer_checks = 0
    evidence_inclusion_checks = 0
    metadata_checks = 0
    for criterion, expected_rows in oracle["requirements"].items():
        expected = {semantic(criterion, row[1], row[2], row[3]): row for row in expected_rows}
        observed_rows = actual["requirements"][criterion]
        observed = {
            semantic(criterion, row["path"], row["method"], row["target"]): row
            for row in observed_rows
        }
        assert len(expected) == len(expected_rows), (criterion, "duplicate manual target")
        assert len(observed) == len(observed_rows), (criterion, "duplicate extracted target")
        assert len(expected_rows) == expected_counts["counts"][criterion]
        assert actual["counts"][criterion] == len(observed_rows)
        for row in observed_rows:
            assert row["criterion"] == criterion
            all_actual_ids.append(row["id"])
            identity = {
                "policy_version": oracle["policy_version"],
                "criterion": criterion,
                "path": row["path"],
                "method": row["method"],
                "target": row["target"],
            }
            digest = hashlib.sha256(canonical(identity).encode("utf-8")).hexdigest()
            assert row["id"] == f"tr:{criterion}:{digest}"
            assert row["sources"] == sorted(set(row["sources"])) and row["sources"]
            for source in row["sources"]:
                resolve(document, source)
                original_pointer_checks += 1
        for key, row in expected.items():
            manual_id, path, method, target, evidence = row
            for source in evidence:
                resolve(document, source)
                oracle_pointer_checks += 1
            match = observed.get(key)
            if match:
                assert set(evidence).issubset(match["sources"]), manual_id
                evidence_inclusion_checks += 1
                if criterion == "parameter":
                    assert match["metadata"]["required"] is True
                    metadata_checks += 1
                if criterion == "status_code_class":
                    assert match["metadata"]["basis"] == "documented"
                    metadata_checks += 1
                if criterion == "response_body_property":
                    annotation = oracle["response_property_required_in_immediate_parent"][manual_id]
                    assert match["metadata"]["declarations"] == [
                        {"source": evidence[0], "required": annotation}
                    ]
                    metadata_checks += 1
            matrix.append(
                {
                    "manual_id": manual_id,
                    "criterion": criterion,
                    "path": path,
                    "method": method or "",
                    "target_json": canonical(target),
                    "set_comparison": "matched" if match else "missing",
                    "generator_id": match["id"] if match else "",
                    "manual_evidence_json": canonical(evidence),
                    "generator_sources_json": canonical(match["sources"]) if match else "[]",
                    "generator_metadata_json": canonical(match["metadata"]) if match else "{}",
                    "human_review_decision": "",
                    "human_review_comment": "",
                }
            )
        extras = [observed[k] for k in sorted(set(observed) - set(expected))]
        missing = [expected[k] for k in sorted(set(expected) - set(observed))]
        records.append(
            {
                "criterion": criterion,
                "expected_count": len(expected),
                "extracted_count": len(observed),
                "matched_count": len(set(expected) & set(observed)),
                "potential_false_positives": extras,
                "potential_false_negatives": missing,
            }
        )
        counts.append(
            {
                "criterion": criterion,
                "expected": len(expected),
                "extracted": len(observed),
                "matched": len(set(expected) & set(observed)),
                "extra": len(extras),
                "missing": len(missing),
                "policy_completeness": actual["completeness"]["by_criterion"][criterion],
                "zero_domain_note": "no documented enum/boolean parameter"
                if criterion == "parameter_value"
                else "",
            }
        )
    assert len(all_actual_ids) == len(set(all_actual_ids)) == actual["total_requirements"]

    # These nine contexts were identified in the source before extraction (protocol §ambiguities).
    generic_contexts = [
        ("GET", "/api/project/{code}", "application/json"),
        ("GET", "/api/project/{code}", "application/xml"),
        ("PUT", "/api/project/{code}", "application/json"),
        ("DELETE", "/api/project/{code}", "*/*"),
        ("POST", "/api/subproblem", "application/json"),
        ("POST", "/api/project", "application/json"),
        ("POST", "/api/problem/{code}", "*/*"),
        ("DELETE", "/api/problem/{code}", "*/*"),
        ("DELETE", "/api/problem/{code}/all", "*/*"),
    ]
    generic_rows = []
    for method, path, media in generic_contexts:
        media_pointer = media.replace("/", "~1")
        source = op_pointer(path, method) + f"/responses/200/content/{media_pointer}/schema"
        assert resolve(document, source) == {"type": "object"}
        named = [
            r
            for r in actual["requirements"]["response_body_property"]
            if r["method"] == method
            and r["path"] == path
            and r["target"]["response"] == "200"
            and r["target"]["media_type"] == media
        ]
        assert not named
        generic_rows.append(
            {
                "method": method,
                "path": path,
                "response": "200",
                "media_type": media,
                "source": source,
                "documented_named_properties": 0,
                "actual_response_properties": "unknown from this contract",
                "distinct_underspecification_diagnostic_emitted": False,
            }
        )

    cycle_evidence = [
        "/paths/~1api~1problem~1{code}/get/responses/200/content/application~1json/schema/items/$ref",
        "/components/schemas/Problem/properties/project/$ref",
        "/components/schemas/Project/properties/problem/items/$ref",
    ]
    assert [resolve(document, p) for p in cycle_evidence] == [
        "#/components/schemas/Problem",
        "#/components/schemas/Project",
        "#/components/schemas/Problem",
    ]
    diagnostic_audit = []
    for index, diagnostic in enumerate(actual["diagnostics"], 1):
        value = resolve(document, diagnostic["source"])
        code = diagnostic["code"]
        if code == "circular_schema_reference":
            assert diagnostic["source"] == "/components/schemas/Problem"
            reason = "Confirmed cycle Problem.project -> Project.problem.items -> Problem."
            evidence = cycle_evidence
            scope = "GET /api/problem/{code}; 200; application/json; [].project.problem[]"
        elif code == "wildcard_media_type":
            assert diagnostic["source"].endswith("/content/*~1*")
            assert isinstance(value, dict)
            reason = "The literal content key is */*; concrete output media are not enumerated."
            evidence = [diagnostic["source"]]
            scope = diagnostic["source"]
        elif code == "error_response_undocumented":
            assert set(value) == {"200"}
            reason = "Only 200 is documented. This does not establish absence of runtime errors."
            evidence = [diagnostic["source"]]
            scope = diagnostic["source"]
        else:
            raise AssertionError(f"Diagnostic needs case-specific investigation: {diagnostic}")
        diagnostic_audit.append(
            {
                "audit_id": f"D{index:02}",
                "diagnostic": diagnostic,
                "investigated": True,
                "source_supports_diagnostic": True,
                "scope": scope,
                "evidence": evidence,
                "assessment": reason,
            }
        )
    assert len(diagnostic_audit) == 14
    assert Counter(d["diagnostic"]["code"] for d in diagnostic_audit) == {
        "circular_schema_reference": 1,
        "wildcard_media_type": 4,
        "error_response_undocumented": 9,
    }
    expected_incomplete = set(expected_counts["expected_incomplete_criteria"])
    assert {
        c for c, complete in actual["completeness"]["by_criterion"].items() if not complete
    } == expected_incomplete
    assert actual["completeness"]["status"] == "incomplete"
    assert all(r["exit_code"] == 1 for r in execution["runs"])
    assert (ROOT / "actual/catalog.json").read_bytes() == (
        ROOT / "actual/catalog.repeat.json"
    ).read_bytes()
    assert (ROOT / "actual/summary.txt").read_bytes() == (
        ROOT / "actual/summary.repeat.txt"
    ).read_bytes()
    for run in execution["runs"]:
        filename = "catalog.json" if run["label"] == "primary" else "catalog.repeat.json"
        assert (
            hashlib.sha256((ROOT / "actual" / filename).read_bytes()).hexdigest()
            == run["catalog_sha256"]
        )
    main_ref = subprocess.check_output(
        ["git", "rev-parse", "main"], cwd=REPOSITORY, text=True
    ).strip()
    assert main_ref == provenance["main_ref_at_start"]
    subprocess.run(
        [
            "git",
            "diff",
            "--exit-code",
            provenance["generator_commit"],
            "--",
            "tr_generator",
            "pyproject.toml",
            "requirements-dev.lock",
            "tests",
        ],
        cwd=REPOSITORY,
        check=True,
        capture_output=True,
    )

    comparison = {
        "scope": "semantic sets in the frozen known policy universe; not test-suite coverage",
        "oracle_freeze_commit": execution["oracle_freeze_commit"],
        "oracle_sha256": freeze["oracle_files_sha256"]["expected-requirements.json"],
        "expected_total": 65,
        "extracted_total": actual["total_requirements"],
        "criteria": records,
        "potential_false_positive_count": sum(len(r["potential_false_positives"]) for r in records),
        "potential_false_negative_count": sum(len(r["potential_false_negatives"]) for r in records),
        "unknown_behavioral_requirements_quantifiable": False,
        "scientific_conclusion": "Known sets agree; extraction incomplete; human review pending.",
    }
    write_json("comparison.json", comparison)
    write_json(
        "diagnostic-audit.json",
        {
            "diagnostics": diagnostic_audit,
            "generic_response_schema_gaps": generic_rows,
            "warning_count": 5,
            "information_count": 9,
        },
    )
    with (ROOT / "comparison-counts.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(counts[0]))
        writer.writeheader()
        writer.writerows(counts)
    with (ROOT / "review-matrix.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(matrix[0]))
        writer.writeheader()
        writer.writerows(matrix)
    write_json(
        "actual/counts.json",
        {
            "counts": actual["counts"],
            "total_requirements": actual["total_requirements"],
            "completeness": actual["completeness"],
        },
    )
    verification = {
        "source_and_oracle_hashes_verified": True,
        "production_code_and_existing_tests_unchanged": True,
        "main_ref_unchanged": True,
        "all_semantic_sets_match": all(
            not r["potential_false_positives"] and not r["potential_false_negatives"]
            for r in records
        ),
        "deterministic_ids_verified": len(all_actual_ids),
        "original_requirement_pointer_occurrences_checked": original_pointer_checks,
        "manual_pointer_occurrences_checked": oracle_pointer_checks,
        "manual_evidence_containment_checks": evidence_inclusion_checks,
        "requiredness_and_status_basis_checks": metadata_checks,
        "individual_diagnostics_investigated": len(diagnostic_audit),
        "generic_schema_gaps_confirmed": len(generic_rows),
        "repeated_catalog_and_summary_byte_identical": True,
        "review_status": "pending human review; no scientific approval inferred",
    }
    write_json("verification.json", verification)
    print(json.dumps(verification, indent=2))


if __name__ == "__main__":
    main()
