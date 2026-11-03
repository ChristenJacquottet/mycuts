# Reference: transformer desk

Imported reference material from the founder's `transformer-desk-windows` project, which
`SPEC.md` §4.5 names as the source of the reference family and ADR-014 records the decision for.

**These files are inputs, not product.** Nothing here is implemented, qualified, orderable, or
owned by this repository's build. They are here so an implementation agent can read the real
parameters, part set, and hardware vocabulary instead of inventing them.

## Provenance

Transferred 2026-11-02 from `desktop-6tb7oim` over Taildrop, unmodified. Verify with
`shasum -a 256`:

| File | SHA-256 | Source path in the original project |
| --- | --- | --- |
| `build.py` | `113e3dbf47b25da74c2ab59a42b3379293759466dbb94a6ea82acc26edde0c40` | `cad/build.py` |
| `verification.json` | `d671d3564f916f8f508ae4c6a6507ebeb781d1c2dd4a9fdcee59a90f2f980fa4` | `checks/verification.json` |
| `bill-of-materials.csv` | `ad3136590a90339bc337047143429eb78dc20254c763e870f57ba9ef17ffb12b` | `bom/bill-of-materials.csv` |
| `store-cut-list.csv` | `9ad371afbdfeb194a780dfebb885da0712d3aa2d18f96a01682af11d000bf137` | `cutlist/store-cut-list.csv` |
| `sheet-layout.svg` | `f0e4957d86fe2b20c139b8bdacc9546ff93d027eee80be9732be4352d602dad8` | `cutlist/sheet-layout.svg` |
| `BUILD.md` | `1e57e4633b41956eb385a3c16305e545e1d54d3c973094841503d31a30a33923` | `docs/BUILD.md` |

The FreeCAD documents themselves, the TechDraw sheets, the mechanism sweep, and the vendored
FreeCAD runtime stay in the original project. Ask for them if a slice needs them.

## What each file is for

| File | Use |
| --- | --- |
| `build.py` | The parameter contract. `PARAMS` carries a name, a value with units, and a provenance note per entry; `DERIVED` carries the expressions between them. This is the shape `DesignSpec.parameters` should take. |
| `store-cut-list.csv` | Nine unique part definitions across two sheets, with quantity, thickness, and both metric and imperial dimensions. The Phase 1 part set. |
| `bill-of-materials.csv` | The hardware vocabulary, and a working example of `price_status`: observed prices carry a date and a URL, everything else is labeled an allowance. §10.2 and §18.4 want exactly this separation. |
| `verification.json` | What an honest check report looks like, including `exclusions` and `unresolved` arrays and a status that refuses to claim certification. Useful as a model for §12.2. |
| `sheet-layout.svg` | A material-use estimate, not a production layout. ADR-008 keeps nesting with the fabricator. |
| `BUILD.md` | The assembly sequence and the hardware conditions. Read it before assuming anything about support, loads, or ordering. |

## Status of the source, in its own words

The source reports geometry checked and structure explicitly not certified. It leaves the
monitor envelope and mass, the frame attachment and minimum height, the hinge load capacity, and
the gas spring force curve and lock-open hardware unresolved. Carry those over as required
unknowns per §9.2 and condition 6 of §29.5. Do not default them.

`build.py` is FreeCAD code and is not executed by anything in this repository. The compiler uses
build123d per ADR-003; this is geometry to port, not a runtime dependency.

## Two things that are easy to miss

**The design has no legs.** It is a carcass that bolts to a separately purchased used electric
standing-desk frame, which the bill of materials explicitly excludes. A self-supporting variant
is new design work, not something to lift from here. §4.6 records how that splits.

**The assembly sequence expects drilling.** That is appropriate for the founder's own build and
incompatible with §13.3, which forbids a paid kit customer from cutting, drilling, or sanding.
The kit version needs factory-installed fittings, which is a design change rather than a
documentation one.
