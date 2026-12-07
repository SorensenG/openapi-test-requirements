from ..context import Context
from ..models import Criterion, pointer


def extract(context: Context) -> None:
    for path in sorted(context.document.get("paths", {})):
        if not path.startswith("x-"):
            context.requirements.add(Criterion.PATH, path, None, {}, [pointer("/paths", path)])
