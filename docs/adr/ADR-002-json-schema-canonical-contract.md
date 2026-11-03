# ADR-002: JSON Schema as the canonical interchange contract

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §7, §9, §22.1

## Context

TypeScript owns domain commands and Python owns CAD compilation. Each language will otherwise
develop its own understanding of units, required fields, and allowed values, and the
disagreement surfaces as a wrong part rather than a type error.

## Decision

JSON Schema in `packages/design-schema/schemas` is canonical. TypeScript and Python bindings
derive from it, and both languages validate the identical accepted and rejected fixtures in CI.

## Consequences

- A contract change is reviewable as a diff in one place.
- Cross-language agreement is testable rather than assumed.
- Binding generation is an extra build step, and generated output must be checked for drift.
- Per SPEC.md §29.4, whether bindings are generated or hand-authored is an implementation
  choice, as long as the shared-fixture test holds.

## Revisit when

Schema churn makes the drift check more expensive than the disagreements it prevents, or a
richer contract format is needed for geometry semantics that JSON Schema cannot express.
