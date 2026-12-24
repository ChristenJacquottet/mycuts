"""Fast parameter and composition rules for riser.monitor.v1 (ADR-021, ADR-022)."""

from typing import Any

import pytest
from conftest import make_request, template_spec

from fabrication.compiler.resolve import resolve_only, resolve_request
from fabrication.composition import Composition
from fabrication.protocol.request import Diagnostic, RequestRejected

RISER = "riser.monitor.v1"


def riser(fixture: str = "accepted/default-900", **parameters: Any) -> dict[str, Any]:
    spec = template_spec(RISER, f"fixtures/{fixture}.design-spec.json", "0.2.0")
    spec["parameters"].update(parameters)
    return spec


def rejection(spec: dict[str, Any]) -> Diagnostic:
    with pytest.raises(RequestRejected) as error:
        resolve_only(make_request(spec, "resolve"))
    assert len(error.value.diagnostics) == 1
    return error.value.diagnostics[0]


def compose(spec: dict[str, Any]) -> Composition:
    catalog, impl, resolution = resolve_request(make_request(spec))
    return impl.compose(spec, catalog, resolution)


def test_default_riser_resolves_with_an_explicit_slot_and_relief() -> None:
    values = {
        k: v["value"]
        for k, v in resolve_only(make_request(riser(), "resolve"))["parameters"].items()
    }
    assert (values["workSurfaceHeight"], values["clearUnderHeight"]) == (110, 92)
    assert (values["jointClearance"], values["cutterDiameterMm"]) == (0.1, 6.35)
    assert values["slotWidth"] == pytest.approx(18.2)
    assert values["cornerReliefDiameter"] == pytest.approx(6.65)


def test_measured_thickness_drives_the_slot() -> None:
    parameters = resolve_only(make_request(riser("accepted/measured-17-6"), "resolve"))[
        "parameters"
    ]
    assert parameters["sheetThickness"]["basis"] == "measured"
    assert parameters["slotWidth"]["value"] == pytest.approx(17.8)


@pytest.mark.parametrize(
    ("fixture", "field", "advice"),
    [
        ("rejected/height-too-low", "parameters.height", "minimum of 70"),
        ("rejected/half-inch-bit", "parameters.cutterDiameterMm", "Use 12.2 mm or smaller"),
        ("rejected/narrow-with-divider", "parameters.centerDivider", "Set centerDivider=false"),
        (
            "rejected/implausible-thickness",
            "materialSelection.stockThicknessMeasuredMm",
            "Expected 16.5 to 19.5 mm",
        ),
    ],
)
def test_rejections_name_the_field_and_the_fix(fixture: str, field: str, advice: str) -> None:
    diagnostic = rejection(riser(fixture))
    assert diagnostic.field == field
    assert advice in diagnostic.message


def test_the_suggested_bit_and_width_really_work() -> None:
    assert resolve_only(make_request(riser(cutterDiameterMm=12.2), "resolve"))["ok"]
    assert "at least 466 mm" in rejection(riser("rejected/narrow-with-divider")).message
    assert resolve_only(make_request(riser(width=466), "resolve"))["ok"]


@pytest.mark.parametrize("bit", [3.0, 6.0, 6.35, 9.525, 12.0])
def test_every_drawn_inside_corner_is_larger_than_the_bit(bit: float) -> None:
    for part in compose(riser(cutterDiameterMm=bit)).parts:
        reliefs = [s.dogbone_diameter_mm for s in part.slots]
        reliefs += [t.dogbone_diameter_mm for t in part.tabs]
        reliefs += [2 * n.corner_radius_mm for n in part.notches]
        assert all(d > bit for d in reliefs), part.part_id


def test_grain_runs_up_the_legs_and_along_their_tenons() -> None:
    grain = {p.part_id: p.grain for p in compose(riser()).parts}
    assert grain == {
        "top-deck": "length",
        "side-leg": "width",  # a leg's width is its height once it stands
        "back-rail": "length",
        "center-divider": "width",
        "fit-coupon-slot": "length",
        "fit-coupon-tab": "width",
    }


def test_the_coupon_tries_several_clearances_including_the_design_value() -> None:
    comp = compose(riser(jointClearance=0.15))
    coupon = next(p for p in comp.parts if p.part_id == "fit-coupon-slot")
    widths = [round(s.length_mm, 3) for s in coupon.slots]
    assert widths == [18.0, 18.1, 18.2, 18.3, 18.4]
    assert coupon.test_piece
    left = coupon.slots[0].center_mm[0] - coupon.slots[0].length_mm / 2
    right = coupon.length_mm - coupon.slots[-1].center_mm[0] - coupon.slots[-1].length_mm / 2
    assert left > 2 * right, "the wide end marks the tightest slot"


def test_furniture_joints_call_for_glue_and_the_coupon_does_not() -> None:
    glued = {j.joint_id: j.glue for j in compose(riser()).joints}  # type: ignore[union-attr]
    assert glued.pop("joint.fit-coupon-test") is False
    assert len(glued) == 5 and all(glued.values())
