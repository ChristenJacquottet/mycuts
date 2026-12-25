# Changelog

Notable changes to mycuts. Entries describe user-visible impact, not every internal edit.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
will follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html) from its first release.

Software releases do not qualify physical designs. A template's qualification status changes
only through the evidence process in `SPEC.md` §12, never through a change recorded here.

## [Unreleased]

### Added

- **Landing page ([ADR-024](docs/adr/ADR-024-static-landing-page.md)):** the site now opens on a page
  where you describe a monitor riser, see it apart or packed in a box, choose plans, a flat pack, or
  assembly, and save a four-page assembly guide as a PDF for your size. Nothing is ordered or
  booked: cutting, delivery, and assembly are previews.
- **Nested sheet DXFs ([ADR-023](docs/adr/ADR-023-joined-dxf-and-nested-sheets.md)):**
  `sheets/sheet-<n>.dxf` lays the parts out on the smallest quarter, half, or full sheet that holds
  them. Parts sit one bit diameter plus 3 mm apart. Fit coupon pieces get their own file on the
  same origin, so they can be cut first. Parts that do not fit are reported, never squeezed in.
- **Bit reach check:** every build rolls the chosen bit along every cut edge and refuses to export a
  part it cannot cut. Bits too large for the riser's slots are rejected with the largest that works.
- `mycuts inspect` and the BOM tool now say which sheet to buy.
- **Playground:** the static site offers three sizes built by the real CLI, each with its cut sheet,
  drawings, checks, and ZIP. A link keeps the chosen size and tab. `just showcase` builds it, and
  `just showcase-check` opens it in Chrome at desktop and phone sizes, with and without WebGL.

### Changed

- **The playground moved to `kits/`.** Old links to a size and tab are forwarded. ZIP, sample, and
  schema addresses are the same.
- **DXF convention `mycuts.dxf-operations@0.3.0`:** every contour is one closed polyline with true
  arcs, instead of loose lines and arcs. Older packages still verify.
- **`riser.monitor.v1@0.2.0` ([ADR-022](docs/adr/ADR-022-cuttable-tab-and-slot-geometry.md)),
  replacing the unpublished `0.1.0`:** slots are 0.1 mm wider than the stock per side (was 0.2),
  legs and divider have vertical grain, inside corners follow the bit, joints call for glue, and
  the coupon tries four clearances. Projects made with `0.1.0` must be created again.
- **Viewer:** works on phones, opens on the front of the furniture, hides the test pieces until asked,
  and still draws in 3D without WebGL.
- **README:** rewritten as a developer preview page, with the steps to take before cutting.
- A failed geometry or export check now fails the build instead of producing a package.

### Fixed

- A 12.7 mm bit was accepted for legs with 5 mm inside corners, which it would have gouged.
- Cut lists rounded sizes to six digits, so a 1150.333 mm part was listed as 1150.33 mm.
- Coupon advice no longer mentions a coupon when the design has none.
- Measured thicknesses that cannot be 18 mm plywood, such as 12 mm, are rejected.
- "Front" showed the back of the furniture, and a missing WebGL still reported "ready".
- The playground's sample had made-up IDs and called an example thickness "measured".
- `pnpm run build` kept files from earlier builds, so deleted templates would have been published.
- The container image was built without the license files the Python package needs.
- `mycuts setup` finds the environment it has just created, and no longer tells you to run itself
  when the engine is not part of the install.

### Earlier in this release

#### Added

- **Slotted CNC monitor riser template (`riser.monitor.v1@0.1.0`) with 2-piece CNC Fit Test Coupon:**
  Compact single-sheet CNC plywood monitor riser/desk shelf (`450–1200 mm` wide, configurable
  `cutterDiameterMm`, `--measured-thickness-mm`, optional center divider & rear cable notch) built
  with real CNC dogbone tab-and-slot joinery (`joint.tab-and-slot-dogbone@0.1.0`, [ADR-021](docs/adr/ADR-021-tab-and-slot-dogbone-joint.md)),
  including a 2-piece scrap fit coupon (`fit-coupon-slot` + `fit-coupon-tab`) and genuinely passing
  `assembly.no-customer-drilling` (while `desk.plywood.fixed.v1` stays intact as the failing control).
- **Maker-ready 2D CNC outputs:** Deterministic MaxRects 2D plywood nesting estimator
  (`drawings/sheet-estimate.svg`, stamped estimate-only per ADR-008), dimensioned per-part
  inspection SVGs (`drawings/<part>.svg`), and experimental 1:1 mm Shaper Origin color-coded SVGs
  (`drawings/shaper/<part>.svg`).
- **Interactive zero-backend 3D & package viewer (`preview/part-map.json`, `preview/viewer.html`, `mycuts view`):**
  Self-contained zero-CDN binary glTF 2.0 WebGL viewer with 0%–100% exploded view, click-to-inspect
  dimensions/DXF layers/2D SVGs, 2D sheet-nesting tab, BOM/hardware tables, check badges, strict
  XSS escaping, and loopback-only HTTP server (`mycuts view <project-or-package> [--port 8731]`).
