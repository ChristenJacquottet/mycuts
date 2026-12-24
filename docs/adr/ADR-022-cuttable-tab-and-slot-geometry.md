# ADR-022: Bit reach, joint clearance, and grain for tab-and-slot parts

- **Status:** Accepted for software; every number below awaits a cut coupon and the joint review in SPEC §29.5
- **Date:** 2026-12-24
- **Relates to:** SPEC.md §12.1, §13.3, §29.5; ADR-012, ADR-021

## Context

Two independent audits of `riser.monitor.v1@0.1.0` found geometry that looked right on screen and
could not be cut, or would be weak:

- A 12.7 mm bit was accepted while the legs kept a fixed 5 mm inside corner. A round bit cannot
  cut an inside corner tighter than its own radius, so it would have cut 1.35 mm into the leg.
- Corner reliefs were exactly the bit's diameter. Some CAM programs skip a zero-length arc.
- Slots were 0.2 mm wider per side, 0.4 mm in total, while the text promised a mallet fit.
- Legs and divider had their grain running horizontally, across the tenons that carry the deck.

## Decision

- **Reach.** The template sizes every relief and inside corner from the bit: diameter plus 0.3 mm.
  A bit too large for the slots is rejected with the largest one that works. Independently, the
  compiler rolls the bit along every contour of every part (`geometry/contours.py`) and refuses to
  build when it would cut into the part anywhere (`machining.cutter-reach`).
- **Clearance.** `jointClearance` stays per side. The default is 0.1 mm (0.2 mm in total), the
  limit 0.3 mm. Total clearance up to 0.1 mm is called a press fit, up to 0.25 mm a snug glue fit,
  and anything above that loose. Every joint record states the number and the name.
- **Glue.** Furniture joints call for glue. Nothing shows they hold without it.
- **Coupon.** The coupon now tries 0, 0.05, 0.1, and 0.2 mm per side, plus the design's own value.
  Its wide end marks the tightest slot.
- **Grain.** Legs and divider run vertically. The divider also has one tenon into the back rail,
  which is therefore cross-grain; `fit.tenon-grain` says so instead of hiding it.
- **Stock.** A measured thickness more than 1.5 mm from the material's nominal is rejected.
- **Versions.** Riser and joint module move to `0.2.0`, plywood to `0.2.0` for its added
  `profile-inside` operation. Riser `0.1.0` was never published, so it is replaced, not kept.

## Assumptions and what would invalidate them

These are software starting points, not test results:

| Value | Would change if |
| --- | --- |
| 0.1 mm per side | The coupon shows another slot fits best on real plywood |
| 0.3 mm relief oversize | CAM still skips the arc, or the relief shows as a gap |
| 0.5 mm minimum flat at a slot end | Tenons do not register, or CAM reports slivers |
| Fit names at 0.1 and 0.25 mm total | The coupon feels different from its name |
| 1.5 mm thickness window | A supplier's nominal 18 mm sheet measures outside 16.5–19.5 mm |

The bit's cutting length is unknown to the software, so `machining.cutter-cutting-length` always
asks for it.

## Consequences

- An uncuttable corner can no longer reach a DXF, whatever a future template author writes.
- Projects pinned to riser `0.1.0` must be created again.
- The SPEC §29.5 gate is unchanged: no coupon is cut and no stock bought until the founder and an
  experienced furniture professional have reviewed this record and ADR-021.

## Revisit when

The first coupon is cut. Record stock thickness, bit diameter, and which slot fitted.
