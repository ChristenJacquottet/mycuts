# Contributing to mycuts

Thank you for contributing to **mycuts**.

## Architecture at a glance

- **TypeScript (`packages/`, `apps/`)** owns domain commands, catalog loading, canonical JSON Schema contracts, local project persistence, CLI, and the stdio MCP server.
- **Python (`services/cad-engine/`)** owns parametric CAD resolution, `build123d` / OpenCascade B-rep geometry, DXF/STEP/GLB/SVG export, sheet nesting estimates, and independent round-trip verification.
- **The landing page (`apps/landing`)** is a static React page. It previews a kit and never generates fabrication files (ADR-024).
- **Canonical schemas (`packages/design-schema/schemas/`)** define the shared contract between TypeScript and Python.

Read [AGENTS.md](AGENTS.md), [SPEC.md](SPEC.md), and [docs/adr/README.md](docs/adr/README.md) before making architectural changes.

## Local setup

Install [Node.js](https://nodejs.org) (see `.node-version`), [pnpm 10](https://pnpm.io), [uv](https://docs.astral.sh/uv/), and [just](https://just.systems), then run:

```bash
just setup
```

## Verification before opening a pull request

Run the fast check suite during development:

```bash
just check
```

Run the full geometry, CLI, and MCP end-to-end suite before submitting:

```bash
just test
just build-reference
just verify-artifacts
```

If you modify any file in `packages/design-schema/schemas/`, regenerate TypeScript types with `just generate` and verify both TypeScript and Python contract suites pass.

## Adding or modifying templates

1. Every template lives under `packages/catalog/templates/<template-id>/<semver>/` with a validated `manifest.json` and accepted/rejected design-spec fixtures.
2. Keep physical honesty intact (ADR-012): software checks verify geometry, dimensions, overlaps, DXF/STEP/GLB round-trips, and tables, never physical load certification. Never mark an untested template as `qualified` or `orderable: true`.
3. Every new CNC joinery operation must emit real 3D B-rep geometry, real layered DXF geometry (ADR-016), and independent round-trip verification.
4. Keep `CHANGELOG.md` updated under `[Unreleased]` for user-visible changes, and use concise Conventional Commits.

## Licensing

- Software code contributions are licensed under **Apache-2.0** ([LICENSE](LICENSE)).
- Parametric CAD templates and drawing assets are licensed under **CERN-OHL-P-2.0** ([NOTICE](NOTICE)).
