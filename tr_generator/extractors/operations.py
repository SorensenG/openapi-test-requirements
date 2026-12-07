from ..context import Context
from ..models import Criterion


def extract(context: Context) -> None:
    for op in context.operations:
        context.requirements.add(Criterion.OPERATION, op.path, op.method, {}, op.view.sources)
