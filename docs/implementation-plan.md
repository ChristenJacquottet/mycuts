# Implementation plan

The persistent record of implementation work, per `SPEC.md` §29.1. An interrupted run must be
resumable from this file and the repository alone, by an agent with no memory of earlier work.

Update it at the end of every slice, before starting the next one.

## Current phase

Phase 1, per `SPEC.md` §26.3, with the P0-03 software spike done. Scope is frozen by §29.2, and
the authorized run ends at the Phase 1 gate per §29.1.

## Next step

The software side of the §26.3 gate is met (see "Phase 1 gate" below). The run stops here and
reports, per §29.1; Phase 3 is not started. What remains for the gate needs people, not code:
another person reproducing the sample, and a fabricator reviewing the package. The next
software step, when authorized, is P0-04's local stub-model spike (not started; see Blockers).
The ADR-019 questions are answered (slice 6).

## Phase 1 gate (§26.3 exit criteria)

| Criterion | State | Evidence |
| --- | --- | --- |
| Full local workflow passes on the declared environment | **Met** on macOS arm64 | `just test`: CLI and MCP end-to-end suites configure, build, inspect, validate, and export; `just build-reference` and `just verify-artifacts` |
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

A slice is listed here only when it satisfies all six conditions in `SPEC.md` §29.3. Record the
verification that was actually run, not the one that was intended.

## Working, substituted, assumed

**Working** (implemented and verified per §29.3): everything in the slices table, through the
CLI and the MCP server, on macOS arm64.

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
| P0-04 local stub-model spike not started | Early evidence on Pi reconnect and replay | In scope and unblocked; deprioritized behind the Phase 1 gate. Start from ADR-013 | 2026-11-02 |
| CI workflow never run | Evidence that `.github/workflows/ci.yml` works on GitHub's macOS runner | The founder pushes the branch to the designated remote; this run did not push (§29.1) | 2026-11-02 |
| OpenCascade license not declared by the OCP wheel | Distributing a container image or bundled binaries | `cadquery-ocp-novtk` declares Apache-2.0 but bundles 77 native libraries, including OpenCascade 8.0.1 (`libTK*`). Review OpenCascade's upstream license and the other bundled libraries before distribution. JS dependencies (MIT 81, ISC 7, BSD 3) and Python metadata are otherwise permissive (`just licenses`) | 2026-11-02 |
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
| `https://mycuts.invalid/schemas/` schema IDs | Every `$id` (ADR-017) | A real domain when the project has one |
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