- **Multi-client MCP config & explicit setup:** `mycuts mcp-config` now supports `--client cursor`,
  `--client claude-desktop`, `--client claude-code` (alias), and `--portable`; added explicit
  `mycuts setup [--check]` command, compiled JS build (`pnpm run build` + standalone `mycuts` npm
  package prep providing `mycuts` and `mycuts-mcp`), standalone Python wheel packaging (`mycuts`
  distribution with bundled schemas and `mycuts-cad` / `mycuts-cad-engine` entrypoints),
  `Dockerfile`, `CONTRIBUTING.md`, `SECURITY.md`, verbatim `LICENSE-HARDWARE` (`CERN-OHL-P-2.0`),
  rendered gallery (`docs/gallery/`), launch hero GIF & OG social preview (`docs/assets/`), static
  GitHub Pages 3D showcase & schema publisher (`scripts/build_pages_site.py`,
  `.github/workflows/pages.yml`), permanent schema `$id` URLs
  (`https://christenjacquottet.github.io/mycuts/schemas/`), and a 3-OS GitHub Actions CI matrix
  (`ubuntu-latest`, `macos-15`, `windows-latest`).

#### Changed

- **DXF convention `mycuts.dxf-operations@0.2.0` (ADR-016):** Added `CUT-PROFILE-INSIDE` and
  `CUT-POCKET-INSIDE-Z<depth>-FACE-<A|B>` layers with full coordinate & bounding-box reconciliation
  in `verify_dxf` plus 3D B-rep void probing in `verify_step`, while maintaining backward-compatible
  verification for legacy `0.1.0` packages.
- **Standalone Python verification:** `python -m fabrication verify` now validates `manifest.json`
  file SHA-256 hashes, unlisted/missing files, schema validity, provenance, and qualification
  consistency in addition to STEP/DXF/GLB/tables/drawings round-trips.

#### Security

- Hardened export and MCP package containment (`resolveContainedSubdir` / `projectSubdir`) with
  `fs.realpathSync` nearest-ancestor resolution to block symlink and Windows directory junction
  escapes (for both existing targets and not-yet-created leaves).
- Implemented RFC-compliant TOML v1.0 basic-string escaping in `apps/cli/src/mcp-config.ts`
  (escaping C0 control characters and DEL `U+007F`, rejecting lone UTF-16 surrogates) and absolute
  path resolution for forwarded `MYCUTS_PYTHON` / `MYCUTS_CAD_ENGINE` environment variables.
- Scrubbed internal workstation paths and trial labels from repository documentation and added a
  repository-wide public-hygiene regression test.

#### Earlier Phase 1 additions

- `mycuts mcp-config <dir> [--client json|claude|codex] [--name <name>]` generates platform-resolved
  stdio MCP configuration with absolute Node 24, entrypoint, and project paths (escaping Windows
  backslashes and spaces, forwarding `MYCUTS_PYTHON` / `MYCUTS_CAD_ENGINE` when set), ready to pipe
  into `claude mcp add-json`, write into Codex `config.toml`, or use in `mcpServers` JSON configs.
- Read-only `verify_manufacturing_package` MCP tool (strictly scoped to subdirectories inside the
  project root) so coding agents can independently verify exported packages and detect tampering.

#### Changed

- `mycuts verify <package-dir>` now runs independent Python STEP/DXF/GLB and BOM/hardware/assembly
  round-trip checks by default in addition to TypeScript manifest SHA-256, schema, and provenance
  verification (pass `--hashes-only` to skip Python round-trips), and prints `orderable: no`,
  missing required documents, and the manifest status statement clearly.
- Updated `README.md` with tested Windows/POSIX registration flows for Claude Code (including
  isolated `CLAUDE_CONFIG_DIR` temp-config verification), Codex CLI (`CODEX_HOME`), and generic
  `mcpServers` JSON clients, plus first-use notes on `out/` project paths, `get_template_schema`
  defaults, PowerShell 5.1 stderr progress lines, and what `verify` proves vs physical qualification.

#### Fixed

- `apps/mcp/src/main.ts` now handles `-h`/`--help` and invalid flags with clean usage output
  instead of an unhandled `parseArgs` error, and `verifyPackageDir` reports missing or malformed
  `manifest.json`/`provenance.json` as structured `ARTIFACT_INTEGRITY` errors.
- Aligned the prepared `docs/operations/p0-03-shop-review.md` brief with the actual 19-file
  reference package: four unique 18 mm sheet-part definitions (five plywood pieces) plus one
  solid-wood cleat, and two default 60 mm through holes in the rear ledge.
- `python -m fabrication verify` now exits `1` (instead of `0`) when a readable exported package
  fails any round-trip or table-reconciliation check (`ok: false`), so `just verify-artifacts` and
  scripted callers detect semantic mismatches.
