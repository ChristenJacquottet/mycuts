"""CNC-machined tab-and-slot (mortise-and-tenon) joinery with dogbone corner relief fillets.

All slots, tabs, and dogbone corner reliefs are cut on the CNC router from flat sheet stock and
emitted as explicit machined operations in `resolved-design.json`: zero customer drilling is
required at assembly (SPEC §13.3).
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from fabrication.export.settings import INSIDE_PROFILE_LAYER, pocket_layer
from fabrication.joints.butt_corner_brace import GLUE, Contribution, Derived
from fabrication.joints.fit import FIT_NOTES, fit_class, relief_diameter

MODULE = {"id": "joint.tab-and-slot-dogbone", "version": "0.2.0"}


@dataclass(frozen=True)
class MachinedSlotSpec:
    """One CNC-machined mortise slot or pocket derived by a TabAndSlotJoint."""

    part_id: str
    feature_id: str
    center_mm: tuple[float, float]
    length_mm: float
    width_mm: float
    dogbone_diameter_mm: float
    through: bool = True
    depth_mm: float | None = None
    face: Literal["A", "B"] = "A"


@dataclass(frozen=True)
class TabAndSlotJoint:
    """Interlocking CNC tab-and-slot joint with dogbone relief for a cylindrical cutter."""

    joint_id: str
    part_instance_ids: tuple[str, ...]
    mating: str
    action: str
    tab_count: int
    tab_width_mm: float
    tab_depth_mm: float
    clearance_mm: float
    cutter_diameter_mm: float
    slot_specs: tuple[MachinedSlotSpec, ...]
    glue: bool = False
    note: str = ""


def derive(joint: TabAndSlotJoint, _hardware: Callable[[str], dict[str, Any]]) -> Derived:
    if not joint.slot_specs:
        raise ValueError(f"{joint.joint_id}: tab-and-slot joint must declare machined slot_specs")

    fittings: list[dict[str, Any]] = []
    contributions: list[Contribution] = []
    operations: list[dict[str, Any]] = []
    unknown_tolerance = {"status": "unknown", "note": "No tolerance agreed with a shop."}

    for slot in joint.slot_specs:
        op_type = "profile-inside" if slot.through else "pocket"
        layer = (
            INSIDE_PROFILE_LAYER if slot.through else pocket_layer(slot.depth_mm or 0.0, slot.face)
        )
        op: dict[str, Any] = {
            "operationId": f"{slot.part_id}.{slot.feature_id}",
            "partId": slot.part_id,
            "type": op_type,
            "face": slot.face,
            "through": slot.through,
            "depthMm": None if slot.through else slot.depth_mm,
            "diameterMm": None,
            "centerMm": [round(slot.center_mm[0], 4), round(slot.center_mm[1], 4)],
            "sizeMm": [round(slot.length_mm, 4), round(slot.width_mm, 4)],
            "dxfLayer": layer,
            "tolerance": unknown_tolerance,
            "source": {"kind": "joint", "id": joint.joint_id},
        }
        if slot.dogbone_diameter_mm > 0:
            op["dogboneDiameterMm"] = round(slot.dogbone_diameter_mm, 4)
        operations.append(op)

    if joint.glue:
        fittings.append(
            {
                "hardwareId": GLUE,
                "quantity": None,
                "placement": "cnc-machined",
                "positionsMm": [],
                "note": "Glue tenons and shoulders after the dry fit. No test shows this joint holds without glue.",
            }
        )
        contributions.append(Contribution(GLUE, None, joint.joint_id))

    fit_note = (
        f"{joint.tab_count} machined tab(s) ({joint.tab_width_mm:g} x {joint.tab_depth_mm:g} mm) "
        f"into {len(joint.slot_specs)} slot(s) with {relief_diameter(joint.cutter_diameter_mm):g} mm "
        f"corner reliefs for a {joint.cutter_diameter_mm:g} mm bit. Clearance is "
        f"{joint.clearance_mm:g} mm per side, {2 * joint.clearance_mm:g} mm in total. "
        f"{FIT_NOTES[fit_class(joint.clearance_mm)]} Untested until a coupon is cut from the same stock."
    )
    if joint.note:
        fit_note = f"{fit_note} {joint.note}"

    record = {
        "jointId": joint.joint_id,
        "module": dict(MODULE),
        "partInstanceIds": list(joint.part_instance_ids),
        "matingDescription": joint.mating,
        "fittings": fittings,
        "fit": {
            "kind": "tab-and-slot",
            "clearanceMm": joint.clearance_mm,
            "note": fit_note,
        },
        "assemblyAction": joint.action,
        "qualification": "unqualified",
    }
    return Derived(record=record, contributions=contributions, operations=operations)
