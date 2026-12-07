from ..context import Context
from ..models import Criterion
from ..references import View
from ..schemas import SchemaProcessor


def extract(context: Context) -> None:
    processor = SchemaProcessor(context)
    for op in context.operations:
        schemas: list[tuple[str, str, View]] = []
        for param in op.parameters:
            if "schema" in param.data:
                schemas.append((param.data["in"], param.data["name"], param.child("schema")))
            else:
                for media_type in sorted(param.data.get("content", {})):
                    media = param.child("content").child(media_type)
                    if "schema" in media.data:
                        schemas.append(
                            (param.data["in"], param.data["name"], media.child("schema"))
                        )
                    else:
                        context.diagnostics.add(
                            "parameter_schema_missing",
                            media.pointer,
                            "This parameter content has no documented value schema.",
                        )
        if op.body:
            for media_type in sorted(op.body.data.get("content", {})):
                media = op.body.child("content").child(media_type)
                if "schema" in media.data:
                    schemas.append(("body", "$body", media.child("schema")))
                else:
                    context.diagnostics.add(
                        "parameter_schema_missing",
                        media.pointer,
                        "This body content has no documented value schema.",
                    )
        for location, name, schema in schemas:
            for value, sources in processor.finite_values(schema):
                context.requirements.add(
                    Criterion.PARAMETER_VALUE,
                    op.path,
                    op.method,
                    {"in": location, "name": name, "value": value},
                    sources,
                )
