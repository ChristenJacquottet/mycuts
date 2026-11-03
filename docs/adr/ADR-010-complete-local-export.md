# ADR-010: Open local export remains complete

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §3.1, §5.6, §20.4, §24.1

## Context

An open repository that becomes useless without a paid account earns neither contributors nor
trust, and it removes the only honest reason for a maker to adopt the tools.

## Decision

The local core configures, builds, checks, and exports a complete manufacturing package with no
account, model key, or hosted service. Hosted features add accounts, collaboration, partner
coordination, and commerce, never the ability to produce usable files.

## Consequences

- The local path has to stay genuinely tested, not merely present.
- A permissive license lets others host the software; the business competes on fulfillment,
  support, and distribution rather than on withheld capability.
- Local and hosted adapters share contract tests so the local path cannot silently rot.
- Demo implementations that bypass the compiler are forbidden, because they would make the open
  path a facade.

## Revisit when

Never, while the project is presented as open source.
