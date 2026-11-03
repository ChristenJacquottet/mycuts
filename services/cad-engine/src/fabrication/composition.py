"""What a template hands the compiler: resolved parameters, part definitions, features,
joints, and authored assembly steps. Plain data; no geometry kernel is imported here, so
parameter resolution runs without build123d."""

from dataclasses import dataclass, field
from typing import Any, Literal

from fabrication.joints.butt_corner_brace import BraceJoint, Contribution
from fabrication.protocol.request import Diagnostic

Axis = Literal["x", "y", "z"]


@dataclass(frozen=True)
class Instance:
    """Places a part definition: local x runs along length_axis, local z along thickness_axis,
    and the part's assembled bounding box starts at min_corner_mm."""

    instance_id: str
    length_axis: Axis
    thickness_axis: Axis
    min_corner_mm: tuple[float, float, float]


@dataclass(frozen=True)
class Hole:
    """A template feature drilled through a sheet part, in part-local millimetres."""

    feature_id: str
    diameter_mm: float
    center_mm: tuple[float, float]
    face: Literal["A", "B"] = "A"


@dataclass(frozen=True)
class PartDefinition:
    part_id: str
    name: str
    role: str
    process: Literal["sheet-cnc", "supplier-cut-stock"]
    material: dict[str, str]
    length_mm: float
    width_mm: float
    thickness_mm: float
    thickness_basis: Literal["nominal", "measured", "stock-section"]
    grain: Literal["length", "width"] | None
    instances: tuple[Instance, ...]
    holes: tuple[Hole, ...] = ()


@dataclass(frozen=True)
class AuthoredStep:
    """An assembly step as the template authors it; the compiler fills in hardware counts."""

    step_id: str
    action: str
    part_instance_ids: tuple[str, ...]
    joint_ids: tuple[str, ...]
    tools: tuple[str, ...]
    orientation: str
    prerequisites: tuple[str, ...]
    verification_cue: str
    extra_hardware: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()


@dataclass
class Resolution:
    parameters: dict[str, dict[str, Any]]
    diagnostics: list[Diagnostic] = field(default_factory=list)


@dataclass
class Composition:
    resolution: Resolution
    parts: list[PartDefinition]
    joints: list[BraceJoint]
    extra_hardware: list[Contribution]
    steps: list[AuthoredStep]
    people_required: int | None
