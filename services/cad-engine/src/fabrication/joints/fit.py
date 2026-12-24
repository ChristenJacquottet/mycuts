"""Fit rules for tab-and-slot joints: clearance, corner relief, and the largest bit a slot takes.

Plain arithmetic with no geometry kernel, so a bad combination is refused when it is typed, not
after a build. Values marked "assumption" are software starting points awaiting a cut coupon and
the joint review in SPEC §29.5; ADR-022 records them.
"""

import math

# Assumption: a relief arc exactly the size of the bit gives CAM a zero-length move, which some
# programs skip. A slightly larger relief gives the bit a real arc to follow.
RELIEF_OVERSIZE_MM = 0.3
# Reliefs sit just inside r/sqrt(2) (~0.707) from each corner so the arc clears it.
RELIEF_OFFSET_FACTOR = 0.68
# Assumption: less flat than this at a slot's end cannot locate a tenon and shows up in CAM as a
# sliver segment.
MIN_SLOT_END_LAND_MM = 0.5

# Width of slot edge one relief arc removes, as a multiple of the relief radius.
_RELIEF_REACH = RELIEF_OFFSET_FACTOR + math.sqrt(1.0 - RELIEF_OFFSET_FACTOR**2)

# Per-side clearances cut into the fit coupon, tightest first.
COUPON_CLEARANCES_MM = (0.0, 0.05, 0.1, 0.2)


def relief_diameter(cutter_mm: float) -> float:
    return cutter_mm + RELIEF_OVERSIZE_MM


def min_inside_radius(cutter_mm: float) -> float:
    """Smallest inside corner to draw for this bit: its own radius plus the relief oversize."""
    return relief_diameter(cutter_mm) / 2.0


def slot_width(stock_mm: float, clearance_per_side_mm: float) -> float:
    return stock_mm + 2.0 * clearance_per_side_mm


def slot_end_land(slot_width_mm: float, cutter_mm: float) -> float:
    """Flat edge left between the two corner reliefs at a slot's end. Negative when they merge."""
    return slot_width_mm - _RELIEF_REACH * relief_diameter(cutter_mm)


def largest_cutter(slot_width_mm: float) -> float:
    """Largest bit that still leaves a locating flat at the slot's end, rounded down to 0.1 mm."""
    limit = (slot_width_mm - MIN_SLOT_END_LAND_MM) / _RELIEF_REACH - RELIEF_OVERSIZE_MM
    return math.floor(limit * 10.0 + 1e-6) / 10.0


def fit_class(clearance_per_side_mm: float) -> str:
    """Names a fit by its total clearance. The bands are assumptions, not test results."""
    total = 2.0 * clearance_per_side_mm
    if total <= 0.1 + 1e-9:
        return "press"
    if total <= 0.25 + 1e-9:
        return "snug-glue"
    return "loose"


FIT_NOTES = {
    "press": "Press fit: expect a mallet, and expect it not to enter if the stock runs thick or the bit cuts narrow.",
    "snug-glue": "Snug glue fit: slides together by hand or with light taps, with room for a glue film.",
    "loose": "Loose fit: easy to assemble, will rack when dry, and depends on glue to fill the gap.",
}


def coupon_clearances(design_clearance_mm: float) -> tuple[float, ...]:
    """The coupon ladder, always including the clearance the furniture itself uses."""
    return tuple(sorted({round(c, 3) for c in (*COUPON_CLEARANCES_MM, design_clearance_mm)}))
