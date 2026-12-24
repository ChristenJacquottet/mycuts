"""What a template hands the compiler: resolved parameters, part definitions, features,
joints, and authored assembly steps. Plain data; no geometry kernel is imported here, so
parameter resolution runs without build123d."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from fabrication.joints import Contribution, JointSpec
from fabrication.protocol.request import Diagnostic

Axis = Literal["x", "y", "z"]
EdgeSide = Literal["top", "bottom", "left", "right"]
SupportMode = Literal["reference-frame-unknown", "self-supporting"]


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
    """A drilled circular feature (through or blind) on a sheet part, in part-local mm."""

    feature_id: str
    diameter_mm: float
    center_mm: tuple[float, float]
    face: Literal["A", "B"] = "A"
    through: bool = True
    depth_mm: float | None = None
    source_kind: Literal["template-feature", "joint"] = "template-feature"
    source_id: str | None = None


@dataclass(frozen=True)
class Slot:
    """An internal rectangular through-slot or blind pocket, optionally with 4-corner CNC
    dogbone corner relief fillets for a cylindrical router bit."""

    feature_id: str
    center_mm: tuple[float, float]
    length_mm: float
    width_mm: float
    dogbone_diameter_mm: float = 0.0
    through: bool = True
    depth_mm: float | None = None
    face: Literal["A", "B"] = "A"
    source_kind: Literal["template-feature", "joint"] = "joint"
    source_id: str | None = None


@dataclass(frozen=True)
class Cutout:
    """An internal rounded-rectangle weight-saving or clearance cutout cut through a sheet part."""

    feature_id: str
    center_mm: tuple[float, float]
    length_mm: float
    width_mm: float
    corner_radius_mm: float
    source_kind: Literal["template-feature", "joint"] = "template-feature"
    source_id: str | None = None


@dataclass(frozen=True)
class Tab:
    """A protruding CNC tenon/tab on an outer edge of a sheet part. The parent PartDefinition's
    length_mm and width_mm are the overall extents INCLUDING all tabs."""

    feature_id: str
    edge: EdgeSide
    center_along_mm: float
    width_mm: float
    depth_mm: float
    dogbone_diameter_mm: float = 0.0


@dataclass(frozen=True)
class Notch:
    """A recessed rectangular cutout on an outer edge (for cable pass-through or leg arches)."""

    feature_id: str
    edge: EdgeSide
    center_along_mm: float
    width_mm: float
    depth_mm: float
    corner_radius_mm: float = 0.0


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
    slots: tuple[Slot, ...] = ()
    cutouts: tuple[Cutout, ...] = ()
    tabs: tuple[Tab, ...] = ()
    notches: tuple[Notch, ...] = ()
    corner_radius_mm: float = 0.0
    rounded_corners: tuple[bool, bool, bool, bool] = (True, True, True, True)  # BL, BR, TR, TL
    test_piece: bool = False  # cut to try the fit, not part of the furniture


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
    joints: Sequence[JointSpec]
    extra_hardware: list[Contribution]
    steps: list[AuthoredStep]
    people_required: int | None
    support_mode: SupportMode = "reference-frame-unknown"
