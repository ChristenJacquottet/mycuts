"""STEP per part, DXF per sheet part, and one preview GLB (P0-03 established what each format
carries; ADR-016 fixes the DXF convention). STEP and GLB use build123d's exporters; DXF is
written directly with ezdxf, the library build123d uses, so the file is produced in one pass."""

import math
from pathlib import Path
from typing import Any

import ezdxf
from build123d import Axis, Compound, Edge, GeomType, Solid, Unit, export_gltf, export_step
from ezdxf import units

from fabrication.composition import PartDefinition
from fabrication.export.settings import (
    EXPORT_SETTINGS,
    GLTF_ROOT,
    INSIDE_PROFILE_LAYER,
    OUTLINE_LAYER,
    pocket_layer,
)
from fabrication.geometry.parts import cutout_face, slot_face


def write_step(solid: Solid, path: Path) -> None:
    export_step(solid, path, unit=Unit.MM, timestamp=EXPORT_SETTINGS["stepTimestamp"])


def _add_edge(msp: Any, edge: Edge, layer: str) -> None:
    """LINE for straight edges; CIRCLE or ARC for circular ones, so arcs are never densified."""
    attribs = {"layer": layer}
    start, end = edge.start_point(), edge.end_point()
    if edge.geom_type == GeomType.LINE:
        msp.add_line((start.X, start.Y), (end.X, end.Y), dxfattribs=attribs)
    elif edge.geom_type == GeomType.CIRCLE:
        center, radius = edge.arc_center, edge.radius
        if edge.is_closed:
            msp.add_circle((center.X, center.Y), radius, dxfattribs=attribs)
        else:
            mid = edge.position_at(0.5)
            a0, a1, am = (
                math.degrees(math.atan2(p.Y - center.Y, p.X - center.X)) for p in (start, end, mid)
            )
            ccw = (am - a0) % 360 < (a1 - a0) % 360
            msp.add_arc(
                (center.X, center.Y),
                radius,
                a0 if ccw else a1,
                a1 if ccw else a0,
                dxfattribs=attribs,
            )
    else:
        raise ValueError(
            f"Unsupported outline edge {edge.geom_type}; ADR-016 allows lines and arcs"
        )


def write_dxf(
    solid: Solid,
    operations: list[dict[str, Any]],
    identity: dict[str, str],
    path: Path,
    part: PartDefinition | None = None,
) -> None:
    """Production geometry only, drawn in part-local XY as seen from face A. Identity travels in
    header custom properties, never as drawn text on a production layer. Written in one pass
    with ezdxf's fixed metadata so identical inputs give identical bytes."""
    previous = ezdxf.options.write_fixed_meta_data_for_testing
    ezdxf.options.write_fixed_meta_data_for_testing = True
    try:
        doc = ezdxf.new(EXPORT_SETTINGS["dxfVersion"], units=units.MM)
        doc.header["$MEASUREMENT"] = 1
        for key, value in identity.items():
            doc.header.custom_vars.append(key, value)
        drills = [op for op in operations if op["type"] == "drill"]
        layers = [
            OUTLINE_LAYER,
            *sorted({op["dxfLayer"] for op in operations if op["dxfLayer"] != OUTLINE_LAYER}),
        ]
        for layer in layers:
            doc.layers.add(layer)
        msp = doc.modelspace()
        # Pick the primary bottom (face B) face with the largest area so blind cavities on z=0
        # never overshadow the outer perimeter.
        bottom_faces = [f for f in solid.faces() if abs(f.center().Z) < 1e-4]
        face_b = (
            max(bottom_faces, key=lambda f: f.area)
            if bottom_faces
            else solid.faces().sort_by(Axis.Z)[0]
        )
        for edge in face_b.outer_wire().order_edges():
            _add_edge(msp, edge, OUTLINE_LAYER)

        if part is not None:
            for slot in part.slots:
                layer = (
                    INSIDE_PROFILE_LAYER
                    if slot.through
                    else pocket_layer(slot.depth_mm or 0.0, slot.face)
                )
                for edge in slot_face(slot).outer_wire().order_edges():
                    _add_edge(msp, edge, layer)
            for cutout in part.cutouts:
                for edge in cutout_face(cutout).outer_wire().order_edges():
                    _add_edge(msp, edge, INSIDE_PROFILE_LAYER)

        for op in drills:
            msp.add_circle(
                tuple(op["centerMm"]), op["diameterMm"] / 2, dxfattribs={"layer": op["dxfLayer"]}
            )
        doc.saveas(path)
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = previous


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
