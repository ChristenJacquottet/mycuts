# ADR-016: DXF and operation-manifest convention

- **Status:** Accepted (software convention); shop acceptance pending, see blockers; contours amended by ADR-023 (`0.3.0`)
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §11.2, §14.2, P0-03; `docs/research/p0-03-cad-export-spike.md`

## Context

P0-03 showed that a DXF layer carries 2D geometry and a name, and nothing else: no depth, no
face, no through or blind semantics. §14.2 asks for operations on clear layers or separate
files with a machine-readable operation manifest, and forbids a projected silhouette standing in
for every operation.

## Decision

Convention `mycuts.dxf-operations@0.2.0` (extending `0.1.0`):

- One DXF per unique sheet part, in the part's local XY plane, millimetres (`$INSUNITS = 4`),
  drawn as seen from face A (local +z), at finished size.
- **No cutter compensation is applied** (`cutterCompensation: none-applied`). The shop applies
  tool compensation, so it is never applied twice.
- Layers: `CUT-PROFILE-OUTSIDE` for the outer perimeter (including tabs and dogbone shoulder
  reliefs); `CUT-PROFILE-INSIDE` for through-slots, dogbone mortises, and interior cutouts;
  `CUT-POCKET-INSIDE-Z<depth>-FACE-<A|B>` for blind pockets; `DRILL-THROUGH-D<d>` for through
  holes; `DRILL-BLIND-D<d>-Z<depth>-FACE-<A|B>` for blind holes. Numbers are millimetres in
  shortest decimal form.
- Every operation is drawn from the operation list in `resolved-design.json`, which is the
  authoritative statement of face, depth, diameter, dogbone cutter size, and through or blind.
  The layer name is a readable mirror of it, never the only source.
- Identity travels in header custom properties (`MYCUTS_PART_ID`, `MYCUTS_BUILD_ID`,
  `MYCUTS_REVISION_ID`, `MYCUTS_PROJECT_ID`, `MYCUTS_DXF_CONVENTION`, `MYCUTS_QUALIFICATION`),
  never as drawn text on a production layer.
- The verifier re-opens each DXF with ezdxf and checks units, header identity, a single closed
  outer contour (LINE and ARC) equal to the part's extents, exact closed contours for every
  `CUT-PROFILE-INSIDE` / `CUT-POCKET-INSIDE-*` operation, no segment under 0.01 mm, no
  undeclared layer, and an exact match between drawn circles and the drill operation list.

## Consequences

- A shop adapter can translate this convention without guessing intent, per §14.2.
- Corner relief, pockets, and blind features from the B face need new layer forms; the
  convention version increments when they arrive.
- Stock that is not sheet, such as the solid-wood cleat, gets STEP only.

## Revisit when

A shop reviews the package and asks for a different layer convention, compensated geometry, or
one file per operation. That review is the outstanding half of P0-03.
