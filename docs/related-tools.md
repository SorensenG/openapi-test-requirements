# Related implementations and published examples

## Reference hierarchy

The extraction definitions follow Martin-Lopez et al. (2019), §3.1 and §3.2;
§5.2 uses the same 2XX versus 4XX/5XX policy adopted here. OpenAPI defines the
syntax, inheritance, reference behavior and schema semantics. Existing tools
are comparison subjects, not an oracle overriding those definitions.

## Restats: source inspection

Inspected revision: `59c2c3d32a325ff5d878d8f270292bc8b0846512`.

- [Paper](https://arxiv.org/abs/2108.08209)
- [Parser](https://github.com/SeUniVr/restats/blob/59c2c3d32a325ff5d878d8f270292bc8b0846512/utils/parsers.py)
- [Statistics](https://github.com/SeUniVr/restats/blob/59c2c3d32a325ff5d878d8f270292bc8b0846512/core/statistic.py)

Useful approaches include separating specification parsing from analysis and
deduplicating response media types per operation. The inspected implementation
has materially different universes:

| Aspect | Inspected Restats code | This generator |
|---|---|---|
| Paths and methods | Iterates every Path Item key as if it were a method | Recognizes exactly eight HTTP operation fields |
| Path-level parameters | Not inherited by the parser; can cause a parsing failure | Inherited per operation, with local overrides |
| Parameter identity | Non-path parameters keyed by name | Operation, location and name |
| Path parameters | Kept separately, outside its parameter/value dictionaries | Included in parameter and finite-value criteria |
| Body parameter | OAS3 requestBody content types read; body not added as one parameter | One synthetic body parameter |
| Booleans | Strings `'true'` / `'false'` in its extracted dictionary | JSON booleans with typed identity |
| Status classes | Statistics uses `code[0]`, separating 4 and 5; default becomes `d` | At most successful and erroneous, with assumptions documented |
| Response properties | Not one of its eight implemented metrics | Recursive named-declaration extraction |
| References and composition | Parser directly indexes inline schema fields | Local references and documented composition policies |

The Restats paper describes wildcard media types as excluded from finite
content-type computation. The inspected parser retains content keys in sets.
We preserve patterns, diagnose incompleteness and do not guess concrete types.

## Executed static-universe comparison

The unchanged upstream `parseOpenAPI3` function was actually imported and run
offline. [restats-comparison.json](restats-comparison.json) contains the output.
The adapter counts potential documented elements according to the upstream
parser/statistics rules; no network logs, API requests or observed-coverage
evaluation were used. This is **not** a run of Restats' entire HTTP-log pipeline.

For the deliberately inline `restats-overlap.yaml` fixture:

| Criterion | This generator | Restats static universe | Explanation |
|---|---:|---:|---|
| Path | 1 | 1 | Same documented template |
| Operation | 2 | 2 | Same explicit methods |
| Parameter | 5 | 2 | Ours includes both path parameters and the body |
| Parameter Value | 8 | 4 | Ours includes path parameter enum values for both methods |
| Input Content-Type | 2 | 2 | Same declared media keys |
| Status Code Class | 3 | 4 | Restats separates 4xx from 5xx |
| Status Code | 4 | 4 | Same concrete selectors |
| Response Body Properties | 5 | — | No upstream metric to compare |
| Output Content-Type | 3 | 3 | Both deduplicate across responses per operation |

The core fixture triggers upstream `AttributeError: 'list' object has no attribute
'keys'` because it has Path Item parameters. This failure was recorded rather
than worked around by changing the input or our universe. The two public OAI
Petstore examples were also compared successfully at the parser level. Their
default selectors explain further status-class differences. Reproduction commands
are in [reproducibility.md](reproducibility.md).

## OpenAPI Coverage: source inspection

Inspected revision: `3c049b2c6b89b4541fec4dfcf2a4e169fa30bf07`.

- [Specification parser](https://github.com/meetmatt/open-api-coverage/blob/3c049b2c6b89b4541fec4dfcf2a4e169fa30bf07/src/OpenApi/OpenApiSpecificationParser.php)
- [Schema parser](https://github.com/meetmatt/open-api-coverage/blob/3c049b2c6b89b4541fec4dfcf2a4e169fa30bf07/src/OpenApi/OpenApiSchemaParser.php)

Its explicit operation/response/content/property objects offer a useful model for
source scopes. However, the inspected parameter parser registers only query/path
parameters; the response parser enumerates top-level schema properties; the
schema parser handles arrays and object allOf while explicitly throwing for
oneOf/anyOf. It also interprets query names ending in `[]` as arrays. We use the
declared schema and do not infer parameter types from names.

This PHP tool was inspected, not executed. No agreement of its numerical output
with this generator is claimed.

## MyMusic: exactly what was validated

The author-hosted [2019 paper](https://personal.us.es/sergiosegura/files/papers/martin-lopez19-atest.pdf)
was read, including Figure 1's embedded Swagger excerpt and §3.1–§3.2.
The paper reports four paths, seven operations, ten parameters, four enum values,
four input content-type obligations and fourteen status-class obligations for
the complete example. These are published aggregate reference facts, not claims
that the complete specification was recovered or executed here.

Figure 1 folds several operations, hides year details and omits the Song and
Playlist definitions. We therefore **did not invent a complete MyMusic schema**.
`tests/fixtures/mymusic-visible-projection.yaml` is labeled as a partial OAS3
projection with wrapper metadata added solely to make the visible subset
parsable. It deliberately omits the hidden year definition, unresolved models
and other operations, rather than filling in guessed definitions.

The automated reference check compares only facts sufficiently specified in the
published material for GET /songs:

| Published element | Checked exact set |
|---|---|
| Enum values of query `type` | all, original, cover, remix |
| Response status selectors | 200, 400, 404 |
| Output media types | application/json, application/xml |

The projection has no reconstructed response properties. A complete result for
this projection does not establish completeness for the original MyMusic API.
