"""bom.csv and hardware.csv. Engineering quantities only: prices, retailers, and availability
are sourcing records and never appear here (SPEC §10.2, §29.1)."""

import csv
import io
from typing import Any

from fabrication.export.settings import number

BOM_COLUMNS = [
    "part_id",
    "name",
    "process",
    "material_id",
    "material_version",
    "quantity",
    "length_mm",
    "width_mm",
    "thickness_mm",
    "thickness_basis",
    "grain",
    "dxf",
    "step",
]
HARDWARE_COLUMNS = [
    "hardware_id",
    "profile_version",
    "description",
    "quantity",
    "quantity_status",
    "unit",
    "supplied_state",
    "selection_status",
    "derived_from",
]


def _csv(columns: list[str], rows: list[dict[str, Any]]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def bom_csv(parts: list[dict[str, Any]]) -> str:
    return _csv(
        BOM_COLUMNS,
        [
            {
                "part_id": p["partId"],
                "name": p["name"],
                "process": p["process"],
                "material_id": p["material"]["id"],
                "material_version": p["material"]["version"],
                "quantity": p["quantity"],
                "length_mm": number(p["nominalSizeMm"]["length"]),
                "width_mm": number(p["nominalSizeMm"]["width"]),
                "thickness_mm": number(p["nominalSizeMm"]["thickness"]),
                "thickness_basis": p["thicknessBasis"],
                "grain": p["grainDirection"] or "unspecified",
                "dxf": p["files"]["dxf"] or "",
                "step": p["files"]["step"],
            }
            for p in parts
        ],
    )


def hardware_csv(lines: list[dict[str, Any]]) -> str:
    return _csv(
        HARDWARE_COLUMNS,
        [
            {
                "hardware_id": h["hardwareId"],
                "profile_version": h["profileVersion"],
                "description": h["description"],
                "quantity": "unknown" if h["requiredQuantity"] is None else h["requiredQuantity"],
                "quantity_status": h["quantityStatus"],
                "unit": h["unit"],
                "supplied_state": h["suppliedState"],
                "selection_status": h["selectionStatus"],
                "derived_from": " ".join(h["derivedFrom"]),
            }
            for h in lines
        ],
    )
