# Offline OpenAPI validation schemas

These are unchanged official OpenAPI Initiative JSON Schema documents.
Their license is included in `LICENSE.txt` (Apache License 2.0).

| Local file | Official schema URI | Upstream blob |
|---|---|---|
| oas30.json | https://spec.openapis.org/oas/3.0/schema/2024-10-18 | a9cd94157508d97197e550b2710628f6d6f7a161 |
| oas31.json | https://spec.openapis.org/oas/3.1/schema/2025-09-15 | 54ddf62ea3581b84b3b6ce03396d2e3a16d7829e |

The upstream repository is https://github.com/OAI/spec.openapis.org, inspected at
revision `b8a5cd92f295ea4805db0487fc29f4d8ec56f7c8`. The 3.0 schema was retrieved
from its official published URI. The 3.1 schema was fetched from the pinned Git
revision. The newer 3.1 schema fixes the older schema's missing Path Item `$ref`
field; the generator does not patch the vendored documents.

The generic 3.1 document schema does not validate Schema Objects themselves.
The generator separately applies JSON Schema 2020-12 meta-schema validation and
its documented focused OpenAPI semantic checks. No schema retrieval occurs at
runtime. Input schema custom dialects remain explicitly unsupported.
