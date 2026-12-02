# mycuts contributor guide

Read `SPEC.md`, `docs/adr/`, `docs/implementation-plan.md`, and nearby code before changing behavior. The spec describes a phased plan; implement only the current slice.

Four subsections govern autonomous work and override anything you infer elsewhere: `SPEC.md` §29.1 (what you may do unsupervised, what needs approval, when to stop and record a blocker), §29.2 (the Phase 1 scope freeze), §29.4 (decisions you must not invent) and §29.5 (decisions the founder has made). Keep `docs/implementation-plan.md` current at the end of every slice so an interrupted run resumes from the repository alone.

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
- Use a `justfile` for repeatable commands as tooling is introduced. Keep `just check` fast: formatting, linting, type checks, and small relevant checks; put expensive suites in separate recipes.
- Test in proportion to risk, and treat `SPEC.md` §29.3 as the definition of a verified slice: re-read persisted state and re-open generated artifacts rather than trusting in-memory assertions. Cover changed behavior, meaningful failures, and regressions; skip redundant tests and tests that mirror implementation. Run targeted checks first; broaden only when the change or evidence warrants it. Report what ran and any gaps.
- Keep the README’s setup and verification commands accurate as tooling is added. Document non-obvious decisions and tradeoffs briefly near the code or in a decision record.
- Treat fixtures and concepts as unqualified until physical evidence exists. Keep secrets out of Git; follow the spec’s authorization requirements for external actions.

## Git and changelog hygiene

- Use branch prefixes (`codex/<short-task>`, `claude/<short-task>`, `gemini/<short-task>`, `feature/<short-task>`) as the only place to identify the contributing tool or agent.
- Never add AI or agent attribution to commit authors, committers, `Co-Authored-By:` or `Signed-off-by:` trailers, commit messages, pull requests, changelogs, or project output (no Claude, Codex, Gemini, Antigravity, model credits, generated-by footers, or agent session IDs). Always use the configured repository Git author identity, while preserving required upstream licenses and human contributor credits.
- Make small, coherent Conventional Commits with clear intent. Review the staged diff, run relevant checks and `git diff --cached --check`, and stage only intended files. Never commit secrets, generated clutter, or unrelated work.
- Keep `CHANGELOG.md` current under `Unreleased` for meaningful behavior changes, fixes, and breaking changes. Describe user impact; avoid entries for every internal edit.
- After a confirmed merge, sync the default branch, prune stale remote references, and remove merged task branches locally and remotely. Verify the merge before deletion; preserve unmerged work, active worktrees, and protected branches. Never force-delete to bypass uncertainty or rewrite shared history without authorization.

A developer should be able to find the entry point, follow the data, understand each boundary, and change one capability without untangling the rest.
