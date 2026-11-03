# Implementation plan

The persistent record of implementation work, per `SPEC.md` §29.1. An interrupted run must be
resumable from this file and the repository alone, by an agent with no memory of earlier work.

Update it at the end of every slice, before starting the next one.

## Current phase

Phase 0 and Phase 1, per `SPEC.md` §26.2 and §26.3. Scope is frozen by §29.2.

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
| Reference template identity and joint system undecided | P1-04 to P1-08 | A founder decision recorded in `SPEC.md` §29.5 | 2026-11-02 |
| Measured stock thickness and material properties unknown | Thickness-sensitive fits, qualification envelope | Physical measurement of actual stock | 2026-11-02 |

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
