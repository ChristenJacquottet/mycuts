"""Builds the static site: the landing page, the kit explorer over real exported packages, their
ZIPs, and the JSON Schemas.

    index.html   landing page, compiled from apps/landing
    kits/        kit explorer
    samples/     exported packages the explorer reads
    downloads/   the same packages as ZIPs
    schemas/     JSON Schemas

Every sample goes through the same `mycuts` commands a user runs, so its build key, checks, and
files are the ones a local build gives. The page only wraps those packages; it never edits them.

Usage:
    services/cad-engine/.venv/Scripts/python.exe scripts/build_pages_site.py --out site
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
from typing import Any

from fabrication.export.viewer import render_viewer_html

REPO = Path(__file__).resolve().parents[1]
CLI = REPO / "apps" / "cli" / "src" / "main.ts"
LANDING = REPO / "apps" / "landing"
SCHEMAS_DIR = REPO / "packages" / "design-schema" / "schemas"
SOCIAL_IMAGE = REPO / "docs" / "assets" / "og-preview.png"
BASE_URL = "https://christenjacquottet.github.io/mycuts"
REPO_URL = "https://github.com/ChristenJacquottet/mycuts"
TEMPLATE = "riser.monitor.v1"
LICENSE_FILES = ("LICENSE", "LICENSE-HARDWARE", "NOTICE")
FIXED_ZIP_DATE = (2026, 1, 1, 0, 0, 0)

SAMPLES: tuple[dict[str, Any], ...] = (
    {
        "slug": "riser-900",
        "label": "900 mm wide",
        "note": "Pre-built sizes. Install mycuts to make your own.",
        "edits": [],
    },
    {
        "slug": "riser-900-thin-ply",
        "label": "900 mm, 17.6 mm ply",
        "note": "17.6 mm is an example, not a measurement of a real sheet. The slots follow it.",
        "edits": ["--measured-thickness-mm", "17.6"],
    },
    {
        "slug": "riser-450",
        "label": "450 mm, no divider",
        "note": "Pre-built sizes. Install mycuts to make your own.",
        "edits": ["--set", "width=450", "--set", "centerDivider=false"],
    },
)


def run_cli(*args: str) -> dict[str, Any]:
    done = subprocess.run(  # the error below says more than CalledProcessError would
        ["node", str(CLI), *args, "--json"],
        cwd=REPO,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=300,
        check=False,
    )
    if done.returncode != 0:
        raise RuntimeError(f"mycuts {args[0]} failed: {done.stderr.strip()}")
    return json.loads(done.stdout)


def _build_landing(out_dir: Path, base_url: str) -> None:
    done = subprocess.run(
        ["node", str(LANDING / "node_modules" / "vite" / "bin" / "vite.js"), "build"]
        + ["--outDir", str(out_dir), "--emptyOutDir", "false"],
        cwd=LANDING,
        env={**os.environ, "VITE_SITE_URL": base_url},
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=300,
        check=False,
    )
    if done.returncode != 0:
        raise RuntimeError(
            f"The landing page did not build. Run `just setup` first. {done.stderr.strip()}"
        )


def _build_sample(sample: dict[str, Any], work: Path, out_dir: Path) -> dict[str, Any]:
    slug = sample["slug"]
    project, package = work / slug, out_dir / "samples" / slug
    run_cli("init", str(project), "--template", TEMPLATE, *sample["edits"])
    run_cli("build", str(project))
    run_cli("export", str(project), "--output", str(package))
    checks = run_cli("verify", str(package))["checks"]
    failed = [c["checkId"] for c in checks if c["status"] != "pass"]
    if failed:
        raise RuntimeError(f"{slug} failed its file checks: {', '.join(failed)}")
    _refuse_local_paths(package)

    zip_path = out_dir / "downloads" / f"mycuts-{slug}.zip"
    write_sample_zip(package, zip_path)
    verify_sample_zip(package, zip_path)
    return {
        **{key: sample[key] for key in ("slug", "label", "note")},
        "zip": zip_path.name,
        "zipSize": f"{zip_path.stat().st_size / 1e6:.1f} MB",
        "fileChecks": len(checks),
    }


def _refuse_local_paths(package: Path) -> None:
    """Published files must not say whose computer built them."""
    needles = {str(p).replace("\\", "/").lower() for p in (Path.home(), REPO)}
    for path in package.rglob("*"):
        if not path.is_file():
            continue
        text = path.read_bytes().decode("utf-8", errors="ignore").lower()
        text = text.replace("\\\\", "/").replace("\\", "/")
        if any(needle in text for needle in needles):
            raise RuntimeError(f"{path.name} contains a local folder path")


def write_sample_zip(package: Path, zip_path: Path) -> None:
    """Zips the package under one folder, with the licenses it is distributed under beside it
    (CERN-OHL-P-2.0 §§3-4). The package itself stays as exported, so its manifest still verifies."""
    entries = [(name, (REPO / name).read_bytes()) for name in LICENSE_FILES]
    folder = zip_path.stem
    for path in sorted(p for p in package.rglob("*") if p.is_file()):
        entries.append(
            (f"{folder}/{path.relative_to(package).as_posix()}", path.read_bytes())
        )
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(
        zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9
    ) as archive:
        for name, payload in entries:
            info = zipfile.ZipInfo(name, FIXED_ZIP_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, payload)


def verify_sample_zip(package: Path, zip_path: Path) -> None:
    """Re-opens the archive and compares every file with its source."""
    expected = {name: (REPO / name).read_bytes() for name in LICENSE_FILES}
    for path in (p for p in package.rglob("*") if p.is_file()):
        expected[f"{zip_path.stem}/{path.relative_to(package).as_posix()}"] = (
            path.read_bytes()
        )
    with zipfile.ZipFile(zip_path) as archive:
        found = {name: archive.read(name) for name in archive.namelist()}
    wrong = sorted(
        n for n in expected.keys() | found.keys() if expected.get(n) != found.get(n)
    )
    if wrong:
        raise RuntimeError(
            f"{zip_path.name} differs from its source: {', '.join(wrong)}"
        )


def _head(base_url: str) -> str:
    title = "mycuts: CNC furniture you can check"
    text = (
        "Turn a monitor riser in 3D, see its parts laid out on a plywood sheet, and download the "
        "DXF and STEP files. Developer preview: no real cut yet."
    )
    icon = (
        "data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27"
        "%3E%3Crect width=%2732%27 height=%2732%27 rx=%276%27 fill=%27%231e293b%27/%3E%3Cpath "
        "d=%27M7 13h18v4H7zm3 4h4v8h-4zm8 0h4v8h-4z%27 fill=%27%23eab676%27/%3E%3C/svg%3E"
    )
    image = f"{base_url}/assets/og-preview.png"
    metas = [
        ("name", "description", text),
        ("property", "og:type", "website"),
        ("property", "og:title", title),
        ("property", "og:description", text),
        ("property", "og:url", f"{base_url}/kits/"),
        ("property", "og:image", image),
        ("property", "og:image:width", "1280"),
        ("property", "og:image:height", "640"),
        ("name", "twitter:card", "summary_large_image"),
    ]
    return "\n".join(
        [f'<link rel="icon" href="{icon}">']
        + [
            f'<meta {kind}="{name}" content="{escape(value)}">'
            for kind, name, value in metas
        ]
    )


def _schemas_page(paths: list[Path]) -> str:
    rows = []
    for path in paths:
        title = json.loads(path.read_text(encoding="utf-8")).get("title", path.stem)
        rows.append(
            f'<li><a href="./{escape(path.name)}">{escape(path.name)}</a>: {escape(title)}</li>'
        )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>mycuts JSON Schemas</title>
<style>
  body {{ font: 16px/1.6 ui-sans-serif, system-ui, sans-serif; max-width: 720px; margin: 32px auto; padding: 0 16px; color: #111827; overflow-wrap: anywhere; }}
  a {{ color: #1d4ed8; }}
</style>
</head>
<body>
<p><a href="../kits/">Back to the viewer</a></p>
<h1>JSON Schemas</h1>
<p>The TypeScript and Python code share these {len(paths)} files.</p>
<ul>
{chr(10).join(rows)}
</ul>
</body>
</html>
"""


