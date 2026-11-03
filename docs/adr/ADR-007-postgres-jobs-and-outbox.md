# ADR-007: Postgres-backed jobs and outbox

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §6.4, §11.3, §17.4, source [S10]

## Context

CAD builds are long enough to need asynchronous jobs, and external actions such as sending an
RFQ must not be lost or duplicated. A dedicated queue or event bus is additional infrastructure
for a team of one.

## Decision

Use a Postgres-backed queue and a transactional outbox in the same database as the domain
records. Persist the intended external action and its domain transition atomically; a dispatcher
sends it and records the provider reference.

## Consequences

- One durable store to operate, back up, and restore.
- A domain transition and its external effect cannot diverge from each other.
- Queue throughput is bounded by the database, which is acceptable at pilot volume.
- Delivery is still at-least-once: leases expire, workers crash after uploading, and providers
  time out after possibly succeeding. Idempotency, attempt tokens, and an `outcome_unknown`
  state are required regardless of the queue's visibility guarantees.

## Revisit when

Queue age under normal load stops responding to added consumers, or the database becomes the
measured bottleneck.
