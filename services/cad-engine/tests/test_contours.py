"""Contour geometry and router-bit reach, without the CAD kernel (ADR-022)."""

import math

import ezdxf
import pytest

from fabrication.geometry.contours import (
    Contour,
    Segment,
    closed,
    deviation,
    largest_bit_diameter,
    reach,
    read_contours,
    tightest_inside_radius,
)

QUARTER = math.tan(math.pi / 8)  # bulge of a 90 degree arc


def polygon(*points: tuple[float, float]) -> Contour:
    return closed(Segment(a, b) for a, b in zip(points, (*points[1:], points[0]), strict=True))


def rounded_rect(w: float, h: float, r: float) -> Contour:
    return closed(
        [
            Segment((r, 0), (w - r, 0)),
            Segment((w - r, 0), (w, r), QUARTER),
            Segment((w, r), (w, h - r)),
            Segment((w, h - r), (w - r, h), QUARTER),
            Segment((w - r, h), (r, h)),
            Segment((r, h), (0, h - r), QUARTER),
            Segment((0, h - r), (0, r)),
            Segment((0, r), (r, 0), QUARTER),
        ]
    )


def test_bulge_arcs_keep_their_exact_radius_center_area_and_extents() -> None:
    circle = closed([Segment((10, 0), (-10, 0), 1.0), Segment((-10, 0), (10, 0), 1.0)])
    assert circle.segments[0].radius == pytest.approx(10)
    assert circle.segments[0].center == pytest.approx((0, 0))
    assert circle.signed_area == pytest.approx(math.pi * 100)
    assert circle.bounds == pytest.approx((-10, -10, 10, 10))
    clockwise = Contour(tuple(s.reversed() for s in reversed(circle.segments)))
    assert clockwise.signed_area < 0 < clockwise.counter_clockwise().signed_area


@pytest.mark.parametrize(
    ("bit", "ok"), [(3.0, True), (6.35, True), (9.9, True), (10.4, False), (12.7, False)]
)
def test_a_round_bit_cannot_cut_a_5_mm_inside_corner_once_its_radius_is_larger(
    bit: float, ok: bool
) -> None:
    opening = rounded_rect(80, 40, 5.0)
    assert reach(opening, "inside", bit / 2).ok is ok
    assert tightest_inside_radius(opening, "inside") == pytest.approx(5.0)
    assert largest_bit_diameter(opening, "inside") == pytest.approx(10.0, abs=0.1)


def test_the_same_corners_are_no_obstacle_when_the_waste_is_outside() -> None:
    assert reach(rounded_rect(80, 40, 5.0), "outside", 12.7 / 2).ok
    assert tightest_inside_radius(rounded_rect(80, 40, 5.0), "outside") is None


def test_sharp_inside_corners_are_never_reachable() -> None:
    assert not reach(polygon((0, 0), (50, 0), (50, 30), (0, 30)), "inside", 1.5).ok
    # An L-shaped part has one sharp corner in the waste outside it.
    ell = polygon((0, 0), (60, 0), (60, 20), (20, 20), (20, 60), (0, 60))
    assert tightest_inside_radius(ell, "outside") == 0.0
    result = reach(ell, "outside", 3.175)
    assert not result.ok and result.at is not None
    assert math.dist(result.at, (20, 20)) < 4


def test_a_bit_wider_than_a_round_ended_slot_or_gap_does_not_fit() -> None:
    slot = closed(
        [
            Segment((0, 0), (40, 0)),
            Segment((40, 0), (40, 6), 1.0),
            Segment((40, 6), (0, 6)),
            Segment((0, 6), (0, 0), 1.0),
        ]
    )
    assert reach(slot, "inside", 3.0).ok
    assert not reach(slot, "inside", 6.35 / 2).ok
    # Two fingers 5 mm apart, seen from outside: the gap is a slot too.
    comb = polygon((0, 0), (25, 0), (25, 40), (15, 40), (15, 10), (10, 10), (10, 40), (0, 40))
    assert not reach(comb, "outside", 6.35 / 2).ok


def test_placing_on_a_sheet_turns_but_never_mirrors() -> None:
    ell = polygon((0, 0), (60, 0), (60, 20), (20, 20), (20, 50), (0, 50))
    turned = ell.placed(100, 200, True, 50)
    assert turned.bounds == pytest.approx((100, 200, 150, 260))
    assert turned.signed_area == pytest.approx(ell.signed_area)  # a mirror would flip the sign
    assert ell.placed(5, 7, False, 50).bounds == pytest.approx((5, 7, 65, 57))


def test_reading_refuses_anything_cam_would_need_to_repair() -> None:
    msp = ezdxf.new().modelspace()
    square = [(0, 0), (10, 0), (10, 10), (0, 10)]
    good = msp.add_lwpolyline(square, close=True)
    assert deviation(read_contours([good], joined_only=True)[0], polygon(*square)) < 1e-9
    with pytest.raises(ValueError, match="open LWPOLYLINE"):
        read_contours([msp.add_lwpolyline(square)], joined_only=True)

    loose = [msp.add_line(a, b) for a, b in zip(square, [*square[1:], square[0]], strict=True)]
    with pytest.raises(ValueError, match="only closed LWPOLYLINE"):
        read_contours(loose, joined_only=True)
    assert len(read_contours(loose, joined_only=False)) == 1  # older packages stay readable
    with pytest.raises(ValueError, match="not composed of closed contours"):
        read_contours(loose[:3], joined_only=False)
