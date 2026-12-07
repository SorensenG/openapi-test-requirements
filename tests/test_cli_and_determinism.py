import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from tr_generator import generate_bytes, generate_document, generate_file

FIXTURE = Path(__file__).parent / "fixtures" / "core.yaml"


def test_every_source_is_an_existing_original_pointer() -> None:
    document = yaml.safe_load(FIXTURE.read_text())
    catalog = generate_file(FIXTURE)
    # Independent RFC 6901 walk: do not call the resolver under test.
    for requirements in catalog["requirements"].values():
        for requirement in requirements:
            assert requirement["sources"]
            for source in requirement["sources"]:
                target = document
                for token in source.split("/")[1:] if source else []:
                    key = token.replace("~1", "/").replace("~0", "~")
                    target = target[int(key)] if isinstance(target, list) else target[key]


def test_hash_of_exact_input_bytes_and_repeatability() -> None:
    raw = FIXTURE.read_bytes()
    first = generate_bytes(raw)
    second = generate_bytes(raw)
    assert json.dumps(first) == json.dumps(second)
    assert first["input_sha256"] == hashlib.sha256(raw).hexdigest()
    modified = generate_bytes(raw + b"\n")
    assert modified["input_sha256"] != first["input_sha256"]
    assert modified["requirements"] == first["requirements"]


def test_unique_ids_and_mapping_order_invariance(document: dict) -> None:
    first = generate_document(document)
    second = generate_document(dict(reversed(list(document.items()))))
    assert first == second
    ids = [r["id"] for group in generate_file(FIXTURE)["requirements"].values() for r in group]
    assert len(set(ids)) == len(ids)
    assert all(len(identifier.rsplit(":", 1)[1]) == 64 for identifier in ids)


@pytest.mark.parametrize("extension", ["json", "yaml"])
def test_cli_json_yaml_and_readable_summary(tmp_path: Path, extension: str) -> None:
    spec = tmp_path / f"openapi.{extension}"
    doc = yaml.safe_load(FIXTURE.read_text())
    spec.write_text(
        json.dumps(doc) if extension == "json" else yaml.safe_dump(doc, sort_keys=False)
    )
    output = tmp_path / "catalog.json"
    summary = tmp_path / "summary.txt"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "tr_generator",
            "generate",
            str(spec),
            "--output",
            str(output),
            "--summary",
            str(summary),
        ],
        capture_output=True,
    )
    assert result.returncode == 0, result.stderr.decode()
    catalog = json.loads(output.read_text())
    assert catalog["total_requirements"] == 38
    assert "TOTAL" in summary.read_text()
    assert summary.read_bytes() == result.stderr
    assert result.stdout == b""


def test_repeated_cli_different_hash_seeds_is_byte_identical() -> None:
    outputs = []
    for seed in ("0", "17"):
        result = subprocess.run(
            [sys.executable, "-m", "tr_generator", "generate", str(FIXTURE)],
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
        )
        assert result.returncode == 0
        outputs.append((result.stdout, result.stderr))
    assert outputs[0] == outputs[1]
    assert json.loads(outputs[0][0])["total_requirements"] == 38


@pytest.mark.parametrize("kind,code", [("incomplete", 1), ("invalid", 2)])
def test_cli_exit_status_and_catalog_for_noncomplete_inputs(
    tmp_path: Path, document: dict, kind: str, code: int
) -> None:
    if kind == "invalid":
        document["info"] = {}
    else:
        document["paths"]["/items"]["get"]["responses"]["default"] = {"description": "Fallback"}
    spec = tmp_path / "input.json"
    spec.write_text(json.dumps(document))
    result = subprocess.run(
        [sys.executable, "-m", "tr_generator", "generate", str(spec)], capture_output=True
    )
    assert result.returncode == code
    assert json.loads(result.stdout)["completeness"]["status"] == kind


def test_cli_prevents_overwriting_input(tmp_path: Path) -> None:
    spec = tmp_path / "input.yaml"
    spec.write_bytes(FIXTURE.read_bytes())
    before = spec.read_bytes()
    result = subprocess.run(
        [sys.executable, "-m", "tr_generator", "generate", str(spec), "--output", str(spec)],
        capture_output=True,
    )
    assert result.returncode == 2
    assert spec.read_bytes() == before


def test_yaml_boolean_words_remain_enum_strings() -> None:
    raw = b"""openapi: 3.1.1
info: {title: Demo, version: '1.0'}
paths:
  /items:
    get:
      parameters:
        - {in: query, name: mode, schema: {enum: [on, off, yes, no]}}
      responses: {'200': {description: OK}}
"""
    catalog = generate_bytes(raw)
    assert {r["target"]["value"] for r in catalog["requirements"]["parameter_value"]} == {
        "on",
        "off",
        "yes",
        "no",
    }
