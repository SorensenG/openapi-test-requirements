# Extraction methodology

Extraction/reporting policy: **1.1.0**. Requirement identity policy: **1.0.0**,
unchanged from the definitions recorded before the extraction implementation.
The catalog describes obligations, not test cases,
observed coverage, feasibility, or a TCL score.

## Evidence and interpretation

The scientific reference is Martin-Lopez, Segura and Ruiz-Cortés (2019),
[Test Coverage Criteria for RESTful Web APIs](https://doi.org/10.1145/3340433.3342822),
especially §3.1 (inputs), §3.2 (outputs), and §5.2 (the experiment's status policy).
The [author-hosted paper](https://personal.us.es/sergiosegura/files/papers/martin-lopez19-atest.pdf)
was read, including the embedded Swagger excerpt in Figure 1.

The paper defines criteria, but does not specify a complete OpenAPI traversal or
canonical identity algorithm. Rules labeled **policy** below are our operational
interpretations, not claims about the authors' implementation.

## Universe, notation, and identity

Let P be the literal keys under `paths`, and O the documented pairs (p, m), where
m is one of GET, PUT, POST, DELETE, OPTIONS, HEAD, PATCH, TRACE. Ignore `x-`
extensions as operations. An empty Path Item still contributes a path requirement;
report that its available operations are unknown. Server URLs, operationId, order
of object keys, descriptions, and examples do not create distinct requirements.
Callbacks and webhooks have a different direction of interaction; this initial
policy reports them as unsupported and marks the catalog incomplete.

Every identity is `(policy_version, criterion, path, method, target)` serialized
with sorted JSON keys, UTF-8, compact separators and no nonfinite numbers. Its full
SHA-256 is prefixed with `tr:<criterion>:`. Sources and descriptive metadata are
excluded from identity. Equal identities merge their sources and declaration
metadata. A path-only requirement has a null method. Names and path templates are
case sensitive and are not rewritten. In particular, parameter identity follows
the OpenAPI `(in, name)` rule, including header parameter names.

In that identity object, `policy_version` means the **identity policy**, fixed at
1.0.0. Catalog/reporting changes are versioned separately. Software 0.2.0 adds
classification and diagnostics without changing any original identity, source,
target or metadata field. The original 0.1.0 evidence remains immutable.

Sources are sorted, distinct RFC 6901 JSON Pointers into the **original document**,
without a leading `#`; the root pointer is the empty string. Escape `~` as `~0` and
`/` as `~1`. Reference use sites and definition sites are both retained. Sources
are evidence locations, not part of the obligation. Parameter overrides replace
the inherited definition and its domain; they do not merge the old enum values.

## The nine criteria

| Criterion | Identity target within its scope | Paper basis and extraction rule |
|---|---|---|
| `path` | `{}` within p | §3.1: one requirement per documented path template. |
| `operation` | `{}` within (p,m) | §3.1: one per documented HTTP operation; all eight OpenAPI methods are supported (policy generalization of the examples). |
| `parameter` | `{in, name}` within (p,m) | §3.1: include mandatory **and** optional effective path/query/header/cookie parameters. One additional `{in: body, name: $body}` for a documented requestBody, irrespective of its properties or media types. |
| `parameter_value` | `{in, name, value}` within (p,m) | §3.1: only whole-parameter documented enum values and boolean values false/true. Do not recursively turn body/object fields or array items into extra parameters. |
| `input_content_type` | `{media_type}` within (p,m) | §3.1: one per distinct requestBody content key, for every method declaring a body. |
| `status_code_class` | `{class: successful}` or `{class: erroneous}` within (p,m) | §3.2: at most two classes, with 2XX successful and the union of 4XX and 5XX erroneous. See the universe rule below. |
| `status_code` | `{status}` within (p,m) | §3.2: one per documented response selector. Concrete codes are exact; range/default selectors remain symbolic and generate incompleteness diagnostics. |
| `response_body_property` | `{response, media_type, property_path}` within (p,m) | §3.2: enumerate every named response property, including optional properties, nested objects, and array elements. Scope by operation, response selector and media type (policy). |
| `output_content_type` | `{media_type}` within (p,m) | §3.2: union response content keys across **all** responses of an operation, deduplicated at operation level. Preserve all source locations. |

### Parameters and finite values

The paper's §3.1 parameter example explicitly counts a body as a parameter (the
unexercised PUT body is one of the four missing parameters). OpenAPI 3 represents
this with requestBody instead of Swagger's `in: body`; `$body` is our synthetic
name. A body object with 20 fields is still one parameter. A body whose root
schema is boolean or enum contributes values for that one body parameter.

Path-level parameters apply to each operation. Operation definitions override
only the same `(in,name)`; a cookie and query parameter sharing a name are distinct.
OpenAPI's reserved header definitions Accept, Content-Type and Authorization are
ignored, with informational diagnostics, as required by the Parameter Object.
Security schemes do not become parameters or authentication obligations.

Bodies declared on GET, HEAD or DELETE are retained, but these methods have
undefined or discouraged body semantics across the supported HTTP/OAS versions.
Emit an incompleteness warning for the three affected input criteria instead of
asserting that the resulting obligations are operationally unambiguous.

An explicit enum restricts a boolean: `type: boolean, enum: [true]` contributes
only true. Preserve JSON types (true differs from 1; null differs from a string).
Nullable booleans contribute false/true, with null included only if it is an
explicit enum value. Examples, defaults, const-only schemas, unconstrained
integers/strings and implicit nullable values do not create value requirements.

For composed whole-parameter schemas, collect finite enum/boolean candidates,
then check each candidate against the whole schema with an offline JSON Schema
validator. A finite enum/boolean constraint or one finite allOf conjunct bounds
the domain; every branch of a oneOf/anyOf must be bounded unless another
conjunct bounds the whole domain. An unresolved or unbounded mixture with finite
branches is diagnosed as incomplete instead of pretending the union is finite.
AllOf means intersection; oneOf requires exactly one matching branch; anyOf
allows any matching branch. Repeated candidate values are deduplicated. Values
under parameter object properties and array items are deliberately out of this
criterion's whole-parameter scope, and an informational diagnostic explains this.

### Status class universe

For every operation, create a successful requirement, following the paper's
explicit assumption that each operation should have a successful response. If no
2xx or 2XX response is documented, use the responses object as source, record
`basis: assumed`, and diagnose `success_response_undocumented`. This is an
assumption, not an invented concrete status code. Otherwise record `basis:
documented` and the supporting responses. Create one erroneous requirement iff
at least one 4xx, 5xx, 4XX or 5XX response is documented; merge 4xx and 5xx evidence.
An operation with no documented error contributes no erroneous requirement and
gets an informational diagnostic. 1xx and 3xx do not create a third class.

That diagnostic explicitly records `runtime_error_possibility: unknown` and
`error_class_synthesized: false`. The documented class universe does not estimate
the universe of runtime failures. A concrete class target is an unambiguous
semantic category; its `basis: assumed|documented` evidence remains separate.

`default` covers responses not otherwise declared. It does not prove the presence
of a successful or erroneous outcome. Do not infer either class from it. Mark
status-code-class extraction incomplete where default leaves the error universe
ambiguous. If an explicit error is already documented, both classes are known
and default cannot add a third class; that criterion remains complete. Range
responses do support their corresponding success/error class,
but do not identify which concrete statuses are possible. Retain `2XX`, `4XX`,
etc. as symbolic status-code requirements and mark that criterion incomplete.
Do not expand a range into 100 invented status codes. This symbolic selector
handling is a policy, not an exact concrete-code denominator from the paper.

### Response property traversal

A property path is a sequence of typed tokens: `{"kind":"property","name":"a"}`
and `{"kind":"items"}`. Thus a literal property named `*` or `[]` cannot collide
with array traversal. Include container properties themselves; an array's items
marker alone is not a property. A primitive root response has no named property
requirements. Absent schemas and `true` schemas have no documented named
properties; report them without guessing definitions or arbitrary keys.

#### Shape diagnostics (policy 1.1.0)

Zero named requirements has several distinct explanations. A schema such as
`{"type":"object"}`, `{}`, or the 3.1 boolean `true` does not determine object
properties. Emit `response_object_properties_undetermined` and mark the property
criterion incomplete. A missing schema is `response_schema_missing`, now also
incomplete. An explicit 3.1 array with no item schema is
`response_array_items_undetermined`, unless `maxItems: 0` precludes items. Primitive
schemas do not have object-property obligations.

By contrast, `additionalProperties: false` with no allowed named/pattern keys,
or `maxProperties: 0`, restricts the **object branch** to zero properties. Emit
`response_object_restricted_empty` as information. This is a restriction, not a
proof that an empty response is feasible: obvious contradictions with `required`
or `minProperties` yield `response_object_constraints_conflict` instead. Named
declarations excluded by closure/zero maximum yield
`response_declared_properties_unobtainable`; retain their original requirements
and mark extraction incomplete for review. No invalid-value requirements result.

The diagnostic analysis combines same-instance local references and allOf,
including nested property/item constraints, and examines oneOf/anyOf alternatives
under inherited constraints. `additionalProperties` closes its own Schema Object,
not the union of allOf declarations (JSON Schema Core §10.3.2.3). Nonempty
patternProperties prevents an empty-object inference. In 3.1, a false
unevaluatedProperties also proves the zero-key restriction in the limited case
with no named declarations or other property evaluators; interactions with
evaluated properties are not solved generally. Reference siblings retain the
different 3.0/3.1 semantics.

The analysis is conservative, not a satisfiability solver. It does not infer
properties from enum, const, examples, endpoint names or unused components. It
does not prove branch reachability, exclusive-choice feasibility, or complete
annotation semantics. Interrupted analysis is explicit
(`response_shape_analysis_incomplete`); exceeding 256 diagnostic analysis steps
per response schema is `response_shape_analysis_limit`. Neither limit truncates
the separate requirement extractor. Existing cycle/depth diagnostics still apply.
Named open objects continue to contribute their documented names only: policy
1.1.0 does not invent an additional infinite universe of arbitrary keys for them.

Traverse properties, items, allOf, oneOf and anyOf recursively. The universe is a
**syntactic union of named declarations**, not an assertion that every branch is
jointly satisfiable or reachable. Deduplicate equal instance paths across
composition branches and merge sources. Record `required` per declaration and
its parent schema's required list; this annotation does not claim global
requiredness across alternatives. Write-only response properties are excluded
with a diagnostic; read-only properties remain included. Do not generate
separate absence, value, boundary, type, or authentication requirements.

Write-only annotations appearing conditionally in oneOf/anyOf alternatives are
reported as ambiguous. The property remains in the known syntactic catalog and
response-property extraction is marked incomplete.

An active reference stack is local to a traversal branch. Reusing a schema at two
different instance paths is valid and must not be suppressed by a global visited
set. On a cycle, retain the named property at the cut edge, stop following that
edge, and mark response-property extraction incomplete. The configurable depth
limit is also recorded and diagnosed on exhaustion. Neither case claims a full
enumeration of unbounded instance paths.

Cycle diagnostics contain operation, response selector, media type, typed
interrupted instance path, reference-use pointer and schema-target pointer.
Distinct scopes/instance paths remain distinct diagnostics, even when the same
definition is reused. Depth diagnostics carry the response context too. Property
identity remains **instance_path**; the declaration-based alternative is analyzed
in [recursive-properties.md](recursive-properties.md) and awaits methodological
approval. No alternative extraction mode has been implemented.

## OpenAPI and JSON Schema policies

Support OpenAPI 3.0.x and 3.1.x, JSON and YAML. Validate structure against vendored
official OpenAPI JSON Schemas without remote retrieval; additionally validate
3.1 Schema Objects with the 2020-12 meta-schema and check focused OpenAPI semantic
rules such as duplicate parameters, operationIds and missing path parameters.
This is structural validation plus documented semantic checks, not a proof of
every normative prose constraint or of schema satisfiability.

3.0 Schema Objects use their restricted schema vocabulary and nullable behavior.
3.0 reference siblings are ignored and diagnosed. In 3.1 Schema Objects, `$ref`
siblings are conjunctive and are traversed; outside schemas, only the defined
Reference Object annotation siblings are meaningful. Path Item references with
overlapping fields are undefined in OpenAPI: use the local field, diagnose the
conflict, and mark affected criteria incomplete. Disjoint Path Item fields merge.

Only root-document URI fragments that are JSON Pointers are resolved. External
URLs, relative files, anchors, dynamic references, custom dialects and `$id`
resource rebasing are diagnosed and never fetched. Dangling or wrongly typed
local references invalidate the document. Unsupported schema applicators (for
example conditionals, patternProperties, schema-valued additionalProperties,
contains, prefixItems and dependentSchemas) produce explicit diagnostics for the
affected value/property criterion. Their supported neighboring declarations are
still extracted. Ordinary assertions like minLength do not create requirements.
Unknown 3.1 schema keywords are conservatively diagnosed; `x-` annotations are
ignored. An unsatisfiable `false` response schema is reported; no feasibility
claim is made for it or for composed object schemas.

Media types are literal content keys; no case/parameter normalization is guessed.
Wildcard keys are retained as patterns, never expanded. They mark the applicable
content-type criterion incomplete because a finite list of concrete types is
unknown. A missing schema does not erase a documented content type.

## Concrete and symbolic targets (policy 1.1.0)

Keep every requirement in its original criterion array. Add `kind` and a sorted
`symbolic_reasons` list; neither enters its identity or changes existing metadata.
Targets with wildcard media keys are symbolic (`wildcard_media_type`). Status
selectors containing X are symbolic (`status_range`); default is symbolic
(`default_response`). Property targets inherit these reasons from their response
selector/media scope. Output media targets are operation-scoped, so a concrete
media key remains concrete even if its evidence comes from a default response.
Status classes remain the two abstract successful/erroneous targets, not one
target per HTTP family or selector. All other targets are concrete in this narrow
syntactic sense, which does not establish feasibility or runtime completeness.

Add disjoint/exhaustive ID partitions and counts by kind without copying or
removing rows. The original total remains the nominal declaration count; symbolic
targets must not be silently dropped or expanded into invented concrete values.
The known-concrete count is not an approved complete evaluation denominator.
For overlapping status selectors, OpenAPI's explicit-code precedence and the
default complement still need consideration by a future evaluator; extraction
preserves the original selectors and records their symbolic status.

## Diagnostics and completeness

The input hash is SHA-256 of the exact input bytes, not a normalized document.
No timestamp, absolute filename, runtime duration, generated random value or
environment-dependent field enters the catalog. Sort requirements by identity
and sort diagnostics and sources deterministically.

Each diagnostic has a code, severity, message, source pointer and affected
criteria and, when applicable, structured response/instance context. Context
participates in diagnostic deduplication. Informational diagnostics document deliberate policies without
reducing completeness. Unsupported/ambiguous extraction emits a warning with
`affects_completeness: true` and marks the listed criteria incomplete. Validation
or parsing errors produce status `invalid`, zero requirements and an explicit
error; they never produce a misleading successful partial catalog. Incomplete
valid documents retain their known requirements. Completeness is relative to this
declared policy and named-declaration universe; it is not a claim that an API is
correct or every obligation can be exercised.

The catalog explicitly states `scope: documented_contract_under_extraction_policy`
and `runtime_behavior_assessed: false`. Completeness describes enumeration under
the declared scope, separately from target kind. A property declaration can have
fully enumerated names within a symbolic response scope; this does not resolve
the concrete status/media universes. Always inspect kind partitions, per-criterion
completeness, and diagnostics together.

## Reproduction and review

Manual fixture oracles list semantic identities, independent of hashed IDs and
generator functions. They are written before extraction code and reviewed
against this table. Small tests separately assert each criterion, source
pointers, override behavior, recursion cuts and diagnostics. Published MyMusic
facts are used only where the paper gives definitions: Figure 1 hides several
operations and the Song definition. Do not reconstruct missing schemas.

Related-tool inspection and executed comparisons are recorded separately in
[related-tools.md](related-tools.md). Validation evidence, precise input revisions
and unexecuted checks belong in [validation-report.md](validation-report.md).
