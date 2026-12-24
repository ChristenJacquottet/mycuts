"""Sheet layout: nothing overlaps, every gap has room for the bit, and nothing is squeezed in."""

from itertools import combinations

import pytest

from fabrication.export.nesting import (
    NestItem,
    SheetLayout,
    edge_margin,
    nest_parts,
    part_spacing,
)

DESK = [
    NestItem("floor", "floor", "Working floor", 1614.0, 611.0, "length"),
    NestItem("back", "back", "Fixed back", 1650.0, 146.0, None),
    NestItem("side", "side-left", "Fixed side", 611.0, 125.0, None),
    NestItem("side", "side-right", "Fixed side", 611.0, 125.0, None),
    NestItem("rear-ledge", "rear-ledge", "Rear ledge", 1614.0, 112.0, None),
]
RISER = [
    NestItem("top-deck", "top-deck", "Deck", 900.0, 240.0, "length"),
    NestItem("side-leg", "leg-left", "Leg", 240.0, 110.0, "width"),
    NestItem("side-leg", "leg-right", "Leg", 240.0, 110.0, "width"),
    NestItem("back-rail", "back-rail", "Rail", 756.0, 74.0, "length"),
    NestItem("center-divider", "center-divider", "Divider", 208.0, 110.0, "width"),
    NestItem("coupon-a", "coupon-a", "Coupon", 170.7, 64.0, "length", test_piece=True),
    NestItem("coupon-b", "coupon-b", "Coupon", 64.0, 60.0, "width", test_piece=True),
]


def assert_cuttable(layout: SheetLayout) -> None:
    boxes = [
        (p.sheet_index, p.x_mm, p.y_mm, p.x_mm + p.placed_length_mm, p.y_mm + p.placed_width_mm)
        for p in layout.placements
    ]
    for _, x0, y0, x1, y1 in boxes:
        assert min(x0, y0) >= layout.margin_mm - 1e-6
        assert x1 <= layout.sheet.length_mm - layout.margin_mm + 1e-6
        assert y1 <= layout.sheet.width_mm - layout.margin_mm + 1e-6
    for a, b in combinations(boxes, 2):
        if a[0] == b[0]:
            gap = max(b[1] - a[3], a[1] - b[3], b[2] - a[4], a[2] - b[4])
            assert gap >= layout.spacing_mm - 1e-6
    for p in layout.placements:
        if p.item.grain is not None:
            assert p.rotated is (p.item.grain == "width"), "grain must follow the sheet"


@pytest.mark.parametrize("bit", [3.0, 6.0, 6.35, 12.7])
@pytest.mark.parametrize("items", [DESK, RISER], ids=["desk", "riser"])
def test_every_gap_and_edge_leaves_more_than_the_bit(items: list[NestItem], bit: float) -> None:
    layout = nest_parts(items, cutter_mm=bit)
    assert not layout.unplaced and layout.sheet_count == 1
    assert layout.spacing_mm == part_spacing(bit) > bit
    assert layout.margin_mm == edge_margin(bit) > bit
    assert_cuttable(layout)


def test_input_order_never_changes_the_layout() -> None:
    assert nest_parts(DESK) == nest_parts(list(reversed(DESK)))


def test_the_smallest_sheet_that_holds_everything_is_used() -> None:
    assert nest_parts(RISER).sheet.label == "2 x 4 ft (quarter sheet)"
    assert nest_parts(DESK).sheet.label == "4 x 8 ft (full sheet)"


def test_large_jobs_spill_onto_more_full_sheets() -> None:
    layout = nest_parts(
        [
            NestItem("panel-a", "a-1", "A", 1400.0, 700.0, "length"),
            NestItem("panel-b", "b-1", "B", 610.0, 740.0, "width"),
            NestItem("panel-b", "b-2", "B", 610.0, 740.0, "width"),
        ]
    )
    assert layout.sheet_count == 2
    assert_cuttable(layout)


def test_a_part_that_needs_the_margin_is_reported_and_never_squeezed_in() -> None:
    too_long = NestItem("beam", "beam", "Beam", 2430.0, 100.0, "length")  # fits only without edges
    layout = nest_parts([*RISER, too_long])
    assert [i.instance_id for i in layout.unplaced] == ["beam"]
    assert layout.record()["unplacedInstanceIds"] == ["beam"]
    assert layout.margin_mm == 15.0 and layout.spacing_mm == pytest.approx(9.35)
    assert_cuttable(layout)


def test_the_coupon_gets_its_own_file_on_the_same_sheet() -> None:
    files = {f.path: [p.item.instance_id for p in f.placements] for f in nest_parts(RISER).files}
    assert set(files) == {"sheets/sheet-1.dxf", "sheets/sheet-1-fit-coupon.dxf"}
    assert sorted(files["sheets/sheet-1-fit-coupon.dxf"]) == ["coupon-a", "coupon-b"]
    assert len(files["sheets/sheet-1.dxf"]) == 5
