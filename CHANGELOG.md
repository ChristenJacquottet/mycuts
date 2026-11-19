# Changelog

Notable changes to mycuts. Entries describe user-visible impact, not every internal edit.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
will follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html) from its first release.

Software releases do not qualify physical designs. A template's qualification status changes
only through the evidence process in `SPEC.md` §12, never through a change recorded here.

## [Unreleased]

### Added

- `mycuts mcp-config <dir> [--client json|claude|codex] [--name <name>]` generates platform-resolved
  stdio MCP configuration with absolute Node 24, entrypoint, and project paths (escaping Windows
  backslashes and spaces, forwarding `MYCUTS_PYTHON` / `MYCUTS_CAD_ENGINE` when set), ready to pipe
  into `claude mcp add-json`, write into Codex `config.toml`, or use in `mcpServers` JSON configs.
- Read-only `verify_manufacturing_package` MCP tool (strictly scoped to subdirectories inside the
  project root) so coding agents can independently verify exported packages and detect tampering.

### Changed

- `mycuts verify <package-dir>` now runs independent Python STEP/DXF/GLB and BOM/hardware/assembly
  round-trip checks by default in addition to TypeScript manifest SHA-256, schema, and provenance
  verification (pass `--hashes-only` to skip Python round-trips), and prints `orderable: no`,
  missing required documents, and the manifest status statement clearly.
- Updated `README.md` with tested Windows/POSIX registration flows for Claude Code (including
  isolated `CLAUDE_CONFIG_DIR` temp-config verification), Codex CLI (`CODEX_HOME`), and generic
  `mcpServers` JSON clients, plus first-use notes on `out/` project paths, `get_template_schema`
  defaults, PowerShell 5.1 stderr progress lines, and what `verify` proves vs physical qualification.

### Fixed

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

### Added

- A P0-03 shop review request in `docs/operations/p0-03-shop-review.md`: what the package is,
  the conventions a shop must accept or correct, and an 18-question set whose groups map onto
  the §10.4 shop capability profile. `just shop-bundle` assembles the package and the brief
  into `out/shop-review`. Prepared only; sending it needs authorization per §29.1.

### Added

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

### Changed

- `depth` is now the overall front-to-back footprint of the static carcass, the number you
  measure to fit an alcove, and defaults to 629 mm. The floor and sides are `depth` less one
  sheet. The source's 650 mm also counted the excluded lid's gap and apron; at the default the
  cut list is unchanged. A local project created before this change refuses to build with
  `CATALOG_HASH_MISMATCH` and needs to be created again.
- `SPEC.md` §4.6 lists the five parts the static carcass actually has.

### Known limitations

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

### Decided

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

### Added

- Reference material under `docs/reference/transformer-desk/`: the parameter contract, cut list,
  bill of materials, sheet layout, verification record, and assembly sequence, with provenance
  and hashes. Inputs only; nothing in the build consumes or executes them.

No template is qualified, and no configuration is orderable.
