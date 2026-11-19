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

Tested on macOS (Apple silicon) and Windows 11 x64 (PowerShell); Linux is not yet tested, and CI
targets macOS arm64. You need [Node.js 24](https://nodejs.org) (`>=24.11 <25`; see
`.node-version`), [pnpm 10](https://pnpm.io), [uv](https://docs.astral.sh/uv/), and
[just](https://just.systems). uv fetches Python 3.12 if you do not have it.

```bash
just setup
```

That installs the pinned JavaScript dependencies and the CAD engine's Python environment
(build123d on OpenCascade) from the lockfiles. On Windows, `just` runs recipes in
`powershell.exe` and the CAD runner uses `services/cad-engine/.venv/Scripts/python.exe`
automatically (set `MYCUTS_PYTHON` to override the interpreter on any platform); `.gitattributes`
keeps repository text checkouts on LF even when `core.autocrlf=true`.

## Quickstart

Create, configure, build, inspect, and export a design with the CLI:

```bash
node apps/cli/src/main.ts init my-desk --template desk.plywood.fixed.v1
```

```bash
node apps/cli/src/main.ts configure my-desk --width-mm 1500 --cable-openings none
```

```bash
node apps/cli/src/main.ts build my-desk
```

```bash
node apps/cli/src/main.ts inspect my-desk
```

```bash
node apps/cli/src/main.ts export my-desk --output my-desk-package
```

```bash
node apps/cli/src/main.ts verify my-desk-package
```

`pnpm cli <command>` is the same CLI. Run it with no arguments for every command and option;
add `--json` for machine-readable output. An invalid change is refused with the field and the
reason, for example `--width-mm 1700` exceeds the source design's stated maximum.

`just build-reference` runs the reference configuration end to end into `out/reference-desk`,
and `just verify-artifacts` re-opens its exported package in fresh processes.

## Using it from a coding agent (MCP)

The stdio MCP server exposes the same commands as tools (`list_templates`, `create_design`,
`modify_design`, `build_design`, `validate_design`, `inspect_part`, `generate_bom`,
`export_manufacturing_package`, and more) over one project directory:

```json
{
  "mcpServers": {
    "mycuts": {
      "command": "node",
      "args": ["/path/to/mycuts/apps/mcp/src/main.ts", "--project", "/path/to/my-desk"]
    }
  }
}
```

Edits require the current `expectedRevisionId` and fail with `REVISION_CONFLICT` rather than
overwrite. Exports stay inside the project directory.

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
