from ..context import Context
from ..models import Criterion


def extract(context: Context) -> None:
    for op in context.operations:
        for response in op.responses:
            context.requirements.add(
                Criterion.STATUS_CODE,
                op.path,
                op.method,
                {"status": response.status},
                response.declaration.sources,
            )
            if response.status == "default" or "X" in response.status:
                context.diagnostics.add(
                    "symbolic_status_selector",
                    response.declaration.pointer,
                    "Symbolic response selector retained; concrete codes are not enumerated.",
                    (Criterion.STATUS_CODE,),
                    incomplete=True,
                )
