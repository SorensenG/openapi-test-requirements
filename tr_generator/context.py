"""Effective operation inputs and resolved response declarations."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .models import ALL_CRITERIA, METHODS, Criterion, Diagnostics, Requirements, pointer
from .references import LocalResolver, View


@dataclass(frozen=True)
class Response:
    status: str
    declaration: View
    resolved: View | None


@dataclass(frozen=True)
class Operation:
    path: str
    method: str
    view: View
    parameters: tuple[View, ...]
    body_declaration: View | None
    body: View | None
    responses: tuple[Response, ...]


@dataclass
class Context:
    document: dict
    diagnostics: Diagnostics
    requirements: Requirements
    max_schema_depth: int = 64

    def __post_init__(self) -> None:
        self.is_31 = self.document["openapi"].startswith("3.1.")
        self.resolver = LocalResolver(self.document, self.diagnostics, self.is_31)
        self.operations = self._operations()

    def _parameters(self, view: View) -> tuple[dict[tuple[str, str], View], bool]:
        parameters: dict[tuple[str, str], View] = {}
        seen: set[tuple[str, str]] = set()
        unresolved = False
        for i in range(len(view.data.get("parameters", []))):
            param = self.resolver.resolve(
                view.child("parameters").child(i),
                "parameter",
                (Criterion.PARAMETER, Criterion.PARAMETER_VALUE),
            )
            if param is None:
                unresolved = True
                continue
            key = (param.data["in"], param.data["name"])
            if key in seen:
                self.diagnostics.error(
                    "duplicate_parameter",
                    param.pointer,
                    "Duplicate (in, name) parameter within one parameter list.",
                )
            seen.add(key)
            if key[0] == "header" and key[1].lower() in {"accept", "content-type", "authorization"}:
                self.diagnostics.add(
                    "ignored_reserved_header_parameter",
                    param.pointer,
                    "OpenAPI requires this reserved header parameter definition to be ignored.",
                )
                continue
            parameters[key] = param
        return parameters, unresolved

    def _operations(self) -> tuple[Operation, ...]:
        operations: list[Operation] = []
        operation_ids: set[str] = set()
        root = View(self.document, "")
        if self.document.get("webhooks"):
            self.diagnostics.add(
                "unsupported_webhooks",
                "/webhooks",
                "Webhook operations are outside this initial paths-based extraction policy.",
                ALL_CRITERIA,
                incomplete=True,
            )
        for path in sorted(self.document.get("paths", {})):
            if path.startswith("x-"):
                continue
            path_view = root.child("paths").child(path)
            path_item = self.resolver.resolve(path_view, "path_item", ALL_CRITERIA)
            if path_item is None:
                continue
            inherited, inherited_unresolved = self._parameters(path_item)
            if not any(m in path_item.data for m in METHODS):
                self.diagnostics.add(
                    "empty_path_item",
                    path_view.pointer,
                    "This path declares no available operations.",
                )
            for method in METHODS:
                if method not in path_item.data:
                    continue
                op_view = path_item.child(method)
                op_id = op_view.data.get("operationId")
                if op_id is not None:
                    if op_id in operation_ids:
                        self.diagnostics.error(
                            "duplicate_operation_id",
                            pointer(op_view.pointer, "operationId"),
                            "operationId must be unique within the API.",
                        )
                    operation_ids.add(op_id)
                local, local_unresolved = self._parameters(op_view)
                effective = {**inherited, **local}
                path_names = set(re.findall(r"\{([^{}]+)\}", path))
                declared = {name for loc, name in effective if loc == "path"}
                missing = path_names - declared
                if declared - path_names or (
                    missing and not (local_unresolved or inherited_unresolved)
                ):
                    self.diagnostics.error(
                        "path_parameter_mismatch",
                        op_view.pointer,
                        "Template variables and declared path parameters must match.",
                    )
                elif missing:
                    self.diagnostics.add(
                        "path_parameter_validation_incomplete",
                        op_view.pointer,
                        "An unresolved parameter may supply the missing template variable.",
                        (Criterion.PARAMETER, Criterion.PARAMETER_VALUE),
                        incomplete=True,
                    )
                for param in effective.values():
                    if param.data["in"] == "path" and param.data.get("required") is not True:
                        self.diagnostics.error(
                            "path_parameter_not_required",
                            param.pointer,
                            "Path parameters must be required.",
                        )
                    if ("schema" in param.data) == ("content" in param.data):
                        self.diagnostics.error(
                            "parameter_schema_or_content",
                            param.pointer,
                            "A parameter must define exactly one of schema or content.",
                        )
                body_decl = op_view.child("requestBody") if "requestBody" in op_view.data else None
                body = (
                    self.resolver.resolve(
                        body_decl,
                        "request_body",
                        (Criterion.PARAMETER_VALUE, Criterion.INPUT_CONTENT_TYPE),
                    )
                    if body_decl
                    else None
                )
                if body_decl and method in {"get", "head", "delete"}:
                    self.diagnostics.add(
                        "unusual_request_body",
                        body_decl.pointer,
                        "Body semantics vary across HTTP/OAS versions for this method; "
                        "declared bodies are retained by policy.",
                        (
                            Criterion.PARAMETER,
                            Criterion.PARAMETER_VALUE,
                            Criterion.INPUT_CONTENT_TYPE,
                        ),
                        incomplete=True,
                    )
                responses: list[Response] = []
                for status in sorted(op_view.data.get("responses", {})):
                    if status.startswith("x-"):
                        continue
                    declaration = op_view.child("responses").child(status)
                    resolved = self.resolver.resolve(
                        declaration,
                        "response",
                        (Criterion.RESPONSE_BODY_PROPERTY, Criterion.OUTPUT_CONTENT_TYPE),
                    )
                    responses.append(Response(status, declaration, resolved))
                if op_view.data.get("callbacks"):
                    self.diagnostics.add(
                        "unsupported_callbacks",
                        pointer(op_view.pointer, "callbacks"),
                        "Callback operations are outside this initial paths-based policy.",
                        ALL_CRITERIA,
                        incomplete=True,
                    )
                operations.append(
                    Operation(
                        path,
                        method.upper(),
                        op_view,
                        tuple(effective[k] for k in sorted(effective)),
                        body_decl,
                        body,
                        tuple(responses),
                    )
                )
        return tuple(operations)
