"""Butt joints fastened with face-mounted corner braces, ported from the founder's design.

Source: docs/reference/transformer-desk/BUILD.md steps 4-5. ADR-018 records what this assumes
about stock thickness, fastener engagement, and tooling, and what would invalidate it.

The source marks and drills every brace hole at assembly, so this module derives no machined
operations. A kit needs factory-installed fittings (SPEC §13.3); that change belongs here.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal

MODULE = {"id": "joint.butt-corner-brace", "version": "0.1.0"}

BRACKET = "bracket.corner.38mm"
BRACKET_SCREW = "screw.wood.no8-half-inch"
DIRECT_SCREW = "screw.wood.unselected"
GLUE = "adhesive.wood-glue"
HARDWARE_VOCABULARY = (BRACKET, BRACKET_SCREW, DIRECT_SCREW, GLUE)


@dataclass(frozen=True)
class BraceJoint:
    """One joint as a template authors it. Low-level holes are never authored here."""

    joint_id: str
    part_instance_ids: tuple[str, ...]
    mating: str
    action: str
    braces: int = 0
    brace_positions_mm: tuple[tuple[float, float, float], ...] | None = None
    direct_screws: bool = False
    glue: bool = False
    fit_kind: Literal["butt-contact", "running-gap"] = "butt-contact"
    clearance_mm: float = 0.0
    note: str = ""


@dataclass(frozen=True)
class Contribution:
    hardware_id: str
    quantity: int | None
    joint_id: str


@dataclass
class Derived:
    record: dict[str, Any]
    contributions: list[Contribution] = field(default_factory=list)
    operations: list[dict[str, Any]] = field(default_factory=list)


def derive(joint: BraceJoint, hardware: Callable[[str], dict[str, Any]]) -> Derived:
    fittings: list[dict[str, Any]] = []
    contributions: list[Contribution] = []

    if joint.braces:
        if joint.brace_positions_mm is not None and len(joint.brace_positions_mm) != joint.braces:
            raise ValueError(f"{joint.joint_id}: brace positions do not match the brace count")
        specified = joint.brace_positions_mm is not None
        fittings.append(
            {
                "hardwareId": BRACKET,
                "quantity": joint.braces,
                "placement": "specified" if specified else "marked-at-assembly",
                "positionsMm": [list(p) for p in joint.brace_positions_mm or ()],
                "note": joint.note,
            }
        )
        contributions.append(Contribution(BRACKET, joint.braces, joint.joint_id))
        holes = hardware(BRACKET)["specification"].get("holesPerLeg")
        screws = joint.braces * 2 * int(holes) if isinstance(holes, int | float) else None
        fittings.append(
            {
                "hardwareId": BRACKET_SCREW,
                "quantity": screws,
                "placement": "marked-at-assembly",
                "positionsMm": [],
                "note": "Count is braces x 2 legs x holes per leg; holes per leg is unmeasured."
                if screws is None
                else "Braces x 2 legs x holes per leg.",
            }
        )
        contributions.append(Contribution(BRACKET_SCREW, screws, joint.joint_id))

    if joint.direct_screws:
        fittings.append(
            {
                "hardwareId": DIRECT_SCREW,
                "quantity": None,
                "placement": "unknown",
                "positionsMm": [],
                "note": "The source gives neither size nor count.",
            }
        )
        contributions.append(Contribution(DIRECT_SCREW, None, joint.joint_id))

    if joint.glue:
        fittings.append(
            {
                "hardwareId": GLUE,
                "quantity": None,
                "placement": "unknown",
                "positionsMm": [],
                "note": "Glue reinforces the butt joint; it does not replace mechanical fastening.",
            }
        )
        contributions.append(Contribution(GLUE, None, joint.joint_id))

    record = {
        "jointId": joint.joint_id,
        "module": dict(MODULE),
        "partInstanceIds": list(joint.part_instance_ids),
        "matingDescription": joint.mating,
        "fittings": fittings,
        "fit": {
            "kind": joint.fit_kind,
            "clearanceMm": joint.clearance_mm,
            "note": "Nominal contact; real fit depends on measured stock and cut accuracy."
            if joint.fit_kind == "butt-contact"
            else "Source running gap, before finish.",
        },
        "assemblyAction": joint.action,
        "qualification": "unqualified",
    }
    # The ported joint drills at assembly: no machined operations are derived (module docstring).
    return Derived(record=record, contributions=contributions, operations=[])
