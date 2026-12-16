"""Public, offline catalog generation API."""

from __future__ import annotations

import hashlib
from pathlib import Path

from .context import Context
from .document import InputError, _check_json, parse_bytes, validate_document
from .extractors import EXTRACTORS
from .models import (
    CATALOG_FORMAT_VERSION,
    GENERATOR_VERSION,
    IDENTITY_POLICY_VERSION,
    JSON,
    POLICY_VERSION,
    RESPONSE_SHAPE_ANALYSIS_LIMIT,
    Criterion,
    Diagnostics,
    Requirements,
    canonical,
)


def _catalog(
    document: dict,
    digest: str,
    diagnostics: Diagnostics,
    requirements: Requirements,
    depth: int,
) -> dict[str, JSON]:
    invalid = diagnostics.invalid
    grouped = (Requirements() if invalid else requirements).grouped()
    by_criterion = {
        str(c): not invalid
        and not any(d["affects_completeness"] and c in d["criteria"] for d in diagnostics.items())
        for c in Criterion
    }
    counts = {key: len(rows) for key, rows in grouped.items()}
    counts_by_kind = {
        criterion: {kind: sum(r["kind"] == kind for r in rows) for kind in ("concrete", "symbolic")}
        for criterion, rows in grouped.items()
    }
    ids_by_kind = {
        kind: {
            criterion: [r["id"] for r in rows if r["kind"] == kind]
            for criterion, rows in grouped.items()
        }
        for kind in ("concrete", "symbolic")
    }
    return {
        "catalog_format_version": CATALOG_FORMAT_VERSION,
        "openapi_version": document.get("openapi")
        if isinstance(document.get("openapi"), str)
        else None,
        "input_sha256": digest,
        "generator_version": GENERATOR_VERSION,
        "extraction_policy_version": POLICY_VERSION,
        "requirement_identity_policy_version": IDENTITY_POLICY_VERSION,
        "configuration": {
            "max_schema_depth": depth,
            "response_property_identity": "instance_path",
            "response_shape_analysis_limit": RESPONSE_SHAPE_ANALYSIS_LIMIT,
        },
        "validation": {
            "status": "invalid" if invalid else "valid",
            "scope": "offline_structural_and_focused_semantic_checks",
        },
        "requirements": grouped,
        "counts": counts,
        "total_requirements": sum(counts.values()),
        "counts_by_kind": counts_by_kind,
        "totals_by_kind": {
            kind: sum(c[kind] for c in counts_by_kind.values()) for kind in ("concrete", "symbolic")
        },
        "requirement_ids_by_kind": ids_by_kind,
        "diagnostics": diagnostics.items(),
        "completeness": {
            "status": "invalid"
            if invalid
            else ("complete" if all(by_criterion.values()) else "incomplete"),
            "by_criterion": by_criterion,
            "scope": "documented_contract_under_extraction_policy",
            "runtime_behavior_assessed": False,
        },
    }


def generate_bytes(raw: bytes, *, input_format: str = "yaml", max_schema_depth: int = 64) -> dict:
    if not 1 <= max_schema_depth <= 128:
        raise ValueError("max_schema_depth must be between 1 and 128")
    digest = hashlib.sha256(raw).hexdigest()
    diagnostics = Diagnostics()
    requirements = Requirements()
    document: dict = {}
    try:
        document = parse_bytes(raw, input_format)
    except InputError as exc:
        diagnostics.error("invalid_input", "", str(exc))
        return _catalog(document, digest, diagnostics, requirements, max_schema_depth)
    try:
        if validate_document(document, diagnostics):
            ctx = Context(document, diagnostics, requirements, max_schema_depth)
            if not diagnostics.invalid:
                for extractor in EXTRACTORS:
                    extractor(ctx)
    except RecursionError:
        diagnostics.error(
            "document_recursion_limit",
            "",
            "The document exceeds safe parsing/validation recursion limits.",
        )
    return _catalog(document, digest, diagnostics, requirements, max_schema_depth)


def generate_document(document: dict, *, max_schema_depth: int = 64) -> dict:
    """Hash canonical JSON bytes for an in-memory document; use files for raw-byte hashes."""
    _check_json(document)
    return generate_bytes(
        canonical(document).encode("utf-8"), input_format="json", max_schema_depth=max_schema_depth
    )


def generate_file(
    path: str | Path, *, max_schema_depth: int = 64, input_format: str | None = None
) -> dict:
    path = Path(path)
    input_format = input_format or ("json" if path.suffix.lower() == ".json" else "yaml")
    return generate_bytes(
        path.read_bytes(), input_format=input_format, max_schema_depth=max_schema_depth
    )
