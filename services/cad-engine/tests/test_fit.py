"""Joint fit arithmetic (ADR-022)."""

import pytest

from fabrication.joints import fit


def test_a_slot_is_the_stock_plus_clearance_on_both_sides() -> None:
    assert fit.slot_width(18.0, 0.1) == pytest.approx(18.2)
    assert fit.slot_width(17.6, 0.0) == pytest.approx(17.6)


@pytest.mark.parametrize("bit", [3.0, 6.0, 6.35, 9.525, 12.0])
def test_every_relief_leaves_the_bit_a_real_arc_to_follow(bit: float) -> None:
    assert fit.min_inside_radius(bit) > bit / 2
    assert fit.relief_diameter(bit) == pytest.approx(bit + 0.3)


def test_the_largest_bit_leaves_a_flat_to_locate_the_tenon_and_the_next_size_does_not() -> None:
    slot = fit.slot_width(18.0, 0.1)
    largest = fit.largest_cutter(slot)
    assert 6.35 < largest < 12.7
    assert fit.slot_end_land(slot, largest) >= fit.MIN_SLOT_END_LAND_MM
    assert fit.slot_end_land(slot, largest + 0.1) < fit.MIN_SLOT_END_LAND_MM


@pytest.mark.parametrize(
    ("per_side", "name"),
    [(0.0, "press"), (0.05, "press"), (0.1, "snug-glue"), (0.125, "snug-glue"), (0.2, "loose")],
)
def test_fits_are_named_by_total_clearance(per_side: float, name: str) -> None:
    assert fit.fit_class(per_side) == name
    assert name in fit.FIT_NOTES


def test_the_coupon_always_includes_the_clearance_the_furniture_uses() -> None:
    assert fit.coupon_clearances(0.1) == (0.0, 0.05, 0.1, 0.2)
    assert fit.coupon_clearances(0.15) == (0.0, 0.05, 0.1, 0.15, 0.2)
