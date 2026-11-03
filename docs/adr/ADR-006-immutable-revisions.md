# ADR-006: Immutable revisions, artifacts, and releases

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §9.1, §9.5, §9.6, §13.6, §14

## Context

A customer approves a specific thing. A shop cuts a specific thing. A replacement part must
match what was shipped years later. Mutable records make all three unanswerable.

## Decision

Design revisions, build artifacts, and manufacturing releases are immutable once written. Edits
create new revisions with a parent link. Commands carry an expected revision and conflict rather
than overwrite. A release may be withdrawn from new orders but is never rewritten.

## Consequences

- Replacement parts and repairs are reproducible from the original release and its pinned
  compiler image.
- Approval can be bound to a release ID and artifact manifest hash, per SPEC.md §14.4.
- Storage grows with every build, so retention and garbage collection of uncommitted attempts
  must be designed rather than assumed.
- An ordered design cannot be edited in place; exploring an upgrade means branching.

## Revisit when

Never, for ordered work. Retention of draft revisions may be revisited on measured storage cost.
