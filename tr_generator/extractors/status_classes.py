from ..context import Context
from ..models import Criterion, pointer


def extract(context: Context) -> None:
    criterion = Criterion.STATUS_CODE_CLASS
    for op in context.operations:
        success = [r for r in op.responses if r.status.startswith("2")]
        errors = [r for r in op.responses if r.status.startswith(("4", "5"))]
        responses_pointer = (
            pointer(op.view.pointer, "responses")
            if "responses" in op.view.data
            else op.view.pointer
        )
        sources = (
            [p for r in success for p in r.declaration.sources] if success else [responses_pointer]
        )
        context.requirements.add(
            criterion,
            op.path,
            op.method,
            {"class": "successful"},
            sources,
            {"basis": "documented" if success else "assumed"},
        )
        if not success:
            context.diagnostics.add(
                "success_response_undocumented",
                responses_pointer,
                "Successful class is assumed; no documented 2xx/2XX response supports it.",
            )
        if errors:
            context.requirements.add(
                criterion,
                op.path,
                op.method,
                {"class": "erroneous"},
                [p for r in errors for p in r.declaration.sources],
                {"basis": "documented"},
            )
        else:
            context.diagnostics.add(
                "error_response_undocumented",
                responses_pointer,
                "No explicit 4xx/5xx response is documented; no erroneous class is synthesized.",
                context={
                    "operation": {"path": op.path, "method": op.method},
                    "documented_response_selectors": [r.status for r in op.responses],
                    "runtime_error_possibility": "unknown",
                    "error_class_synthesized": False,
                },
            )
        if not errors and any(r.status == "default" for r in op.responses):
            context.diagnostics.add(
                "default_response_class_ambiguous",
                responses_pointer,
                "default does not prove which success/error classes are possible.",
                (criterion,),
                incomplete=True,
            )
