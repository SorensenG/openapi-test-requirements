# OpenAPI Test Requirement Generator

**A reproducible catalog of what a REST API test suite needs to cover, extracted directly from its OpenAPI contract.**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![OpenAPI 3.0 / 3.1](https://img.shields.io/badge/OpenAPI-3.0%20%7C%203.1-6BA539?logo=openapiinitiative&logoColor=white)](https://spec.openapis.org/oas/v3.1.1.html)
[![CI](https://github.com/SorensenG/openapi-test-requirements/actions/workflows/ci.yml/badge.svg)](https://github.com/SorensenG/openapi-test-requirements/actions/workflows/ci.yml)
[![Policy 1.1.0](https://img.shields.io/badge/Extraction_policy-1.1.0-64748B)](docs/methodology.md)

This standalone Python tool turns a JSON or YAML OpenAPI specification into a
deterministic, traceable catalog of **test requirements (TRs)**. It implements the
nine input and output criteria from Martin-Lopez, Segura and Ruiz-Cortés (2019),
excluding operation flows.

Developed for an undergraduate scientific research project at **UNICAMP**, the
catalog is intended to become an independent reference for later comparisons of
LLM-generated REST API tests. This repository focuses exclusively on extracting
that reference. The generator runs offline and needs only the specification.

**[Methodology](docs/methodology.md) · [Validation report](docs/validation-report.md) · [Related tools](docs/related-tools.md) · [Reproducibility](docs/reproducibility.md)**

Version **0.2.0** adds concrete/symbolic partitions, generic-response diagnostics
and contextual recursion diagnostics. Requirement identity policy **1.0.0** is
preserved. The [recursive identity study](docs/recursive-properties.md) records
decisions awaiting scientific approval; instance-path identity remains in force.
See the [0.2.0 development report](validation/diagnostics-0.2.0/report.md) for
the before/after comparison against the preserved mini-experiment oracle.

## Quick start

```bash
git clone https://github.com/SorensenG/openapi-test-requirements.git
cd openapi-test-requirements

python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .

python -m tr_generator generate examples/openapi.yaml \
  --output requirements.json \
  --summary requirements-summary.txt
```

The included example produces **38 requirements**. Its committed
[JSON catalog](examples/generated/widgets.catalog.json) and
[readable summary](examples/generated/widgets.summary.txt) preserve the original
0.1.0 output. Regeneration with 0.2.0 adds reporting fields and retains all 38 IDs.

After installation, the `tr-generator` command is equivalent:

```bash
tr-generator generate your-api.json --output requirements.json
```

Without `--output`, JSON goes to stdout; the summary goes to stderr. Optional
arguments include `--format json|yaml` and `--max-schema-depth 64` (1–128).
Quote YAML response keys, such as `'200'`, so they remain strings.

| Exit code | Meaning |
|---|---|
| `0` | Valid input; extraction complete under the declared policy |
| `1` | Known requirements extracted; unsupported or ambiguous elements remain |
| `2` | Invalid input or command/file error |

Incomplete catalogs are useful evidence, but must be reviewed before serving as
an evaluation denominator. Invalid documents produce an explicit diagnostic and
an empty requirement catalog.

## The nine criteria

| Criterion | Requirement scope | Example count |
|---|---|---:|
| Path | Each documented path template | 1 |
| Operation | Each path and HTTP method | 2 |
| Parameter | Each effective parameter, including one request body | 8 |
| Parameter Value | Whole-parameter enum and boolean values | 7 |
| Input Content-Type | Distinct request body media types per operation | 2 |
| Status Code Class | Successful and erroneous outcomes per operation | 4 |
| Status Code | Documented response selectors per operation | 5 |
| Response Body Properties | Named properties per operation, response and media type | 7 |
| Output Content-Type | Distinct response media types per operation | 2 |
| **Total** | | **38** |

The exact semantic requirement sets for the example are independently written in
[core.expected.json](tests/fixtures/core.expected.json). Tests compare complete
sets, including locations and values, rather than only counts.

## What the catalog records

Each requirement has a full SHA-256-based stable ID, criterion, path, optional
HTTP method, structured target, and original-document **JSON Pointer sources**.
Metadata preserves information such as requiredness or an assumed status class.

The catalog also records:

- OpenAPI, generator and extraction policy versions;
- SHA-256 of the exact input bytes and the effective depth configuration;
- requirements grouped by criterion, per-criterion counts and total;
- concrete/symbolic classification, reasons, counts and original-ID partitions;
- diagnostics and completeness for each criterion and for the whole extraction.

Equal identities merge their sources. Identifiers do not depend on descriptions,
timestamps, operationIds, runtime environment or the input filename. Repeated
executions with identical bytes and configuration produce identical JSON.
See the [catalog format](docs/catalog-format.md) for the data model and ID recipe.

## Methodological choices

The [formal policy](docs/methodology.md) separates rules grounded in the paper
from interpretations needed to operate on OpenAPI 3.

| Question | Policy 1.1.0 (identities unchanged) |
|---|---|
| What is a body parameter? | One synthetic `body/$body` parameter per operation; its object fields are not extra parameters. |
| Which values count? | Documented whole-parameter enums and booleans; composition candidates are validated against the complete schema offline. |
| What are the status classes? | Two classes: **successful = 2XX**, **erroneous = 4XX ∪ 5XX**. |
| What if success is undocumented? | Retain the paper's success-per-operation assumption, label it `assumed`, and emit a diagnostic. |
| What if error is undocumented? | Do not synthesize an erroneous class; `default` makes that universe ambiguous unless an explicit error is already documented. |
| How are content types counted? | Deduplicate at operation level; response property requirements retain response/media scope. |
| What do schema compositions mean? | Named response declarations are a syntactic union; finite parameter candidates obey allOf/oneOf/anyOf validation semantics. |
| How does recursion terminate? | Cut active circular reference edges, retain known properties, and report incomplete extraction. |
| Is an undocumented object empty? | No. Generic objects are incomplete; explicit zero-property restrictions have a separate informational diagnostic. |
| Is a wildcard a concrete format? | It remains a symbolic target with its original ID and sources; concrete and symbolic totals are separate. |

Required and optional response properties both count. Nested objects, arrays,
local references, inherited parameters and operation overrides are supported.
All eight OpenAPI HTTP operation fields are recognized, including PATCH, OPTIONS,
HEAD and TRACE. OpenAPI 3.0 reference siblings and 3.1 schema reference siblings
are handled according to their different semantics.

## Architecture

| Module | Responsibility |
|---|---|
| `document.py` | Strict decoding, vendored OpenAPI structural validation, schema locations |
| `references.py` | Local JSON Pointer resolution, object roles and reference provenance |
| `context.py` | Effective operations, inherited/overridden parameters and response declarations |
| `schemas.py` | Finite parameter domains, composition and recursive property traversal |
| `response_shapes.py` | Conservative shape/closure diagnostics, separate from requirement extraction |
| `extractors/` | Nine separate criterion entry points |
| `models.py` | Identities, deduplication, source aggregation and diagnostics |
| `generator.py` / `cli.py` | Catalog orchestration and command line interface |

The public Python API is small:

```python
from tr_generator import generate_file

catalog = generate_file("examples/openapi.yaml")
print(catalog["counts"])
print(catalog["completeness"]["status"])
```

`generate_bytes` and `generate_document` are also available. The latter hashes
canonical JSON because no original file bytes exist.

## Validation and development

```bash
python -m pip install -r requirements-dev.lock
python -m pip install --no-deps --no-build-isolation -e .
python -m pytest -q
ruff check .
ruff format --check .
python scripts/validate_examples.py
```

The tests cover exact manual oracles, each criterion, JSON/YAML CLI execution,
inherited overrides, references, recursive schemas, compositions, diagnostics,
source pointers, invalid inputs and reproducibility across different Python hash
seeds. CI runs the suite on Python 3.12, 3.13 and 3.14.

The validation corpus contains pinned OpenAPI Initiative examples and the Restats
Petstore input. Swagger 2 is deliberately rejected. An actual offline comparison
with the unchanged Restats parser records both differing universes and parser
failures. The MyMusic check uses only a clearly labeled projection of visible
published declarations; it does not reconstruct hidden definitions.

Read [validation-report.md](docs/validation-report.md) for executed checks and
[related-tools.md](docs/related-tools.md) for the comparisons and their limits.

## Known limitations

- External files/URLs, anchor references, dynamic references, `$id` rebasing and
  custom schema dialects are not resolved or fetched.
- Callbacks and webhooks are reported as unsupported. This initial universe
  concerns operations under `paths`.
- Range/default status selectors and wildcard media types remain symbolic;
  affected concrete universes are explicitly incomplete.
- Conditional schemas, tuple arrays, pattern-defined properties and other
  unsupported applicators emit diagnostics. Supported neighboring declarations
  are retained.
- Composed response schemas are not solved for satisfiability or reachability.
  Requiredness is annotated per declaration, not inferred globally across branches.
- Recursive instance paths are truncated and remain incomplete; declaration-based
  identity has been studied but is not implemented. Generic object shapes have no
  invented properties. Diagnostic shape analysis has an explicit 256-step limit.
- Missing documented 4XX/5XX responses do not imply runtime errors are impossible.
  Completeness concerns the documented contract, not observed API behavior.
- Structural validation and focused semantic checks do not prove every prose
  constraint of the OpenAPI standard. YAML duplicate/merge keys, non-string keys
  and cyclic aliases are rejected explicitly.

No LLM integration, test generation, HTTP execution, executed-test evaluator,
Postman/Insomnia export, operation flow criterion, boundary/negative-test criteria
or TCL calculation is included.

## Scientific references

1. **Martin-Lopez, A.; Segura, S.; Ruiz-Cortés, A. (2019).** *Test Coverage Criteria
   for RESTful Web APIs.* [DOI](https://doi.org/10.1145/3340433.3342822) ·
   [Full paper](https://personal.us.es/sergiosegura/files/papers/martin-lopez19-atest.pdf)
2. **Corradini, D.; Zampieri, A.; Pasqua, M.; Ceccato, M. (2021).** *Restats: A Test
   Coverage Tool for RESTful APIs.* [Paper](https://arxiv.org/abs/2108.08209) ·
   [Implementation](https://github.com/SeUniVr/restats)
3. **OpenAPI Coverage.** [Implementation](https://github.com/meetmatt/open-api-coverage)
4. **OpenAPI Initiative.** [OpenAPI 3.1.1](https://spec.openapis.org/oas/v3.1.1.html) ·
   [OpenAPI 3.0.3](https://spec.openapis.org/oas/v3.0.3.html)

Third-party schema and example notices are preserved in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
