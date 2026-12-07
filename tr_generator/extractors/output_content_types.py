from ..context import Context
from ..models import Criterion


def extract(context: Context) -> None:
    for op in context.operations:
        for response in op.responses:
            if response.resolved is None:
                continue
            for media_type in sorted(response.resolved.data.get("content", {})):
                media = response.resolved.child("content").child(media_type)
                context.requirements.add(
                    Criterion.OUTPUT_CONTENT_TYPE,
                    op.path,
                    op.method,
                    {"media_type": media_type},
                    media.sources,
                )
                if "*" in media_type:
                    context.diagnostics.add(
                        "wildcard_media_type",
                        media.pointer,
                        "Wildcard key is retained as a pattern; concrete media types are unknown.",
                        (Criterion.OUTPUT_CONTENT_TYPE,),
                        incomplete=True,
                    )
