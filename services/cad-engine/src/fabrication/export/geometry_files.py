"""STEP per part, DXF per sheet part, DXF per nested sheet, and one preview GLB (P0-03 established
what each format carries; ADR-016 fixes the DXF convention). STEP and GLB use build123d's
exporters; DXF is written directly with ezdxf, the library build123d uses, so the file is produced
in one pass."""

import math
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import ezdxf
from build123d import (
    Axis,
    Compound,
    Edge,
    Face,
    GeomType,
    Solid,
    Unit,
    export_gltf,
    export_step,
)
from ezdxf import units

from fabrication.composition import PartDefinition
from fabrication.export.dxf_reader import read_drawing
from fabrication.export.nesting import SheetFile, SheetLayout
from fabrication.export.settings import (
    EXPORT_SETTINGS,
    GLTF_ROOT,
    INSIDE_PROFILE_LAYER,
    OUTLINE_LAYER,
    STOCK_LAYER,
    pocket_layer,
)
from fabrication.geometry.contours import JOIN_TOLERANCE_MM, Contour, Segment, closed
from fabrication.geometry.parts import cutout_face, slot_face


def write_step(solid: Solid, path: Path) -> None:
    export_step(solid, path, unit=Unit.MM, timestamp=EXPORT_SETTINGS["stepTimestamp"])


def _segment(edge: Edge) -> Segment:
    """A straight or circular kernel edge as a line or true arc; arcs are never densified."""
    start, end = edge.start_point(), edge.end_point()
    p0, p1 = (start.X, start.Y), (end.X, end.Y)
    if edge.geom_type == GeomType.LINE:
        return Segment(p0, p1)
    if edge.geom_type != GeomType.CIRCLE or edge.is_closed:
        raise ValueError(
            f"Unsupported outline edge {edge.geom_type}; ADR-016 allows lines and arcs"
        )
    middle = edge.position_at(0.5)
    (cx, cy), radius = (edge.arc_center.X, edge.arc_center.Y), edge.radius
    a0, a1, am = (math.atan2(y - cy, x - cx) for x, y in (p0, p1, (middle.X, middle.Y)))
    sweep = (a1 - a0) % math.tau
    if (am - a0) % math.tau > sweep:
        sweep -= math.tau
    if abs(abs(sweep) * radius - edge.length) > JOIN_TOLERANCE_MM:
        raise ValueError("An outline arc does not match its kernel edge")
    return Segment(p0, p1, math.tan(sweep / 4.0))


def _contour(edges: Iterable[Edge]) -> Contour:
    """Joins a wire's edges, which may each run in either direction, into one closed loop."""
    pending = [_segment(e) for e in edges]
    if len(pending) > 1 and not any(
        math.dist(pending[0].end, p) <= JOIN_TOLERANCE_MM
        for p in (pending[1].start, pending[1].end)
    ):
        pending[0] = pending[0].reversed()
    joined = pending[:1]
    for s in pending[1:]:
        here = joined[-1].end
        joined.append(s if math.dist(s.start, here) <= math.dist(s.end, here) else s.reversed())
    return closed(joined).counter_clockwise()


def _face_b(solid: Solid) -> Face:
    """The bottom face, picked by area so a blind cavity never stands in for the outline."""
    bottom = [f for f in solid.faces() if abs(f.center().Z) < 1e-4]
    return max(bottom, key=lambda f: f.area) if bottom else solid.faces().sort_by(Axis.Z)[0]


def face_b_loops(solid: Solid) -> tuple[Contour, list[Contour]]:
    """The outline and every opening on face B except round holes, read from the solid itself."""
    face = _face_b(solid)
    openings = [w.order_edges() for w in face.inner_wires()]
    return (
        _contour(face.outer_wire().order_edges()),
        [_contour(edges) for edges in openings if len(edges) > 1],
    )


