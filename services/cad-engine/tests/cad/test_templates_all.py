"""Real CAD geometry, dogbone CNC joinery, 2-piece fit coupon, displaced-slot tamper detection,
STEP solid void probing, 0.1.0 backward compatibility, and regression-control tests."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import ezdxf
import pytest
from build123d import Align, Box, Unit, export_step
from conftest import make_request, reference_spec, template_spec

from fabrication.compiler.pipeline import compile_package
from fabrication.export.manifest_verify import verify_manifest
from fabrication.export.nesting import NESTING_NOTICE
from fabrication.export.verify import verify_dxf, verify_package, verify_step
from fabrication.protocol import schemas
from fabrication.protocol.canonical import sha256_hex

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


def test_monitor_riser_compiles_with_dogbone_joinery_fit_coupon_and_drawings(
    tmp_path: Path,
) -> None:
    spec = template_spec(
        "riser.monitor.v1", "fixtures/accepted/default-900.design-spec.json", "0.2.0"
    )
    pkg = tmp_path / "riser"
    resolved = _build_and_verify(spec, pkg)

    checks = {c["checkId"]: c for c in resolved["checks"]}
    assert checks["geometry.valid-solids"]["status"] == "pass"
    assert checks["geometry.part-dimensions"]["status"] == "pass"
    assert checks["geometry.no-overlap"]["status"] == "pass"
    assert checks["geometry.no-overlap"]["observed"] == 0.0
    assert checks["assembly.no-customer-drilling"]["status"] == "pass"
    assert checks["support.self-supporting"]["status"] == "pass"
    assert checks["qualification.template-status"]["status"] == "review_required"

    part_ids = {p["partId"] for p in resolved["parts"]}
    assert part_ids == {
        "top-deck",
        "side-leg",
        "back-rail",
        "center-divider",
        "fit-coupon-slot",
        "fit-coupon-tab",
    }
    assert resolved["assemblyPlan"]["steps"][0]["stepId"] == "step.test-fit-coupon"

    # Every TabAndSlotJoint must derive real profile-inside CNC operations with dogboneDiameterMm
    joint_ops = [op for op in resolved["operations"] if op["source"]["kind"] == "joint"]
    assert len(joint_ops) == 12  # 6 top-deck + 1 side-leg + 1 back-rail + 4 fit-coupon-slot
    assert all(
        op["type"] == "profile-inside" and op["dogboneDiameterMm"] == 6.65 for op in joint_ops
    )

    # Drawings & nesting estimate generated and honest
    nest_svg = (pkg / "drawings" / "sheet-estimate.svg").read_text(encoding="utf-8")
    assert NESTING_NOTICE in nest_svg
    assert "fit-coupon-slot" in nest_svg and "fit-coupon-tab" in nest_svg
    shaper_svg = (pkg / "drawings" / "shaper" / "top-deck.svg").read_text(encoding="utf-8")
    assert "EXPERIMENTAL" in shaper_svg
    assert 'width="900mm"' in shaper_svg

    # Without fit coupon, center divider, or rear notch
    spec2 = template_spec(
        "riser.monitor.v1", "fixtures/accepted/default-900.design-spec.json", "0.2.0"
    )
    spec2["parameters"]["includeFitCoupon"] = False
    spec2["parameters"]["centerDivider"] = False
    spec2["parameters"]["rearCableNotch"] = False
    resolved2 = _build_and_verify(spec2, tmp_path / "riser-minimal")
    assert {p["partId"] for p in resolved2["parts"]} == {"top-deck", "side-leg", "back-rail"}


def test_displaced_or_removed_slot_and_uncut_step_fail_independent_verification(
    tmp_path: Path,
) -> None:
    """Deliberate tamper tests proving verify_dxf checks real slot coordinates/sizes (not just
    loop counts) and verify_step probes the re-imported 3D STEP solid at declared slot centers."""
    spec = template_spec(
        "riser.monitor.v1", "fixtures/accepted/default-900.design-spec.json", "0.2.0"
    )
    pkg = tmp_path / "riser-base"
    resolved = _build_and_verify(spec, pkg)
    top_part = next(p for p in resolved["parts"] if p["partId"] == "top-deck")

    # 1. Displace a single dogbone slot in top-deck.dxf by +8 mm along X (loop count unchanged!)
    displaced_pkg = tmp_path / "riser-displaced"
    shutil.copytree(pkg, displaced_pkg)
    dxf_path = displaced_pkg / "parts" / "top-deck.dxf"
    doc = ezdxf.readfile(dxf_path)
    msp = doc.modelspace()
    # Shift the CUT-PROFILE-INSIDE slots whose X < 150 (left-rear/front leg slots) by +8 mm
    shifted = 0
    for e in msp:
        if e.dxf.layer == "CUT-PROFILE-INSIDE" and max(x for x, _ in e.get_points("xy")) < 150:
            e.translate(8.0, 0, 0)
            shifted += 1
    assert shifted > 0
    doc.saveas(dxf_path)

    dxf_problems = verify_dxf(displaced_pkg, top_part, resolved["operations"], resolved["identity"])
    assert any("missing/mismatched loop" in p for p in dxf_problems), dxf_problems

    # Re-hash manifest to prove standalone Python CLI still catches displaced slot geometry!
    mpath = displaced_pkg / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    for entry in manifest["artifacts"]:
        if entry["path"] == "parts/top-deck.dxf":
            raw = dxf_path.read_bytes()
            entry["bytes"] = len(raw)
            entry["sha256"] = sha256_hex(raw)
    mpath.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    cli = subprocess.run(
        [sys.executable, "-m", "fabrication", "verify", "--package", str(displaced_pkg)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert cli.returncode == 1
    payload = json.loads(cli.stdout)
    assert payload["ok"] is False
    checks = {c["checkId"]: c for c in payload["checks"]}
    assert checks["export.dxf-roundtrip"]["status"] == "fail"

    # 2. Remove a dogbone slot completely
    removed_pkg = tmp_path / "riser-removed"
    shutil.copytree(pkg, removed_pkg)
    rem_dxf = removed_pkg / "parts" / "top-deck.dxf"
    doc2 = ezdxf.readfile(rem_dxf)
    msp2 = doc2.modelspace()
    to_del = [
        e
        for e in msp2
        if e.dxf.layer == "CUT-PROFILE-INSIDE"
        and all(x < 150 and y < 130 for x, y in e.get_points("xy"))
    ]
    assert to_del
    for e in to_del:
        msp2.delete_entity(e)
    doc2.saveas(rem_dxf)
    rem_problems = verify_dxf(removed_pkg, top_part, resolved["operations"], resolved["identity"])
    assert rem_problems, "removing a slot must fail DXF verification"

    # 3. Replace top-deck.step with an uncut solid box -> STEP probe catches missing slot void
    uncut_pkg = tmp_path / "riser-uncut-step"
    shutil.copytree(pkg, uncut_pkg)
    fake_box = Box(
        top_part["nominalSizeMm"]["length"],
        top_part["nominalSizeMm"]["width"],
        top_part["nominalSizeMm"]["thickness"],
        align=(Align.MIN,) * 3,
    )
    fake_box.label = "top-deck"
    export_step(fake_box, uncut_pkg / "parts" / "top-deck.step", unit=Unit.MM)
    step_problems = verify_step(uncut_pkg, top_part, resolved["operations"])
    assert any("still contains material" in p for p in step_problems), step_problems


def test_fixed_desk_remains_regression_control_for_customer_drilling_and_v010_compat(
    tmp_path: Path,
) -> None:
    """desk.plywood.fixed.v1 must keep assembly.no-customer-drilling == fail (ADR-018), and
    a legacy 0.1.0 package without generated SVGs must still pass standalone verification."""
    spec = reference_spec()
    pkg = tmp_path / "fixed"
    resolved = _build_and_verify(spec, pkg)
    checks = {c["checkId"]: c for c in resolved["checks"]}
    assert checks["assembly.no-customer-drilling"]["status"] == "fail"

    # Synthesize a strict legacy 0.1.0 package (no drawings/*.svg or viewer files, dxfConvention 0.1.0)
    legacy = tmp_path / "legacy-010"
    shutil.copytree(pkg, legacy)
    shutil.rmtree(legacy / "drawings")
    shutil.rmtree(legacy / "sheets")
    for path in (legacy / "parts").glob("*.dxf"):  # older conventions drew loose lines and arcs
        doc = ezdxf.readfile(path)
        for e in list(doc.modelspace().query("LWPOLYLINE")):
            e.explode()
        assert not doc.modelspace().query("LWPOLYLINE")
        doc.saveas(path)
    (legacy / "preview" / "part-map.json").unlink(missing_ok=True)
    (legacy / "preview" / "viewer.html").unlink(missing_ok=True)
    res_legacy = json.loads((legacy / "resolved-design.json").read_text(encoding="utf-8"))
    prov_legacy = json.loads((legacy / "provenance.json").read_text(encoding="utf-8"))
    res_legacy["provenance"]["exportSettings"]["dxfConvention"]["version"] = "0.1.0"
    prov_legacy["exportSettings"]["dxfConvention"]["version"] = "0.1.0"
    del res_legacy["nesting"]
    for p in res_legacy["parts"]:
        p["files"].pop("svg", None)
        p["files"].pop("shaperSvg", None)
    (legacy / "resolved-design.json").write_text(
        json.dumps(res_legacy, indent=2) + "\n", encoding="utf-8"
    )
    (legacy / "provenance.json").write_text(
        json.dumps(prov_legacy, indent=2) + "\n", encoding="utf-8"
    )
    manifest = json.loads((legacy / "manifest.json").read_text(encoding="utf-8"))
    manifest["artifacts"] = [
        a
        for a in manifest["artifacts"]
        if not a["path"].startswith(("drawings/", "sheets/"))
        and a["path"] not in ("preview/part-map.json", "preview/viewer.html")
    ]
    for a in manifest["artifacts"]:
        raw = (legacy / a["path"]).read_bytes()
        a["bytes"] = len(raw)
        a["sha256"] = sha256_hex(raw)
    (legacy / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    cli = subprocess.run(
        [sys.executable, "-m", "fabrication", "verify", "--package", str(legacy)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert cli.returncode == 0, cli.stdout + cli.stderr
    assert json.loads(cli.stdout)["ok"] is True
