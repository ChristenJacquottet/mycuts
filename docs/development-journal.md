# MyCuts development journal

This journal records how the project changed and the evidence behind each decision. The changelog remains the place for release notes.

## How to add an entry

Add a dated entry after a material change, a meaningful failed experiment, or a verified delivery. Use the event date and include a time zone if a time matters. Record the problem and decision, the before and after, the tested revision or artifact checksum, the exact result and its limits. Link to existing images, GIFs, video or reproducible commands. For media, add a short caption, the scenario and relevant version, the original source or path, and who can share it. For a comparison, match the scenario, input and viewpoint where possible and say what differs when they cannot match. Prefer short captioned clips, GIF previews, annotated screenshots and small excerpts. Keep original datasets, model weights, raw logs and large captures in their existing evidence locations. Include only cleared excerpts in this repo.

For a documentation or first-use usability trial, use a fresh coding-agent session at default effort. Give the tester only the materials a real user receives. Record the exact commands, exit statuses and outputs, the first blocker before workarounds, elapsed time, final artifacts and any hints. Record whether it ran on a clean OS, with warm dependencies, or in a modelled environment. Keep this evidence separate from ML quality, independent code review, human feedback and physical acceptance.

Portfolio and public-use clearance is tracked per artifact. Entries and private-repo assets are internal by default. Before reuse, verify attribution, licensing, and approval for both the visual and the claim.

## 2026-11-19 · Real MCP client registration and unified package verification on Windows

**Problem and decision.** The 2026-11-19 first-use trial succeeded on CLI and a hand-written JSON-RPC script, but exposed two concrete gaps: `README.md` only gave a `/path/to/...` MCP snippet with no tested agent registration flow or Windows path handling, and package verification was split—`mycuts verify` only checked manifest hashes/schemas without running Python geometry/table round-trips or printing the full unqualified-package caveat, while the MCP server had no package verification tool at all.

**Before and after.** Starting from native Windows candidate `d9b455b`, commits `0551e72`, `85bdd57`, and `809416d` added:
1. `mycuts mcp-config <dir> [--client json|claude|codex] [--name <name>]` to emit platform-resolved stdio configs with absolute Node 24, entrypoint, and project paths (escaping Windows spaces/backslashes and forwarding `MYCUTS_PYTHON` / `MYCUTS_CAD_ENGINE` if set), plus clean `--help` handling in `apps/mcp/src/main.ts` and updated `README.md` registration instructions.
2. `LocalCadCompiler.verify`, upgraded `verifyPackageDir` / `mycuts verify`, and a read-only `verify_manufacturing_package` MCP tool (strictly confined inside the project root) so both CLI and MCP verify manifest hashes/schemas/provenance and re-open STEP, DXF, GLB, BOM, hardware, and assembly files independently by default (`--hashes-only` optional on CLI), while always repeating `qualification: unqualified (orderable: no)`, `incomplete-development-package`, missing required documents, and `statusStatement`.

**Result (Windows 11 x64, 2026-11-19 UTC-06:00, warm toolchain/caches).**
- **Temp-config agent registration:** Running `node apps/cli/src/main.ts mcp-config "<dir with spaces>" --client claude | claude mcp add-json -s user mycuts -` in an isolated `CLAUDE_CONFIG_DIR` (`Claude Code 2.1.328`) registered the server without touching user config, and `claude mcp list` / `claude mcp get mycuts` completed a live stdio handshake (`Status: ✔ Connected`). Writing `--client codex` TOML to an isolated `CODEX_HOME/config.toml` (`codex-cli 0.170.0`) parsed cleanly via `codex mcp list --json` and `codex mcp get mycuts --json` (exit `0`).
- **End-to-end MCP & CLI verification:** Launching the official `@modelcontextprotocol/sdk` client directly from the emitted `temp-mcp-servers.json` exercised all 14 MCP tools on a non-existent spaced project directory (`mcp desk 1500`), configuring `width=1500` and `cableOpenings="none"` (`rev_7306f2be…`, `bld_784dab8a…`, `buildKey` `249e98582f0bea36255a360195f9f6977114c2763372cdd24d60ec4c7c81c041`, matching a fresh CLI quickstart run; manifest SHA-256 `fea1ec529f6336d200566208866c9ed03ecc7b7c3581d7f0fe6e5f777e9d1471`; GLB SHA-256 `576f01284dabdbe6633a50f1afcc5c2196b6270b7b383b9c2a9f9daa86651b40`). Both MCP `verify_manufacturing_package` and fresh-process CLI `verify` + Python `fabrication verify` passed 4/4 round-trip/reconcile checks and preserved `unqualified` / `orderable: false` / `incomplete-development-package`.
- **Corruption checks:** (A) Tampering `parts/floor.dxf` (`1464` → `1465`) with `manifest.json` untouched failed CLI verify (exit `1`), MCP `verify_manufacturing_package` (`isError: true`, `ARTIFACT_INTEGRITY`), and Python `fabrication verify` (exit `1`, `export.dxf-roundtrip: fail`). (B) Re-hashing the tampered DXF into `manifest.json` bypassed `--hashes-only` (exit `0`), while default CLI `verify` (exit `1`) and MCP `verify_manufacturing_package` (`isError: true`) both rejected it with `ARTIFACT_INTEGRITY` (`export.dxf-roundtrip`). (C) Flipping `manifest.json` to `qualified` / `orderable: true` failed both CLI and MCP with `ARTIFACT_INTEGRITY`.

