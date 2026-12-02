"""Fast parameter-resolution and rule tests for riser.monitor.v1 (ADR-021)."""

import pytest
from conftest import make_request, template_spec

from fabrication.compiler.resolve import resolve_only
from fabrication.protocol.request import RequestRejected


def test_monitor_riser_resolves_with_coupon_and_measured_thickness() -> None:
    spec = template_spec("riser.monitor.v1", "fixtures/accepted/default-900.design-spec.json")
    resolved = resolve_only(make_request(spec, "resolve"))
    assert resolved["ok"] is True
    assert resolved["parameters"]["workSurfaceHeight"]["value"] == 110
    assert resolved["parameters"]["clearUnderHeight"]["value"] == 92
    assert resolved["parameters"]["cutterDiameterMm"]["value"] == 6.35
    assert resolved["parameters"]["includeFitCoupon"]["value"] is True

    spec["materialSelection"]["stockThicknessMeasuredMm"] = 17.6
    spec["parameters"]["cutterDiameterMm"] = 6.0
    measured = resolve_only(make_request(spec, "resolve"))
    assert measured["parameters"]["sheetThickness"]["value"] == 17.6
    assert measured["parameters"]["sheetThickness"]["basis"] == "measured"
    assert measured["parameters"]["cutterDiameterMm"]["value"] == 6.0


def test_monitor_riser_rejects_low_height_and_oversized_cutter() -> None:
    bad = template_spec("riser.monitor.v1", "fixtures/rejected/height-too-low.design-spec.json")
    with pytest.raises(RequestRejected) as exc:
        resolve_only(make_request(bad, "resolve"))
    assert any(d.field == "parameters.height" for d in exc.value.diagnostics)

    spec = template_spec("riser.monitor.v1", "fixtures/accepted/default-900.design-spec.json")
    spec["materialSelection"]["stockThicknessMeasuredMm"] = 14.0
    spec["parameters"]["cutterDiameterMm"] = 12.5
    with pytest.raises(RequestRejected) as exc2:
        resolve_only(make_request(spec, "resolve"))
    assert any(d.field == "parameters.cutterDiameterMm" for d in exc2.value.diagnostics)
