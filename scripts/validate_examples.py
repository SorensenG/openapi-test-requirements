"""Repeat offline public-example extraction, verify determinism and record evidence."""

from __future__ import annotations

import json
from pathlib import Path

from tr_generator import generate_file


def main() -> None:
    records = []
    for path in sorted(Path("examples/public").glob("*")):
        if path.suffix not in {".json", ".yaml"} or path.name == "sources.json":
            continue
        first, second = generate_file(path), generate_file(path)
        if first != second:
            raise RuntimeError(f"Nondeterministic extraction: {path}")
        records.append(
            {
                "input": str(path),
                "input_sha256": first["input_sha256"],
                "openapi_version": first["openapi_version"],
                "status": first["completeness"]["status"],
                "counts": first["counts"],
                "total": first["total_requirements"],
                "diagnostics": first["diagnostics"],
                "repeated_output_identical": True,
            }
        )
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
