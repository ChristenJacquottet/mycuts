"""Builds each part definition as an exact solid in its own coordinate system (SPEC §9.2).

Part-local frame: x along the part's length, y along its width, z through its thickness, with
the bounding box's minimum corner at the origin. Face A is local +z; face B is local z = 0.
"""

from dataclasses import dataclass
from typing import Any

from build123d import (
    Align,
    Box,
    Circle,
    Cylinder,
    Face,
    Location,
    Plane,
    Pos,
    Rectangle,
    RectangleRounded,
    Solid,
    extrude,
    fillet,
)

from fabrication.composition import Cutout, Instance, Notch, PartDefinition, Slot, Tab
from fabrication.protocol.canonical import canonical_sha256

_AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
_QUANTUM = 3  # decimal places of millimetres used for semantic geometry identity
_DOGBONE_OFFSET_FACTOR = 0.68  # slightly inside r/sqrt(2) (~0.707) to clear the corner cleanly


def _cross(a: tuple[float, ...], b: tuple[float, ...]) -> tuple[float, float, float]:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _as_face(shape: Any) -> Face:
    return shape if isinstance(shape, Face) else shape.face()


def _as_solid(shape: Any) -> Solid:
    return shape if isinstance(shape, Solid) else shape.solid()


@dataclass(frozen=True)
class Placement:
    """Rigid part-local to assembly transform."""

    x_dir: tuple[float, float, float]
    y_dir: tuple[float, float, float]
    z_dir: tuple[float, float, float]
    origin: tuple[float, float, float]

    def matrix(self) -> list[float]:
        """Row-major 4x4, millimetres."""
        cols = (self.x_dir, self.y_dir, self.z_dir)
        rows = [[cols[0][i], cols[1][i], cols[2][i], self.origin[i]] for i in range(3)]
        return [0.0 + v for row in rows for v in row] + [0.0, 0.0, 0.0, 1.0]

    def location(self) -> Location:
        return Location(Plane(origin=self.origin, x_dir=self.x_dir, z_dir=self.z_dir))


def placement(part: PartDefinition, instance: Instance) -> Placement:
    x_dir, z_dir = _AXES[instance.length_axis], _AXES[instance.thickness_axis]
    if x_dir == z_dir:
        raise ValueError(f"{instance.instance_id}: length and thickness axes coincide")
    y_dir = _cross(z_dir, x_dir)
    dims = (part.length_mm, part.width_mm, part.thickness_mm)
    cols = (x_dir, y_dir, z_dir)
    # Rotated box minimum along each assembly axis, so the instance's box starts at min_corner.
    rotated_min = [sum(min(0.0, cols[j][i] * dims[j]) for j in range(3)) for i in range(3)]
    origin = tuple(instance.min_corner_mm[i] - rotated_min[i] for i in range(3))
    return Placement(x_dir, y_dir, z_dir, (origin[0], origin[1], origin[2]))


def slot_face(slot: Slot) -> Face:
    """Exact 2D profile of an internal slot or pocket, including 4-corner CNC dogbone relief."""
    cx, cy = slot.center_mm
    face: Any = Pos(cx, cy) * Rectangle(slot.length_mm, slot.width_mm)
    if slot.dogbone_diameter_mm > 0:
        r = slot.dogbone_diameter_mm / 2.0
        offset = min(_DOGBONE_OFFSET_FACTOR * r, slot.length_mm * 0.35, slot.width_mm * 0.35)
        hx = slot.length_mm / 2.0 - offset
        hy = slot.width_mm / 2.0 - offset
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                face = face + (Pos(cx + sx * hx, cy + sy * hy) * Circle(r))
    return _as_face(face)


def cutout_face(cutout: Cutout) -> Face:
    """Exact 2D profile of a rounded-rectangle interior cutout."""
    cx, cy = cutout.center_mm
    if cutout.corner_radius_mm > 0:
        return _as_face(
            Pos(cx, cy)
            * RectangleRounded(cutout.length_mm, cutout.width_mm, cutout.corner_radius_mm)
        )
    return _as_face(Pos(cx, cy) * Rectangle(cutout.length_mm, cutout.width_mm))


