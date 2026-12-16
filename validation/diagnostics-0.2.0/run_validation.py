"""Run development checks without overwriting any 0.1.0 evidence.

Run from the repository root with an installed 0.2.0 environment. This compares
catalog evidence, never executed API tests or runtime coverage.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ACTUAL = HERE / "actual"
BASE = "d41ac7cbde378d9395149428b2b98835cee5bd8a"
MAIN = "e8a9318a0f46eb5bc6b2cd62b32e5bf43e312fd4"


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def json_file(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ruff", default="ruff", help="Ruff executable")
    args = parser.parse_args()
    ACTUAL.mkdir(exist_ok=True)
    history = git("ls-tree", "-r", "--name-only", BASE, "validation/mini-experiment").splitlines()
    for name in history:
        original = subprocess.check_output(["git", "show", f"{BASE}:{name}"], cwd=ROOT)
        assert (ROOT / name).read_bytes() == original, name
    manifest = ROOT / "validation/mini-experiment/SHA256SUMS"
    for line in manifest.read_text().splitlines():
        digest, name = line.split("  ", 1)
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    assert git("rev-parse", "main") == MAIN
    assert git("rev-parse", "validation/mini-experiment-openapi") == BASE

    records = []

    def run(name: str, command: list[str], expected: int = 0, seed: str = "0") -> None:
        result = subprocess.run(
            command,
            cwd=ROOT,
            env={**os.environ, "PYTHONHASHSEED": seed},
            text=True,
            capture_output=True,
            check=False,
        )
        (ACTUAL / f"{name}.stdout.txt").write_text(result.stdout, encoding="utf-8")
        (ACTUAL / f"{name}.stderr.txt").write_text(result.stderr, encoding="utf-8")
        records.append(
            {
                "check": name,
                "command": command,
                "hash_seed": seed,
                "expected_exit_code": expected,
                "exit_code": result.returncode,
            }
        )
        if result.returncode != expected:
            raise RuntimeError(f"{name}: exit {result.returncode}, expected {expected}")

    old_tests = [
        name
        for name in git("ls-tree", "-r", "--name-only", MAIN, "tests").splitlines()
        if Path(name).name.startswith("test_") and name.endswith(".py")
    ]
    run("original-tests", [sys.executable, "-m", "pytest", "-q", *old_tests])
    run("all-tests", [sys.executable, "-m", "pytest", "-q"])
    run("lint", [args.ruff, "check", "."])
    run("format", [args.ruff, "format", "--check", "."])
    run("public-corpus", [sys.executable, "scripts/validate_examples.py"])
    source = "validation/mini-experiment/input/openapi.original.json"
    target = HERE.relative_to(ROOT).as_posix() + "/actual"
    for name, seed, suffix in [("primary", "0", ""), ("repeat", "17", ".repeat")]:
        run(
            name,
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
            expected=1,
            seed=seed,
        )
    # YAML is an explicit serialization control, not a new scientific input.
    import yaml

    converted = ACTUAL / "serialization-control.yaml"
    converted.write_text(
        yaml.safe_dump(json.loads((ROOT / source).read_text()), sort_keys=False), encoding="utf-8"
    )
    run(
        "yaml-control",
        [
            sys.executable,
            "-m",
            "tr_generator",
            "generate",
            str(converted.relative_to(ROOT)),
            "--output",
            f"{target}/catalog.yaml.json",
        ],
        expected=1,
    )
    json_file(
        HERE / "execution.json",
        {
            "report_date": "2026-12-16",
            "generator_commit": git("rev-parse", "HEAD"),
            "production_files_dirty": bool(
                git("status", "--porcelain", "--", "tr_generator", "pyproject.toml")
            ),
            "baseline_validation_commit": BASE,
            "preserved_main_commit": MAIN,
            "historical_files_byte_verified": len(history),
            "historical_manifest_entries_verified": len(manifest.read_text().splitlines()),
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": {
                name: importlib.metadata.version(name)
                for name in ["openapi-test-requirements", "pytest", "ruff", "jsonschema", "PyYAML"]
            },
            "checks": records,
        },
    )
    print(f"Recorded {len(records)} successful checks; original evidence unchanged.")


if __name__ == "__main__":
    main()
