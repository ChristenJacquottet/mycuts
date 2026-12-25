# Implementation plan

The persistent record of implementation work, per `SPEC.md` §29.1. An interrupted run must be
resumable from this file and the repository alone, by an agent with no memory of earlier work.

Update it at the end of every slice, before starting the next one.

## Current phase

**Stage 1 authorization (2026-12-24):** The founder's launch brief authorizes slice 13 on the local
branch `feat/stage1-cnc-fixes-and-preview`: the cut-file fixes, nested sheet files, playground, and
preview README. It does not authorize a push, a public repository, npm or PyPI publication, or a cut.

**Landing page authorization (2026-12-24):** The founder approved the interactive "Made to Measure"
design and authorized slice 14: building it into the public site, with pushes to its branch and an
update of its pull request. It does not authorize a merge, a deployment, orders, backend work, or
contact with the named suppliers. `apps/web` stays deferred (ADR-024).

Phase 1, per `SPEC.md` §26.3, with the P0-03 software spike done. Scope is frozen by §29.2, and
the standing ceiling in `SPEC.md` §29.1 and §29.5 remains the Phase 1 gate.

**One-session authorization (2026-11-18):** The founder authorized one bounded local session on a
separate Windows x64 worktree (starting from `d75cb892962990476d861a2177bdfcb271ca8e49`) covering
only the council-approved independent Phase 1 slices `W0` (native Windows baseline), `W1`
(deterministic Windows local repairs), `W2` (Python `fabrication verify` nonzero exit on readable
semantic mismatch and `.github/workflows/ci.yml` `setup-uv` tag repair), and `W3` (aligning the
prepared private `docs/operations/p0-03-shop-review.md` brief and local bundle with the actual
rebuilt package).

**Follow-on local slice authorization (2026-11-19):** Bounded local Phase 1 work on a separate
Windows x64 worktree (starting from `d9b455b`) to close
the first-use MCP registration and verified-output gap identified by the 2026-11-19 first-use
trial, exercise registration in actual
supported agent clients using isolated temporary configs, run local CLI/MCP verification and
corruption checks, and record local receipts and a dated visual journal entry without GitHub
Actions, spending, outreach, publishing, or deployment. `P0-04` and all other candidate follow-on,
hosted, outreach, publishing, push, merge, physical, or commercial work continue to require a fresh
explicit go-ahead.

## Next step

Slice 14 (landing page) waits for the founder to review and merge its pull request, then to start the
`pages` workflow by hand.

Slice 11 (first-use MCP registration and unified package verification) is complete on Windows 11
x64. The run stops here and reports, per `SPEC.md` §29.1; Phase 3 is not started, and `P0-04` and
any other candidate follow-on remain held for a fresh explicit go-ahead. What remains for the
§26.3 gate needs people, not code: another person reproducing the sample, and a fabricator
reviewing the package (sending `out/shop-review` requires founder authorization per §29.1). The
ADR-019 questions are answered (slice 6).

## Phase 1 gate (§26.3 exit criteria)

| Criterion | State | Evidence |
| --- | --- | --- |
| Full local workflow passes on the declared environment | **Met** on macOS arm64 (`d75cb89` baseline); candidate also verified locally on Windows x64 (`W1`) | Historical macOS arm64 run (`just test`, `just build-reference`, `just verify-artifacts`); Windows x64 (`Node 24.14.1`, `Python 3.12.16`) verified in slice 7 without inferring macOS candidate results |
| Another person reproduces the sample without undocumented steps | **Not met: needs a person.** A clean clone in a fresh directory, following only the README, passed on this machine with warm package caches | Slice 5 |
| Changing a supported dimension updates geometry, quantities, hardware, assembly data | **Met** | `test_changing_width_updates_...` (pytest) and the CLI suite: width 1650 to 1500 changes back, floor, ledge, cleat, and opening positions; sides keep their geometry hash; hardware lines unchanged as the joint rules say |
| Invalid changes are rejected with useful diagnostics | **Met** | Four rejected template fixtures (width over maximum, self-supporting, ledge behind cleat, floor wider than sheet) fail with code and field in Python and through CLI and MCP |
| The fabricator can review the package without reconstructing intent | **Not met: needs a shop.** The package states units, faces, layers, operations, and what is missing | P0-03 shop review is blocked |

