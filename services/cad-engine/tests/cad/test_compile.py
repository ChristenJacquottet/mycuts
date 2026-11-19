"""Full compile against real geometry. Every assertion reads files back from disk."""

import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import ezdxf
import pytest
from conftest import make_request

from fabrication.compiler.pipeline import compile_package
from fabrication.export.verify import dxf_signature
from fabrication.protocol import schemas
from fabrication.protocol.canonical import sha256_hex

pytestmark = pytest.mark.cad


def _compile(spec: dict, out: Path) -> dict:
    out.mkdir()
    compile_package(make_request(spec), out)
    return json.loads((out / "resolved-design.json").read_text(encoding="utf-8"))


def test_reference_package_is_complete_verified_and_honest(spec: dict, tmp_path: Path) -> None:
    resolved = _compile(spec, tmp_path / "pkg")
    pkg = tmp_path / "pkg"
    manifest = json.loads((pkg / "manifest.json").read_text(encoding="utf-8"))
    assert schemas.issues("artifact-manifest", manifest) == []
    assert schemas.issues("resolved-design", resolved) == []
    for artifact in manifest["artifacts"]:
        assert sha256_hex((pkg / artifact["path"]).read_bytes()) == artifact["sha256"]
    assert manifest["qualification"]["status"] == "unqualified"
    assert manifest["qualification"]["orderable"] is False
    assert {"drawings/shop-drawings.pdf", "packaging/packing-plan.json"} <= {
        r["path"] for r in manifest["requiredNotPresent"]
    }

    checks = {c["checkId"]: c for c in resolved["checks"]}
    for export_check in (
        "export.step-roundtrip",
        "export.dxf-roundtrip",
        "export.glb-roundtrip",
        "export.tables-reconcile",
    ):
        assert checks[export_check]["status"] == "pass", checks[export_check]["explanation"]
    assert checks["geometry.no-overlap"]["status"] == "pass"
    assert checks["material.measured-thickness"]["status"] == "unknown"
    assert checks["qualification.template-status"]["status"] == "review_required"
    assert not any(
        c["status"] == "pass" and c["layer"] in ("structural", "physical")
        for c in resolved["checks"]
    )

    with (pkg / "bom.csv").open(encoding="utf-8") as bom_file:
        bom = {row["part_id"]: row for row in csv.DictReader(bom_file)}
    assert {k: (v["length_mm"], v["width_mm"], v["quantity"]) for k, v in bom.items()} == {
        "back": ("1650", "146", "1"),
        "side": ("611", "125", "2"),
        "floor": ("1614", "611", "1"),
        "rear-ledge": ("1614", "112", "1"),
        "ledge-cleat": ("1614", "25", "1"),
    }
    with (pkg / "hardware.csv").open(encoding="utf-8") as hardware_file:
        hardware = {row["hardware_id"]: row["quantity"] for row in csv.DictReader(hardware_file)}
    assert hardware["bracket.corner.38mm"] == "14"
    assert hardware["screw.wood.no8-half-inch"] == "unknown"
    assert "price" not in (pkg / "hardware.csv").read_text(encoding="utf-8").splitlines()[0]

    ledge = ezdxf.readfile(pkg / "parts" / "rear-ledge.dxf")
    circles = sorted(
        (round(e.dxf.center[0], 3), e.dxf.radius, e.dxf.layer)
        for e in ledge.modelspace().query("CIRCLE")
    )
    assert circles == [(394.5, 30, "DRILL-THROUGH-D60"), (1219.5, 30, "DRILL-THROUGH-D60")]


