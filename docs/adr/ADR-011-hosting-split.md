# ADR-011: Dedicated Node and Python hosting plus a separate agent runtime

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §20.1, §20.7, sources [S01], [S09]

## Context

Three workloads have different shapes: a Node web app and domain API, heavyweight Python CAD
that cannot run in an edge runtime, and durable conversational sessions.

## Decision

Run the web and domain API as a Node container behind a TLS reverse proxy on venture-owned
infrastructure, run the CAD supervisor and its isolated jobs as a resource-limited worker, and
run agent sessions on a separate durable runtime. Keep queue, storage, and agent access behind
narrow adapters so any one can be replaced.

## Consequences

- Each workload runs where it fits, and the CAD sandbox has no database, agent, supplier, or
  payment access.
- Three control planes, each with its own credentials, deployment path, and failure modes, is a
  real operational cost for a small team. The agent runtime was examined and kept; ADR-013
  records that decision and the mitigations that make it survivable.
- Portability is preserved: a managed Node host or container platform can replace either half
  without touching the domain API or compiler.

## Revisit when

Measured cost, reliability, or operational load justifies consolidation, or the agent runtime
proves unable to meet the recovery requirements in ADR-013.
