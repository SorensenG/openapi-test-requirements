from ..context import Context
from ..models import Criterion


def extract(context: Context) -> None:
    for op in context.operations:
        for param in op.parameters:
            context.requirements.add(
                Criterion.PARAMETER,
                op.path,
                op.method,
                {"in": param.data["in"], "name": param.data["name"]},
                param.sources,
                {"required": param.data.get("required", False)},
            )
        if op.body_declaration:
            sources = op.body.sources if op.body else op.body_declaration.sources
            context.requirements.add(
                Criterion.PARAMETER,
                op.path,
                op.method,
                {"in": "body", "name": "$body"},
                sources,
                {"required": op.body.data.get("required", False) if op.body else None},
            )
