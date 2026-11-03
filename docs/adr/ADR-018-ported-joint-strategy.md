# ADR-018: Ported joint strategy: butt joints with face-mounted corner braces

- **Status:** Accepted for software; **not reviewed** by the founder or a furniture professional
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §4.5, §4.6, §13.3, §29.5 (conditions 1-6), ADR-014

## Context

§29.5 condition 1 requires an ADR stating what the ported strategy assumes about stock
thickness, fastener engagement, and tooling, what would invalidate it, and what the source left
unresolved. The source is `docs/reference/transformer-desk/` (`build.py` geometry, `BUILD.md`
steps 3-5 and 11).

## Decision

The joint module `joint.butt-corner-brace@0.1.0` (`services/cad-engine/src/fabrication/joints/
butt_corner_brace.py`) implements the source's construction: flat 18 mm nominal panels with no
joinery machined into them, butt-jointed, fastened with face-mounted 1.5 in (38.1 mm) corner
braces and short wood screws, glue as reinforcement, and a supplier-cut 25 × 25 mm solid-wood
cleat carrying the rear ledge.

Brace allocation, from `BUILD.md` step 4-5:

| Joint | Braces | Placement |
| --- | --- | --- |
| Back to floor | 4 | Marked at assembly; the source gives no positions |
| Each side to floor | 2 | Specified: 70 mm from the back and 39 mm from the carcass front (source: "near y=70 and y=590", with the fixed front edges at y=629) |
| Each side to back | 2 | Marked at assembly; the source says "4 to side/back", read as two per side |
| Ledge to each side | 1 | Marked at assembly; the source says "add 2 side braces", read as one per side joining ledge to side |
| Cleat to back | 0 | Glued and screwed; screw size and count not given |
| Ledge to cleat | 0 | Screwed down into the cleat; size and count not given |

Fourteen braces in total. Templates author only this table; the module derives fittings,
hardware lines, and (when there are any) machined operations from it, per condition 4.

Two inferences are recorded rather than hidden: the side-to-floor positions are carried as
offsets from the back and front edges, and the cable-opening centres, given as 412.5 and
1237.5 mm at 1650 mm width, are carried as `width/4` and `3·width/4`. The 60 mm openings move
from hole-saw drilling at assembly into the ledge's machining file; size and position are
unchanged.

## What it assumes

- **Stock thickness:** geometry uses nominal 18 mm until a measurement is recorded on the
  design. The source warns "nominal 3/4 inch is not 18 mm". Every thickness-sensitive dimension
  (back height, inner width, carcass depth, side height, ledge depth) is derived from the
  effective thickness, so a measurement regenerates them.
- **Fastener engagement:** #8 × 1/2 in face screws are the source's "typical" choice, conditional
  on bracket thickness and a scrap test so no point breaks through an 18 mm face. Brace hole
  count, hole size, and thickness are unmeasured, so screw count and length stay unknown.
- **Tooling:** the source needs only a drill: 2-3 mm pilot bits, a screwdriver bit, clamps, and a
  tape depth mark. No router, dado, rabbet, pocket-hole jig, or mortise.
- **Fit:** butt contacts are nominal zero-gap; the ledge sits one running gap (3 mm) above the
  sides. Real fit depends on cut accuracy; the source asks for about ±0.5 mm, which no shop has
  agreed to.

## What the source left unresolved, carried as required unknowns

Measured sheet thickness; the frame's attachment pattern, height range, and permitted desktop
mass; the bracket's hole pattern and screw engagement; structural behaviour. Equipment
envelopes, monitor mass, and VESA engagement belong to the excluded lid and rails (ADR-019),
which leaves monitor support on the static carcass an open item for P0-02.
None of them has a default.

## What would invalidate it

- Fit coupons under P2-01 show braces cannot hold the joints square with the measured stock.
- Review by the founder and an experienced furniture professional rejects face-mounted braces.
- A shop cannot hold the tolerances the butt joints need.
- The kit requirement in §13.3: the module drills at assembly, which a paid kit forbids. The
  check `assembly.no-customer-drilling` fails on every build until the module derives
  factory-installed fittings. That is a design change confined to this module and the manifest.

## Consequences

- The template is `unqualified` with an empty orderable domain, and every artifact says so.
- Swapping the strategy after P0-02 touches the joint module and the template manifest only.
- Nothing physical is committed until the review in §29.5 condition 5 happens; that is a
  recorded blocker.

## Revisit when

P0-02 selects a different construction, P2-01 fit coupons fail, or the review in condition 5
asks for changes.
