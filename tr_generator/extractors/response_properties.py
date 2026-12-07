from ..context import Context
from ..schemas import SchemaProcessor


def extract(context: Context) -> None:
    processor = SchemaProcessor(context)
    for op in context.operations:
        for response in op.responses:
            if response.resolved is None:
                continue
            for media_type in sorted(response.resolved.data.get("content", {})):
                media = response.resolved.child("content").child(media_type)
                if "schema" in media.data:
                    processor.response_properties(
                        op, response.status, media_type, media.child("schema")
                    )
                else:
                    context.diagnostics.add(
                        "response_schema_missing",
                        media.pointer,
                        "This content has no documented named response-property schema.",
                    )
