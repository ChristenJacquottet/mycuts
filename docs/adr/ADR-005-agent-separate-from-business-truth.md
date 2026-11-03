# ADR-005: Agent orchestration separate from business truth

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §3.1, §6.3, §16, §14.4, source [S01]

## Context

The conversational harness, Pi Durable per ADR-013, is an experimental dependency with its own
storage and recovery model. Designs, releases, and orders must survive its outage, its upgrade,
and its replacement.

## Decision

The agent runtime holds transcript and orchestration state only. Designs, revisions, builds,
releases, quotes, and orders live in the domain store. The agent calls authenticated domain
APIs and never holds broad database credentials.

## Consequences

- An order can be inspected and fulfilled while the agent service is down.
- Direct editing remains a complete path, which is also what SPEC.md §5.5 and §22.4 require.
- The agent cannot shortcut a gate: a model saying "approved" is not an approval record.
- A bridge between harness events and the chat UI must be written and maintained deliberately,
  including reconnect, replay, and cancellation.

## Revisit when

The harness offers durable guarantees strong enough to own commercial state, which would still
be a commercial decision rather than a technical one.