## Completed slices

| Slice | What works | How it was verified | What was not verified |
| --- | --- | --- | --- |
| 1. P0-03 export spike | Findings on what STEP, DXF, and GLB carry (`docs/research/p0-03-cad-export-spike.md`); ADR-016 convention | Spike script re-opened each export with an independent reader | Shop acceptance of anything; CAM import |
| 2. Foundations and contracts (P1-01, P1-02) | pnpm and uv workspaces, `justfile`, Apache-2.0, 13 canonical schemas, TS bindings and generated types, Python validation | Vitest and pytest accept 4 and reject 8 identical fixtures; both reproduce 30 canonical-hash vectors byte for byte; drift check in `just check` | Install on any platform but macOS arm64 |
| 3. Catalog and compiler (P1-04 to P1-08) | Reference template, profiles, and the Python compiler: parts, joint module, checks, STEP/DXF/GLB, BOM, hardware, assembly plan, manifest, provenance, re-open verification | 25 pytest tests: source cut list reproduced; source's own width/thickness perturbation (1562 mm floor) reproduced; rejects; tamper refusal; round-trips; dimension change; separate-process reproducibility | DXF byte identity (semantic only); any physical fit; shop review |
| 4. Domain, repository, SDK, CLI, MCP (P1-03, P1-09, P1-10) | Domain commands, local repository with lock and recovery, contract tests, SDK, CLI, stdio MCP | Repository contract (7) and recovery (4) tests; domain tests with a fake compiler (6, labelled); CLI e2e (4) re-reads state from disk in separate processes and re-opens exports with both verifiers; MCP e2e (2) through the official client, cross-checked against the CLI | Concurrent writers on a network drive; Windows/Linux file semantics |
| 6. ADR-019 decisions applied | `depth` is the overall footprint of the static carcass (default 629, floor and sides `depth - ply`); rails and stud doublers confirmed as mechanism parts; `SPEC.md` §4.6 and §29.5 corrected | Source arithmetic checked first: 650 = back 18 + floor 611 + gap 3 + apron 18, and BUILD.md puts the fixed front at y = 629. New pytest pins the decomposition and that a 19 mm measurement takes depth from the floor (610), not the footprint. `just test` passes; the cut list is unchanged at the default; the earlier local `out/reference-desk` project refused to build with `CATALOG_HASH_MISMATCH` and was rebuilt with `just build-reference` | Any physical check of the 629 mm footprint against the founder's room |
| 5. Quickstart and gate (P1-11) | README setup and quickstart, `just build-reference`, `just verify-artifacts` | `git clone` of this branch into a fresh directory, then the README verbatim: `just setup` from the lockfiles, the six quickstart commands, `just build-reference`, `just verify-artifacts`, and `just test` all pass. That run caught Biome scanning the quickstart's output, now fixed | A second person; a second machine; a cold install (the pnpm store and uv cache were already warm) |
| 7. Windows local execution repairs (W0–W1) | Native Windows `just` PowerShell recipes alongside unchanged Unix recipes, default `win32` `.venv\Scripts\python.exe` resolution in `LocalCadCompiler` and e2e suites (preserving `MYCUTS_PYTHON`), `fileURLToPath` contract output path, explicit UTF-8 reads/writes in Python tests, and LF `.gitattributes` rule preserving byte-exact reference inputs | Baseline failures measured first at `d75cb89` with cold isolated pnpm store (145 pkgs) and uv wheel cache (72 pkgs). Verified on Windows 11 x64 (`Node 24.14.1`, `pnpm 10.33.1`, `uv 0.13.7`, `Python 3.12.16`, `just 1.59.0`) including a fresh detached clone in a spaced NTFS path with `core.autocrlf=true`: `just setup`, `just check`, `just test`, `just build-reference`, `just verify-artifacts`, and `just licenses` | Re-running this candidate on macOS arm64; Linux; cold uv CPython 3.12 interpreter download (interpreter was warm); physical or shop review |
| 8. Python artifact verifier exit status (W2a) | `python -m fabrication verify --package <dir>` returns exit status `1` whenever any geometry round-trip or table-reconciliation check fails (`ok: false`), matching the TypeScript verifier's nonzero failure contract | Reproduced baseline `ok: false` with exit `0` on readable copied packages (modified `bom.csv` and swapped DXFs); verified valid (`0`, `ok: true`) and semantically invalid (`1`, `ok: false`) packages in fresh subprocesses via `test_verify_cli_exits_nonzero_when_readable_package_has_semantic_mismatch`, `cli.e2e.test.ts`, and `just verify-artifacts` | Shop review of DXF/STEP conventions |
| 9. CI workflow `setup-uv` action pin (W2b) | `.github/workflows/ci.yml` pins `astral-sh/setup-uv@v10.3.3` (`68559e99cc807c1eb7e9238fd43a15bba460eec2`) in place of nonexistent bare `v10`, keeping all macOS recipe commands (`just setup`, `just test`, `just build-reference`, `just verify-artifacts`, `just licenses`) unchanged | Read-only `git ls-remote` confirmed bare `v10` is absent upstream while `v10.3.3`, `actions/checkout@v7`, `pnpm/action-setup@v6`, `actions/setup-node@v7`, `extractions/setup-just@v4`, `uv` `0.7.8`, and `just` `1.46.0` all resolve | Hosted GitHub Actions macOS execution (Actions credits exhausted; no push authorized) |
| 10. Shop review brief alignment and Windows setup docs (W3) | `docs/operations/p0-03-shop-review.md` matches the rebuilt 19-file reference package (four unique 18 mm sheet-part definitions / five plywood pieces, one solid-wood cleat, four DXFs, five STEPs, `design-spec.json`, and two 60 mm rear-ledge through holes); `README.md` records the tested Windows 11 x64 setup alongside macOS arm64; `just shop-bundle` builds the local bundle in `out/shop-review` | Rebuilt `out/shop-review` locally via `just shop-bundle`, verified all 19 files in `out/shop-review/manufacturing-package` with both TS (`mycuts verify`) and Python (`fabrication verify`) verifiers, and confirmed `REVIEW-REQUEST.md` matches `docs/operations/p0-03-shop-review.md` byte-for-byte | Sending the bundle to a shop (requires founder authorization per §29.1); shop review responses |
| 11. First-use MCP registration and unified package verification | `mycuts mcp-config <dir> [--client json\|claude\|codex] [--name <name>]` emits platform-resolved stdio configs (escaping Windows spaces/backslashes and forwarding `MYCUTS_PYTHON` / `MYCUTS_CAD_ENGINE`); `apps/mcp/src/main.ts` handles `--help` cleanly; `LocalCadCompiler.verify`, `verifyPackageDir`, `mycuts verify`, and a new read-only `verify_manufacturing_package` MCP tool run manifest/schema/provenance checks plus independent Python STEP/DXF/GLB/BOM/hardware/assembly round-trips by default (`--hashes-only` optional on CLI) while printing `orderable: no`, missing documents, and `statusStatement`; `README.md` documents tested Claude Code, Codex CLI, and JSON registration and first-use caveats | Exercised verbatim on Windows 11 x64 (`Node 24.14.1`, `Python 3.12.16`): Claude Code `2.1.328` with isolated `CLAUDE_CONFIG_DIR` (`claude mcp add-json` + `claude mcp get mycuts` -> `✔ Connected` on spaced path), Codex CLI `0.170.0` with isolated `CODEX_HOME` (`codex mcp get mycuts --json`), official MCP SDK client launched from emitted `mcp-config` JSON across all 14 tools, fresh-process CLI/Python cross-checks (`buildKey` `249e9858…` matched CLI parity), 3 corruption checks (raw DXF tamper, re-hashed DXF tamper bypassing `--hashes-only` but caught by default CLI and MCP verify, and qualification-gate tamper), plus `just check`, `just test`, `just build-reference`, `just verify-artifacts`, and `just licenses` | Interactive paid LLM turn through Claude Code/Codex (no API spend authorized); macOS arm64 and Linux re-execution; independent human README reproduction; shop review or physical qualification |
| 12. Release v0.1.0 hardening, dogbone CNC joinery, maker outputs, and 3D viewer | Hardened symlink/junction containment (`realpathSync`), RFC TOML escaping, standalone Python manifest/qualification verification, verbatim `CERN-OHL-P-2.0` (`LICENSE-HARDWARE`), 3-OS CI matrix, `CONTRIBUTING.md`, `SECURITY.md`, public-hygiene test; added `joint.tab-and-slot-dogbone@0.1.0` (ADR-021) + `riser.monitor.v1@0.1.0` with 2-piece CNC Fit Test Coupon; added DXF v0.2.0 coordinate/extent verification & STEP B-rep void probing with `0.1.0` backward compatibility; added 2D MaxRects nesting estimate (`sheet-estimate.svg`), dimensioned per-part SVGs, experimental Shaper Origin SVGs, deterministic XSS-safe zero-CDN 3D viewer (`viewer.html`, `part-map.json`, `mycuts view`), multi-client `mcp-config` (`cursor`, `claude-desktop`, `claude-code`, `--portable`), explicit `mycuts setup`, bundled wheel schemas (`mycuts-cad-engine`), `Dockerfile`, and real rendered gallery (`docs/gallery/`) | Full local CI verification on Windows 11 x64 (`just check`, `just test`, `just build-reference`, `just verify-artifacts`, `just shop-bundle`, `just licenses`, `pnpm run build`, standalone wheel install outside repo, and `mycuts view` loopback HTTP smoke check on port 8731) | Hosted 3-OS GitHub Actions CI run on push; physical CNC test cut of the fit coupon and riser; shop review and physical qualification |
| 13. Cuttable riser files and the public playground | ADR-022: bit reach check on every contour, reliefs sized from the bit, 0.1 mm clearance per side, vertical leg grain, four-slot coupon, stock thickness window. ADR-023: DXF convention `0.3.0` with closed polylines, nested sheet and coupon DXFs spaced for the bit, contour-level DXF-to-STEP comparison, builds refused on failed geometry, export, or reach checks. `riser.monitor.v1@0.2.0` replaces the unpublished `0.1.0`. Viewer rewritten as `export/viewer.html`; showcase built from three CLI exports; Pages workflow; developer preview README | Windows 11 x64, 2026-12-24: every part of `just check` and `just test` (50 vitest, 80 fast pytest, 19 CAD, 7 CLI and MCP end-to-end), `pnpm run build` with the packed tarball started from outside the repository, a Python wheel build, the `build-reference` and `verify-artifacts` steps in a scratch folder, and `just showcase` plus `just showcase-check` in Chrome at 1440 × 900, 390 × 844, 375 × 667, and 844 × 390, and without WebGL. Claude Code and Codex registered the server from temporary configurations | Opening the DXFs in a CAM program; the coupon and the riser cut; hosted CI and Pages runs; a real phone; the joint review |
| 14. Landing page in front of the kit explorer | ADR-024: `apps/landing`, a static React page at the site root. It shapes a riser from words or sizes, shows it apart or in a box that opens, offers plans, flat pack, and separate assembly, saves a brief, a quote request, and a four-page PDF guide for the current size, and explains pricing, local setup, and MCP. The explorer moved to `kits/`; its old links are forwarded, and ZIP, sample, and schema addresses are unchanged. Cut lists now round as the compiler does | Windows 11 x64, 2026-12-24: every part of `just check` and `just test`; two custom kits built through the CLI with the settings from the page's own brief, exported, and re-read to match its cut list; `just showcase` and `just showcase-check` in Chrome. The landing check ran at 1440 × 900 and 390 × 844 under `/mycuts/`, and at 320 × 568 with reduced motion at a domain root. It re-opened the downloaded PDF and the ZIPs' first bytes, and compared both sample cut lists with the compiled packages | The published Pages site; a real phone; Safari and Firefox; a screen reader; anything physical |

