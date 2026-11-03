# ADR-003: build123d as the initial CAD library

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §7, §11, source [S03]

## Context

The compiler needs exact parametric solids, the ability to derive machining operations from
joint definitions, and export to STEP, DXF, and a browser-renderable mesh. A browser CAD kernel
and generic G-code generation are explicitly out of scope.

## Decision

Use build123d, backed by OCCT, in the Python compiler. Pin both the package release and the
container image digest that was tested.

## Consequences

- Parametric geometry is ordinary Python, which keeps templates reviewable.
- STEP, DXF, and mesh export come from one kernel, so units and identities have one source.
- OCCT boolean chains are single-threaded and memory-hungry; the resource limits in SPEC.md
  §11.6 are starting values to be measured, not validated capacity.
- DXF fidelity, particularly arcs versus densified polylines and layer semantics for machining
  operations, is the known risk and is what P0-03 must prove with a real shop.

- The reference geometry originates in FreeCAD per ADR-014. That model is a source to port, not
  a runtime dependency: the compiler keeps a headless kernel with no GUI requirement, which is
  what makes the container worker in ADR-011 and the isolation rules in §19.3 possible.

## Revisit when

Export fidelity or kernel stability blocks a supported workflow, or a template needs geometry
the library cannot express exactly.
