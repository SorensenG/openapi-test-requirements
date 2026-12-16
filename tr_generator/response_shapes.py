"""Conservative response-shape diagnostics; never adds or removes requirements.

Same-instance references/allOf constraints are combined before diagnosing an
object. Alternative branches are examined under those inherited constraints.
This deliberately does not attempt general JSON Schema satisfiability.
"""

from __future__ import annotations

from collections.abc import Callable

from .context import Context
from .models import JSON, RESPONSE_SHAPE_ANALYSIS_LIMIT, Criterion
from .references import View


class ResponseShapes:
    def __init__(self, context: Context, write_only: Callable[[View], bool]) -> None:
        self.ctx = context
        self.write_only = write_only

    def inspect(self, view: View, context: dict[str, JSON], depth: int, rebased: bool) -> None:
        budget = [RESPONSE_SHAPE_ANALYSIS_LIMIT]
        self._check([view], view, context, depth, rebased, frozenset(), budget, ())

    def _conjuncts(
        self, view: View, depth: int, rebased: bool, active: tuple[str, ...] = ()
    ) -> tuple[list[View], str | None]:
        """Return same-instance constraints and whether analysis was interrupted."""
        if view.pointer in active:
            return [], "cycle"
        if depth >= self.ctx.max_schema_depth:
            return [], "depth"
        if isinstance(view.data, bool):
            return [view], None
        if not isinstance(view.data, dict):
            return [], "schema_type"
        data = view.data
        if self.ctx.is_31 or "$ref" not in data:
            rebased |= "$id" in data
        if rebased:
            return [], "resource_rebasing"
        dialect = data.get("$schema", self.ctx.document.get("jsonSchemaDialect"))
        if dialect and dialect.rstrip("#") not in {
            "https://spec.openapis.org/oas/3.1/dialect/base",
            "https://json-schema.org/draft/2020-12/schema",
        }:
            return [], "dialect"
        next_active = (*active, view.pointer)
        views: list[View] = []
        interrupted = None
        if "$ref" in data:
            target = self.ctx.resolver.target(view, (Criterion.RESPONSE_BODY_PROPERTY,))
            if target is None:
                return [], "reference"
            found, interrupted = self._conjuncts(target, depth + 1, rebased, next_active)
            views.extend(found)
            if not self.ctx.is_31:
                return views, interrupted
        views.append(view)
        for i in range(len(data.get("allOf", []))):
            found, stopped = self._conjuncts(
                view.child("allOf").child(i), depth + 1, rebased, next_active
            )
            views.extend(found)
            interrupted = interrupted or stopped
        return views, interrupted

    def _check(
        self,
        inputs: list[View],
        source: View,
        context: dict[str, JSON],
        depth: int,
        rebased: bool,
        selected: frozenset[tuple[str, str]],
        budget: list[int],
        active: tuple[str, ...],
    ) -> None:
        def emit(code: str, message: str, *, incomplete: bool = True) -> None:
            self.ctx.diagnostics.add(
                code,
                source.pointer,
                message,
                (Criterion.RESPONSE_BODY_PROPERTY,),
                incomplete=incomplete,
                context=context,
            )

        budget[0] -= 1
        if budget[0] < 0:
            emit(
                "response_shape_analysis_limit",
                "Response-shape alternatives exceed the diagnostic analysis budget.",
            )
            return
        views: dict[str, View] = {}
        for view in inputs:
            found, interrupted = self._conjuncts(view, depth, rebased, active)
            if interrupted:
                if interrupted == "cycle":
                    # The requirement walker supplies the exact cut-edge context.
                    return
                emit(
                    "response_shape_analysis_incomplete",
                    "Same-instance shape analysis stopped at a reference, dialect, or depth limit; "
                    "object restrictions could not be established.",
                )
                return
            views.update({v.pointer: v for v in found})
        if any(v.data is False for v in views.values()):
            return
        for view in views.values():
            if not isinstance(view.data, dict):
                continue
            for keyword in ("oneOf", "anyOf"):
                key = (view.pointer, keyword)
                if key in selected or keyword not in view.data:
                    continue
                for i in range(len(view.data[keyword])):
                    branch = view.child(keyword).child(i)
                    self._check(
                        [*views.values(), branch],
                        branch,
                        context,
                        depth + 1,
                        rebased,
                        selected | {key},
                        budget,
                        active,
                    )
                    if budget[0] < 0:
                        return
                return
        constraints = [v.data for v in views.values() if isinstance(v.data, dict)]
        next_active = (*active, *views)
        children: dict[str, list[View]] = {}
        items: list[View] = []
        for view in views.values():
            if not isinstance(view.data, dict):
                continue
            for name in sorted(view.data.get("properties", {})):
                child = view.child("properties").child(name)
                if not self.write_only(child):
                    children.setdefault(name, []).append(child)
            if "items" in view.data and not isinstance(view.data["items"], list):
                items.append(view.child("items"))
        child_groups = [
            (schemas, {"kind": "property", "name": name})
            for name, schemas in sorted(children.items())
        ]
        if items:
            child_groups.append((items, {"kind": "items"}))
        for schemas, token in child_groups:
            self._check(
                schemas,
                schemas[0],
                {**context, "instance_path": [*context["instance_path"], token]},
                depth + 1,
                rebased,
                frozenset(),
                budget,
                next_active,
            )
            if budget[0] < 0:
                return
        explicit_array = any(
            data.get("type") == "array"
            or isinstance(data.get("type"), list)
            and "array" in data["type"]
            for data in constraints
        )
        if (
            explicit_array
            and not any("items" in data for data in constraints)
            and not any(data.get("maxItems") == 0 for data in constraints)
        ):
            self.ctx.diagnostics.add(
                "response_array_items_undetermined",
                source.pointer,
                "The array has no item schema; possible item-object properties are unknown.",
                (Criterion.RESPONSE_BODY_PROPERTY,),
                incomplete=True,
                context={
                    **context,
                    "instance_path": [*context["instance_path"], {"kind": "items"}],
                },
            )
        for data in constraints:
            declared = data.get("type")
            if declared is not None:
                types = declared if isinstance(declared, list) else [declared]
                if "object" not in types:
                    return
        names = {name for data in constraints for name in data.get("properties", {})}
        required = {name for data in constraints for name in data.get("required", [])}
        upper_bounds = [data["maxProperties"] for data in constraints if "maxProperties" in data]
        maximum = min(upper_bounds) if upper_bounds else None
        minimum = max([data.get("minProperties", 0) for data in constraints] or [0])
        closed_sets = [
            set(data.get("properties", {}))
            for data in constraints
            if data.get("additionalProperties") is False and not data.get("patternProperties")
        ]
        allowed = set.intersection(*closed_sets) if closed_sets else None
        if (maximum is not None and max(minimum, len(required)) > maximum) or (
            allowed is not None and (not required <= allowed or minimum > len(allowed))
        ):
            emit(
                "response_object_constraints_conflict",
                "Object property-count/closure constraints conflict with required names "
                "or minimum size; feasibility is unresolved.",
            )
            return
        forbidden = names if maximum == 0 else (names - allowed if allowed is not None else set())
        if forbidden:
            emit(
                "response_declared_properties_unobtainable",
                "Documented properties are excluded by object closure or maxProperties:0; "
                "their original requirements are retained for review.",
            )
        restricted_empty = maximum == 0 or allowed == set()
        # With no named declarations or other key evaluators, 3.1's false
        # unevaluatedProperties leaves the object branch with no allowed keys.
        # Do not generalize this proof to evaluated-property interactions.
        if (
            self.ctx.is_31
            and not names
            and any(data.get("unevaluatedProperties") is False for data in constraints)
            and not any(
                data.get("patternProperties")
                or data.get("additionalProperties") is True
                or isinstance(data.get("additionalProperties"), dict)
                or data.get("unevaluatedProperties") is True
                for data in constraints
            )
        ):
            restricted_empty = True
            if required or minimum > 0:
                emit(
                    "response_object_constraints_conflict",
                    "An empty object restriction conflicts with required names or minimum size.",
                )
                return
        if restricted_empty:
            emit(
                "response_object_restricted_empty",
                "The object branch is restricted to zero properties; "
                "this is not a general satisfiability or runtime assertion.",
                incomplete=False,
            )
        elif not names:
            emit(
                "response_object_properties_undetermined",
                "Object property names are undetermined by supported schema declarations; "
                "zero extracted properties does not establish an empty response object.",
            )
