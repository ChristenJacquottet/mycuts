"""Builds each part definition as an exact solid in its own coordinate system (SPEC §9.2).

Part-local frame: x along the part's length, y along its width, z through its thickness, with
the bounding box's minimum corner at the origin. Face A is local +z; face B is local z = 0.
"""

from dataclasses import dataclass
from typing import Any

from build123d import Align, Box, Cylinder, Location, Plane, Pos, Solid

from fabrication.composition import Instance, PartDefinition
from fabrication.protocol.canonical import canonical_sha256

_AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
_QUANTUM = 3  # decimal places of millimetres used for semantic geometry identity


def _cross(a: tuple[float, ...], b: tuple[float, ...]) -> tuple[float, float, float]:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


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


def build_solid(part: PartDefinition) -> Solid:
    solid = Box(part.length_mm, part.width_mm, part.thickness_mm, align=(Align.MIN,) * 3)
    for hole in part.holes:
        cutter = Pos(hole.center_mm[0], hole.center_mm[1], part.thickness_mm / 2) * Cylinder(
            hole.diameter_mm / 2, part.thickness_mm + 2
        )
        solid = solid - cutter
    result = solid if isinstance(solid, Solid) else solid.solid()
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
    identity = {
        "volumeMm3": round(solid.volume, _QUANTUM),
        "areaMm2": round(solid.area, _QUANTUM),
        "boundingBoxMm": bbox,
        "holes": sorted(
            [
                h.feature_id,
                round(h.diameter_mm, _QUANTUM),
                round(h.center_mm[0], _QUANTUM),
                round(h.center_mm[1], _QUANTUM),
            ]
            for h in part.holes
        ),
    }
    return {
        "volumeMm3": identity["volumeMm3"],
        "areaMm2": identity["areaMm2"],
        "boundingBoxMm": bbox,
        "geometryHash": canonical_sha256(identity),
    }
