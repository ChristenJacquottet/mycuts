"""Fast unit tests for standalone Python manifest/qualification integrity verification (N4)."""

import json
from pathlib import Path
from typing import Any

from fabrication.export.manifest_verify import verify_manifest
from fabrication.protocol.canonical import sha256_hex


def _write_minimal_valid_manifest_package(pkg: Path, spec: dict[str, Any]) -> None:
    pkg.mkdir(parents=True, exist_ok=True)
    identity = {
        "projectId": "prj_verify-test-0001",
        "revisionId": "rev_verify-test-0001",
        "buildId": "bld_verify-test-0001",
        "buildKey": "a" * 64,
        "specSha256": "b" * 64,
    }
    template_ref = {
        "id": "desk.plywood.fixed.v1",
        "version": "0.1.0",
        "sha256": "c" * 64,
    }
    qualification = {
        "status": "unqualified",
        "orderable": False,
        "orderableParameterDomain": {},
        "statement": "Unqualified test package.",
    }
    provenance = {
        "schemaVersion": "0.1.0",
        "projectId": identity["projectId"],
        "revisionId": identity["revisionId"],
        "buildId": identity["buildId"],
        "buildKey": identity["buildKey"],
        "inputSha256": "d" * 64,
        "specSha256": identity["specSha256"],
        "template": template_ref,
        "catalog": [],
        "jointModules": [{"id": "joint.butt-corner-brace", "version": "0.1.0"}],
        "ruleSetVersion": "0.1.0",
        "toolchain": {
            "compiler": "mycuts-cad-engine",
            "compilerVersion": "0.1.0",
            "python": "3.12.16",
            "packages": {},
            "platform": "test",
            "imageDigest": None,
        },
        "exportSettings": {
            "lengthUnit": "mm",
            "stepTimestamp": "2000-01-01T00:00:00",
            "dxfVersion": "AC1027",
            "dxfConvention": {"id": "mycuts.dxf-operations", "version": "0.1.0"},
            "cutterCompensation": "none-applied",
            "gltf": {
                "unit": "m",
                "upAxis": "+Y",
                "transform": "test",
                "linearDeflectionMm": 0.1,
                "angularDeflectionRad": 0.1,
            },
        },
    }
    resolved = {
        "schemaVersion": "0.1.0",
        "identity": identity,
        "template": template_ref,
        "qualification": qualification,
        "units": "mm",
        "coordinateSystem": "right-handed-z-up",
        "parameters": {},
        "parts": [
            {
                "partId": "panel",
                "name": "Panel",
                "role": "Test",
                "process": "sheet-cnc",
                "material": {"id": "plywood.reference.nominal-18", "version": "0.1.0"},
                "nominalSizeMm": {"length": 100, "width": 100, "thickness": 18},
                "thicknessBasis": "nominal",
                "manufacturingFace": "A",
                "grainDirection": None,
                "edgeTreatment": None,
                "quantity": 1,
                "instances": [
                    {
                        "instanceId": "panel",
                        "transform": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
                    }
                ],
                "geometry": {
                    "volumeMm3": 180000,
                    "areaMm2": 27200,
                    "boundingBoxMm": [0, 0, 0, 100, 100, 18],
                    "geometryHash": "e" * 64,
                },
                "files": {"step": "parts/panel.step", "dxf": "parts/panel.dxf"},
                "massEstimate": {"kg": 0.108, "basis": "test"},
            }
        ],
        "operations": [],
        "joints": [],
        "hardware": [],
        "assemblyPlan": {
            "schemaVersion": "0.1.0",
            "status": "authored-untested",
            "statusNote": "test",
            "peopleRequired": 1,
            "steps": [
                {
                    "stepId": "step.one",
                    "action": "test",
                    "partInstanceIds": ["panel"],
                    "jointIds": [],
                    "hardware": [],
                    "tools": [],
                    "orientation": "flat",
                    "prerequisites": [],
                    "verificationCue": "ok",
                    "illustration": None,
                    "notes": [],
                }
            ],
        },
        "packingPlan": None,
        "checks": [],
        "provenance": provenance,
    }

    files = {
        "design-spec.json": (json.dumps(spec, indent=2) + "\n").encode("utf-8"),
        "resolved-design.json": (json.dumps(resolved, indent=2) + "\n").encode("utf-8"),
        "provenance.json": (json.dumps(provenance, indent=2) + "\n").encode("utf-8"),
    }
    artifacts = []
    for rel, data in sorted(files.items()):
        (pkg / rel).write_bytes(data)
        artifacts.append(
            {
                "path": rel,
                "role": rel.removesuffix(".json"),
                "mediaType": "application/json",
                "bytes": len(data),
                "sha256": sha256_hex(data),
                "partId": None,
                "units": None,
            }
        )
    manifest = {
        "schemaVersion": "0.1.0",
        "identity": {
            "projectId": identity["projectId"],
            "revisionId": identity["revisionId"],
            "buildId": identity["buildId"],
            "buildKey": identity["buildKey"],
            "template": template_ref,
        },
        "qualification": qualification,
        "completeness": "incomplete-development-package",
        "statusStatement": "Unqualified test package.",
        "artifacts": artifacts,
        "requiredNotPresent": [],
    }
    (pkg / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def test_verify_manifest_accepts_valid_and_rejects_hash_unlisted_and_qualification_tampering(
    spec: dict[str, Any], tmp_path: Path
) -> None:
    pkg = tmp_path / "pkg"
    _write_minimal_valid_manifest_package(pkg, spec)

    check_ok, resolved = verify_manifest(pkg)
    assert check_ok["status"] == "pass", check_ok["explanation"]
    assert resolved is not None

    # 1. Unlisted file injected
    extra = pkg / "sneaky.txt"
    extra.write_text("unlisted", encoding="utf-8")
    check_unlisted, _ = verify_manifest(pkg)
    assert check_unlisted["status"] == "fail"
    assert "unlisted files" in check_unlisted["explanation"]
    extra.unlink()

    # 2. Tampered file hash
    spec_path = pkg / "design-spec.json"
    orig_spec = spec_path.read_bytes()
    spec_path.write_bytes(orig_spec + b" ")
    check_hash, _ = verify_manifest(pkg)
    assert check_hash["status"] == "fail"
    assert "design-spec.json" in check_hash["explanation"]
    spec_path.write_bytes(orig_spec)

    # 3. Qualification tampered to orderable=True
    manifest_path = pkg / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["qualification"]["orderable"] = True
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    check_qual, _ = verify_manifest(pkg)
    assert check_qual["status"] == "fail"
    assert "qualification" in check_qual["explanation"].lower()
