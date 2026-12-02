# mycuts

**Parametric CNC sheet-furniture compiler & local MCP server.**

Prompt **Claude Code, Cursor, Claude Desktop, or Codex** — or drive the CLI directly — to turn explicit millimetre parameters into a tamper-evident manufacturing package: per-part B-rep **STEP**, layered CNC **DXF** (with real dogbone corner relief), **2D sheet-nesting estimates**, dimensioned per-part **SVGs**, **BOM & hardware tables**, an **assembly plan**, and a self-contained **interactive 3D & package viewer**. Everything runs 100% locally with no account, cloud service, or API key.

![Interactive 3D WebGL exploded view, dimensioned dogbone CNC drawings, 2D sheet nesting, and verification checks in mycuts](docs/assets/hero-mycuts-viewer.gif)

*Recorded directly from the live local WebGL viewer (`riser.monitor.v1`, 17.6 mm measured plywood, Ø6.35 mm CNC bit, 2-piece fit test coupon, 6/6 independent package verification checks passing).*

> **Status: development software, unqualified designs.** Neither template has been physically cut on a CNC router, load-tested, or reviewed by a fabricator or furniture professional yet. Nothing produced here is orderable, and passing software checks (zero overlap, B-rep validity, STEP/DXF/GLB round-trips, manifest SHA-256) are **not** structural certification or physical qualification ([ADR-012](docs/adr/ADR-012-qualification-separate-from-ci.md)). Always measure your real plywood with calipers (`--measured-thickness-mm`) and cut a scrap fit test coupon first.

---

## Visual Showcase

*All visuals below are rendered directly from verified local CAD exports (`assembly.glb` and `drawings/*.svg`), not hand-drawn mockups.*

| Slotted CNC Monitor Riser + 2-Piece Fit Test Coupon (`riser.monitor.v1`) | Reference Fixed Plywood Carcass (`desk.plywood.fixed.v1`) |
| :---: | :---: |
| ![riser.monitor.v1 3D isometric preview](docs/gallery/riser-monitor-3d.svg) | ![desk.plywood.fixed.v1 3D isometric preview](docs/gallery/desk-fixed-3d.svg) |

| Dimensioned Dogbone Top Deck (`drawings/top-deck.svg`) | 2-Piece CNC Fit Test Coupon (`drawings/fit-coupon-slot.svg`) |
| :---: | :---: |
| ![Dimensioned dogbone top deck SVG](docs/gallery/riser-dogbone-top-deck.svg) | ![CNC fit test coupon SVG](docs/gallery/riser-fit-coupon.svg) |

![2D sheet nesting estimate for riser.monitor.v1](docs/gallery/riser-sheet-nesting.svg)

---

## Template Catalog

| Template | Purpose | Joinery | Customer Drilling | Fit Coupon | Qualification |
| --- | --- | --- | --- | --- | --- |
| `riser.monitor.v1@0.1.0` | Compact single-sheet CNC monitor riser / desk shelf (`450–1200 mm` wide, optional center divider & rear cable notch) | CNC dogbone tab-and-slot ([ADR-021](docs/adr/ADR-021-tab-and-slot-dogbone-joint.md)) | **None** (`assembly.no-customer-drilling: pass`) | **Included** (2-piece scrap test coupon) | `unqualified` (not orderable) |
| `desk.plywood.fixed.v1@0.1.0` | Static plywood desk carcass ported from the reference design (`SPEC.md` §4.5) | Face-mounted corner braces ([ADR-018](docs/adr/ADR-018-ported-joint-strategy.md)) | **Required** (`assembly.no-customer-drilling: fail` control) | No | `unqualified` (not orderable) |

---

## Setup

**Platform verification status:** Verified locally on **Windows 11 x64 (PowerShell)** with Node 24 and Python 3.12, and across GitHub Actions CI's **3-OS matrix** (`ubuntu-latest`, `macos-15`, `windows-latest`) in [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

