# ADR-013: Pi Durable is the conversational harness

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §7, §16.3, §16.4, §26.5, §29.5, source [S01]

## Context

The hosted MVP needs a conversational interface over the same domain commands the UI uses. The
candidate harness, Pi Durable on Cloudflare Agents, is documented by its vendor as
experimental, and it brings a second cloud runtime, Durable Object session storage, a custom
transport bridge to assistant-ui, and session credential signing onto the Phase 3 path.

The alternative considered was shipping the hosted MVP with direct controls only and adding
conversation later. The acceptance criteria in SPEC.md §22.4 are satisfiable without an agent,
so deferring was technically available.

## Decision

Build on Pi Durable, in Phase 3, as the founder decided on 2026-11-02 and recorded in SPEC.md
§29.5. The conversational workflow is treated as a first-class part of the product rather than
an addition after launch.

## Consequences

- The product's conversational positioning is real from the first hosted release.
- Cloudflare becomes a third control plane alongside the application host and the data platform,
  with its own credentials, deployment path, and failure modes to operate.
- An experimental upstream can change its lifecycle, storage, or streaming behavior between
  releases. Four mitigations are therefore binding, not optional:
  1. The integration stays behind the adapter boundary in §16.3; harness types do not reach
     domain commands and the domain layer does not import the agent runtime.
  2. Direct editing, exports, and order views keep working with the agent unavailable, per §5.5
     and §22.4.
  3. The agent holds transcript and orchestration state only, per ADR-005.
  4. The harness version is pinned, and upgrades pass the reconnect, replay, and
     duplicate-action tests from P0-04 before they ship.
- Session storage migrations need their own compatibility tests and recovery plan, per §21.3.
  Rolling back application code does not undo an incompatible change to persisted session state.
- P0-04 should run early. Its purpose is to learn whether reconnect and replay behave, while
  the cost of knowing is still low.

## Revisit when

The harness's lifecycle or storage behavior breaks recovery in a way the adapter cannot absorb,
or operating a third runtime costs more than the conversational interface returns.
