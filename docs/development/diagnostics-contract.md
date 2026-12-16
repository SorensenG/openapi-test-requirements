# Development contract: diagnostics and symbolic requirements

Base: validation commit `d41ac7cbde378d9395149428b2b98835cee5bd8a`.
Production base: `e8a9318a0f46eb5bc6b2cd62b32e5bf43e312fd4`.
Branch: `development/diagnostics-and-symbolic-requirements`.

The entire `validation/mini-experiment/` directory is immutable in this work.
Neither main nor the published validation branch will be moved. New evidence
will live in a separate directory. Exactly nine coverage criteria remain.

## Versions and compatibility

- Software: 0.2.0.
- Extraction/reporting policy: 1.1.0, reflecting new diagnostics and stricter
  completeness reporting for indeterminate response shapes.
- Requirement identity policy: **1.0.0**, unchanged. Keep this separate from
  the reporting policy so all retained requirement IDs remain stable.
- Property identities remain instance paths. Declaration identity is researched
  and documented only; it is not a new extraction mode or a default change.

## Additive catalog contract

Retain requirements, counts, total, targets, sources and existing metadata.
Each requirement additionally has `kind: concrete|symbolic` and a sorted
`symbolic_reasons` list. Reasons are `wildcard_media_type`, `status_range`, and
`default_response`. Response-property scope inherits symbolic response/media
selectors. Status-code classes are semantic classes, not response selectors;
an unambiguous class stays concrete, with assumed/documented evidence retained.
Concrete does not assert feasibility, runtime coverage or complete documentation.

Add per-criterion `counts_by_kind`, `totals_by_kind`, and
`requirement_ids_by_kind` partitions referencing the original requirement IDs.
Do not expand patterns, invent concrete types/statuses, or remove symbolic rows.

## Diagnostic contract

Diagnostics may carry structured `context` (operation, response, media_type,
typed instance_path). Context participates in deduplication. A repeated schema
used at multiple response scopes must not collapse those distinct diagnostics.
Cycle diagnostics retain the target source and identify the reference use site
and the interrupted instance path. Depth truncation also carries response context.

Diagnose response objects with no known property declarations as indeterminate
when the schema leaves names open. An absent schema, an unconstrained 3.1 true
schema and array items with unknown object shape are explicit gaps. Primitive
responses do not have object-property obligations. Direct property restrictions
such as additionalProperties:false with no allowed named/pattern properties,
or maxProperties:0, are distinguished as object-branch empty restrictions, not
as unknown shapes. Empty restriction does not prove satisfiability; obvious
required/minProperties conflicts are reported, never called a valid empty object.

Composition handling must not mistake a generic allOf conjunct for the complete
response schema. Combine same-instance reference/allOf evidence and examine
alternatives with inherited constraints. This is a conservative diagnostic
analysis, not a general satisfiability solver. It must not change named targets.

An undocumented error response remains unknown at runtime. Keep the documented
class universe and success assumption, add explicit context, and never interpret
an informational diagnostic as proof that runtime errors are impossible.

## Validation sequence

Write independent small examples and expected diagnostic contexts/partitions
before changing implementation. Run the original tests unchanged, the new tests,
and the frozen mini-experiment input. Compare complete legacy requirement records,
not just totals. Record additions to fields, metadata, diagnostics and completeness,
repeat output under independent hash seeds, and verify all historical file hashes.
Preserve the prior oracle and prior generated catalogs byte for byte.
