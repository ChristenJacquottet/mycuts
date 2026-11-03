# ADR-001: One shared domain engine across UI, MCP, and CLI

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §6.1, §8.2, §15

## Context

The same design work reaches the system through a web workspace, a conversational agent, a
CLI, an MCP server, and an SDK. If each interface implements its own validation and edit
semantics, they drift, and the drift shows up as a part that differs between the preview a
customer approved and the file a shop cuts.

## Decision

All interfaces call the same versioned domain commands in `packages/domain`. Route handlers,
MCP tool handlers, and CLI commands adapt input and transport only. They contain no validation,
revision, or authorization logic of their own.

## Consequences

- A behavior change is made once and every interface inherits it.
- Interface packages stay thin and are cheap to add or replace.
- The domain layer must express everything an interface needs, including progress and partial
  failure, rather than letting a UI improvise.
- Local and hosted modes differ only by which ports are bound, which is what makes the offline
  core in ADR-010 possible.

## Revisit when

An interface needs behavior the domain layer genuinely cannot express without becoming a union
of unrelated concerns.