def _apply_tab(
    face: Any,
    tab: Tab,
    body_bounds: tuple[float, float, float, float],
) -> Any:
    bx0, by0, bx1, by1 = body_bounds
    overlap = 1.0
    if tab.edge == "top":
        cx = tab.center_along_mm
        rect = Pos(cx, by1 + (tab.depth_mm - overlap) / 2.0) * Rectangle(
            tab.width_mm, tab.depth_mm + overlap
        )
        roots = [
            ((cx - tab.width_mm / 2.0, by1), (-1.0, 1.0)),
            ((cx + tab.width_mm / 2.0, by1), (1.0, 1.0)),
        ]
    elif tab.edge == "bottom":
        cx = tab.center_along_mm
        rect = Pos(cx, by0 - (tab.depth_mm - overlap) / 2.0) * Rectangle(
            tab.width_mm, tab.depth_mm + overlap
        )
        roots = [
            ((cx - tab.width_mm / 2.0, by0), (-1.0, -1.0)),
            ((cx + tab.width_mm / 2.0, by0), (1.0, -1.0)),
        ]
    elif tab.edge == "left":
        cy = tab.center_along_mm
        rect = Pos(bx0 - (tab.depth_mm - overlap) / 2.0, cy) * Rectangle(
            tab.depth_mm + overlap, tab.width_mm
        )
        roots = [
            ((bx0, cy - tab.width_mm / 2.0), (-1.0, -1.0)),
            ((bx0, cy + tab.width_mm / 2.0), (-1.0, 1.0)),
        ]
    else:  # right
        cy = tab.center_along_mm
        rect = Pos(bx1 + (tab.depth_mm - overlap) / 2.0, cy) * Rectangle(
            tab.depth_mm + overlap, tab.width_mm
        )
        roots = [
            ((bx1, cy - tab.width_mm / 2.0), (1.0, -1.0)),
            ((bx1, cy + tab.width_mm / 2.0), (1.0, 1.0)),
        ]

    face = face + rect
    if tab.dogbone_diameter_mm > 0:
        r = tab.dogbone_diameter_mm / 2.0
        offset = min(_DOGBONE_OFFSET_FACTOR * r, tab.width_mm * 0.35, tab.depth_mm * 0.6)
        for (rx, ry), (sx, sy) in roots:
            face = face - (Pos(rx + sx * offset, ry + sy * offset) * Circle(r))
    return face


def _apply_notch(
    face: Any,
    notch: Notch,
    body_bounds: tuple[float, float, float, float],
) -> Any:
    bx0, by0, bx1, by1 = body_bounds
    cr = notch.corner_radius_mm
    pad = max(2.0 * cr, 2.0)
    if notch.edge == "bottom":
        h = notch.depth_mm + pad
        shape = RectangleRounded(notch.width_mm, h, cr) if cr > 0 else Rectangle(notch.width_mm, h)
        cutter = Pos(notch.center_along_mm, by0 + notch.depth_mm - h / 2.0) * shape
    elif notch.edge == "top":
        h = notch.depth_mm + pad
        shape = RectangleRounded(notch.width_mm, h, cr) if cr > 0 else Rectangle(notch.width_mm, h)
        cutter = Pos(notch.center_along_mm, by1 - notch.depth_mm + h / 2.0) * shape
    elif notch.edge == "left":
        w = notch.depth_mm + pad
        shape = RectangleRounded(w, notch.width_mm, cr) if cr > 0 else Rectangle(w, notch.width_mm)
        cutter = Pos(bx0 + notch.depth_mm - w / 2.0, notch.center_along_mm) * shape
    else:  # right
        w = notch.depth_mm + pad
        shape = RectangleRounded(w, notch.width_mm, cr) if cr > 0 else Rectangle(w, notch.width_mm)
        cutter = Pos(bx1 - notch.depth_mm + w / 2.0, notch.center_along_mm) * shape
    return face - cutter


def _outer_face(part: PartDefinition) -> Face:
    left_in = max((t.depth_mm for t in part.tabs if t.edge == "left"), default=0.0)
    right_in = max((t.depth_mm for t in part.tabs if t.edge == "right"), default=0.0)
    bottom_in = max((t.depth_mm for t in part.tabs if t.edge == "bottom"), default=0.0)
    top_in = max((t.depth_mm for t in part.tabs if t.edge == "top"), default=0.0)

    bx0, by0 = left_in, bottom_in
    bx1, by1 = part.length_mm - right_in, part.width_mm - top_in
    bw, bh = bx1 - bx0, by1 - by0
    cx, cy = (bx0 + bx1) / 2.0, (by0 + by1) / 2.0

    if part.corner_radius_mm > 0 and any(part.rounded_corners):
        if all(part.rounded_corners):
            face: Any = Pos(cx, cy) * RectangleRounded(bw, bh, part.corner_radius_mm)
        else:
            rect = _as_face(Pos(cx, cy) * Rectangle(bw, bh))
            targets = [
                (bx0, by0),
                (bx1, by0),
                (bx1, by1),
                (bx0, by1),
            ]
            chosen = [
                v
                for v in rect.vertices()
                if any(
                    flag and abs(v.X - tx) < 1e-4 and abs(v.Y - ty) < 1e-4
                    for flag, (tx, ty) in zip(part.rounded_corners, targets, strict=True)
                )
            ]
            face = fillet(chosen, part.corner_radius_mm) if chosen else rect
    else:
        face = Pos(cx, cy) * Rectangle(bw, bh)

    bounds = (bx0, by0, bx1, by1)
    for tab in part.tabs:
        face = _apply_tab(face, tab, bounds)
    for notch in part.notches:
        face = _apply_notch(face, notch, bounds)
    return _as_face(face)


