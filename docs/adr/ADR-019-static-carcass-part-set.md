# ADR-019: Static carcass part set and the meaning of depth

- **Status:** Accepted. The founder confirmed both decisions on 2026-11-02.
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §4.2, §4.5, §4.6, §4.7, §29.4, §29.5, ADR-014, ADR-018

## Context

§4.6 originally listed the static subset as working floor (1), fixed back (1), fixed sides
(2), fixed ledge (1), load-spreading rails (2), and stud doublers (4), and ADR-014 repeated
that list. Tracing where each part mounts in the source showed that the last two do not
belong to the static carcass:

- The **VESA load-spreading rails** (`RailRear`, `RailFront`) are built into the `Lid` group and
  laid flat against the lid underside (`build.py`; `BUILD.md` step 7). §4.5 excludes the lid.
- Of the four **stud doublers**, two (`UpperPadL/R`) are on the lid, and two (`StudPadL/R`) are
  fixed to the sides only to "reinforce gas-spring bracket zones" (`build.py` comment). §4.5
  excludes the gas springs and strut studs.

Separately, the source's `Depth` (650 mm) did not match the fixed carcass. Its derived
expressions decompose cleanly: back 18 + floor and sides 611 (`Depth - 2*Ply - Gap`) + running
gap 3 + apron 18 (the apron sits at `Depth - Ply`, and `BUILD.md` step 3 puts the fixed front
edges at y = 629 and the apron at y = 632). The 39 mm between `Depth` and the floor is the back,
the gap, and the excluded apron.

## Decision

1. **Part set.** The template generates five definitions (six pieces): back, two sides, floor,
   rear ledge, and the supplier-cut solid-wood ledge cleat that carries the ledge. The rails
   and stud doublers belong to the mechanism variant and are not generated. §4.6 is corrected
   to match; this ADR is the trace behind the correction to ADR-014's list.
2. **Depth.** `depth` is the overall front-to-back footprint of the assembled static carcass,
   measured over the deepest fixed parts: from the back's outer face to the front edges of the
   floor and sides. The floor and side depth is `depth - sheet thickness`. The default is
   629 mm, which keeps the source's 611 mm floor; it is not 650, because 650 included the
   excluded gap and apron. A customer measuring an alcove measures this number (§2.2, §4.2), and
   it stays stable if the apron returns in the mechanism variant.

The ledge keeps its source position, so it still sits 3 mm (the running gap) above the sides,
whose height the source set to clear the excluded lid.

## Consequences

- The generated cut list reproduces the source's list for every part it keeps: back 1650 × 146,
  sides 611 × 125, floor 1614 × 611, ledge 1614 × 112, cleat 1614 × 25 × 25.
- A measured thickness now takes depth from the floor, not from the footprint: at 19 mm the
  floor is 610 mm deep and the overall depth stays as specified.
- The side-to-floor braces keep the source positions at the default: 70 mm from the back and
  39 mm from the carcass front (source y = 590 with the front at 629).
- **The static carcass has no monitor support.** Monitors would go on a clamp-mounted arm, which
  puts a concentrated clamping load on an 18 mm plywood edge. Whether the carcass needs local
  reinforcement at a clamp zone is a load-path question for the furniture professional under
  P0-02. §4.2's monitor-clamp zones and §4.7's accessory interface are where it belongs. No clamp
  zone, reinforcement, or position is defined until then.
- `desk.plywood.fixed.v1@0.1.0` was edited in place, because it had never been released. A local
  project created from the earlier draft refuses to build with `CATALOG_HASH_MISMATCH`, which is
  the protection ADR-020 describes.

## Revisit when

The mechanism variant is designed, or P0-02 settles how a static desk supports monitors.
