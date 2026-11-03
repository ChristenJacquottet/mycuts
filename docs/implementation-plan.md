# Implementation plan

The persistent record of implementation work, per `SPEC.md` §29.1. An interrupted run must be
resumable from this file and the repository alone, by an agent with no memory of earlier work.

Update it at the end of every slice, before starting the next one.

## Current phase

Phase 0 and Phase 1, per `SPEC.md` §26.2 and §26.3. Scope is frozen by §29.2, and the run ends
at the Phase 1 gate per §29.1.

## Next step

Nothing started. The first slice is P1-01, subject to the blockers below.

## Completed slices

| Slice | What works | How it was verified | What was not verified |
| --- | --- | --- | --- |
| — | — | — | — |

A slice is listed here only when it satisfies all six conditions in `SPEC.md` §29.3. Record the
verification that was actually run, not the one that was intended.

## Blockers

| Blocker | Blocks | What would resolve it | Raised |
| --- | --- | --- | --- |
| Measured stock thickness and material properties unknown | Thickness-sensitive fits, qualification envelope | Physical measurement of actual stock | 2026-11-02 |
| No founder or professional review of the ported joint | P2-01 and everything physical | Review of the joint ADR, per condition 5 in `SPEC.md` §29.5 | 2026-11-02 |
| Hinge capacity, gas spring force curve, lock-open hardware unresolved | The mechanism variant only | Hardware selection and review; out of scope for the first template per ADR-014 | 2026-11-02 |
| Cloudflare account and model credential unavailable | The non-local part of P0-04 | Founder provisions them when Phase 3 begins | 2026-11-02 |

The joint strategy is not a blocker: it is ported from the founder's existing design per ADR-014,
under the six conditions in `SPEC.md` §29.5. The review in condition 5 is the blocker, and it
bites at P2-01, not before.

## Reference inputs

The reference geometry lives outside this repository, in the founder's `transformer-desk-windows`
FreeCAD project: a parametric model, a store cut list of nine unique parts across two sheets, a
costed bill of materials, TechDraw sheets, and a geometry verification record. `SPEC.md` §4.5 and
§4.6 record what carries into the template and what does not. Treat its unresolved items as
required unknowns, per condition 6.

## Assumptions in force

Routine, reversible choices live in the code. Consequential ones get an ADR and a row here.

| Assumption | Where it is isolated | Replaced by |
| --- | --- | --- |
| — | — | — |

## Status honesty

Every claim in this file is one of:

- **Working**: implemented and verified per §29.3.
- **Test substitute**: a fake, fixture, or stub standing in for a real dependency.
- **Unverified assumption**: believed but not demonstrated.

Label which one applies. Never describe a test substitute as working software, and never infer
physical qualification from a software check.
