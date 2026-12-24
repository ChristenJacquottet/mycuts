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


def _pages_builder():
    script = REPO_ROOT / "scripts" / "build_pages_site.py"
    spec = importlib.util.spec_from_file_location("build_pages_site", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_pages_sample_zip_includes_and_verifies_all_license_files(tmp_path: Path) -> None:
    pages = _pages_builder()
    package = tmp_path / "pkg"
    (package / "parts").mkdir(parents=True)
    (package / "manifest.json").write_text("{}\n", encoding="utf-8")
    (package / "parts" / "top-deck.step").write_text("STEP\n", encoding="utf-8")

    archive_path = tmp_path / "mycuts-riser-900.zip"
    pages.write_sample_zip(package, archive_path)
    pages.verify_sample_zip(package, archive_path)
    with zipfile.ZipFile(archive_path) as archive:
        assert set(archive.namelist()) == {
            *REQUIRED_LICENSES,
            "mycuts-riser-900/manifest.json",
            "mycuts-riser-900/parts/top-deck.step",
        }
        for name in REQUIRED_LICENSES:
            assert archive.read(name) == (REPO_ROOT / name).read_bytes()

    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("LICENSE", (REPO_ROOT / "LICENSE").read_bytes())
        archive.writestr("mycuts-riser-900/manifest.json", b"{}\n")
    with pytest.raises(RuntimeError, match="LICENSE-HARDWARE, NOTICE"):
        pages.verify_sample_zip(package, archive_path)


def test_pages_builder_refuses_local_paths_and_foreign_folders(tmp_path: Path) -> None:
    pages = _pages_builder()
    (tmp_path / "provenance.json").write_text(f'{{"root": "{Path.home().as_posix()}/x"}}')
    with pytest.raises(RuntimeError, match=r"provenance\.json contains a local folder path"):
        pages._refuse_local_paths(tmp_path)
    with pytest.raises(RuntimeError, match="has other files in it"):
        pages._prepare_output(tmp_path)
    assert (tmp_path / "provenance.json").is_file()
