"""P0-03 spike: what build123d's exporters faithfully carry for one representative panel."""
import hashlib, json, struct, sys
from pathlib import Path
from build123d import (Box, Cylinder, Pos, Location, Compound, Axis, Plane, Unit, ExportDXF, LineType,
                       export_step, export_gltf, import_step, Face, Wire, Edge, Rectangle, Circle, Sketch)
import ezdxf
ezdxf.options.write_fixed_meta_data_for_testing = True

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
L, W, T = 611.0, 125.0, 18.0
# Side panel with one through hole (d=8) and one blind pilot (d=3, 10 deep) from the A face.
from build123d import Align
panel = Box(L, W, T, align=(Align.MIN,)*3)
through = Pos(70, 40, T/2) * Cylinder(4, T)
blind = Pos(70, 85, T - 5) * Cylinder(1.5, 10)
part = panel - through - blind
part.label = "side-left"
print("volume", part.volume, "bbox", part.bounding_box())

# STEP, twice with a fixed timestamp for byte identity.
for n in (1, 2):
    export_step(part, out / f"side-{n}.step", unit=Unit.MM, timestamp="2026-01-01T00:00:00")
h = [hashlib.sha256((out / f"side-{n}.step").read_bytes()).hexdigest() for n in (1, 2)]
print("step byte-identical:", h[0] == h[1])
txt = (out / "side-1.step").read_text()
print("step has side-left name:", "side-left" in txt, "| SI_UNIT MILLI:", ".MILLI." in txt)
back = import_step(out / "side-1.step")
print("step reimport volume", back.volume, "bbox", back.bounding_box())

# DXF: outline from the bottom face (face B, z=0), plus operation layers.
outline_face = part.faces().sort_by(Axis.Z)[0]
outer = outline_face.outer_wire()
dxf = ExportDXF(unit=Unit.MM)
dxf.add_layer("CUT_OUTSIDE")
dxf.add_layer("DRILL_THROUGH_D8")
dxf.add_layer("DRILL_BLIND_D3_DEPTH10_FACE-A")
dxf.add_shape(outer, layer="CUT_OUTSIDE")
for w in outline_face.inner_wires():
    dxf.add_shape(w, layer="DRILL_THROUGH_D8")
dxf.add_shape(Edge.make_circle(1.5, Plane.XY.offset(0).move(Location((70, 85, 0)))), layer="DRILL_BLIND_D3_DEPTH10_FACE-A")
dxf.write(out / "side.dxf")

doc = ezdxf.readfile(out / "side.dxf")
print("dxf $INSUNITS", doc.header.get("$INSUNITS"), "$MEASUREMENT", doc.header.get("$MEASUREMENT"))
msp = doc.modelspace()
for e in msp:
    d = {"type": e.dxftype(), "layer": e.dxf.layer}
    if e.dxftype() == "CIRCLE": d.update(r=e.dxf.radius, c=tuple(round(v, 3) for v in e.dxf.center))
    if e.dxftype() == "LINE": d.update(s=tuple(round(v, 3) for v in e.dxf.start), e=tuple(round(v, 3) for v in e.dxf.end))
    if e.dxftype() == "LWPOLYLINE": d.update(n=len(e), closed=e.closed)
    print(" ", d)
from ezdxf import bbox
print("dxf extents", bbox.extents(msp))
dxf.write(out / "side-2.dxf")
print("dxf byte-identical:", (out/"side.dxf").read_bytes() == (out/"side-2.dxf").read_bytes())

# GLB: what transform does export_gltf apply?
export_gltf(part, out / "side.glb", unit=Unit.MM, binary=True)
blob = (out / "side.glb").read_bytes()
jl = struct.unpack("<I", blob[12:16])[0]
gj = json.loads(blob[20:20+jl])
print("gltf nodes", [(n.get("name"), n.get("matrix"), n.get("rotation"), n.get("scale")) for n in gj["nodes"]])
print("gltf accessor POSITION min/max", [(a.get("min"), a.get("max")) for a in gj["accessors"] if a.get("min") and len(a["min"]) == 3][:1])
import trimesh
s = trimesh.load(out / "side.glb")
print("trimesh extents (glb)", s.extents)
export_gltf(part, out / "side-2.glb", unit=Unit.MM, binary=True)
print("glb byte-identical:", blob == (out/"side-2.glb").read_bytes())

a = Box(100,50,18,align=(Align.MIN,)*3); a.label="part-a"
b = Pos(0,0,18)*Box(100,50,18,align=(Align.MIN,)*3); b.label="part-b"
asm = Compound(children=[a,b]); asm.label="assembly"
export_gltf(asm, out/"asm.glb", unit=Unit.MM, binary=True)
blob=(out/"asm.glb").read_bytes(); jl=struct.unpack("<I", blob[12:16])[0]; gj=json.loads(blob[20:20+jl])
print("asm nodes", [(n.get("name"), n.get("children"), n.get("mesh"), n.get("rotation"), n.get("translation")) for n in gj["nodes"]])
print("asm scenes", gj["scenes"], "meshes", len(gj["meshes"]), [m.get("name") for m in gj["meshes"]])
print("ExportDXF attrs", [a for a in vars(ExportDXF(unit=Unit.MM)) ])