def test_changing_width_updates_geometry_hardware_and_assembly_consistently(
    spec: dict, tmp_path: Path
) -> None:
    base = _compile(spec, tmp_path / "a")
    spec["parameters"]["width"] = 1500
    wider = _compile(spec, tmp_path / "b")
    sizes = {p["partId"]: p["nominalSizeMm"]["length"] for p in wider["parts"]}
    assert sizes["floor"] == 1464 and sizes["back"] == 1500 and sizes["ledge-cleat"] == 1464
    holes = sorted(op["centerMm"][0] for op in wider["operations"] if op["type"] == "drill")
    assert holes == [1500 / 4 - 18, 3 * 1500 / 4 - 18]
    assert {p["partId"]: p["geometry"]["geometryHash"] for p in base["parts"]}["side"] == {
        p["partId"]: p["geometry"]["geometryHash"] for p in wider["parts"]
    }["side"], "an unaffected part keeps its identity and geometry"
    assert [h["requiredQuantity"] for h in base["hardware"]] == [
        h["requiredQuantity"] for h in wider["hardware"]
    ]
    assert all(
        c["status"] != "fail"
        for c in wider["checks"]
        if c["layer"] in ("geometry", "export", "assembly")
        and c["checkId"] != "assembly.no-customer-drilling"
    )


def test_no_cable_openings_removes_holes_grommets_and_their_step(
    spec: dict, tmp_path: Path
) -> None:
    spec["parameters"]["cableOpenings"] = "none"
    resolved = _compile(spec, tmp_path / "pkg")
    assert not [op for op in resolved["operations"] if op["type"] == "drill"]
    assert "grommet.cable.60mm" not in {h["hardwareId"] for h in resolved["hardware"]}
    assert "step.fit-grommets" not in {s["stepId"] for s in resolved["assemblyPlan"]["steps"]}


def test_same_inputs_reproduce_equivalent_outputs_in_separate_processes(
    spec: dict, tmp_path: Path
) -> None:
    """Each build runs in a fresh worker process, as the domain runs it. STEP, GLB, JSON, and CSV
    files are byte-identical. DXF files are semantically identical: ezdxf orders the OBJECTS
    section differently between processes, so DXF bytes are compared by content."""
    request = tmp_path / "request.json"
    request.write_text(json.dumps(make_request(spec)), encoding="utf-8")
    hashes = []
    for name in ("a", "b"):
        out = tmp_path / name
        out.mkdir()
        done = subprocess.run(
            [
                sys.executable,
                "-m",
                "fabrication",
                "compile",
                "--request",
                str(request),
                "--out",
                str(out),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert done.returncode == 0, done.stdout + done.stderr
        artifacts = json.loads((out / "manifest.json").read_text(encoding="utf-8"))["artifacts"]
        hashes.append({a["path"]: a["sha256"] for a in artifacts if not a["path"].endswith(".dxf")})
    assert hashes[0] == hashes[1]
    for dxf in sorted((tmp_path / "a" / "parts").glob("*.dxf")):
        assert dxf_signature(dxf) == dxf_signature(tmp_path / "b" / "parts" / dxf.name)


def test_verify_cli_exits_nonzero_when_readable_package_has_semantic_mismatch(
    spec: dict, tmp_path: Path
) -> None:
    pkg = tmp_path / "valid"
    _compile(spec, pkg)

    valid = subprocess.run(
        [sys.executable, "-m", "fabrication", "verify", "--package", str(pkg)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert valid.returncode == 0, valid.stderr
    assert json.loads(valid.stdout)["ok"] is True

    swapped = tmp_path / "swapped"
    shutil.copytree(pkg, swapped)
    shutil.copyfile(pkg / "parts" / "side.dxf", swapped / "parts" / "back.dxf")

    invalid = subprocess.run(
        [sys.executable, "-m", "fabrication", "verify", "--package", str(swapped)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert invalid.returncode == 1, invalid.stdout + invalid.stderr
    payload = json.loads(invalid.stdout)
    assert payload["ok"] is False
    checks = {c["checkId"]: c for c in payload["checks"]}
    assert checks["export.dxf-roundtrip"]["status"] == "fail"
    assert "back" in checks["export.dxf-roundtrip"]["affectedIds"]
