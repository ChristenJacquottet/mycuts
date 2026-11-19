"""Parameter resolution and relationship rules for desk.plywood.fixed.v1. No geometry kernel."""

import json

import pytest
from conftest import TEMPLATE_DIR, make_request

from fabrication.compiler.resolve import resolve_only
from fabrication.protocol.request import RequestRejected

REJECTED = TEMPLATE_DIR / "fixtures" / "rejected"


def _values(spec: dict) -> dict:
    return {
        k: v["value"] for k, v in resolve_only(make_request(spec, "resolve"))["parameters"].items()
    }


def test_reference_resolution_reproduces_the_source_cut_list(spec: dict) -> None:
    v = _values(spec)
    # docs/reference/transformer-desk/store-cut-list.csv: Back 1650x146, SideL 611x125, Floor 1614x611, RearLedge 1614x112.
    assert (v["width"], v["backHeight"]) == (1650, 146)
    assert (v["carcassDepth"], v["sideHeight"]) == (611, 125)
    assert (v["innerWidth"], v["ledgeDepth"]) == (1614, 112)
    assert v["sheetThickness"] == 18
    assert v["workSurfaceHeight"] is None


def test_depth_is_the_overall_footprint_of_the_fixed_carcass(spec: dict) -> None:
    # Source Depth 650 = back 18 + floor 611 + gap 3 + apron 18; the fixed parts end at 629.
    assert spec["parameters"]["depth"] == 629
    assert _values(spec)["carcassDepth"] == 611
    spec["materialSelection"]["stockThicknessMeasuredMm"] = 19
    assert _values(spec)["carcassDepth"] == 610, (
        "a thicker back takes depth from the floor, not the footprint"
    )


def test_measured_thickness_propagates_like_the_source_perturbation(spec: dict) -> None:
    # build.py run_checks: Width 1600 and Ply 19 give Floor.Length 1562.
    spec["parameters"]["width"] = 1600
    spec["materialSelection"]["stockThicknessMeasuredMm"] = 19
    resolved = resolve_only(make_request(spec, "resolve"))["parameters"]
    assert resolved["innerWidth"]["value"] == 1562
    assert resolved["sheetThickness"]["basis"] == "measured"


def test_work_surface_height_follows_a_measured_frame(spec: dict) -> None:
    spec["parameters"]["frame"]["topHeightMm"] = 712
    assert _values(spec)["workSurfaceHeight"] == 730  # BUILD.md: frame height + 18 mm


@pytest.mark.parametrize(
    "name", sorted(json.loads((REJECTED / "expectations.json").read_text(encoding="utf-8")))
)
def test_rejected_fixture_fails_with_a_useful_reason(name: str) -> None:
    expectation = json.loads((REJECTED / "expectations.json").read_text(encoding="utf-8"))[name]
    spec = json.loads((REJECTED / name).read_text(encoding="utf-8"))
    with pytest.raises(RequestRejected) as rejected:
        resolve_only(make_request(spec, "resolve"))
    found = [(d.code, d.field) for d in rejected.value.diagnostics]
    assert (expectation["code"], expectation["field"]) in found
    assert all(d.message for d in rejected.value.diagnostics)


def test_tampered_catalog_entry_is_refused(spec: dict) -> None:
    request = make_request(spec, "resolve")
    request["materials"][0]["density"]["kgPerM3"] = 700
    with pytest.raises(RequestRejected) as rejected:
        resolve_only(request)
    assert rejected.value.diagnostics[0].code == "CATALOG_HASH_MISMATCH"