- Local Windows execution no longer requires `sh` or `MYCUTS_PYTHON`: `LocalCadCompiler` defaults
  to `.venv\Scripts\python.exe` on `win32` when `MYCUTS_PYTHON` is unset, `justfile` adds Windows
  PowerShell recipes alongside the unchanged Unix recipes, `scripts/generate-contracts.ts`
  resolves its output directory with `fileURLToPath`, and `.gitattributes` keeps repository text
  checkouts on LF while leaving imported reference files byte-exact.

#### Added

- A P0-03 shop review request in `docs/operations/p0-03-shop-review.md`: what the package is,
  the conventions a shop must accept or correct, and an 18-question set whose groups map onto
  the §10.4 shop capability profile. `just shop-bundle` assembles the package and the brief
  into `out/shop-review`. Prepared only; sending it needs authorization per §29.1.

#### Added

- A local workflow that configures, builds, inspects, and exports the reference desk with no
  account or key, through both a CLI (`apps/cli`) and a stdio MCP server (`apps/mcp`) that call
  the same domain commands.
- Template `desk.plywood.fixed.v1@0.1.0`: the static carcass of the founder's transformer desk
  (back, two sides, floor, rear ledge, ledge cleat), ported from the reference design with its
  cut list reproduced exactly. It is unqualified, its orderable domain is empty, and every
  package says so.
- Manufacturing packages with per-part STEP and DXF, a preview GLB, `bom.csv`, `hardware.csv`,
  an assembly plan, resolved design, check report, provenance, README, and a hashed manifest
  that lists the documents still required. Every export is re-opened and checked before a build
  succeeds.
- Structured checks that keep `unknown` and `review_required` distinct from `pass`, and report
  which manufacturing and order gates each blocks. Measured stock thickness, the frame
  interface, and the bracket hole pattern are required unknowns, never defaults.
- Invalid changes are refused with the field and the reason, for example a width over the
  source's stated maximum or a ledge too shallow for its cleat.
- Immutable revisions with conflict detection, idempotent retries by operation ID, reused builds
  for identical inputs, and recovery from a writer that stops mid-build.
- `mycuts verify` re-checks any exported package against its manifest.
- Canonical JSON Schemas shared by TypeScript and Python, with fixtures both languages accept and
  reject identically.
- The P0-03 CAD export spike (`docs/research/`) and ADR-015 to ADR-020.
- Architecture decision records for the twelve baseline decisions in `SPEC.md` §28.2.
- An autonomous implementation scope, a Phase 1 scope freeze, a verification convention, and a
  founder decision record in `SPEC.md` §29, so implementation work can proceed unsupervised
  within stated limits.

#### Changed

- `depth` is now the overall front-to-back footprint of the static carcass, the number you
  measure to fit an alcove, and defaults to 629 mm. The floor and sides are `depth` less one
  sheet. The source's 650 mm also counted the excluded lid's gap and apron; at the default the
  cut list is unchanged. A local project created before this change refuses to build with
  `CATALOG_HASH_MISMATCH` and needs to be created again.
- `SPEC.md` §4.6 lists the five parts the static carcass actually has.

#### Known limitations

- Local software runs have been verified on macOS Apple silicon (earlier `d75cb89` baseline) and
  on Windows 11 x64 (`Node 24.14.1`, `Python 3.12.16`); GitHub Actions CI targets `macos-14`,
  Linux is untested, and the Windows-repaired candidate has not been re-run on macOS.
- DXF files are semantically, not byte-for-byte, reproducible between runs.
- The static carcass has no monitor support. The source's load-spreading rails and stud doublers
  belong to the mechanism variant (ADR-019); how a static desk carries a clamp-mounted monitor
  arm is open for professional review under P0-02.
- The joint drills at assembly, which a paid kit forbids; the check
  `assembly.no-customer-drilling` fails until the joint derives factory-installed fittings.
- No shop has reviewed the files or the DXF layer convention.

#### Decided

- The software license is Apache-2.0.
- The hosted MVP includes the conversational agent, built on Pi Durable (ADR-013).
- The authorized unattended run ends at the Phase 1 gate.
- The reference family derives from the founder's existing transformer-desk FreeCAD design
  (ADR-014), superseding the earlier decision to let the agent propose a joint strategy. The
  joint is ported, behind a swappable module, and still subject to founder and professional
  review before anything physical is committed.
- The first physical build is the static carcass. The transforming mechanism is deferred as a
  custom lifting mechanism under §3.3 and a safety-critical assembly under §2.4.
- Support is a declared interface rather than a fixed assumption: the source design has no legs
  and mounts to a purchased frame. Phase 2 builds the frame-mounted variant; a self-supporting
  variant is new design work. Phase 2 starts with fit coupons, then the desk.

#### Added

- Reference material under `docs/reference/transformer-desk/`: the parameter contract, cut list,
  bill of materials, sheet layout, verification record, and assembly sequence, with provenance
  and hashes. Inputs only; nothing in the build consumes or executes them.

No template is qualified, and no configuration is orderable.
