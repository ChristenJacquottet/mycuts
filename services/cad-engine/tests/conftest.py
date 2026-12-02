"""Builds compile requests straight from the committed catalog, the way the domain does."""

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from fabrication.protocol.canonical import canonical_sha256

REPO = Path(__file__).resolve().parents[3]
CATALOG = REPO / "packages" / "catalog"
TEMPLATE_DIR = CATALOG / "templates" / "desk.plywood.fixed.v1" / "0.1.0"


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def reference_spec() -> dict[str, Any]:
    return _read(
        TEMPLATE_DIR / "fixtures" / "accepted" / "reference-development-only.design-spec.json"
    )


def template_spec(template_id: str, fixture_rel: str, version: str = "0.1.0") -> dict[str, Any]:
    return _read(CATALOG / "templates" / template_id / version / fixture_rel)


def make_request(spec: dict[str, Any], mode: str = "build") -> dict[str, Any]:
    tid = spec["template"]["id"]
    tver = spec["template"]["version"]
    template = _read(CATALOG / "templates" / tid / tver / "manifest.json")
    materials = [
        _read(CATALOG / "materials" / r["id"] / f"{r['version']}.json")
        for r in template["compatibleMaterials"]
    ]
    hardware = [
        _read(CATALOG / "hardware" / r["id"] / f"{r['version']}.json") for r in template["hardware"]
    ]
    lock = [
        {
            "kind": "template",
            "id": template["id"],
            "version": template["version"],
            "sha256": canonical_sha256(template),
        }
    ]
    lock += [
        {"kind": "material", "id": m["id"], "version": m["version"], "sha256": canonical_sha256(m)}
        for m in materials
    ]
    lock += [
        {"kind": "hardware", "id": h["id"], "version": h["version"], "sha256": canonical_sha256(h)}
        for h in hardware
    ]
    spec_hash = canonical_sha256(spec)
    return {
        "requestVersion": "0.1.0",
        "mode": mode,
        "identity": {
            "projectId": "prj_test-fixture-0001",
            "revisionId": "rev_test-fixture-0001",
            "buildId": "bld_test-fixture-0001",
            "buildKey": canonical_sha256({"test": spec_hash}),
            "inputSha256": canonical_sha256({"spec": spec, "lock": lock}),
            "specSha256": spec_hash,
        },
        "designSpec": spec,
        "template": template,
        "materials": materials,
        "hardware": hardware,
        "catalogLock": lock,
    }


@pytest.fixture
def spec() -> dict[str, Any]:
    return copy.deepcopy(reference_spec())
