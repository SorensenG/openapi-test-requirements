# Catalog format

Catalog and extraction policy version: 1.0.0. Generator version: 0.1.0.
See [the complete example](../examples/generated/widgets.catalog.json).

| Field | Meaning |
|---|---|
| `openapi_version` | Parsed input release version; null if absent or undecodable |
| `input_sha256` | SHA-256 of the original bytes, including formatting and any BOM |
| `generator_version` | Software version that generated the file |
| `extraction_policy_version` | Version of requirement identity and extraction policies |
| `configuration.max_schema_depth` | Maximum traversal depth, default 64 |
| `validation` | Structural/focused semantic validation result and stated scope |
| `requirements` | Exactly nine arrays, keyed by criterion |
| `counts` | Size of each requirement array |
| `total_requirements` | Sum of the nine counts |
| `diagnostics` | Sorted diagnostic records |
| `completeness.status` | `complete`, `incomplete`, or `invalid` |
| `completeness.by_criterion` | Boolean completeness for each criterion |

Requirements have `id`, `criterion`, `path`, `method`, `target`, `sources`, and
`metadata`. Method is uppercase or null for path requirements. Targets and their
scope are defined in the [methodology](methodology.md). Metadata does not alter
identity. An empty target is valid for path and operation requirements.

## Identifier recipe

Serialize the following object with Python `json.dumps(sort_keys=True,
separators=(',', ':'), ensure_ascii=False, allow_nan=False)`, encode UTF-8 and hash
with SHA-256:

```json
{
  "policy_version": "1.0.0",
  "criterion": "parameter",
  "path": "/widgets/{id}",
  "method": "GET",
  "target": {"in": "query", "name": "mode"}
}
```

The ID is `tr:<criterion>:<full 64-character lowercase digest>`. Parameter values
retain JSON types. Descriptions, examples, metadata, filenames and sources do not
enter the hash. Equal identities aggregate distinct sources and declaration
metadata. Sorting does not truncate identifiers or depend on Python's hash seed.

## Sources and annotations

Sources are JSON Pointers into the parsed, original document, with no leading `#`.
Root is `""`; `~` becomes `~0`, `/` becomes `~1`. A reference chain records both
the reference use and its target declaration. No rewritten or fully dereferenced
copy is used for source locations. YAML source line numbers are not included.

Response-property paths use typed tokens; for example:

```json
{
  "response": "200",
  "media_type": "application/json",
  "property_path": [
    {"kind": "property", "name": "tags"},
    {"kind": "items"},
    {"kind": "property", "name": "name"}
  ]
}
```

`metadata.declarations` contains `{source, required}` records. `required` describes
that property declaration's immediate parent schema. It does not infer a global
mandatory/optional classification across allOf/oneOf/anyOf. Repeated declarations
at one target path may consequently carry different required annotations.

## Completeness and error handling

Diagnostics contain `code`, `severity`, `message`, `source`, `criteria`, and
`affects_completeness`. Informational messages explain deliberate policy choices.
Warnings affecting completeness name the affected criteria. Errors invalidate
the catalog and clear every requirement array; the exact input hash remains.

`validation.status: valid` means the implemented structural and focused semantic
checks passed. It does not mean all references, dialects, runtime behavior or
schema satisfiability were validated. Check extraction completeness separately.
Symbolic range/default selectors are deliberately counted as retained declaration
targets while the concrete status-code universe is marked incomplete.

In-memory `generate_document` inputs have no original bytes: their input hash is
over canonical JSON. File and byte APIs always hash their exact input bytes.
