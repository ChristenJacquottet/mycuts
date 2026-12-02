"""Factory CNC-machined threaded-insert mounting joints (blind or through drill patterns).

All insert pilot bores and clearance holes are CNC-machined on declared DRILL-* layers so the
assembler only threads machine bolts with a hex key — zero customer drilling (SPEC §13.3).
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from fabrication.joints.butt_corner_brace import Contribution, Derived

MODULE = {"id": "joint.threaded-insert-mount", "version": "0.1.0"}

INSERT_M6 = "insert.threaded.m6-13mm"
BOLT_M6 = "bolt.machine.m6-20mm"


@dataclass(frozen=True)
class ThreadedInsertJoint:
    """Factory-drilled M6 threaded insert mounting joint."""

    joint_id: str
    part_instance_ids: tuple[str, ...]
    mating: str
    action: str
    insert_count: int
    hole_diameter_mm: float = 9.5
    hole_depth_mm: float | None = 13.0
    through: bool = False
    face: Literal["A", "B"] = "B"
    positions_mm: tuple[tuple[float, float, float], ...] = ()
    include_bolts: bool = True
    note: str = ""


def derive(joint: ThreadedInsertJoint, hardware: Callable[[str], dict[str, Any]]) -> Derived:
    # Touch catalog profiles so missing catalog pins fail loudly.
    hardware(INSERT_M6)
    fittings: list[dict[str, Any]] = [
        {
            "hardwareId": INSERT_M6,
            "quantity": joint.insert_count,
            "placement": "cnc-machined",
            "positionsMm": [list(p) for p in joint.positions_mm],
            "note": joint.note
            or f"CNC-machined {joint.hole_diameter_mm:g} mm pilot bore"
            + (
                " (through)"
                if joint.through
                else f" x {joint.hole_depth_mm:g} mm deep on face {joint.face}."
            ),
        }
    ]
    contributions: list[Contribution] = [
        Contribution(INSERT_M6, joint.insert_count, joint.joint_id)
    ]

    if joint.include_bolts:
        hardware(BOLT_M6)
        fittings.append(
            {
                "hardwareId": BOLT_M6,
                "quantity": joint.insert_count,
                "placement": "cnc-machined",
                "positionsMm": [list(p) for p in joint.positions_mm],
                "note": "One M6x20 machine bolt per threaded insert.",
            }
        )
        contributions.append(Contribution(BOLT_M6, joint.insert_count, joint.joint_id))

    record = {
        "jointId": joint.joint_id,
        "module": dict(MODULE),
        "partInstanceIds": list(joint.part_instance_ids),
        "matingDescription": joint.mating,
        "fittings": fittings,
        "fit": {
            "kind": "threaded-insert",
            "clearanceMm": 0.0,
            "note": (
                f"CNC-drilled {joint.hole_diameter_mm:g} mm bore"
                + (
                    " (through)"
                    if joint.through
                    else f" x {joint.hole_depth_mm:g} mm blind on face {joint.face}"
                )
                + "; verify pilot bore diameter on scrap stock before production cutting."
            ),
        },
        "assemblyAction": joint.action,
        "qualification": "unqualified",
    }
    return Derived(record=record, contributions=contributions, operations=[])
