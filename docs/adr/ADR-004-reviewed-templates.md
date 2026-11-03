# ADR-004: Reviewed 2.5D templates for managed products

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §3.1, §10.3, §19.1, §19.3

## Context

Universal generated furniture would require arbitrary code execution, an open-ended
qualification problem, and a sandbox appropriate to hostile input. None of that is affordable
or necessary to deliver one desk.

## Decision

Managed products come from a small set of reviewed templates whose Python is trusted code,
pinned by version before it reaches the hosted service. A public pull request does not become
executable in production by being merged.

## Consequences

- Execution risk is bounded by review rather than by sandbox strength.
- The qualification envelope has a finite shape and can actually be tested.
- Community templates can remain exportable and experimental without becoming orderable.
- Accepting third-party executable templates later requires a separate security review and a
  stronger sandbox; ordinary containerization is not sufficient for hostile code.

## Revisit when

There is real demand for contributed executable templates in managed fulfillment, and a
sandbox proportionate to that risk exists.
