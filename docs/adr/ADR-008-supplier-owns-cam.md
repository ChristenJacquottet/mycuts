# ADR-008: Supplier owns final CAM and nesting in the pilot

- **Status:** Accepted; amended by ADR-023, which adds suggested nested sheets and leaves CAM with the operator
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §10.4, §11.7, §14.2, §18.7, source [S05]

## Context

Nesting and CAM depend on the shop's usable sheet area, tooling, workholding, stock defects,
and grain handling. Generating toolpaths without that knowledge produces files a shop must redo
and quietly moves responsibility for a cut part onto the platform.

## Decision

The platform issues per-part geometry with explicit operation semantics. The fabricator owns
final nesting, cutter compensation, toolpath strategy, and workholding. Any material-use figure
the platform shows is labeled an estimate, not a production layout.

## Consequences

- Responsibility stays where the equipment and the liability are.
- Supplier adapters translate canonical operations into an agreed submission convention without
  changing design intent, and the supplier accepts the convention before production.
- Yield cannot be promised, and material cost estimates stay approximate until quoted.
- Who applies cutter compensation must be agreed explicitly so it is not applied twice.

## Revisit when

A specific shop asks for nested output, and a shop-specific adapter plus their explicit
acceptance exists.
