# Catalog format

Catalog format and extraction/reporting policy: **1.1.0**. Generator: **0.2.0**.
Requirement identity policy: **1.0.0**, unchanged. The committed
[0.1.0 example](../examples/generated/widgets.catalog.json) is historical evidence;
regenerating it with 0.2.0 adds the fields below without changing its identities.

| Field | Meaning |
|---|---|
| `openapi_version` | Parsed input release version; null if absent or undecodable |
| `input_sha256` | SHA-256 of the original bytes, including formatting and any BOM |
| `generator_version` | Software version that generated the file |
| `catalog_format_version` | Version of the JSON field contract |
| `extraction_policy_version` | Version of extraction/diagnostic/reporting policies |
| `requirement_identity_policy_version` | Hash identity policy, currently 1.0.0 |
| `configuration.max_schema_depth` | Maximum traversal depth, default 64 |
| `configuration.response_property_identity` | Fixed `instance_path`; no declaration mode |
| `configuration.response_shape_analysis_limit` | Fixed 256 diagnostic steps per response schema; exhaustion is explicit |
| `validation` | Structural/focused semantic validation result and stated scope |
| `requirements` | Exactly nine arrays, keyed by criterion |
| `counts` | Size of each requirement array |
| `total_requirements` | Sum of the nine counts |
| `counts_by_kind` | Per criterion: `{concrete: n, symbolic: n}` |
| `totals_by_kind` | Totals of those two disjoint partitions |
| `requirement_ids_by_kind` | `{concrete: {criterion: [id, ...]}, symbolic: {...}}` references the original rows |
| `diagnostics` | Sorted diagnostic records |
| `completeness.status` | `complete`, `incomplete`, or `invalid` |
| `completeness.by_criterion` | Boolean completeness for each criterion |
| `completeness.scope` | `documented_contract_under_extraction_policy` |
| `completeness.runtime_behavior_assessed` | Always false: no HTTP execution |

Requirements have `id`, `criterion`, `path`, `method`, `target`, `sources`, and
`metadata`, plus `kind` and `symbolic_reasons`. Method is uppercase or null for path requirements. Targets and their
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
The `policy_version` in this object equals `requirement_identity_policy_version`,
not the newer extraction/reporting policy. Kind, reasons and context are excluded.

## Kind partitions

Concrete means an unambiguous target under this policy, including an abstract
successful/erroneous class. It does not mean observed, satisfiable or fully
documented. Evidence such as `metadata.basis: assumed` must still be reviewed.
Symbolic reasons are sorted and may overlap on a single row:

| Reason | Applicable target |
|---|---|
| `wildcard_media_type` | Input/output media key or response property's media scope contains `*` |
| `status_range` | Status selector or response property's response scope contains `X` |
| `default_response` | Status selector or response property's response scope is `default` |

The arrays under `requirements` retain every original row once. ID partitions use
the same stable array order. Counts for concrete + symbolic equal original counts
per criterion and globally. No wildcard/range expansion or denominator decision
is hidden in this classification.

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
An optional `context` carries `operation: {path, method}`, `response`, `media_type`
and typed `instance_path`. Cycle context additionally contains `reference_source`
and `schema_target`; its source still identifies the referenced definition.
Missing-error context explicitly records unknown runtime error possibility.
Context is part of deduplication, preserving different uses of a common schema.
Warnings affecting completeness name the affected criteria. Errors invalidate
the catalog and clear every requirement array; the exact input hash remains.

`validation.status: valid` means the implemented structural and focused semantic
checks passed. It does not mean all references, dialects, runtime behavior or
schema satisfiability were validated. Check extraction completeness separately.
Symbolic range/default selectors are deliberately counted as retained declaration
targets while the concrete status-code universe is marked incomplete.

In-memory `generate_document` inputs have no original bytes: their input hash is
over canonical JSON. File and byte APIs always hash their exact input bytes.
