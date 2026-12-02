"""Fast regression tests ensuring standalone distributions bundle LICENSE, LICENSE-HARDWARE, and NOTICE."""

from __future__ import annotations

import importlib.util
import tomllib
import zipfile
from pathlib import Path

import pytest

ENGINE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = ENGINE_DIR.parents[1]
REQUIRED_LICENSES = ("LICENSE", "LICENSE-HARDWARE", "NOTICE")


def _normalized_bytes(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def test_python_package_declares_and_syncs_all_license_files() -> None:
    pyproject = tomllib.loads((ENGINE_DIR / "pyproject.toml").read_text(encoding="utf-8"))
    declared = pyproject["project"].get("license-files")
    assert declared == list(REQUIRED_LICENSES)

    for name in REQUIRED_LICENSES:
        root_file = REPO_ROOT / name
        pkg_file = ENGINE_DIR / name
        assert root_file.is_file(), f"Missing repository root {name}"
        assert pkg_file.is_file(), f"Missing synced services/cad-engine/{name}"
        assert _normalized_bytes(pkg_file) == _normalized_bytes(root_file), (
            f"services/cad-engine/{name} drifted from repository root {name}"
        )


def test_pages_sample_zip_includes_and_verifies_all_license_files(tmp_path: Path) -> None:
    script_path = REPO_ROOT / "scripts" / "build_pages_site.py"
    spec = importlib.util.spec_from_file_location("build_pages_site", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    pkg_dir = tmp_path / "pkg"
    (pkg_dir / "parts").mkdir(parents=True)
    (pkg_dir / "manifest.json").write_text("{}\n", encoding="utf-8")
    (pkg_dir / "parts" / "top-deck.step").write_text("STEP\n", encoding="utf-8")

    zip_path = tmp_path / "mycuts-riser-monitor-v1-sample.zip"
    module._write_deterministic_zip(pkg_dir, zip_path)
    module._verify_sample_zip(zip_path)

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        assert set(REQUIRED_LICENSES).issubset(names)
        assert "mycuts-riser-monitor-v1/manifest.json" in names
        assert "mycuts-riser-monitor-v1/parts/top-deck.step" in names
        for name in REQUIRED_LICENSES:
            assert f"mycuts-riser-monitor-v1/{name}" not in names
            assert _normalized_bytes(REPO_ROOT / name) == zf.read(name).replace(b"\r\n", b"\n")

    incomplete_zip = tmp_path / "missing-license.zip"
    with zipfile.ZipFile(incomplete_zip, "w") as zf:
        zf.writestr("LICENSE", (REPO_ROOT / "LICENSE").read_bytes())
        zf.writestr("mycuts-riser-monitor-v1/manifest.json", b"{}\n")
    with pytest.raises(RuntimeError, match="LICENSE-HARDWARE, NOTICE"):
        module._verify_sample_zip(incomplete_zip)
