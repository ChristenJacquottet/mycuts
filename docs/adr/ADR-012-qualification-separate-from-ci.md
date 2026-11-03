# ADR-012: Qualification evidence is separate from CI

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §12, §21.2, §22.2, §30.1

## Context

Software checks confirm that geometry is valid, operations are reachable, and quantities
reconcile. They say nothing about whether a desk holds a load, survives assembly by a stranger,
or fits stock whose real thickness varies.

## Decision

Physical qualification is a separate gate attached to an exact template, catalog, and compiler
version. Passing CI never changes a template's qualification status, and a green check never
appears as evidence of structural safety.

## Consequences

- Check results carry distinct statuses, including `unknown` and `review_required`, and are not
  flattened into one badge.
- A required unknown blocks the applicable order gate rather than defaulting to a guess.
- A software release does not qualify a new physical configuration, and a failed physical test
  produces a tracked product issue that affects order eligibility.
- The repository must never present a dimension or a load figure as safe because it appears in
  a fixture.

## Revisit when

Never. The boundary is the point.
