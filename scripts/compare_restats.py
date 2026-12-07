"""Compare static documented universes; never run API requests or coverage evaluation.

Run from the repository root with PYTHONPATH=. and a separate checkout of Restats
at 59c2c3d32a325ff5d878d8f270292bc8b0846512. This adapter uses its unchanged
parseOpenAPI3 function and the documented-denominator rules in core/statistic.py.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

import yaml

from tr_generator import generate_file


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--restats-root", type=Path, required=True)
    parser.add_argument("specifications", nargs="+", type=Path)
    args = parser.parse_args()
    module_spec = importlib.util.spec_from_file_location(
        "upstream_restats_parser", args.restats_root / "utils" / "parsers.py"
    )
    if module_spec is None or module_spec.loader is None:
        parser.error("Cannot load the upstream Restats parser")
    upstream = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(upstream)
    results = []
    for path in args.specifications:
        document = yaml.safe_load(path.read_text())
        ours = generate_file(path)
        row = {
            "input": str(path),
            "generator": ours["counts"],
            "generator_status": ours["completeness"]["status"],
        }
        try:
            parsed = upstream.parseOpenAPI3(document)
            ops = [
                op for key, methods in parsed.items() if key != "bases" for op in methods.values()
            ]
            row["restats_static_universe"] = {
                "path": len(parsed) - 1,
                "operation": len(ops),
                "parameter": sum(len(op["parameters"]) for op in ops),
                "parameter_value": sum(
                    len(set(v)) for op in ops for v in op["parameters"].values()
                ),
                "input_content_type": sum(len(op["consumes"]) for op in ops),
                "status_code_class": sum(len({s[0] for s in op["responses"]}) for op in ops),
                "status_code": sum(len(op["responses"]) for op in ops),
                "output_content_type": sum(len(op["produces"]) for op in ops),
            }
        except (AttributeError, KeyError, TypeError, ValueError) as exc:
            row["restats_parser_failure"] = {"type": type(exc).__name__, "message": str(exc)}
        results.append(row)
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
