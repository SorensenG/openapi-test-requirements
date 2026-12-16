# Reproducibility

Use Python 3.12 or later. Direct dependencies and the development environment are
pinned in `pyproject.toml` and `requirements-dev.lock`. Official validation schemas
and public examples are vendored, so extraction and tests require no network.
Installing packages initially requires PyPI access or an existing wheelhouse.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.lock
python -m pip install --no-deps --no-build-isolation -e .
python -m pytest -q
ruff check .
ruff format --check .
```

For installation from an offline wheelhouse, add `--no-index --find-links /path/to/wheels`.
The project does not access servers in `servers`, external `$ref` URLs, live APIs,
an LLM, implementation code, previous tests or request/response logs.

## Byte-identical CLI output

```bash
PYTHONHASHSEED=0 python -m tr_generator generate examples/openapi.yaml \
  --output /tmp/catalog-a.json 2>/tmp/summary-a.txt
PYTHONHASHSEED=17 python -m tr_generator generate examples/openapi.yaml \
  --output /tmp/catalog-b.json 2>/tmp/summary-b.txt
cmp /tmp/catalog-a.json /tmp/catalog-b.json
cmp /tmp/summary-a.txt /tmp/summary-b.txt
```

Both comparisons must exit 0. This check is also automated with separate Python
processes. Formatting changes to the input alter its byte hash; they do not
necessarily alter requirement identities. There are no timestamps or absolute
paths in generated catalogs.

## Public corpus

```bash
python scripts/validate_examples.py > /tmp/public-validation.json
```

Pinned source paths, Git revisions and blob hashes are recorded in
`examples/public/sources.json`. Each input is extracted twice and compared.
Hand-checked public counts are also asserted in the test suite. Retained symbolic
selectors must still report incompleteness; a smaller warning count is not a goal.
The Restats Petstore example is Swagger 2 and should be rejected, not converted
silently. Its original bytes are preserved as a version-rejection control.

## Restats comparison

```bash
git clone https://github.com/SeUniVr/restats.git /tmp/restats
git -C /tmp/restats checkout 59c2c3d32a325ff5d878d8f270292bc8b0846512
python scripts/compare_restats.py --restats-root /tmp/restats \
  tests/fixtures/restats-overlap.yaml tests/fixtures/core.yaml \
  examples/public/oai-petstore.yaml examples/public/oai-petstore-expanded.yaml
```

Only the unchanged upstream parser is imported. The adapter reports potential
documented universe counts using its statistics code's counting rules. It does
not compute observed coverage, exercise an API, or run a TCL evaluator. Do not
interpret parser/count agreement as scientific equivalence of the criteria.

## Packaging

```bash
python -m pip wheel --no-deps --no-build-isolation . --wheel-dir dist
```

The wheel includes the offline validation schemas and typing marker. For a clean
installation check, install that wheel in another virtual environment and run
the CLI from outside the checkout. See the validation report for checks actually
executed in this development session.

## Development validation 0.2.0

The original `validation/mini-experiment/` directory is immutable. Use the new
scripts for the current implementation; they write a separate evidence directory:

```bash
python validation/diagnostics-0.2.0/run_validation.py --ruff ruff
python validation/diagnostics-0.2.0/compare_evidence.py
shasum -a 256 -c validation/mini-experiment/SHA256SUMS
```

The older verifier deliberately checks hashes of software 0.1.0 and should run
only in a separate checkout of its original commit. Do not rewrite its oracle,
catalogs, provenance or hashes to accommodate the new implementation. The new
[report](../validation/diagnostics-0.2.0/report.md) records the actual tests, exact
legacy-field comparison, kind partitions, contextual diagnostics and unresolved
methodological decisions. Its YAML control is a reserialization of the preserved
JSON input, not a new scientific source.
