"""Command line interface; JSON on stdout, readable summary on stderr."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .generator import generate_file
from .models import GENERATOR_VERSION


def summary(catalog: dict) -> str:
    lines = [
        "OpenAPI Test Requirement Generator",
        f"OpenAPI: {catalog['openapi_version'] or 'unknown'}",
        f"Input SHA-256: {catalog['input_sha256']}",
        f"Generator: {catalog['generator_version']} | "
        f"Policy: {catalog['extraction_policy_version']}",
        f"Extraction: {catalog['completeness']['status']}",
        "",
    ]
    for criterion, count in catalog["counts"].items():
        state = "complete" if catalog["completeness"]["by_criterion"][criterion] else "incomplete"
        lines.append(f"  {criterion:<28} {count:>6}  {state}")
    lines.extend([f"  {'TOTAL':<28} {catalog['total_requirements']:>6}", ""])
    lines.extend(
        f"[{d['severity']}] {d['code']} at {d['source'] or '<root>'}: {d['message']}"
        for d in catalog["diagnostics"]
    )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extract the nine REST API test requirement criteria offline."
    )
    parser.add_argument("--version", action="version", version=GENERATOR_VERSION)
    commands = parser.add_subparsers(dest="command", required=True)
    generate = commands.add_parser("generate", help="Generate a deterministic requirement catalog")
    generate.add_argument("specification", type=Path)
    generate.add_argument("--output", "-o", type=Path, help="JSON output file; stdout when omitted")
    generate.add_argument("--summary", type=Path, help="Also save the readable summary")
    generate.add_argument("--format", choices=("json", "yaml"), dest="input_format")
    generate.add_argument("--max-schema-depth", type=int, default=64)
    args = parser.parse_args(argv)
    try:
        paths = [p.resolve() for p in (args.specification, args.output, args.summary) if p]
        if len(set(paths)) != len(paths):
            parser.error("Input, output and summary must be different files.")
        catalog = generate_file(
            args.specification,
            max_schema_depth=args.max_schema_depth,
            input_format=args.input_format,
        )
        encoded = json.dumps(catalog, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        if args.output:
            args.output.write_text(encoded, encoding="utf-8")
        else:
            sys.stdout.write(encoded)
        readable = summary(catalog)
        sys.stderr.write(readable)
        if args.summary:
            args.summary.write_text(readable, encoding="utf-8")
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"tr-generator: {exc}\n")
        return 2
    status = catalog["completeness"]["status"]
    return 2 if status == "invalid" else (1 if status == "incomplete" else 0)
