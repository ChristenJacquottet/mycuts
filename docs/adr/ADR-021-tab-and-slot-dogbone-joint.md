# ADR-021: CNC tab-and-slot joinery with dogbone corner relief

- **Status:** Accepted for software; physical fit coupon and load testing pending (ADR-012); relief size, clearance, coupon, and glue amended by ADR-022
- **Date:** 2026-12-01
- **Relates to:** SPEC.md §13.3, §29.5; ADR-012, ADR-016, ADR-018

## Context

`desk.plywood.fixed.v1` faithfully ports the founder's corner-brace butt joints (ADR-018), which
require marking and drilling pilot holes at assembly and therefore fail `assembly.no-customer-drilling`
(SPEC §13.3). To demonstrate factory-machined CNC sheet joinery on a low-stakes, single-sheet
template (`riser.monitor.v1`) without inventing unverified load-bearing desk structures, we need a
purely CNC-cut joint module whose geometry, tolerances, and assumptions are explicit and verifiable.

## Decision

Introduce `joint.tab-and-slot-dogbone@0.1.0` (`services/cad-engine/src/fabrication/joints/tab_and_slot_dogbone.py`):

- Every joint derives explicit `profile-inside` (or `pocket`) operations in `resolved-design.json`
  carrying part-local center coordinates, nominal slot dimensions, and `dogboneDiameterMm` for the
  cylindrical CNC router bit (`cutterDiameterMm`).
- Internal mortise slots receive 4-corner diagonal dogbone relief arcs of radius `r = cutterDiameterMm / 2`
  offset inward along the 45° diagonal (`0.68 * r`), and mating tenon shoulders receive matching
  concave-root dogbone relief arcs on `CUT-PROFILE-OUTSIDE`.
- Slot dimensions are parameterized from the resolved sheet thickness (`stockThicknessMeasuredMm`
  when measured, otherwise the material profile's nominal thickness) plus `2 * jointClearance`.
- Every `riser.monitor.v1` build includes a 2-piece CNC fit test coupon (`fit-coupon-slot` and
  `fit-coupon-tab`, enabled by default via `includeFitCoupon: true`) using the exact same cutter
  diameter, stock thickness, and slot clearance so a maker can test fit on scrap before cutting
  full parts.
- `assembly.no-customer-drilling` passes only when no joint requires field drilling **and** every
  joint derives explicit CNC-machined operations verified against both the DXF inner loops
  (coordinate & bounding extent match) and the independently re-imported 3D STEP solid (B-rep void
  probe at every declared feature center).

## Assumptions and what would invalidate them

- **Measured stock thickness:** Nominal 18 mm plywood routinely measures 17.2–18.6 mm. Until
  `materialSelection.stockThicknessMeasuredMm` is measured with calipers on actual stock, slot fits
  remain nominal (`material.measured-thickness: unknown`).
- **Cutter diameter and deflection:** Actual bit diameter (e.g. resharpened 6.35 mm vs nominal 6 mm)
  and spindle runout directly affect slip fit (`fit.dogbone-tab-slot-clearance: review_required`).
- **Dry-fit retention vs adhesive:** Friction fit varies with plywood ply quality and humidity;
  physical testing is required before claiming tool-free retention under load.

## Consequences

- `riser.monitor.v1` demonstrates genuine zero-customer-drilling CNC joinery (`assembly.no-customer-drilling: pass`)
  while `desk.plywood.fixed.v1` remains an intact regression control (`assembly.no-customer-drilling: fail`).
- DXF operation convention advances to `mycuts.dxf-operations@0.2.0` (ADR-016) while preserving
  backward-compatible verification of `0.1.0` packages.
- Software verification still never implies physical qualification or structural certification (ADR-012).

## Revisit when

Physical fit coupons and a full `riser.monitor.v1` prototype are cut on a real CNC router and
measured against the generated DXF/STEP files.