def _prepare_output(out_dir: Path) -> None:
    """Replaces an earlier site, and nothing else."""
    if (
        out_dir.exists()
        and any(out_dir.iterdir())
        and not (out_dir / ".nojekyll").is_file()
    ):
        raise RuntimeError(f"{out_dir} has other files in it. Choose an empty folder.")
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True)
    (out_dir / ".nojekyll").touch()  # GitHub Pages then serves files as they are


def build_site(out_dir: Path, base_url: str = BASE_URL) -> dict[str, Any]:
    out_dir, base_url = out_dir.resolve(), base_url.rstrip("/")
    _prepare_output(out_dir)
    with (
        tempfile.TemporaryDirectory(prefix="mycuts-pages-") as work,
        ThreadPoolExecutor(len(SAMPLES) + 1) as pool,
    ):
        landing = pool.submit(_build_landing, out_dir, base_url)
        samples = list(
            pool.map(lambda s: _build_sample(s, Path(work), out_dir), SAMPLES)
        )
        landing.result()

    first = out_dir / "samples" / samples[0]["slug"] / "resolved-design.json"
    links = [
        {"text": "Home", "href": "../"},
        {"text": "GitHub", "href": REPO_URL},
        {"text": "Schemas", "href": "../schemas/"},
    ]
    page = render_viewer_html(
        json.loads(first.read_text(encoding="utf-8")),
        showcase={"samples": samples, "links": links, "root": "../"},
        head=_head(base_url),
    )
    (out_dir / "kits").mkdir()
    (out_dir / "kits" / "index.html").write_text(page, encoding="utf-8", newline="\n")

    schemas = sorted(SCHEMAS_DIR.glob("*.schema.json"))
    (out_dir / "schemas").mkdir()
    for path in schemas:
        shutil.copyfile(path, out_dir / "schemas" / path.name)
    (out_dir / "schemas" / "index.html").write_text(
        _schemas_page(schemas), encoding="utf-8", newline="\n"
    )
    (out_dir / "assets").mkdir(exist_ok=True)
    shutil.copyfile(SOCIAL_IMAGE, out_dir / "assets" / SOCIAL_IMAGE.name)
    _refuse_local_paths(out_dir)
    return {"outDir": str(out_dir), "samples": samples, "schemas": len(schemas)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the static mycuts showcase.")
    parser.add_argument("--out", type=Path, default=REPO / "site", help="output folder")
    parser.add_argument(
        "--base-url", default=BASE_URL, help="public address, for link previews"
    )
    args = parser.parse_args()
    print(json.dumps(build_site(args.out, args.base_url), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
