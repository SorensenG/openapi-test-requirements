# Changelog

## 0.2.0 — 2026-12-16

- Add concrete/symbolic kinds, reasons, counts and ID partitions. Retain original
  requirement arrays, IDs, targets, sources and metadata.
- Diagnose indeterminate response objects, missing schemas and undocumented array
  items. Distinguish zero-property restrictions from unknown shapes and report
  obvious closure/size conflicts without changing named-property requirements.
- Include operation, response, media and instance path in cycle/depth diagnostics;
  include reference use and target in cycle reports. Deduplicate by context too.
- State that undocumented runtime errors remain unknown. No API execution occurs.
- Version catalog/extraction reporting as 1.1.0 and keep requirement identity at
  1.0.0. Study recursive declaration identity without enabling or adopting it.
- Preserve all `validation/mini-experiment/` files. New development evidence is
  stored separately; main and the published validation branch are unchanged.

## 0.1.0

Initial deterministic implementation of the nine input/output criteria, offline
OpenAPI 3.0/3.1 validation, local references, CLI and independent manual fixtures.
The subsequent mini-experiment froze 65 known targets with incomplete extraction;
its original report and oracle remain historical evidence.
