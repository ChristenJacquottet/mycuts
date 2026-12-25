# Architecture decision records

One file per consequential decision. An implementation agent reads every accepted record
before editing, per `SPEC.md` §29.7.

## Status values

| Status | Meaning |
| --- | --- |
| Accepted | In force. Implementation must follow it. |
| Proposed | Drafted, not yet in force. Do not build against it. |
| Superseded | Replaced; the record names its successor and stays for history. |

ADR-001 through ADR-012 are the baseline decisions adopted by `SPEC.md` §28.2. They were
accepted with the specification itself and are not supported by implementation evidence yet.
A record that turns out to be wrong is superseded by a new record, never edited into agreement
with the code.

## Template

```markdown
# ADR-NNN: Title

- **Status:** Proposed | Accepted | Superseded by ADR-NNN
- **Date:** YYYY-MM-DD
- **Relates to:** SPEC.md §N

## Context
What forced a decision, and what was unknown at the time.

## Decision
What was decided, in one or two sentences.

## Consequences
What this makes easy, what it makes hard, and what it commits future work to.

## Revisit when
The observation that would make this decision wrong.
```

## Index

| ADR | Title | Status |
| --- | --- | --- |
| [001](ADR-001-shared-domain-engine.md) | One shared domain engine across UI, MCP, and CLI | Accepted |
| [002](ADR-002-json-schema-canonical-contract.md) | JSON Schema as the canonical interchange contract | Accepted |
| [003](ADR-003-build123d-cad-library.md) | build123d as the initial CAD library | Accepted |
| [004](ADR-004-reviewed-templates.md) | Reviewed 2.5D templates for managed products | Accepted |
| [005](ADR-005-agent-separate-from-business-truth.md) | Agent orchestration separate from business truth | Accepted |
| [006](ADR-006-immutable-revisions.md) | Immutable revisions, artifacts, and releases | Accepted |
| [007](ADR-007-postgres-jobs-and-outbox.md) | Postgres-backed jobs and outbox | Accepted |
| [008](ADR-008-supplier-owns-cam.md) | Supplier owns final CAM and nesting in the pilot | Accepted |
| [009](ADR-009-partner-invoiced-pilot.md) | Partner-invoiced complete-kit pilot | Accepted |
| [010](ADR-010-complete-local-export.md) | Open local export remains complete | Accepted |
| [011](ADR-011-hosting-split.md) | Dedicated Node and Python hosting plus a separate agent runtime | Accepted |
| [012](ADR-012-qualification-separate-from-ci.md) | Qualification evidence is separate from CI | Accepted |
| [013](ADR-013-pi-durable-harness.md) | Pi Durable is the conversational harness | Accepted |
| [014](ADR-014-reference-geometry-source.md) | The reference family derives from the founder's existing desk design | Accepted |
| [015](ADR-015-runtime-and-toolchain.md) | Runtime versions and toolchain | Accepted |
| [016](ADR-016-dxf-operation-convention.md) | DXF and operation-manifest convention | Accepted; shop acceptance pending |
| [017](ADR-017-schema-bindings.md) | Schema binding strategy | Accepted |
| [018](ADR-018-ported-joint-strategy.md) | Ported joint strategy: butt joints with face-mounted corner braces | Accepted for software; not reviewed |
| [019](ADR-019-static-carcass-part-set.md) | Static carcass part set and the meaning of depth | Accepted |
| [020](ADR-020-identity-and-local-storage.md) | Build identity, canonical serialization, and local project storage | Accepted |
| [021](ADR-021-tab-and-slot-dogbone-joint.md) | CNC tab-and-slot joinery with dogbone corner relief | Accepted for software; physical fit coupon pending |
| [022](ADR-022-cuttable-tab-and-slot-geometry.md) | Bit reach, joint clearance, and grain for tab-and-slot parts | Accepted for software; coupon and joint review pending |
| [023](ADR-023-joined-dxf-and-nested-sheets.md) | Joined DXF contours and nested sheet files | Accepted for software; no CAM import recorded |
| [024](ADR-024-static-landing-page.md) | A static landing page in front of the kit explorer | Accepted |
