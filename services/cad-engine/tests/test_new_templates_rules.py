"""Fast parameter-resolution and rule tests for the 3 new CNC furniture templates."""

import pytest
from conftest import make_request, template_spec

from fabrication.compiler.resolve import resolve_only
from fabrication.protocol.request import RequestRejected


def test_flatpack_desk_resolves_and_rejects_invalid_configs() -> None:
    spec = template_spec(
        "desk.plywood.flatpack.v1", "fixtures/accepted/default-1400.design-spec.json"
    )
    resolved = resolve_only(make_request(spec, "resolve"))
    assert resolved["ok"] is True
    assert resolved["parameters"]["workSurfaceHeight"]["value"] == 740
    assert resolved["parameters"]["kneeClearWidth"]["value"] > 1000

    bad = template_spec(
        "desk.plywood.flatpack.v1", "fixtures/rejected/width-too-narrow.design-spec.json"
    )
    with pytest.raises(RequestRejected) as exc:
        resolve_only(make_request(bad, "resolve"))
    assert any(d.field == "parameters.width" for d in exc.value.diagnostics)


def test_standing_top_resolves_all_presets_and_rejects_excessive_spacing() -> None:
    for preset in ("uplift-v2", "flexispot-e7", "custom"):
        spec = template_spec(
            "desk.plywood.standing-top.v1", "fixtures/accepted/default-uplift-1500.design-spec.json"
        )
        spec["parameters"]["framePreset"] = preset
        resolved = resolve_only(make_request(spec, "resolve"))
        assert resolved["ok"] is True
        assert resolved["parameters"]["frameInsertCount"]["value"] >= 8

    bad = template_spec(
        "desk.plywood.standing-top.v1",
        "fixtures/rejected/custom-spacing-wider-than-desk.design-spec.json",
    )
    with pytest.raises(RequestRejected) as exc:
        resolve_only(make_request(bad, "resolve"))
    assert any(d.field == "parameters.customFrameSpacingMm" for d in exc.value.diagnostics)


def test_monitor_riser_resolves_and_rejects_low_height() -> None:
    spec = template_spec("riser.monitor.v1", "fixtures/accepted/default-900.design-spec.json")
    resolved = resolve_only(make_request(spec, "resolve"))
    assert resolved["ok"] is True
    assert resolved["parameters"]["workSurfaceHeight"]["value"] == 110
    assert resolved["parameters"]["clearUnderHeight"]["value"] == 92

    bad = template_spec("riser.monitor.v1", "fixtures/rejected/height-too-low.design-spec.json")
    with pytest.raises(RequestRejected) as exc:
        resolve_only(make_request(bad, "resolve"))
    assert any(d.field == "parameters.height" for d in exc.value.diagnostics)
