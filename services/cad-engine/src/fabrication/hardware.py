"""Hardware lines derived from joint contributions (SPEC §9.4, §10.2). An unknown count anywhere
makes the line's total unknown; it is never rounded to a guess."""

from collections import defaultdict
from typing import Any

from fabrication.joints.butt_corner_brace import Contribution
from fabrication.protocol.request import Catalog


def total(quantities: list[int | None]) -> int | None:
    return (
        None if any(q is None for q in quantities) else sum(q for q in quantities if q is not None)
    )


def aggregate(contributions: list[Contribution], catalog: Catalog) -> list[dict[str, Any]]:
    grouped: dict[str, list[Contribution]] = defaultdict(list)
    for c in contributions:
        grouped[c.hardware_id].append(c)
    lines = []
    for hardware_id in sorted(grouped):
        profile = catalog.hardware_profile(hardware_id)
        quantity = total([c.quantity for c in grouped[hardware_id]])
        lines.append(
            {
                "hardwareId": hardware_id,
                "profileVersion": profile["version"],
                "description": profile["name"],
                "requiredQuantity": quantity,
                "quantityStatus": "unknown" if quantity is None else "known",
                "unit": profile["unit"],
                "suppliedState": profile["suppliedState"],
                "selectionStatus": profile["selectionStatus"],
                "approvedSubstitutions": [],
                "derivedFrom": sorted({c.joint_id for c in grouped[hardware_id]}),
            }
        )
    return lines
