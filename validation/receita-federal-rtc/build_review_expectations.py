"""Materialize a direct census and hand-transcribed property groups.

No catalog/generator module is read. Property paths come exclusively from the
manual JSON; the source only checks that transcription. This audit helper is
not an independently validated general-purpose requirement extractor.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ptr(base: str, token: str | int) -> str:
    return base + "/" + str(token).replace("~", "~0").replace("/", "~1")


def tokens(path: str) -> list[dict]:
    result = []
    for segment in path.split(".") if path else []:
        array = segment.endswith("[]")
        result.append({"kind": "property", "name": segment[:-2] if array else segment})
        if array:
            result.append({"kind": "items"})
    return result


def main() -> None:
    doc = json.loads((HERE / "input/openapi.original.json").read_bytes())
    operations = json.loads((HERE / "operations-inventory.json").read_text())
    manual = json.loads((HERE / "manual-property-groups.json").read_text())
    selection = json.loads((HERE / "sampling-plan.json").read_text())
    census = {
        c: []
        for c in [
            "path",
            "operation",
            "parameter",
            "parameter_value",
            "input_content_type",
            "status_code_class",
            "status_code",
            "output_content_type",
        ]
    }

    def add(
        c: str,
        path: str,
        method: str | None,
        target: dict,
        sources: list,
        meta: dict | None = None,
        kind: str = "concrete",
    ) -> None:
        census[c].append(
            {
                "path": path,
                "method": method,
                "target": target,
                "expected_sources": sorted(set(sources)),
                "metadata_subset": meta or {},
                "kind": kind,
            }
        )

    for path in sorted(doc["paths"]):
        add("path", path, None, {}, [ptr("/paths", path)])
    for op in operations:
        path, method, location = op["path"], op["method"], op["source"]
        add("operation", path, method, {}, [location])
        for i, param in enumerate(op["parameters"]):
            add(
                "parameter",
                path,
                method,
                {"in": param["in"], "name": param["name"]},
                [ptr(ptr(location, "parameters"), i)],
                {"required": param.get("required", False)},
            )
        if op["request_body"]:
            body = op["request_body"]
            add(
                "parameter",
                path,
                method,
                {"in": "body", "name": "$body"},
                [ptr(location, "requestBody")],
                {"required": body.get("required", False)},
            )
            for media in body["content"]:
                add(
                    "input_content_type",
                    path,
                    method,
                    {"media_type": media},
                    [ptr(ptr(ptr(location, "requestBody"), "content"), media)],
                )
        assert "200" in op["responses"]
        add(
            "status_code_class",
            path,
            method,
            {"class": "successful"},
            [ptr(ptr(location, "responses"), "200")],
            {"basis": "documented"},
        )
        errors = [s for s in op["responses"] if s[0] in {"4", "5"}]
        if errors:
            add(
                "status_code_class",
                path,
                method,
                {"class": "erroneous"},
                [ptr(ptr(location, "responses"), s) for s in errors],
                {"basis": "documented"},
            )
        media_sources = {}
        for status, response in op["responses"].items():
            assert len(status) == 3 and status.isdigit()
            response_source = ptr(ptr(location, "responses"), status)
            add("status_code", path, method, {"status": status}, [response_source])
            for media in response.get("content", {}):
                media_sources.setdefault(media, []).append(
                    ptr(ptr(response_source, "content"), media)
                )
        for media, sources in media_sources.items():
            add(
                "output_content_type",
                path,
                method,
                {"media_type": media},
                sources,
                kind="symbolic" if media == "*/*" else "concrete",
            )

    # Explicit manual values from the four finite whole-parameter declarations.
    xml_types = ["nfe", "nfce", "nfse", "cte", "cte-simplificado", "bpe", "bpe-tm", "nf3e"]
    finite = [
        ("/calculadora/xml/validate", "POST", 0, "tipo", xml_types),
        ("/calculadora/xml/validate", "POST", 1, "subtipo", ["grupo", "nota"]),
        ("/calculadora/xml/generate", "POST", 0, "tipo", xml_types),
        ("/calculadora/dados-abertos/ator/grupos", "GET", 1, "papel", ["FORNECEDOR", "ADQUIRENTE"]),
    ]
    for path, method, index, name, values in finite:
        param = doc["paths"][path][method.lower()]["parameters"][index]
        assert param["name"] == name and param["schema"]["enum"] == values
        base = ptr(ptr(ptr(ptr("/paths", path), method.lower()), "parameters"), index)
        for i, value in enumerate(values):
            add(
                "parameter_value",
                path,
                method,
                {"in": "query", "name": name, "value": value},
                [ptr(ptr(ptr(base, "schema"), "enum"), i)],
            )
    observed = [
        (op["path"], op["method"], i, p["name"])
        for op in operations
        for i, p in enumerate(op["parameters"])
        if "enum" in p["schema"] or p["schema"].get("type") == "boolean"
    ]
    assert set(observed) == {row[:4] for row in finite}
    for op in operations:
        for media in (op["request_body"] or {}).get("content", {}).values():
            schema = media["schema"]
            if "$ref" in schema:
                schema = doc["components"]["schemas"][schema["$ref"].split("/")[-1]]
            assert "enum" not in schema and schema.get("type") != "boolean"

    scopes = []
    for method, path, status, media, template in manual["scope_templates"]:
        rows = []
        for prefix, schema_name, fields in manual["templates"][template]:
            schema = doc["components"]["schemas"][schema_name]
            assert set(fields.split()) == set(schema["properties"]), schema_name
            assert not schema.get("required"), schema_name
            for name in fields.split():
                text = prefix + "." + name if prefix else name
                declaration = ptr(ptr(ptr("/components/schemas", schema_name), "properties"), name)
                rows.append(
                    {
                        "property_path": tokens(text),
                        "display_path": text,
                        "declaration_source": declaration,
                        "required": False,
                    }
                )
        assert len({json.dumps(r["property_path"], sort_keys=True) for r in rows}) == len(rows)
        scopes.append(
            {
                "path": path,
                "method": method,
                "response": status,
                "media_type": media,
                "template": template,
                "kind": "symbolic" if media == "*/*" else "concrete",
                "expected": rows,
            }
        )
    fields = ("method", "path", "response", "media_type")
    assert {tuple(u[k] for k in fields) for u in selection["units"]} == {
        tuple(u[k] for k in fields) for u in scopes
    }
    output = {
        "input_sha256": selection["input_sha256"],
        "independence": "same agent; no catalog observed; census plus hand-transcribed groups",
        "census": census,
        "property_sample": scopes,
        "census_counts": {c: len(rows) for c, rows in census.items()},
        "sample_property_count": sum(len(u["expected"]) for u in scopes),
        "sample_scope_count": len(scopes),
    }
    (HERE / "expected-requirements.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2) + "\n"
    )
    print(output["census_counts"])
    print(
        {
            "sample_scopes": len(scopes),
            "sample_properties": output["sample_property_count"],
            "parameter_locations": dict(
                Counter(p["in"] for op in operations for p in op["parameters"])
            ),
        }
    )


if __name__ == "__main__":
    main()
