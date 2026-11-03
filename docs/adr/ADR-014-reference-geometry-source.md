# ADR-014: The reference family derives from the founder's existing desk design

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §2.4, §3.3, §4.1, §4.5, §4.6, §29.5

## Context

Phase 1 needs a template to compile, and SPEC.md §29.5 originally authorized the implementation
agent to propose a placeholder joint strategy so the compiler could be built and verified. That
was a deliberate second-best: an invented joint teaches the compiler nothing true, and it has to
be replaced once a real construction is chosen.

A real one already exists. The founder's `transformer-desk-windows` project is a
spreadsheet-driven parametric FreeCAD model with a geometry check, a mechanism sweep, a store
cut list, TechDraw sheets, and a costed bill of materials that separates observed prices from
allowances. Its own verification reports geometry checked and structure explicitly not certified,
and it lists what remains unresolved rather than defaulting it.

That design is a transforming desk: a hinged lid on a continuous hinge, gas-spring assisted,
carrying roughly 24 kg of moving mass through 82 degrees of travel, with monitors mounted on
load-spreading rails. Its verification leaves hinge capacity, gas spring force curve, and
physical lock-open supports unresolved, and the hand force it reports at full open makes
positive lock-open hardware a safety requirement rather than a convenience.

## Decision

The reference family derives from that project, split in two.

The static carcass — working floor, back, sides, rear ledge, load-spreading rails, and stud
doublers, butt-jointed and mechanically fastened in 18 mm sheet — becomes the Phase 1 and Phase 2
reference. Its parameter vocabulary, hardware vocabulary, and sheet strategy carry over.

The transforming mechanism does not. §3.3 defers custom lifting mechanisms and §2.4 excludes
safety-critical assemblies; this is both. It stays the founder's personal build and is the most
credible candidate for a later template variant.

The agent therefore ports a real construction rather than proposing a placeholder. The five
conditions in §29.5 still bind, with a sixth added: the source project's unresolved items carry
over as required unknowns, not as defaults.

## Consequences

- The compiler is shaped by geometry that someone intends to build, so its abstractions are
  derived rather than speculative, as §1.3 asks.
- P0-01 is largely satisfied: the brief exists, quantified, with provenance on each parameter.
- P0-03 has real input. TechDraw sheets, a sheet layout, and a store cut list already exist and
  can go to a shop for review without being regenerated first.
- The founder gets the desk they actually want, built as a one-off from the existing model,
  without waiting on the product or dragging a mechanism into the first qualification effort.
- The first qualification effort is a static assembly, which is the difference between a
  tractable Phase 2 and an intractable one.
- Porting is not approval. The source model's geometry check is not a structural certification,
  and re-encoding it in a different tool does not improve its status.
- The source is FreeCAD and the compiler is build123d per ADR-003. The model is reference
  geometry to port, not a runtime dependency; the compiler keeps a headless, container-friendly
  kernel with no GUI dependency.
- The source design has no legs. It is a carcass bolted to a separately purchased used electric
  standing-desk frame that its own bill of materials excludes. Support therefore becomes a
  declared interface rather than a fixed assumption: Phase 2 builds the frame-mounted variant,
  and a self-supporting variant is new design work for P0-02, because §18.1 does not let a
  managed kit assume the customer supplies a used frame. §4.6 records the split.
- The source's assembly sequence expects the builder to drill. That suits the founder's own
  build and conflicts with §13.3, which forbids a paid kit customer from cutting, drilling, or
  sanding. Reaching a kit means factory-installed fittings, which is a design change.
- The reference files are imported under `docs/reference/transformer-desk/` with recorded
  hashes. They are inputs, not product, and nothing in the build consumes or executes them.

## Revisit when

The ported construction fails fit coupons under P2-01, or review by the founder and a furniture
professional rejects it. Either outcome changes the joint module and the template manifest, which
is what condition 2 of §29.5 exists to make cheap.
