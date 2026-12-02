"""Fast unit tests for deterministic 2D plywood sheet nesting (no build123d import)."""

from fabrication.export.nesting import NestItem, nest_parts


def test_nesting_packs_reference_desk_on_single_sheet_and_respects_grain_and_kerf() -> None:
    items = [
        NestItem("floor", "floor", "Working floor", 1614.0, 611.0, "length"),
        NestItem("back", "back", "Fixed back", 1650.0, 146.0, None),
        NestItem("side", "side-left", "Fixed side", 611.0, 125.0, None),
        NestItem("side", "side-right", "Fixed side", 611.0, 125.0, None),
        NestItem("rear-ledge", "rear-ledge", "Rear ledge", 1614.0, 112.0, None),
    ]
    layout1 = nest_parts(items)
    layout2 = nest_parts(list(reversed(items)))

    assert layout1 == layout2, "nesting must be 100% deterministic regardless of input order"
    assert layout1.sheet_count == 1
    assert 40.0 < layout1.utilization_pct < 70.0
    assert round(layout1.utilization_pct + layout1.waste_pct, 1) == 100.0

    # Verify zero overlap, grain constraint, and margin/kerf respected
    for i, a in enumerate(layout1.placements):
        assert a.x_mm >= layout1.margin_mm - 1e-6
        assert a.y_mm >= layout1.margin_mm - 1e-6
        assert a.x_mm + a.placed_length_mm <= layout1.sheet_length_mm - layout1.margin_mm + 1e-6
        assert a.y_mm + a.placed_width_mm <= layout1.sheet_width_mm - layout1.margin_mm + 1e-6
        if a.item.grain == "length":
            assert a.rotated is False
        elif a.item.grain == "width":
            assert a.rotated is True
        for b in layout1.placements[i + 1 :]:
            if a.sheet_index != b.sheet_index:
                continue
            sep_x = (a.x_mm + a.placed_length_mm + layout1.kerf_mm <= b.x_mm + 1e-6) or (
                b.x_mm + b.placed_length_mm + layout1.kerf_mm <= a.x_mm + 1e-6
            )
            sep_y = (a.y_mm + a.placed_width_mm + layout1.kerf_mm <= b.y_mm + 1e-6) or (
                b.y_mm + b.placed_width_mm + layout1.kerf_mm <= a.y_mm + 1e-6
            )
            assert sep_x or sep_y, (
                f"{a.item.instance_id} overlaps or violates kerf with {b.item.instance_id}"
            )


def test_nesting_handles_multi_sheet_spillover_and_grain_width() -> None:
    large = [
        NestItem("panel-a", "a-1", "A", 1400.0, 700.0, "length"),
        NestItem("panel-b", "b-1", "B", 610.0, 740.0, "width"),
        NestItem("panel-b", "b-2", "B", 610.0, 740.0, "width"),
    ]
    layout = nest_parts(large)
    assert layout.sheet_count == 2
    assert all(p.rotated for p in layout.placements if p.item.grain == "width")
    assert round(layout.utilization_pct + layout.waste_pct, 1) == 100.0


def test_compact_riser_with_fit_coupon_fits_on_2x4_hobby_sheet() -> None:
    riser_items = [
        NestItem("top-deck", "top-deck", "Deck", 900.0, 240.0, "length"),
        NestItem("side-leg", "leg-left", "Leg", 240.0, 110.0, "length"),
        NestItem("side-leg", "leg-right", "Leg", 240.0, 110.0, "length"),
        NestItem("back-rail", "back-rail", "Rail", 756.0, 74.0, "length"),
        NestItem("center-divider", "center-divider", "Divider", 208.0, 110.0, "length"),
        NestItem("fit-coupon-slot", "fit-coupon-slot", "Coupon Slot", 110.0, 64.0, None),
        NestItem("fit-coupon-tab", "fit-coupon-tab", "Coupon Tab", 64.0, 60.0, None),
    ]
    layout = nest_parts(riser_items)
    assert layout.sheet_count == 1
    assert layout.fits_compact_sheet == "1220 x 610 mm (2x4 ft)"
