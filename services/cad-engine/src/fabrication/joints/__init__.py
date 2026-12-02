"""Joint module registry and dispatch."""

from collections.abc import Callable, Sequence
from typing import Any

from fabrication.joints import butt_corner_brace, tab_and_slot_dogbone, threaded_insert_mount
from fabrication.joints.butt_corner_brace import BraceJoint, Contribution, Derived
from fabrication.joints.tab_and_slot_dogbone import TabAndSlotJoint
from fabrication.joints.threaded_insert_mount import ThreadedInsertJoint

JointSpec = BraceJoint | TabAndSlotJoint | ThreadedInsertJoint

__all__ = [
    "BraceJoint",
    "Contribution",
    "Derived",
    "JointSpec",
    "TabAndSlotJoint",
    "ThreadedInsertJoint",
    "derive_joint",
    "requires_customer_drilling",
    "used_modules",
]


def derive_joint(joint: JointSpec, hardware: Callable[[str], dict[str, Any]]) -> Derived:
    if isinstance(joint, BraceJoint):
        return butt_corner_brace.derive(joint, hardware)
    if isinstance(joint, TabAndSlotJoint):
        return tab_and_slot_dogbone.derive(joint, hardware)
    if isinstance(joint, ThreadedInsertJoint):
        return threaded_insert_mount.derive(joint, hardware)
    raise TypeError(f"Unsupported joint type: {type(joint)!r}")


def requires_customer_drilling(joints: Sequence[JointSpec]) -> bool:
    """True when any joint expects the customer/assembler to mark or drill holes at assembly."""
    return any(isinstance(j, BraceJoint) for j in joints)


def used_modules(joints: Sequence[JointSpec]) -> list[dict[str, str]]:
    """Unique joint modules used by a composition, in deterministic order."""
    seen: dict[tuple[str, str], dict[str, str]] = {}
    for joint in joints:
        if isinstance(joint, BraceJoint):
            mod = butt_corner_brace.MODULE
        elif isinstance(joint, TabAndSlotJoint):
            mod = tab_and_slot_dogbone.MODULE
        else:
            mod = threaded_insert_mount.MODULE
        seen[(mod["id"], mod["version"])] = dict(mod)
    return [seen[k] for k in sorted(seen)]