A slice is listed here only when it satisfies all six conditions in `SPEC.md` §29.3. Record the
verification that was actually run, not the one that was intended.

## Working, substituted, assumed

**Working** (implemented and verified per §29.3): slices 1–6 through the CLI and the MCP server
on macOS arm64 (`d75cb892962990476d861a2177bdfcb271ca8e49` baseline), and slices 7–11 locally
on Windows x64 (`Node 24.14.1`, `Python 3.12.16`). Keep the two platform records distinct: macOS
candidate re-execution has not been run on this Windows host.

**Test substitutes** (named as such in code):

- `FakeCompilerForTests` and `MemoryRepositoryForTests` in `packages/domain/tests`, used only by
  the fast domain suite. The real compiler and repository are covered by the CAD, contract,
  recovery, and end-to-end suites.
- `contract.fixture` template and material IDs inside the repository contract suite.

**Unverified assumptions:**

- The source's assembly sequence was read correctly where it is terse: "4 to side/back" as two
  per side, "add 2 side braces" as one ledge-to-side brace per side, side-to-floor brace
  positions as offsets from back and front, and cable-opening centres at width/4 and 3·width/4
  (ADR-018).
- The nominal 4 x 8 ft sheet is the stock size for the sheet-fit check.
- The 600 kg/m3 density in mass estimates is the source's own assumption.