![Matched-scale comparison of 1650 mm reference baseline and 1500 mm MCP-configured desk GLBs](journal-media/mcp-first-use-1500mm-comparison.svg)

*Matched-scale front-top orthographic projections (`az=152°`, `el=34°`, identical mm-to-px scale) rendered directly from two verified local GLBs on Windows 11 x64 (`85bdd57`). Left: `1650 mm` reference baseline with two Ø60 mm rear-ledge cable holes (`out/reference-desk/export/preview/assembly.glb`, SHA-256 `99848d944805b6b826b187dab6919d0448006a9f9230ef2cf4287ff0cec07336`, `buildKey` `7913d5d2…`). Right: `1500 mm` MCP-configured edit with `cableOpenings: none` (`mcp-package/preview/assembly.glb`, SHA-256 `576f01284dabdbe6633a50f1afcc5c2196b6270b7b383b9c2a9f9daa86651b40`, `buildKey` `249e9858…`). Unqualified development prototype.*

**Limits.** Zero LLM API calls were made through Claude Code or Codex (no spend authorized), so this verifies real client config ingestion, Claude Code's live stdio connection check, and official MCP SDK tool execution rather than a paid interactive agent turn. Re-execution on macOS arm64 and Linux, hosted GitHub Actions CI, independent human README reproduction, shop review (`out/shop-review`), and all physical/commercial gates (`assembly.no-customer-drilling` still fails; measured thickness, bracket pattern, frame interface, tolerances, and structural review remain open) are unchanged.

## 2026-11-18 · A desk package that verifies on native Windows

The existing local exporter had passed on macOS, but Windows exposed shell, checkout line-ending, interpreter-path and encoding problems. A corrupted package could also produce a successful Python process exit. The native Windows candidate `d9b455b` fixed these paths and corrected the shop review description to match the actual output.

**Result.** Two fresh candidate checkouts completed the documented setup and export. The package contains 19 files, both verifiers reopened it, and six CLI/MCP end-to-end tests passed. A tampered DXF now exits with an error.

![Assembly preview rendered from the exported reference desk GLB](journal-media/reference-desk-assembly.svg)

*Orthographic projection of the actual local candidate's reference export. The SVG records the source GLB's checksum. Prototype geometry.*

**First-use evidence.** A fresh first-use coding-agent trial configured a 1500 mm desk, built and reopened the export in about 41 seconds of command time including setup, and exercised the documented MCP server with a scratch stdio client. It found that the README assumes the repo root and omits agent-specific MCP registration steps. Native registration was not checked. The PC already had prerequisites installed. Human reproduction and fabricator review remain open.

## 2026-11-03 · Turning a reference build into a configurable design

The first local workflow turns a desk configuration into a design revision, CAD parts, a preview, a bill of materials and an assembly record. The project used the founder's existing desk as the geometry reference. The captured source and the reusable template have different qualification and distribution status. [Reference materials](reference/transformer-desk/README.md) · [Implementation slices](implementation-plan.md) · [Shop review packet](operations/p0-03-shop-review.md)
