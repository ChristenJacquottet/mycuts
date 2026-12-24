# ADR-023: Joined DXF contours and nested sheet files

- **Status:** Accepted for software; no shop or CAM import has been recorded yet
- **Date:** 2026-12-24
- **Relates to:** SPEC.md §11.7, §14.2, §29.2; amends ADR-008 and ADR-016

## Context

Convention `0.2.0` drew each outline as separate LINE and ARC entities that touched but were not
joined: 62 in one top deck. Many CAM programs treat those as open vectors until someone joins them.
There was no nested DXF, only an SVG estimate, and its spacing was a fixed 6.35 mm whatever the
bit. When parts did not fit, it silently dropped the edge margin and then the spacing.

ADR-008 left nesting to the shop and SPEC §29.2 deferred it. A hobby maker is the shop, and laying
out parts by hand is where spacing mistakes happen. The founder's launch plan asks for a nested
sheet file.

## Decision

- **Convention `mycuts.dxf-operations@0.3.0`.** Every contour is one closed `LWPOLYLINE`. Arcs are
  bulges, so they stay exact arcs. Drilled holes stay `CIRCLE`. Layers, units, header identity, and
  "no cutter compensation" are unchanged from ADR-016.
- **Nested sheets.** `sheets/sheet-<n>.dxf` holds the furniture. Fit coupon pieces go in
  `sheets/sheet-<n>-fit-coupon.dxf` on the same origin, so the coupon can be cut first from the
  clamped sheet. `REFERENCE-STOCK-DO-NOT-CUT` draws the stock edge for alignment.
- **Spacing.** The gap between parts is the bit diameter plus 3 mm. The edge margin is at least
  15 mm and never less than that gap. Both extras are assumptions, recorded in the export settings
  and in `resolved-design.json`.
- **No squeezing.** A part that does not fit with that room is listed as unplaced and fails
  `machining.sheet-layout`. It is never placed with less.
- **Sheet choice.** A quarter or half of the stock sheet is used when everything fits on one.
  Grain follows the sheet's length. Parts turn, and are never mirrored.
- **Verification.** Sheets are copied from the part DXFs, then re-opened and compared with them.
  Part DXFs are compared with the re-imported STEP solid, contour by contour, within 0.02 mm.
- **Refusal.** A failed geometry, export, or cutter-reach check now fails the build. Other failed
  checks, such as the desk's customer drilling, still export and stay visible.

## What this does not decide

The files are shapes, not toolpaths. Hold-down, tabs, feeds, speeds, cut order, and usable sheet
area stay with whoever runs the machine, as ADR-008 says. A professional shop still nests its own
way from the part files.

## Consequences

- Packages from conventions `0.1.0` and `0.2.0` still verify.
- "Imports cleanly" is tested with a DXF parser only. Opening the files in Fusion, VCarve, Carbide
  Create, or Estlcam is still to be done and recorded.

## Revisit when

A CAM program rejects or repairs a file, or a shop asks for other spacing.
