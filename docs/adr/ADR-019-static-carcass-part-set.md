# ADR-019: Static carcass part set: rails and stud doublers not generated

- **Status:** Accepted as an interim decision; **needs founder confirmation**
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §4.5, §4.6, §29.4, ADR-014

## Context

§4.6 lists the static subset as working floor (1), fixed back (1), fixed sides (2), fixed ledge
(1), load-spreading rails (2), and stud doublers (4). In the source, those last two do not
belong to the static carcass:

- The **VESA load-spreading rails** (`RailRear`, `RailFront`) are built into the `Lid` group and
  laid flat against the lid underside (`build.py`; `BUILD.md` step 7). §4.5 excludes the lid.
- Of the four **stud doublers**, two (`UpperPadL/R`) are on the lid, and two (`StudPadL/R`) are
  fixed to the sides only to "reinforce gas-spring bracket zones" (`build.py` comment). §4.5
  excludes the gas springs and strut studs.

Generating them would mean inventing a host for the rails and a purpose for the doublers. §29.4
and §29.1 forbid inventing what the source does not say, and quietly dropping them would narrow
the work package without saying so.

## Decision

The template generates the five part definitions (six instances) that have a host and a
function in the static carcass: back, two sides, floor, rear ledge, and the solid-wood ledge
cleat that carries the ledge. The rails and stud doublers are not generated. The template
manifest's `knownLimitations` and this ADR say so, and the implementation plan carries it as an
open question for the founder.

Two further source conventions are ported unchanged and flagged for the same review:

- `depth` keeps the source's meaning, so the floor and sides stop one sheet thickness plus the
  running gap short of it, where the excluded apron stood. At 650 mm the carcass is 629 mm deep.
- The sides keep their source height (`Well + Ply - Gap`), which stopped them 3 mm below the
  excluded lid; the ledge therefore sits 3 mm above the sides.

## Consequences

- The generated cut list reproduces the source's nine-part list for every part it keeps:
  back 1650 × 146, sides 611 × 125, floor 1614 × 611, ledge 1614 × 112, cleat 1614 × 25 × 25.
- Adding the rails needs a decision about where monitors mount on a static desk; adding the
  doublers needs a fixing they reinforce. Either is a template change plus a version increment.

## Revisit when

The founder says where the rails should mount on the static carcass, or confirms they belong
only to the mechanism variant; or says whether `depth` should mean the carcass depth once the
apron is gone.