Prerequisites: [Node.js 24](https://nodejs.org) (`.node-version` pins `24.22.2`), [pnpm 10](https://pnpm.io) (`10.33.1`), [uv](https://docs.astral.sh/uv/), and [just](https://just.systems). `uv` fetches Python 3.12 automatically if absent.

```bash
just setup
```

You can also verify or sync the local Python CAD engine explicitly via the CLI (MCP calls never auto-download OpenCascade wheels in the background):

```bash
node apps/cli/src/main.ts setup --check
```

> **Packaging note:** Standalone Python wheel builds (`services/cad-engine` packaged as `mycuts` with bundled JSON schemas and `mycuts-cad` / `mycuts-cad-engine` CLI entrypoints) and compiled Node ESM builds (`pnpm run build` + `npm pack --dry-run` under unscoped `mycuts` providing `mycuts` and `mycuts-mcp`, plus `Dockerfile`) are built and verified locally; public npm (`mycuts`) and PyPI (`mycuts`) publication is a separate release step.

> **Windows PowerShell 5.1 note:** Progress lines written to stderr (such as `Building...` or `just` echoing recipes) may render in red even when exit status is `0`; check `$LASTEXITCODE`.

---

## Quickstart (1-Hour Weekend CNC Monitor Riser)

Run from the repository root (`out/` is gitignored, or pass any directory outside the repository):

```bash
# 1. Initialize a monitor riser project
node apps/cli/src/main.ts init out/my-riser --template riser.monitor.v1

# 2. Customize dimensions, measured plywood thickness, and CNC router bit diameter
node apps/cli/src/main.ts configure out/my-riser \
  --width-mm 900 --depth-mm 240 \
  --measured-thickness-mm 17.6 \
  --cutter-diameter-mm 6.35

# 3. Compile B-rep STEP, layered CNC DXF, GLB, SVGs, sheet estimate, and 3D viewer
node apps/cli/src/main.ts build out/my-riser

# 4. Launch the interactive zero-backend 3D & manufacturing package viewer (http://127.0.0.1:8731)
node apps/cli/src/main.ts view out/my-riser

# 5. Export and independently verify the package (hashes, schemas, DXF coordinates, STEP void probes)
node apps/cli/src/main.ts export out/my-riser --output out/my-riser-package
node apps/cli/src/main.ts verify out/my-riser-package
```

`pnpm cli <command>` runs the same CLI. Add `--json` to any command for machine-readable output.

### Sample Compiled BOM (`riser.monitor.v1` defaults, 900 × 240 × 110 mm)

| Part ID | Qty | Length × Width × Thickness (mm) | Process | Role |
| --- | :---: | --- | --- | --- |
| `top-deck` | 1 | `900 × 240 × 18` (nominal) | `sheet-cnc` | Monitor shelf with 6 dogbone mortises & rear cable notch |
| `side-leg` | 2 | `240 × 110 × 18` (nominal) | `sheet-cnc` | Slotted side legs with dogbone top tenons & rear rail slot |
| `back-rail` | 1 | `756 × 74 × 18` (nominal) | `sheet-cnc` | Anti-racking rear stabilizer rail |
| `center-divider` | 1 | `208 × 110 × 18` (nominal) | `sheet-cnc` | Interlocking dual-bay storage divider |
| `fit-coupon-slot` | 1 | `110 × 64 × 18` (nominal) | `sheet-cnc` | Scrap CNC fit test coupon (mortise) — cut first |
| `fit-coupon-tab` | 1 | `64 × 60 × 18` (nominal) | `sheet-cnc` | Scrap CNC fit test coupon (tenon) — cut first |

*All 7 pieces nest on a single `1220 × 610 mm` (2×4 ft) hobby CNC sheet with `6.35 mm` kerf and `15 mm` edge margin.*

---

## Using mycuts from Coding Agents (MCP)

The stdio MCP server exposes **14 local domain tools** (`list_templates`, `get_template_schema`, `create_design`, `get_design`, `modify_design`, `build_design`, `get_job`, `validate_design`, `inspect_part`, `render_design`, `generate_bom`, `generate_assembly_guide`, `export_manufacturing_package`, `verify_manufacturing_package`) strictly confined to one project directory (symlink/junction escapes are blocked via `fs.realpathSync`). Every edit requires `expectedRevisionId` (preventing silent overwrites).

Generate platform-resolved configuration (pass `--portable` to emit `"command": "node"` instead of an absolute Node path):

### Claude Code

```bash
# Project-local scope (-s local) or user profile (-s user)
node apps/cli/src/main.ts mcp-config out/mcp-riser --client claude-code | claude mcp add-json -s local mycuts -
claude mcp get mycuts
```

### Cursor (`.cursor/mcp.json`)

```bash
node apps/cli/src/main.ts mcp-config out/mcp-riser --client cursor > .cursor/mcp.json
```

### Claude Desktop (`claude_desktop_config.json`)

```bash
node apps/cli/src/main.ts mcp-config out/mcp-riser --client claude-desktop
```

Paste the emitted `mcpServers` entry into `%APPDATA%\Claude\claude_desktop_config.json` (Windows) or `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS).

### Codex CLI (`~/.codex/config.toml`)

```bash
node apps/cli/src/main.ts mcp-config out/mcp-riser --client codex
```

Emits RFC-compliant TOML ready for `~/.codex/config.toml` (inspect with `codex mcp get mycuts --json`).

### Generic `mcpServers` JSON

```bash
node apps/cli/src/main.ts mcp-config out/mcp-riser --client json
```

---

## What a Manufacturing Package Contains

Every exported package is hash-verified against `manifest.json` and independently re-opened through the CAD engine (`mycuts verify` and `python -m fabrication verify`):

| Path | Description |
| --- | --- |
| `manifest.json` | SHA-256 checksums for every file, qualification status (`unqualified`), and explicit list of documents still required |
| `parts/*.step` | Exact B-rep 3D solids in mm (independently re-imported and probed at every declared slot/hole center) |
| `parts/*.dxf` | Production 2D geometry (`$INSUNITS = 4`, mm, Face A view, no cutter compensation) following [ADR-016](docs/adr/ADR-016-dxf-operation-convention.md) v0.2.0 (`CUT-PROFILE-OUTSIDE`, `CUT-PROFILE-INSIDE`, `CUT-POCKET-INSIDE-*`, `DRILL-THROUGH-*`, `DRILL-BLIND-*`) |
| `drawings/<part>.svg` | Dimensioned per-part technical inspection SVGs with layer callouts |
| `drawings/shaper/<part>.svg` | **Experimental** 1:1 mm Shaper Origin color-coded SVGs (not yet tested on physical Shaper Origin hardware) |
| `drawings/sheet-estimate.svg` | Deterministic 2D MaxRects plywood nesting estimate — **estimate only; shop owns final CAM ([ADR-008](docs/adr/ADR-008-supplier-owns-cam.md))** |
| `preview/assembly.glb` | 3D preview assembly in metres (`+Y` up; node names match part instance IDs) |
| `preview/part-map.json` & `preview/viewer.html` | Self-contained zero-CDN WebGL 3D & package viewer with exploded view (0%–100%), click-to-inspect part drawings, nesting sheet tab, BOM tables, and check badges |
| `bom.csv`, `hardware.csv` | Engineering part and hardware quantities (unknowns stay `unknown`; never prices or SKUs) |
| `assembly/assembly-plan.json` | Dependency-verified assembly steps reconciled against hardware and joints |
| `design-spec.json`, `resolved-design.json`, `checks.json`, `provenance.json`, `README.md` | Full immutable input, resolved operations, structured check report, and build provenance |

---

## Verification & Development

```bash
just check              # Biome, tsc, contract & bundled-schema drift, ruff, mypy, fast TS & Python tests (~4s)
just test               # Full check + real OpenCascade CAD build/tamper tests + CLI & MCP E2E suites
just build-reference    # Build and export the reference desk package into out/reference-desk
just verify-artifacts   # Re-open exported package with both TypeScript and standalone Python verifiers
just shop-bundle        # Assemble P0-03 shop review bundle into out/shop-review
just licenses           # Print production JS & Python dependency license inventory
pnpm run build          # Emit compiled Node ESM output into dist/
```

## Architecture Layout

| Path | Responsibility |
| --- | --- |
| `packages/design-schema` | Canonical JSON Schemas, cross-language fixtures, canonical hashing, generated types |
| `packages/catalog` | Versioned templates, material profiles, and hardware profiles |
| `packages/domain` | Domain commands, revision concurrency, package integrity verification |
| `packages/repositories/local` | Local project persistence: atomic writes, single-writer lock, crash recovery, realpath containment |
| `packages/fabrication-sdk` | Typed local SDK, CAD subprocess runner, unified package verifier |
| `services/cad-engine` | Python CAD compiler (`build123d` / OpenCascade, `ezdxf`, `trimesh`), bundled schemas, drawings, nesting, viewer, independent verifier |
| `apps/cli`, `apps/mcp` | Thin CLI (including `view`, `setup`, `mcp-config`) and stdio MCP server |

Read [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [SPEC.md](SPEC.md), and [docs/adr](docs/adr/README.md) for engineering standards and architecture decisions.

## Licensing

- **Software code:** [Apache-2.0](LICENSE)
- **Parametric CAD templates, plans, and generated drawings:** [CERN-OHL-P-2.0](LICENSE-HARDWARE) (see [NOTICE](NOTICE))
- **Imported reference inputs (`docs/reference/`):** preserved for historical traceability; not licensed product.

[Development journal](docs/development-journal.md) · [Changelog](CHANGELOG.md)
