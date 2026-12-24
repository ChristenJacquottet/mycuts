# P0-03: shop review request

- **Work package:** P0-03 (`SPEC.md` §29.6). Acceptance evidence: a representative panel file
  reviewed by a shop.
- **Also closes:** the fabricator criterion of the Phase 1 gate (§26.3) and several `unknown`
  checks the package carries.
- **Status:** prepared, not sent. Contacting a shop needs the founder's explicit authorization
  per §29.1. Nothing in this document authorizes it.

Produce the package with `just shop-bundle`. It writes `out/shop-review/` containing the
31-file manufacturing package and this brief.

---

## For the shop

### What we are asking

Please tell us whether you could machine the attached parts, and what you would need changed.

We are **not** asking for a quote, and this is **not** an order. We are at the stage of finding
out whether our files are usable before we design anything further around them. A short answer
to the questions below is more useful to us than a formal document.

If the answer is "we would not take this job," that is a useful answer and we would still like
to know which part of it is the problem.

### What the design is

A fixed plywood desk carcass: four unique part definitions in 18 mm sheet (five plywood pieces:
back, floor, rear ledge, and two identical sides) plus one solid-wood cleat (five part
definitions, six pieces in total). No moving parts, no mechanism. It is derived from a working
design that has been modelled and geometry-checked, but it has **not** been built, load-tested,
or reviewed by an engineer, and we are not representing it as a finished product. Nothing here is
being offered for sale.

### What is in the package

| Path | What it is |
| --- | --- |
| `README.md` | Units, conventions, and every open item, stated plainly |
| `parts/*.dxf` | Production geometry for the four unique 18 mm sheet parts, finished size |
| `parts/*.step` | Exact solids for all five part definitions (the four sheet parts plus `ledge-cleat.step`) |
| `sheets/sheet-1.dxf`, `drawings/*.svg` | A suggested sheet layout and a drawing of each part. For information only |
| `bom.csv`, `hardware.csv` | Parts with quantities (five plywood pieces plus one cleat) and dimensions; hardware with counts |
| `design-spec.json`, `resolved-design.json` | The input specification and the authoritative resolved parts and operations (face, depth, diameter, through or blind) |
| `checks.json` | What we checked, what we could not, and what is unresolved |
| `assembly/assembly-plan.json` | Assembly order and which hardware goes where |
| `manifest.json`, `provenance.json` | Hashes of the 30 package artifacts (31 files including `manifest.json`) and the exact versions that produced them |
| `preview/assembly.glb` | A 3D preview. **Not** a manufacturing file |

Deliberately absent, and listed as such in the package: dimensioned shop drawings, a rendered
assembly guide, a packing plan, and labels. We did not want to send you a drawing set we have
not yet earned the right to call correct.

### Conventions we need you to accept or correct

These are ours, chosen from what the file format can actually carry. We would rather adopt your
conventions than have you work around ours.

- **Millimetres.** DXF sets `$INSUNITS = 4`; STEP declares millimetres.
- **One DXF per unique sheet part** (four DXF files; `bom.csv` gives quantities, and the
  solid-wood cleat has STEP only), drawn as seen from face A, at **finished size**.
- **No cutter compensation is applied.** We expect you to apply tool compensation, so it is
  never applied twice. Please confirm this is the right way round for you.
- **Layers carry the operation:** `CUT-PROFILE-OUTSIDE` for the outline, `DRILL-THROUGH-D<d>`
  for through holes, and `DRILL-BLIND-D<d>-Z<depth>-FACE-<A|B>` for blind holes.
- **`resolved-design.json` is authoritative**, not the layer name. A DXF layer cannot carry
  depth, face, or through-versus-blind, so the layer name is a readable mirror of the operation
  list, never the only source of it.
- **Outlines are closed, and arcs stay arcs.** Every contour is one closed `LWPOLYLINE` whose
  arcs are bulges, and drilled holes are `CIRCLE`. Nothing is broken into short segments.
- **You own nesting, CAM, workholding, and toolpath strategy.** The sheet file is a
  suggestion you can ignore, and we send no machine code.

Note that this particular package only exercises rectangular outlines and two 60 mm through holes
in the rear ledge. The blind-hole layer form above is specified but unused here, and pockets and
corner relief are not defined at all yet. Questions 9 and 10 matter more than the rest for that
reason.

### Questions

**Material and machine**

1. What is your usable cutting area, and what sheet sizes do you stock or accept?
2. For sanded plywood around 18 mm: what do you actually stock, and what thickness does it
   measure? We have designed to a nominal 18 mm and know that is not the real number.
3. Do you handle grain direction as a constraint if we specify it per part?

**Files**

4. Which formats do you want: DXF, STEP, DWG, something else? Per part, or one file?
5. Does our layer convention work for you, or do you have one we should emit instead?
6. Do you want finished-size geometry with you applying compensation, or pre-compensated
   geometry?
7. Is anything in the attached files unreadable, ambiguous, or wrong?

**Features and tolerances**

8. What is your minimum internal corner radius, and what cutter diameter would you use here?
9. Can you machine blind depths, and from both faces? How would you want them specified?
10. Do you cut pockets and corner relief? What convention do you use for each?
11. What is your minimum acceptable distance from a hole to a part edge? Our smallest web is
    **10 mm** and we do not know whether that is comfortable for you.
12. What dimensional tolerance do you commit to on mating dimensions? The source design asks
    for about ±0.5 mm. We would like to know whether that is realistic or optimistic.
13. What is the narrowest strip you will cut? One part is 611 × 125 mm and another is
    1614 × 112 mm.

**Scope beyond cutting**

14. Do you sand, edge-treat, or finish? To what standard?
15. Would you install hardware, label parts, and pack a kit, or is that ours to arrange?
16. Can you supply or cut the solid-wood cleat (25 × 25 × 1614 mm), or does that come from
    elsewhere?

**Working together**

17. Typical lead time, minimum order, and how you prefer to receive files and questions.
18. Delivery or pickup, and whether you palletise or crate.

### What we already know is unresolved on our side

We are not asking you to solve these; we list them so nothing here looks more settled than it
is. The package states each one as a failing or unresolved check.

- Stock thickness is nominal, not measured. Geometry changes when we measure it.
- The corner brace, its hole pattern, and screw lengths are unselected.
- The frame the carcass mounts to is unselected, so its attachment pattern is unknown.
- The current assembly sequence expects drilling at assembly. For a kit that has to become
  factory-installed fittings, which is a design change we have not made yet.
- There is no structural review, load test, or stability assessment. Our checks are geometry
  only and are explicitly not a structural certification.

---

## For us, afterwards

Record the answers as a shop capability profile under §10.4, not as prose in a thread. The
question groups above map onto its fields on purpose: questions 1–3 to materials and usable
area, 4–7 to accepted formats and submission requirements, 8–13 to tooling, feature, and
tolerance commitments, 14–16 to finishing, hardware, and packing scope, 17–18 to capacity and
delivery.

Then:

- Any convention the shop rejects or amends is an ADR-016 revision and a version increment of
  `mycuts.dxf-operations`, not a quiet edit.
- A minimum hole-to-edge distance tighter than our 10 mm web turns the
  `machining.hole-edge-distance` check from `review_required` into a real bound.
- An agreed tolerance replaces the `machining.tolerances` unknown with a number and the name of
  whoever agreed it.
- Record what they say about measured stock thickness, but treat it as a lead for P2-01, not as
  a measurement. §29.5 condition 6 keeps it a required unknown until stock is in hand.
- Capability matching stays `requires_review` until the profile is complete. Per §10.5, an
  unknown never passes as compatible, and none of this is the shop accepting the job.
