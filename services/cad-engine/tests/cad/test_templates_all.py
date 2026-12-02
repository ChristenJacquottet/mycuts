"""Real CAD geometry, dogbone CNC joinery, blind M6 insert, and round-trip verification tests
across all 3 new parametric furniture templates."""

import json
from pathlib import Path

import ezdxf
import pytest
from conftest import make_request, template_spec

from fabrication.compiler.pipeline import compile_package
from fabrication.export.manifest_verify import verify_manifest
from fabrication.export.verify import verify_package
from fabrication.protocol import schemas

pytestmark = pytest.mark.cad


def _build_and_verify(spec: dict, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    result = compile_package(make_request(spec), out)
    assert result["ok"] is True
    resolved = json.loads((out / "resolved-design.json").read_text(encoding="utf-8"))
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert schemas.issues("resolved-design", resolved) == []
    assert schemas.issues("artifact-manifest", manifest) == []

    m_check, m_resolved = verify_manifest(out)
    assert m_check["status"] == "pass", m_check["explanation"]
    assert m_resolved is not None
    for c in verify_package(out, m_resolved):
        assert c["status"] == "pass", f"{c['checkId']}: {c['explanation']}"
    return resolved


def test_flatpack_desk_compiles_with_real_dogbone_joinery_and_zero_customer_drilling(
    tmp_path: Path,
) -> None:
    spec = template_spec(
        "desk.plywood.flatpack.v1", "fixtures/accepted/default-1400.design-spec.json"
    )
    pkg = tmp_path / "flatpack"
    resolved = _build_and_verify(spec, pkg)

    checks = {c["checkId"]: c for c in resolved["checks"]}
    assert checks["geometry.valid-solids"]["status"] == "pass"
    assert checks["geometry.part-dimensions"]["status"] == "pass"
    assert checks["geometry.no-overlap"]["status"] == "pass", checks["geometry.no-overlap"][
        "explanation"
    ]
    assert checks["geometry.no-overlap"]["observed"] == 0.0
    assert checks["assembly.no-customer-drilling"]["status"] == "pass"
    assert checks["support.self-supporting"]["status"] == "pass"
    assert checks["support.work-surface-height"]["observed"] == 740
    assert checks["qualification.template-status"]["status"] == "review_required"

    # Verify desktop DXF carries real CUT-PROFILE-OUTSIDE, CUT-PROFILE-INSIDE (6 dogbone slots), and DRILL-THROUGH-D60
    dxf = ezdxf.readfile(pkg / "parts" / "desktop.dxf")
    msp = dxf.modelspace()
    inside_arcs = [e for e in msp if e.dxf.layer == "CUT-PROFILE-INSIDE" and e.dxftype() == "ARC"]
    assert len(inside_arcs) == 6 * 4, "6 through-slots x 4 dogbone corner arcs"
    circles = list(msp.query("CIRCLE"))
    assert len(circles) == 2 and all(e.dxf.layer == "DRILL-THROUGH-D60" for e in circles)

    # Verify leg DXF carries outer tab dogbone arcs + portal cutout + 3 dogbone slots
    leg_dxf = ezdxf.readfile(pkg / "parts" / "leg-frame.dxf")
    outer_arcs = [
        e
        for e in leg_dxf.modelspace()
        if e.dxf.layer == "CUT-PROFILE-OUTSIDE" and e.dxftype() == "ARC"
    ]
    assert len(outer_arcs) >= 6, "2 top tabs (4 dogbone arcs) + bottom foot arch (2 corner arcs)"


def test_standing_top_compiles_with_blind_m6_inserts_and_monitor_doubler(tmp_path: Path) -> None:
    spec = template_spec(
        "desk.plywood.standing-top.v1", "fixtures/accepted/default-uplift-1500.design-spec.json"
    )
    pkg = tmp_path / "standing"
    resolved = _build_and_verify(spec, pkg)

    checks = {c["checkId"]: c for c in resolved["checks"]}
    assert checks["geometry.valid-solids"]["status"] == "pass"
    assert checks["geometry.part-dimensions"]["status"] == "pass"
    assert checks["geometry.no-overlap"]["status"] == "pass"
    assert checks["assembly.no-customer-drilling"]["status"] == "pass"
    assert checks["fit.threaded-insert-depth"]["status"] == "pass"

    # 10 frame inserts + 4 monitor-doubler inserts = 14 blind M6 bores on Face B
    dxf = ezdxf.readfile(pkg / "parts" / "desktop.dxf")
    blind_circles = [
        e for e in dxf.modelspace().query("CIRCLE") if e.dxf.layer == "DRILL-BLIND-D9.5-Z13-FACE-B"
    ]
    assert len(blind_circles) == 14

    hw = {h["hardwareId"]: h["requiredQuantity"] for h in resolved["hardware"]}
    assert hw["insert.threaded.m6-13mm"] == 14
    assert hw["bolt.machine.m6-20mm"] == 14
    assert hw["grommet.cable.60mm"] == 2

    # Also test rear-notch + custom preset without monitor doubler
    spec2 = template_spec(
        "desk.plywood.standing-top.v1", "fixtures/accepted/default-uplift-1500.design-spec.json"
    )
    spec2["parameters"]["cableOpenings"] = "rear-notch"
    spec2["parameters"]["framePreset"] = "custom"
    spec2["parameters"]["customFrameSpacingMm"] = 1000
    spec2["parameters"]["monitorClampZone"] = False
    resolved2 = _build_and_verify(spec2, tmp_path / "standing-custom")
    assert len(resolved2["parts"]) == 1
    assert {c["checkId"]: c["status"] for c in resolved2["checks"]}[
        "assembly.no-customer-drilling"
    ] == "pass"


def test_monitor_riser_compiles_with_and_without_center_divider(tmp_path: Path) -> None:
    spec = template_spec("riser.monitor.v1", "fixtures/accepted/default-900.design-spec.json")
    pkg = tmp_path / "riser"
    resolved = _build_and_verify(spec, pkg)

    checks = {c["checkId"]: c for c in resolved["checks"]}
    assert checks["geometry.valid-solids"]["status"] == "pass"
    assert checks["geometry.part-dimensions"]["status"] == "pass"
    assert checks["geometry.no-overlap"]["status"] == "pass"
    assert checks["geometry.no-overlap"]["observed"] == 0.0
    assert checks["assembly.no-customer-drilling"]["status"] == "pass"
    assert checks["support.self-supporting"]["status"] == "pass"
    assert len(resolved["parts"]) == 4  # top-deck, side-leg (x2), back-rail, center-divider

    # Without center divider & without rear cable notch
    spec2 = template_spec("riser.monitor.v1", "fixtures/accepted/default-900.design-spec.json")
    spec2["parameters"]["centerDivider"] = False
    spec2["parameters"]["rearCableNotch"] = False
    resolved2 = _build_and_verify(spec2, tmp_path / "riser-simple")
    assert len(resolved2["parts"]) == 3
    assert {c["checkId"]: c["status"] for c in resolved2["checks"]}["geometry.no-overlap"] == "pass"
