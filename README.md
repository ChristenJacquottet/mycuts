# mycuts

Configurable desk kits, from design intent to manufacturable parts.

mycuts turns a small set of explicit parameters into a manufacturing package: per-part STEP and
DXF files, a preview model, a bill of materials, hardware quantities, an assembly plan, and a
check report, all tied to an immutable design revision. Everything runs locally, with no account
or API key.

> **Status: development software, unqualified designs.** The one template,
> `desk.plywood.fixed.v1`, is ported from the founder's own desk and has never been built, tested,
> or reviewed by a furniture professional. Nothing it produces is orderable, and its checks are
> not structural certification. See [SPEC.md](SPEC.md) §12 and
> [docs/implementation-plan.md](docs/implementation-plan.md) for what is and is not verified.

## Setup

Tested locally on Windows 11 x64 (PowerShell) and historically on macOS (Apple silicon);
GitHub Actions CI defines a 3-OS matrix (`ubuntu-latest`, `macos-14`, `windows-latest`). You need [Node.js 24](https://nodejs.org) (`>=24.11 <25`; `.node-version` pins
`24.22.2`), [pnpm 10](https://pnpm.io) (`packageManager` pins `10.33.1`),
[uv](https://docs.astral.sh/uv/), and [just](https://just.systems). uv fetches Python 3.12 if you
do not have it.

```bash
just setup
```

That installs the pinned JavaScript dependencies and the CAD engine's Python environment
(build123d on OpenCascade) from the lockfiles. On Windows, `just` runs recipes in
`powershell.exe` and the CAD runner uses `services/cad-engine/.venv/Scripts/python.exe`
automatically (set `MYCUTS_PYTHON` to override the interpreter on any platform); `.gitattributes`
keeps repository text checkouts on LF even when `core.autocrlf=true`. In Windows PowerShell 5.1,
progress lines written to stderr (such as `Building...` or `just` echoing recipes) may render in
red even when exit status is `0`; judge commands by `$LASTEXITCODE`.

## Quickstart

Run from the repository root (paths are relative to the current working directory; `out/` is
gitignored, or pass any directory outside the repository):

```bash
node apps/cli/src/main.ts init out/my-desk --template desk.plywood.fixed.v1
```

```bash
node apps/cli/src/main.ts configure out/my-desk --width-mm 1500 --cable-openings none
```

```bash
node apps/cli/src/main.ts build out/my-desk
```

```bash
node apps/cli/src/main.ts inspect out/my-desk
```

```bash
node apps/cli/src/main.ts export out/my-desk --output out/my-desk-package
```

```bash
node apps/cli/src/main.ts verify out/my-desk-package
```

`pnpm cli <command>` is the same CLI. Run it with no arguments for every command and option;
add `--json` for machine-readable output. The first local `build` typically takes 15–30 seconds
while Python loads OpenCascade; later builds are faster. An invalid change is refused with the
field and the reason, for example `--width-mm 1700` exceeds the source design's stated maximum.

`verify` checks every file against `manifest.json` (SHA-256, canonical schemas, and provenance)
and re-opens every STEP, DXF, GLB, BOM, hardware, and assembly file independently through the CAD
engine (pass `--hashes-only` to check manifest hashes and schemas without running Python). A
passing `verify` proves package integrity and geometry/table consistency; it does **not** certify
physical safety, shop acceptance, or orderability, and every report repeats the `unqualified`
status and missing required documents.

`just build-reference` runs the reference configuration end to end into `out/reference-desk`,
and `just verify-artifacts` re-opens its exported package in fresh processes.

## Using it from a coding agent (MCP)

The stdio MCP server exposes the same domain commands as 14 local tools (`list_templates`,
`get_template_schema`, `create_design`, `get_design`, `modify_design`, `build_design`, `get_job`,
`validate_design`, `inspect_part`, `render_design`, `generate_bom`, `generate_assembly_guide`,
`export_manufacturing_package`, and `verify_manufacturing_package`) scoped to one project
directory. The project directory does not need to exist yet (`create_design` creates it). Call
`get_template_schema` for parameter names and defaults (for example, `width` and `cableOpenings`,
which defaults to `"pair-60"`). Edits require the current `expectedRevisionId` and fail with
`REVISION_CONFLICT` rather than overwrite. Exports and package verification stay inside the
project directory.

Generate platform-resolved registration config for any project directory (absolute Node 24,
entrypoint, and project paths with valid Windows escaping, plus `MYCUTS_PYTHON` /
`MYCUTS_CAD_ENGINE` if set):

### Claude Code

Register directly from the generated config (`-s local` for the current repo, or `-s user` for your user profile) and run Claude Code's live stdio health check:

```bash
node apps/cli/src/main.ts mcp-config out/mcp-desk --client claude | claude mcp add-json -s local mycuts -
claude mcp get mycuts
```

To test registration in an isolated temporary config without touching your personal Claude Code
settings, set `CLAUDE_CONFIG_DIR` to an empty temporary directory first (in PowerShell:
`$env:CLAUDE_CONFIG_DIR = "$env:TEMP\mycuts-claude-test"`, then remove `Env:\CLAUDE_CONFIG_DIR`
when done). `claude mcp get mycuts` launches the stdio server and reports `✔ Connected`.

### Codex CLI

Emit the TOML block for `~/.codex/config.toml` (or an isolated temporary `CODEX_HOME` directory)
and inspect it with `codex mcp get mycuts --json`:

```bash
node apps/cli/src/main.ts mcp-config out/mcp-desk --client codex
```

### Generic `mcpServers` JSON clients

For `.mcp.json`, Antigravity `mcp_config.json`, Claude Desktop, or `claude --mcp-config`:

```bash
node apps/cli/src/main.ts mcp-config out/mcp-desk
```

## What a package contains

`manifest.json` lists every file with its SHA-256 and declares the documents still required
(shop drawings, assembly guide, packing plan, labels). Alongside it: `design-spec.json`,
`resolved-design.json`, `checks.json`, `provenance.json`, `bom.csv`, `hardware.csv`,
`assembly/assembly-plan.json`, `parts/*.step`, `parts/*.dxf` (layer convention in
[ADR-016](docs/adr/ADR-016-dxf-operation-convention.md)), and `preview/assembly.glb`.

## Development

```bash
just check
```

Formatting, linting, type checks, schema drift, and fast tests, in about ten seconds.

```bash
just test
```

Adds the geometry suite and the CLI and MCP end-to-end suites (about a minute).

`just cad-test`, `just generate`, and `just licenses` cover the rest. Read [AGENTS.md](AGENTS.md)
before contributing, and [SPEC.md](SPEC.md) for the product, engineering, and business
specification. Architecture decisions are in [docs/adr](docs/adr/README.md).

## Layout

| Path | Responsibility |
| --- | --- |
| `packages/design-schema` | Canonical JSON Schemas, fixtures, canonical hashing, generated types |
| `packages/catalog` | Versioned template, material, and hardware profiles |
| `packages/domain` | Domain commands and the ports they depend on |
| `packages/repositories/local` | Local project directories: atomic writes, lock, recovery |
| `packages/repositories/contract-tests` | Behaviour every repository adapter must share |
| `packages/fabrication-sdk` | Typed local client and the CAD engine runner |
| `services/cad-engine` | Python compiler: geometry, checks, exports, verification |
| `apps/cli`, `apps/mcp` | Thin interfaces over the SDK |

## License

Software: [Apache-2.0](LICENSE). The licenses for CAD plans, drawings, and instruction assets are
not yet decided; see [NOTICE](NOTICE).

[Development journal](docs/development-journal.md)