def build_solid(part: PartDefinition) -> Solid:
    simple_box = (
        part.corner_radius_mm == 0.0
        and not part.tabs
        and not part.notches
        and not part.slots
        and not part.cutouts
    )
    if simple_box:
        solid: Any = Box(part.length_mm, part.width_mm, part.thickness_mm, align=(Align.MIN,) * 3)
    else:
        solid = extrude(_outer_face(part), amount=part.thickness_mm)

    for slot in part.slots:
        sface = slot_face(slot)
        if slot.through:
            cutter = Pos(0, 0, -1.0) * extrude(sface, amount=part.thickness_mm + 2.0)
        else:
            depth = slot.depth_mm
            if depth is None:
                raise ValueError(f"{part.part_id}.{slot.feature_id}: blind slot needs depth_mm")
            if slot.face == "A":
                cutter = Pos(0, 0, part.thickness_mm - depth) * extrude(sface, amount=depth + 1.0)
            else:
                cutter = Pos(0, 0, -1.0) * extrude(sface, amount=depth + 1.0)
        solid = solid - cutter

    for cutout in part.cutouts:
        cface = cutout_face(cutout)
        cutter = Pos(0, 0, -1.0) * extrude(cface, amount=part.thickness_mm + 2.0)
        solid = solid - cutter

    for hole in part.holes:
        if hole.through:
            cyl = Pos(hole.center_mm[0], hole.center_mm[1], part.thickness_mm / 2.0) * Cylinder(
                hole.diameter_mm / 2.0, part.thickness_mm + 2.0
            )
        else:
            depth = hole.depth_mm
            if depth is None:
                raise ValueError(f"{part.part_id}.{hole.feature_id}: blind hole needs depth_mm")
            z_mid = part.thickness_mm - depth / 2.0 + 0.5 if hole.face == "A" else depth / 2.0 - 0.5
            cyl = Pos(hole.center_mm[0], hole.center_mm[1], z_mid) * Cylinder(
                hole.diameter_mm / 2.0, depth + 1.0
            )
        solid = solid - cyl

    result = _as_solid(solid)
    result.label = part.part_id
    return result


def placed(solid: Solid, part: PartDefinition, instance: Instance) -> Solid:
    moved = solid.moved(placement(part, instance).location())
    moved.label = instance.instance_id
    return moved


def summary(solid: Solid, part: PartDefinition) -> dict[str, Any]:
    box = solid.bounding_box()
    bbox = [
        round(v, _QUANTUM)
        for v in (box.min.X, box.min.Y, box.min.Z, box.max.X, box.max.Y, box.max.Z)
    ]
    identity: dict[str, Any] = {
        "volumeMm3": round(solid.volume, _QUANTUM),
        "areaMm2": round(solid.area, _QUANTUM),
        "boundingBoxMm": bbox,
        "holes": sorted(
            [
                h.feature_id,
                round(h.diameter_mm, _QUANTUM),
                round(h.center_mm[0], _QUANTUM),
                round(h.center_mm[1], _QUANTUM),
                h.through,
                round(h.depth_mm, _QUANTUM) if h.depth_mm is not None else None,
                h.face,
            ]
            for h in part.holes
        ),
    }
    if part.slots:
        identity["slots"] = sorted(
            [
                s.feature_id,
                round(s.center_mm[0], _QUANTUM),
                round(s.center_mm[1], _QUANTUM),
                round(s.length_mm, _QUANTUM),
                round(s.width_mm, _QUANTUM),
                round(s.dogbone_diameter_mm, _QUANTUM),
                s.through,
                round(s.depth_mm, _QUANTUM) if s.depth_mm is not None else None,
            ]
            for s in part.slots
        )
    if part.cutouts:
        identity["cutouts"] = sorted(
            [
                c.feature_id,
                round(c.center_mm[0], _QUANTUM),
                round(c.center_mm[1], _QUANTUM),
                round(c.length_mm, _QUANTUM),
                round(c.width_mm, _QUANTUM),
                round(c.corner_radius_mm, _QUANTUM),
            ]
            for c in part.cutouts
        )
    if part.tabs:
        identity["tabs"] = sorted(
            [
                t.feature_id,
                t.edge,
                round(t.center_along_mm, _QUANTUM),
                round(t.width_mm, _QUANTUM),
                round(t.depth_mm, _QUANTUM),
                round(t.dogbone_diameter_mm, _QUANTUM),
            ]
            for t in part.tabs
        )
    if part.notches:
        identity["notches"] = sorted(
            [
                n.feature_id,
                n.edge,
                round(n.center_along_mm, _QUANTUM),
                round(n.width_mm, _QUANTUM),
                round(n.depth_mm, _QUANTUM),
                round(n.corner_radius_mm, _QUANTUM),
            ]
            for n in part.notches
        )
    if part.corner_radius_mm:
        identity["cornerRadiusMm"] = round(part.corner_radius_mm, _QUANTUM)
    return {
        "volumeMm3": identity["volumeMm3"],
        "areaMm2": identity["areaMm2"],
        "boundingBoxMm": bbox,
        "geometryHash": canonical_sha256(identity),
    }
