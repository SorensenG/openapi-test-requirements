"""Root-document JSON Pointer references. No network or filesystem retrieval."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import unquote

from .models import METHODS, Criterion, Diagnostics, JSON, pointer


@dataclass(frozen=True)
class View:
    data: JSON
    pointer: str
    trail: tuple[str, ...] = ()
    locations: dict[str, str] = field(default_factory=dict)

    @property
    def sources(self) -> tuple[str, ...]:
        return tuple(sorted({self.pointer, *self.trail}))

    def child(self, key: str | int) -> View:
        return View(self.data[key], self.locations.get(str(key), pointer(self.pointer, key)), self.trail)


class LocalResolver:
    def __init__(self, document: dict, diagnostics: Diagnostics, is_31: bool) -> None:
        self.document = document
        self.diagnostics = diagnostics
        self.is_31 = is_31

    def lookup(self, ref: str) -> tuple[JSON, str]:
        fragment = unquote(ref[1:], errors="strict")
        if fragment and not fragment.startswith("/"):
            raise ValueError("Only JSON Pointer fragments are supported")
        node: JSON = self.document
        for token in fragment.split("/")[1:] if fragment else []:
            if re.search(r"~(?:[^01]|$)", token):
                raise KeyError("Invalid JSON Pointer escape")
            token = token.replace("~1", "/").replace("~0", "~")
            if isinstance(node, list):
                if not re.fullmatch(r"0|[1-9][0-9]*", token):
                    raise KeyError("Invalid array index")
                node = node[int(token)]
            else:
                node = node[token]
        return node, fragment

    def target(self, view: View, criteria: tuple[Criterion, ...]) -> View | None:
        ref = view.data["$ref"]
        source = pointer(view.pointer, "$ref")
        if not isinstance(ref, str):
            self.diagnostics.error("invalid_reference", source, "$ref must be a string.")
            return None
        if not ref.startswith("#"):
            self.diagnostics.add("external_reference", source,
                "External references are not retrieved; supply a bundled single-document input.",
                criteria, incomplete=True)
            return None
        try:
            node, target_pointer = self.lookup(ref)
        except ValueError:
            self.diagnostics.add("unsupported_reference_fragment", source,
                "Anchor fragments are unsupported; use a root-document JSON Pointer.",
                criteria, incomplete=True)
            return None
        except (KeyError, IndexError, TypeError, UnicodeError):
            self.diagnostics.error("unresolved_local_reference", source,
                "The local JSON Pointer does not resolve to an existing element.")
            return None
        return View(node, target_pointer, (*view.trail, view.pointer, source))

    def resolve(
        self, view: View, kind: str, criteria: tuple[Criterion, ...],
        active: tuple[str, ...] = (),
    ) -> View | None:
        if not isinstance(view.data, dict):
            self.diagnostics.error("reference_target_type", view.pointer,
                f"Expected an object for {kind}.")
            return None
        if "$ref" not in view.data:
            return self._check_kind(view, kind)
        if view.pointer in active:
            self.diagnostics.add("circular_object_reference", view.pointer,
                "Circular non-schema reference cannot be resolved.", criteria, incomplete=True)
            return None
        target = self.target(view, criteria)
        if target is None:
            return None
        resolved = self.resolve(target, kind, criteria, (*active, view.pointer))
        if resolved is None:
            return None
        siblings = {k: v for k, v in view.data.items() if k != "$ref"}
        if kind == "path_item" and siblings:
            overlap = set(siblings) & set(resolved.data)
            if overlap:
                self.diagnostics.add("path_item_ref_conflict", view.pointer,
                    "Path Item reference fields overlap; local fields take precedence by policy.",
                    criteria, incomplete=True)
            data = {**resolved.data, **siblings}
            locations = {k: resolved.locations.get(k, pointer(resolved.pointer, k))
                         for k in resolved.data}
            locations.update({k: pointer(view.pointer, k) for k in siblings})
            return View(data, resolved.pointer, resolved.trail, locations)
        ignored = set(siblings) - ({"summary", "description"} if self.is_31 else set())
        if ignored:
            self.diagnostics.add("ignored_reference_siblings", view.pointer,
                "Reference Object siblings outside the version's allowed annotations are ignored.")
        return resolved

    def _check_kind(self, view: View, kind: str) -> View | None:
        required = {
            "parameter": ("in", "name"), "request_body": ("content",),
            "response": ("description",),
        }.get(kind, ())
        if any(k not in view.data for k in required):
            self.diagnostics.error("reference_target_type", view.pointer,
                f"The referenced element is not a valid {kind} object.")
            return None
        if kind == "parameter" and (
            view.data["in"] not in {"path", "query", "header", "cookie"}
            or not isinstance(view.data["name"], str)
        ):
            self.diagnostics.error("reference_target_type", view.pointer,
                "A parameter needs a supported location and a string name.")
            return None
        if kind == "path_item" and any(k in view.data for k in ("type", "properties", "content")):
            self.diagnostics.error("reference_target_type", view.pointer,
                f"Expected a Path Item with HTTP operation fields {METHODS}.")
            return None
        return view
