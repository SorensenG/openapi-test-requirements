"""Run the unchanged 0.2.0 generator only after checking the oracle freeze."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main() -> None:
    freeze = json.loads((HERE / "oracle-freeze.json").read_text())
    provenance = json.loads((HERE / "provenance.json").read_text())
    for name, digest in freeze["files_sha256"].items():
        assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == digest, name
    for name, digest in provenance["preserved_generator_tests_configuration_sha256"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    actual = HERE / "actual"
    actual.mkdir(exist_ok=True)
    records = []

    def run(label: str, command: list[str], seed: str = "0") -> None:
        result = subprocess.run(
            command,
            cwd=ROOT,
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
            check=False,
        )
        (actual / f"{label}.stdout.txt").write_text(result.stdout)
        (actual / f"{label}.stderr.txt").write_text(result.stderr)
        records.append(
            {"check": label, "command": command, "hash_seed": seed, "exit_code": result.returncode}
        )
        if label.endswith("tests") and result.returncode:
            raise RuntimeError(f"{label} failed; see preserved logs")

    source = "validation/receita-federal-rtc/input/openapi.original.json"
    target = "validation/receita-federal-rtc/actual"
    for label, seed, suffix in [("primary", "0", ""), ("repeat", "17", ".repeat")]:
        run(
            label,
            [
                sys.executable,
                "-m",
                "tr_generator",
                "generate",
                source,
                "--output",
                f"{target}/catalog{suffix}.json",
                "--summary",
                f"{target}/summary{suffix}.txt",
            ],
            seed,
        )
    run("existing-tests", [sys.executable, "-m", "pytest", "-q"])
    first = json.loads((actual / "catalog.json").read_text())
    execution = {
        "generator_base_commit": provenance["generator_base_commit"],
        "oracle_freeze_commit": "310c6db",
        "python": platform.python_version(),
        "platform": platform.platform(),
        "packages": {
            name: importlib.metadata.version(name)
            for name in ["openapi-test-requirements", "pytest", "jsonschema", "PyYAML"]
        },
        "configuration": first["configuration"],
        "checks": records,
        "catalog_repeat_byte_identical": (actual / "catalog.json").read_bytes()
        == (actual / "catalog.repeat.json").read_bytes(),
        "summary_repeat_byte_identical": (actual / "summary.txt").read_bytes()
        == (actual / "summary.repeat.txt").read_bytes(),
        "public_rfb_tests_executed": False,
    }
    (HERE / "execution.json").write_text(json.dumps(execution, ensure_ascii=False, indent=2) + "\n")
    (actual / "counts.json").write_text(
        json.dumps(
            {
                k: first[k]
                for k in [
                    "counts",
                    "total_requirements",
                    "counts_by_kind",
                    "totals_by_kind",
                    "completeness",
                ]
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n"
    )
    print(
        {
            "counts": first["counts"],
            "total": first["total_requirements"],
            "kinds": first["totals_by_kind"],
            "completeness": first["completeness"],
            "diagnostics": len(first["diagnostics"]),
            "checks": [(r["check"], r["exit_code"]) for r in records],
        }
    )


if __name__ == "__main__":
    main()