## Blockers

| Blocker | Blocks | What would resolve it | Raised |
| --- | --- | --- | --- |
| The riser joint is not reviewed, and `SPEC.md` §29.5 puts the riser after the desk | Cutting the coupon or the riser, buying stock, and the launch film | A recorded founder decision to cut the riser first, and a review of ADR-021 and ADR-022 by the founder and an experienced furniture professional | 2026-12-24 |
| Measured stock thickness and material properties unknown | Thickness-sensitive fits, qualification envelope; the `material.measured-thickness` check | Physical measurement of actual stock, recorded with `--measured-thickness-mm` | 2026-11-02 |
| No founder or professional review of the ported joint | P2-01 and everything physical | Review of ADR-018, per condition 5 in `SPEC.md` §29.5 | 2026-11-02 |
| No monitor support on the static carcass | Any monitor arrangement on the static desk | Load-path review under P0-02: a clamp-mounted arm puts a concentrated clamping load on an 18 mm plywood edge, and whether a clamp zone needs local reinforcement is for the furniture professional. Belongs with §4.2 monitor-clamp zones and the §4.7 accessory interface. Nothing is invented meanwhile (ADR-019) | 2026-11-02 |
| P0-03 shop review of the package and DXF convention | P0-03 acceptance; fabricator criterion of the §26.3 gate; the `machining.hole-edge-distance` and `machining.tolerances` checks | The review request and its question set are ready in `docs/operations/p0-03-shop-review.md`; `just shop-bundle` assembles what to send. Sending it needs the founder's authorization (§29.1) | 2026-11-02 |
| Second person reproducing the sample | §26.3 reproduction criterion | Someone else follows the README on their machine | 2026-11-02 |
| Frame not selected or measured | `support.frame-interface`; work-surface height; attachment step | Measure a specific frame | 2026-11-02 |
| Bracket hole pattern and screws unselected | Screw counts and lengths; `fit.*` checks | Select and measure an exact brace and screw | 2026-11-02 |
| Hinge capacity, gas spring force curve, lock-open hardware unresolved | The mechanism variant only | Hardware selection and review; out of scope for the first template per ADR-014 | 2026-11-02 |
| No self-supporting variant exists; the source has no legs | A complete managed kit, per §18.1 | Design work under P0-02; the frame-mounted variant is unaffected | 2026-11-02 |
| Assembly sequence expects drilling, which §13.3 forbids for a paid kit | Kit-ready assembly; `assembly.no-customer-drilling` fails | Factory-installed fittings derived by the joint module; a design change | 2026-11-02 |
| Cloudflare account and model credential unavailable | The non-local part of P0-04 | Founder provisions them when Phase 3 begins | 2026-11-02 |
| P0-04 local stub-model spike not started | Early evidence on Pi reconnect and replay | Held outside the 2026-11-18 `W0`–`W3` authorization; needs a fresh explicit go-ahead. Start from ADR-013 when authorized | 2026-11-02 |
| Hosted GitHub Actions CI run failed at setup and credits are exhausted | Hosted macOS runner evidence for `.github/workflows/ci.yml` | Historical push run `41689853908` on `d75cb89` failed before repository steps because bare `astral-sh/setup-uv@v10` does not exist upstream (`W2` pins a valid release tag locally); GitHub Actions credits are currently exhausted, so hosted macOS CI remains unverified until funded and pushed with authorization | 2026-11-02 |
| OpenCascade and bundled native libraries not declared by OCP wheel metadata | Distributing a container image or bundled binaries | `cadquery-ocp-novtk` declares Apache-2.0 in Python metadata (`bd_materials` and `ocpsvg` report `UNKNOWN`), while bundling 77 native libraries on macOS arm64 (`libTK*`, etc.) and 71 `.dll`s on Windows x64 (`TK*.dll`, `FreeImage`, `raw`/LibRaw, `OpenEXR`, `freetype`, `msvcp140`, `vcomp140`, etc.). Review upstream native licenses before distribution. Production JS dependencies (`just licenses`: MIT, ISC, BSD-2/3-Clause) are permissive | 2026-11-02 |
| CAD asset and documentation licenses undecided | Public distribution of the template's design assets | Founder decision (§24.3); `NOTICE` says so | 2026-11-02 |

