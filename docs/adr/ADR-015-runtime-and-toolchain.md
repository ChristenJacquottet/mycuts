# ADR-015: Runtime versions and toolchain

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §7, §7.1, §29.4 (Node and Python runtime versions)

## Context

§29.4 leaves the Node and Python versions to the implementation agent, provided they are
currently supported, pinned, and recorded. The CAD stack constrains Python more than anything
else: build123d and its OCCT bindings ship wheels for a narrower range than CPython itself.

## Decision

- **Node.js 24 LTS**, pinned to 24.22.2 in `.node-version`, with `engines` allowing `>=24.11 <25`.
  TypeScript runs directly through Node's built-in type stripping, so there is no build step:
  `node apps/cli/src/main.ts` runs the source. The code is limited to erasable syntax
  (`erasableSyntaxOnly`), and `tsc --noEmit` (TypeScript 7.0.2) is the type check.
- **pnpm 10.33.1** (`packageManager`), with exact versions in every `package.json` and
  `pnpm-lock.yaml` committed.
- **Python 3.12** (3.12.7 tested), `requires-python >=3.12,<3.13`, managed by uv with `uv.lock`
  committed. §7 names 3.12 as the initial compatibility candidate.
- **CAD stack**: build123d 0.13.0 on cadquery-ocp-novtk 8.0.1.1.0 (OCCT bindings without VTK),
  ezdxf 1.4.5, trimesh 5.2.0, jsonschema 4.26.0.
- **Quality tools**: Biome 2.6.4 (format and lint for TypeScript and JSON), Vitest 5.1.0, ruff
  0.17.3, mypy 2.4.1, pytest 9.0.2.

## Consequences

- No transpile step means no `dist/` drift and stack traces that point at source lines.
- Type stripping forbids enums, namespaces, and parameter properties; the code uses unions and
  plain classes instead.
- Packages resolve each other through pnpm workspace links to `src/*.ts`. That works because
  Node refuses to strip types only under `node_modules` real paths, and workspace links resolve
  to the packages' real paths.
- The installation matrix tested is one machine: macOS arm64. Linux and Windows are untested,
  and no container image exists yet, so `imageDigest` in provenance is null.

## Revisit when

Node 24 leaves maintenance, build123d publishes wheels that require a newer Python, or a
supported platform fails the local workflow.
