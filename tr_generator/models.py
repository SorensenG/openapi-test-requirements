"""Catalog identities, deterministic aggregation and diagnostics."""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass, field
from enum import StrEnum

GENERATOR_VERSION = "0.1.0"
POLICY_VERSION = "1.0.0"
type JSON = None | bool | int | float | str | list[JSON] | dict[str, JSON]


class Criterion(StrEnum):
    PATH = "path"
    OPERATION = "operation"
    PARAMETER = "parameter"
    PARAMETER_VALUE = "parameter_value"
    INPUT_CONTENT_TYPE = "input_content_type"
    STATUS_CODE_CLASS = "status_code_class"
    STATUS_CODE = "status_code"
    RESPONSE_BODY_PROPERTY = "response_body_property"
    OUTPUT_CONTENT_TYPE = "output_content_type"


ALL_CRITERIA = tuple(Criterion)
METHODS = ("get", "put", "post", "delete", "options", "head", "patch", "trace")


def canonical(value: JSON) -> str:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def pointer(parent: str, token: str | int) -> str:
    return parent + "/" + str(token).replace("~", "~0").replace("/", "~1")


@dataclass
class Diagnostics:
    _items: dict[str, dict[str, JSON]] = field(default_factory=dict)

    def add(
        self,
        code: str,
        source: str,
        message: str,
        criteria: tuple[Criterion, ...] = (),
        *,
        incomplete: bool = False,
        severity: str | None = None,
    ) -> None:
        severity = severity or ("warning" if incomplete else "info")
        key = canonical([code, source, message, severity, incomplete])
        item = self._items.setdefault(
            key,
            {
                "code": code,
                "severity": severity,
                "message": message,
                "source": source,
                "criteria": [],
                "affects_completeness": incomplete,
            },
        )
        item["criteria"] = sorted(set(item["criteria"]) | {str(c) for c in criteria})

    def error(self, code: str, source: str, message: str) -> None:
        self.add(code, source, message, ALL_CRITERIA, incomplete=True, severity="error")

    @property
    def invalid(self) -> bool:
        return any(d["severity"] == "error" for d in self._items.values())

    def items(self) -> list[dict[str, JSON]]:
        return sorted(self._items.values(), key=lambda d: (d["source"], d["code"], canonical(d)))


@dataclass
class Requirements:
    _items: dict[str, dict[str, JSON]] = field(default_factory=dict)

    def add(
        self,
        criterion: Criterion,
        path: str,
        method: str | None,
        target: dict[str, JSON],
        sources: list[str] | tuple[str, ...],
        metadata: dict[str, JSON] | None = None,
    ) -> None:
        identity = canonical(
            {
                "policy_version": POLICY_VERSION,
                "criterion": str(criterion),
                "path": path,
                "method": method,
                "target": target,
            }
        )
        digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        identifier = f"tr:{criterion}:{digest}"
        item = self._items.setdefault(
            identifier,
            {
                "id": identifier,
                "criterion": str(criterion),
                "path": path,
                "method": method,
                "target": copy.deepcopy(target),
                "sources": [],
                "metadata": {},
            },
        )
        item["sources"] = sorted(set(item["sources"]) | set(sources))
        for key, value in (metadata or {}).items():
            if isinstance(value, list):
                values = {canonical(v): v for v in item["metadata"].get(key, []) + value}
                item["metadata"][key] = [copy.deepcopy(values[k]) for k in sorted(values)]
            else:
                item["metadata"][key] = copy.deepcopy(value)

    def grouped(self) -> dict[str, list[dict[str, JSON]]]:
        return {
            str(c): sorted(
                (r for r in self._items.values() if r["criterion"] == c),
                key=lambda r: (r["path"], r["method"] or "", canonical(r["target"])),
            )
            for c in Criterion
        }
