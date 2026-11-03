# P0-03: CAD export feasibility spike

- **Date:** 2026-11-02
- **Work package:** P0-03, `SPEC.md` §26.2 and §29.6
- **Status:** Software half done. Shop review, the acceptance evidence P0-03 names, is blocked:
  it needs a supplier contact, which §29.1 does not authorize.

## Question

What can build123d's exporters faithfully carry for one representative panel, so the compiler
is designed around what a DXF, STEP, and GLB actually hold rather than what we hope they hold?

## Method

`p0-03-spike.py` in this directory builds the reference fixed side (611 × 125 × 18 mm, from
`docs/reference/transformer-desk/store-cut-list.csv`) with one through hole and one blind pilot,
exports STEP, DXF, and GLB, then re-opens each with an independent reader (build123d's STEP
importer, ezdxf, trimesh). Toolchain: Python 3.12.7, build123d 0.13.0, cadquery-ocp-novtk
8.0.1.1.0, ezdxf 1.4.5, trimesh 5.2.0, macOS arm64.

Run it with `python docs/research/p0-03-spike.py <out-dir>` inside the cad-engine environment.

## Findings

| Question | Observed | Consequence for the compiler |
| --- | --- | --- |
| STEP units | `SI_UNIT(.MILLI.,.METRE.)`; re-imported volume and bounding box equal to the source | STEP is exact interchange; re-import is a cheap round-trip check |
| STEP identity | The shape `label` is written as the product name | Part IDs survive in STEP; the verifier reads them back |
| STEP bytes | Byte-identical across runs when `timestamp` is fixed and each build runs in a fresh process. OCCT numbers assembly occurrences per process, so a second export in the same process differs | Fix the header timestamp and compile in a fresh worker process; build time lives in the build record, not the file |
| DXF units | `$INSUNITS = 4` (mm), `$MEASUREMENT = 1` (metric) | Units are explicit in the file; the verifier asserts both |
| DXF arcs | Circles export as `CIRCLE`, fillets as `ARC`; nothing is densified | §14.2's "preserve arcs" holds with the stock exporter |
| DXF layers | Arbitrary named layers; each shape goes to the layer given | Operations can live on one layer per operation semantics |
| DXF depth and face | A layer holds 2D geometry only; nothing carries depth or which face | Depth, face, and through/blind must be encoded in the layer name **and** a machine-readable operation manifest; the layer name alone is a convention a shop has to accept |
| Blind features | Projecting the B face shows the through hole and omits the blind pilot, as it should | Confirms §14.2: an outline alone cannot describe blind features; each operation is drawn explicitly from the operation list, never from a silhouette |
| DXF identity | `$CUSTOMPROPERTY` header variables round-trip through ezdxf | The part ID travels in the header, not as drawn text on a production layer |
| DXF bytes | Byte-identical in a small process with ezdxf's fixed metadata option; in a full compile, ezdxf orders the OBJECTS section differently between processes (found after the spike) | DXF identity is semantic: the verifier compares units, header identity, and every entity. Hash every issued file; never promise DXF byte identity |
| GLB transform | build123d writes metres (×0.001) and puts a −90° rotation about X on the root node (Z-up to Y-up) | One tested CAD-to-glTF transform, per §9.2. The viewer must not re-apply either |
| GLB identity | Each labelled child becomes a named node with its own mesh; child locations become node translations | Part IDs survive as node names; the verifier maps nodes back to parts |
| GLB bytes | Byte-identical across runs | Hash it like any other artifact |

## What this does not establish

- That any shop accepts the layer convention, the cutter-compensation convention, or the file
  set. That is the P0-03 acceptance evidence and needs a shop. **Blocked.**
- Behaviour under CAM software. Only ezdxf, an independent reader, re-opened the files.
- Anything about the transforming mechanism, which the first template excludes.

## Decision taken from it

ADR-016 records the DXF and operation-manifest convention the compiler uses.
