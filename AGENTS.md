# mycuts contributor guide

Read `SPEC.md`, relevant decision records, and nearby code before changing behavior. The spec describes a phased plan; implement only the current slice.

## Philosophy

Follow [Pi’s philosophy](https://github.com/earendil-works/pi/tree/main/packages/coding-agent#philosophy): keep the core small and compose focused capabilities through explicit extension points. Apply that principle to the whole product.

- Prefer straightforward functions and explicit data flow. Choose the simplest design that meets the requirement and is easy to change.
- Give each module one clear responsibility. Compose small parts; avoid large controllers, deep inheritance, and hidden global state.
- Extract abstractions around a real domain concept, repeated behavior, or an external boundary. Every layer should make the code easier to understand; avoid speculative frameworks and one-line forwarding chains.
- Add dependencies only when they remove meaningful complexity. Use existing project conventions before introducing new patterns.

## Organization and boundaries

- Follow `SPEC.md` §8 as capabilities arrive; create directories and packages when they contain working code.
- Group code by capability. Keep implementation details private, expose a small public interface, and avoid circular dependencies.
- Use descriptive domain names. Keep related code, tests, and fixtures easy to find; avoid catch-all `utils`, `helpers`, and `services` modules.
- Keep domain rules independent of UI, agent runtimes, databases, and providers. Use narrow adapters at those boundaries; UI, CLI, MCP, and API handlers call the same domain commands.
- TypeScript owns domain commands; Python owns CAD compilation. Shared schemas define their contract. Pi coordinates work; persisted domain records own product state.
- Keep business logic deterministic where practical. Validate external inputs, make side effects explicit, and return actionable errors.

## Working standard

- Deliver one small, complete vertical slice at a time. Preserve existing work and keep unrelated changes separate.
- Test observable behavior, important boundaries, and failure cases. Verify the real flow and run available relevant checks; report any gaps honestly.
- Keep the README’s setup and verification commands accurate as tooling is added. Document non-obvious decisions and tradeoffs briefly near the code or in a decision record.
- Treat fixtures and concepts as unqualified until physical evidence exists. Keep secrets out of Git; follow the spec’s authorization requirements for external actions.

A developer should be able to find the entry point, follow the data, understand each boundary, and change one capability without untangling the rest.