The joint strategy is not a blocker: it is ported from the founder's existing design per
ADR-014 and ADR-018, under the six conditions in `SPEC.md` §29.5. The review in condition 5 is
the blocker, and it bites at P2-01, not before.

## Reference inputs

Imported under `docs/reference/transformer-desk/`, with provenance and hashes in its README.
`SPEC.md` §4.5 and §4.6 record what carries into the template and what does not. The compiler
reproduces the source cut list for every part it generates. Nothing executes `build.py`.

## Assumptions in force

| Assumption | Where it is isolated | Replaced by |
| --- | --- | --- |
| Ported joint: butt joints with face-mounted braces, drilled at assembly | `services/cad-engine/src/fabrication/joints/butt_corner_brace.py` and the template manifest (ADR-018) | P0-02 selection and condition-5 review; factory fittings for a kit |
| DXF layer convention `mycuts.dxf-operations@0.1.0`, no cutter compensation | `export/settings.py`, `export/geometry_files.py` (ADR-016) | A shop's accepted convention |
| Node 24 / Python 3.12 / pinned CAD stack, macOS arm64 only tested | `.node-version`, `pyproject.toml`, lockfiles (ADR-015) | A tested installation matrix |
| `https://christenjacquottet.github.io/mycuts/schemas/` schema IDs | Every `$id` (ADR-017) | Custom domain if adopted later (GitHub Pages serves schemas live under `/schemas/`) |
| NOTICE copyright holder "the mycuts contributors" | `NOTICE` | Founder's choice of holder (founder or venture) |

## How to resume

1. `just setup`, then `just test` (about a minute). Everything should pass.
2. Read the blockers above; most need the founder.
3. Do not start Phase 3 without new authorization (§29.1, §29.5).

## Status honesty

Every claim in this file is one of:

- **Working**: implemented and verified per §29.3.
- **Test substitute**: a fake, fixture, or stub standing in for a real dependency.
- **Unverified assumption**: believed but not demonstrated.

Label which one applies. Never describe a test substitute as working software, and never infer
physical qualification from a software check.
