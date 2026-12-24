"""Export settings. They are part of the build key, so changing one changes build identity."""

from typing import Any

DXF_CONVENTION = {"id": "mycuts.dxf-operations", "version": "0.3.0"}
OUTLINE_LAYER = "CUT-PROFILE-OUTSIDE"
INSIDE_PROFILE_LAYER = "CUT-PROFILE-INSIDE"
# The stock rectangle on nested sheets. It is there to line up the job, never to cut.
STOCK_LAYER = "REFERENCE-STOCK-DO-NOT-CUT"
GLTF_ROOT = "assembly"

EXPORT_SETTINGS: dict[str, Any] = {
    "lengthUnit": "mm",
    "stepTimestamp": "2000-01-01T00:00:00",
    "dxfVersion": "AC1027",
    "dxfConvention": DXF_CONVENTION,
    "cutterCompensation": "none-applied",
    "dxfContours": "closed-lwpolyline-with-bulge-arcs",
    # Assumptions, not shop rules: room beyond the bit between parts, and a border for clamps.
    "nesting": {"toolClearanceMm": 3.0, "minimumEdgeMarginMm": 15.0},
    "gltf": {
        "unit": "m",
        "upAxis": "+Y",
        "transform": "glTF = Rx(-90 deg) . (0.001 x CAD); build123d applies it once, on the root node",
        "linearDeflectionMm": 0.1,
        "angularDeflectionRad": 0.1,
    },
}


def number(value: float) -> str:
    """Shortest form to the micrometre for names and tables: 60 -> '60', 1150.333 -> '1150.333'."""
    return f"{value:.3f}".rstrip("0").rstrip(".")


def drill_layer(diameter_mm: float, through: bool, depth_mm: float | None, face: str) -> str:
    """ADR-016: DRILL-THROUGH-D<d> or DRILL-BLIND-D<d>-Z<depth>-FACE-<A|B>."""
    if through:
        return f"DRILL-THROUGH-D{number(diameter_mm)}"
    if depth_mm is None:
        raise ValueError("A blind operation needs a depth")
    return f"DRILL-BLIND-D{number(diameter_mm)}-Z{number(depth_mm)}-FACE-{face}"


def pocket_layer(depth_mm: float, face: str) -> str:
    """ADR-016 v0.2.0: CUT-POCKET-INSIDE-Z<depth>-FACE-<A|B>."""
    return f"CUT-POCKET-INSIDE-Z{number(depth_mm)}-FACE-{face}"
