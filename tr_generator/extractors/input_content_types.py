from ..context import Context
from ..models import Criterion


def extract(context: Context) -> None:
    for op in context.operations:
        if op.body:
            for media_type in sorted(op.body.data.get("content", {})):
                view = op.body.child("content").child(media_type)
                context.requirements.add(
                    Criterion.INPUT_CONTENT_TYPE,
                    op.path,
                    op.method,
                    {"media_type": media_type},
                    view.sources,
                )
                if "*" in media_type:
                    context.diagnostics.add(
                        "wildcard_media_type",
                        view.pointer,
                        "Wildcard key is retained as a pattern; concrete media types are unknown.",
                        (Criterion.INPUT_CONTENT_TYPE,),
                        incomplete=True,
                    )
