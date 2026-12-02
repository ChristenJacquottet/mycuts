# ADR-017: Schema binding strategy

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §7, §9, §29.4 (schema binding strategy), ADR-002

## Context

§29.4 lets the implementation choose generated or hand-authored bindings, provided TypeScript
and Python accept and reject the identical fixtures. Two different things are called "binding":
the runtime check that decides whether a document is valid, and the static types a developer
codes against.

## Decision

- **Runtime validation comes straight from the canonical schemas in both languages.** TypeScript
  uses Ajv 8 (draft 2020-12, strict mode) and Python uses `jsonschema` with a `referencing`
  registry, both loading `packages/design-schema/schemas/*.schema.json`. Neither language has a
  second copy of any rule.
- **TypeScript types are generated** by `json-schema-to-typescript` into
  `packages/design-schema/generated/typescript`, committed, and checked for drift in
  `just check`.
- **Python generates no types.** The compiler works with validated dictionaries and small
  dataclasses of its own; the request is validated on entry and every document it emits is
  validated before it is written.
- Cross-language agreement is a test, not an assumption: both suites run every file in
  `fixtures/accepted` and `fixtures/rejected`, and both reproduce the canonical serialization
  vectors in `fixtures/canonical` byte for byte (ADR-020).
- Schemas use permanent `$id`s under `https://christenjacquottet.github.io/mycuts/schemas/`
  (upgraded from the initial `.invalid` placeholder). Runtime validation still resolves schemas
  locally from disk/bundled package resources with zero network fetches.

## Consequences

- A contract change is one schema diff plus a regenerate.
- Template parameters are validated twice: generically by `design-spec` and specifically by the
  template manifest's embedded `parameterSchema`, in both languages.
- Generated TypeScript types repeat shared definitions per file; only each schema's root type is
  exported from the index.

## Revisit when

Python code starts depending on document shapes deeply enough that untyped dictionaries hide
mistakes, at which point generated dataclasses or pydantic models become worth their weight.