def part_contours(solid: Solid, part: PartDefinition | None) -> list[tuple[str, Contour]]:
    """Every contour the router cuts, with its layer: the outline first, then slots and cutouts."""
    contours = [(OUTLINE_LAYER, _contour(_face_b(solid).outer_wire().order_edges()))]
    if part is not None:
        for slot in part.slots:
            layer = (
                INSIDE_PROFILE_LAYER
                if slot.through
                else pocket_layer(slot.depth_mm or 0.0, slot.face)
            )
            contours.append((layer, _contour(slot_face(slot).outer_wire().order_edges())))
        for cutout in part.cutouts:
            wire = cutout_face(cutout).outer_wire()
            contours.append((INSIDE_PROFILE_LAYER, _contour(wire.order_edges())))
    return contours


def _write_drawing(
    path: Path, identity: dict[str, str], layers: list[str], draw: Callable[[Any], None]
) -> None:
    """One millimetre DXF. Identity travels in header custom properties, never as drawn text on a
    production layer. ezdxf's fixed metadata keeps identical inputs semantically identical."""
    previous = ezdxf.options.write_fixed_meta_data_for_testing
    ezdxf.options.write_fixed_meta_data_for_testing = True
    try:
        doc = ezdxf.new(EXPORT_SETTINGS["dxfVersion"], units=units.MM)
        doc.header["$MEASUREMENT"] = 1
        for key, value in identity.items():
            doc.header.custom_vars.append(key, value)
        for layer in layers:
            doc.layers.add(layer)
        draw(doc.modelspace())
        doc.saveas(path)
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = previous


def _add_contour(msp: Any, contour: Contour, layer: str) -> None:
    msp.add_lwpolyline(contour.points(), format="xyb", close=True, dxfattribs={"layer": layer})


def write_dxf(
    solid: Solid,
    operations: list[dict[str, Any]],
    identity: dict[str, str],
    path: Path,
    part: PartDefinition | None = None,
) -> None:
    """Production geometry only, drawn in part-local XY as seen from face A. Each contour is one
    closed LWPOLYLINE whose arcs are bulges; drilled holes are CIRCLEs."""

    def draw(msp: Any) -> None:
        for layer, contour in part_contours(solid, part):
            _add_contour(msp, contour, layer)
        for op in operations:
            if op["type"] == "drill":
                msp.add_circle(
                    tuple(op["centerMm"]),
                    op["diameterMm"] / 2,
                    dxfattribs={"layer": op["dxfLayer"]},
                )

    others = sorted({op["dxfLayer"] for op in operations if op["dxfLayer"] != OUTLINE_LAYER})
    _write_drawing(path, identity, [OUTLINE_LAYER, *others], draw)


def write_sheet_dxf(
    layout: SheetLayout, file: SheetFile, identity: dict[str, str], path: Path
) -> None:
    """One nested sheet, y up, with the sheet's lower-left corner at the origin. Geometry is copied
    from the part DXFs already on disk, so a sheet cannot disagree with its parts."""
    sources = {
        p.item.part_id: read_drawing(p.item.dxf_path, joined_only=True)
        for p in file.placements
        if p.item.dxf_path is not None
    }

    def draw(msp: Any) -> None:
        length, width = layout.sheet.length_mm, layout.sheet.width_mm
        msp.add_lwpolyline(
            [(0, 0), (length, 0), (length, width), (0, width)],
            close=True,
            dxfattribs={"layer": STOCK_LAYER},
        )
        for p in file.placements:
            source = sources[p.item.part_id]
            for layer, contours in source.contours.items():
                for contour in contours:
                    _add_contour(msp, p.place(contour), layer)
            for hole in source.holes:
                msp.add_circle(
                    p.locate((hole.x, hole.y)), hole.radius, dxfattribs={"layer": hole.layer}
                )

    cut_layers = {
        layer for s in sources.values() for layer in (*s.contours, *(h.layer for h in s.holes))
    }
    _write_drawing(path, identity, [STOCK_LAYER, *sorted(cut_layers)], draw)


def write_glb(instances: list[Solid], path: Path) -> None:
    assembly = Compound(children=instances)
    assembly.label = GLTF_ROOT
    gltf = EXPORT_SETTINGS["gltf"]
    export_gltf(
        assembly,
        path,
        unit=Unit.MM,
        binary=True,
        linear_deflection=gltf["linearDeflectionMm"],
        angular_deflection=gltf["angularDeflectionRad"],
    )
