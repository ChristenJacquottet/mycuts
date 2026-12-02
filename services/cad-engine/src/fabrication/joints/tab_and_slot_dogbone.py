"""CNC-machined tab-and-slot (mortise-and-tenon) joinery with dogbone corner relief fillets.

All slots, tabs, and dogbone corner reliefs are cut on the CNC router from flat sheet stock:
zero customer drilling is required at assembly (SPEC §13.3).
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from fabrication.joints.butt_corner_brace import GLUE, Contribution, Derived

MODULE = {"id": "joint.tab-and-slot-dogbone", "version": "0.1.0"}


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
    glue: bool = False
    note: str = ""


def derive(joint: TabAndSlotJoint, _hardware: Callable[[str], dict[str, Any]]) -> Derived:
    fittings: list[dict[str, Any]] = []
    contributions: list[Contribution] = []

    if joint.glue:
        fittings.append(
            {
                "hardwareId": GLUE,
                "quantity": None,
                "placement": "cnc-machined",
                "positionsMm": [],
                "note": "Optional wood glue along tab shoulders after dry-fit confirmation.",
            }
        )
        contributions.append(Contribution(GLUE, None, joint.joint_id))

    fit_note = (
        f"{joint.tab_count} machined tab(s) ({joint.tab_width_mm:g} x {joint.tab_depth_mm:g} mm) "
        f"into dogbone-relieved through-slot(s) for a {joint.cutter_diameter_mm:g} mm cutter "
        f"with {joint.clearance_mm:g} mm per-side clearance. Cut a scrap fit coupon against "
        "measured sheet stock before cutting the full sheet."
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
    return Derived(record=record, contributions=contributions, operations=[])
