# Third-party notices

## OpenAPI Initiative

The official OpenAPI validation schemas in `tr_generator/validation_schemas/` and
the OAI examples in `examples/public/` originate from the OpenAPI Initiative.
The upstream repositories distribute these materials under Apache License 2.0;
the small Petstore example additionally declares MIT in its API metadata.
The source repository license is preserved in
[docs/licenses/OAI-Apache-2.0.txt](docs/licenses/OAI-Apache-2.0.txt), and a copy is
included with the packaged validation schemas.

- [OpenAPI Specification](https://github.com/OAI/OpenAPI-Specification)
- [OpenAPI published schemas](https://github.com/OAI/spec.openapis.org)
- Exact example revisions and source paths: [sources.json](examples/public/sources.json)
- Exact schema sources: [schema notice](tr_generator/validation_schemas/NOTICE.md)

## Restats

`examples/public/restats-petstore.json` is an unchanged example from Restats,
revision `59c2c3d32a325ff5d878d8f270292bc8b0846512`.

Copyright (c) 2021 Amedeo Zampieri, Davide Corradini, Michele Pasqua, Mariano Ceccato.

The MIT license and original copyright notice are preserved in
[docs/licenses/Restats-MIT.txt](docs/licenses/Restats-MIT.txt).
The comparison script imports a separately obtained upstream checkout; this
repository does not vendor the Restats implementation.

## Research references

The research paper is cited rather than redistributed. MyMusic's visible enum,
media types and response selectors are used in a deliberately partial projection.
Hidden models and operation definitions have not been reconstructed.
