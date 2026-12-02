"""Builds the static GitHub Pages 3D interactive showcase, live JSON Schema directory, and
verified downloadable sample manufacturing package for mycuts.

Usage:
    services/cad-engine/.venv/Scripts/python.exe scripts/build_pages_site.py --out site
"""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import zipfile
from html import escape
from pathlib import Path
from typing import Any

from fabrication.protocol.canonical import canonical_sha256

REPO = Path(__file__).resolve().parents[1]
CATALOG = REPO / "packages" / "catalog"
SCHEMAS_DIR = REPO / "packages" / "design-schema" / "schemas"
OG_IMAGE_SRC = REPO / "docs" / "assets" / "og-preview.png"
PAGES_BASE_URL = "https://christenjacquottet.github.io/mycuts"
REPO_URL = "https://github.com/ChristenJacquottet/mycuts"
SAMPLE_ZIP_NAME = "mycuts-riser-monitor-v1-sample.zip"
LICENSE_FILES = ("LICENSE", "LICENSE-HARDWARE", "NOTICE")
FIXED_ZIP_DATE = (2026, 1, 1, 0, 0, 0)


def _build_riser_request() -> dict[str, Any]:
    tdir = CATALOG / "templates" / "riser.monitor.v1" / "0.1.0"
    template = json.loads((tdir / "manifest.json").read_text(encoding="utf-8"))
    spec = json.loads(
        (tdir / "fixtures" / "accepted" / "default-900.design-spec.json").read_text(
            encoding="utf-8"
        )
    )
    # Use realistic caliper-measured 18 mm birch plywood thickness and 1/4" CNC bit.
    spec["materialSelection"]["stockThicknessMeasuredMm"] = 17.6
    spec["parameters"]["cutterDiameterMm"] = 6.35
    spec["parameters"]["includeFitCoupon"] = True

    materials = [
        json.loads(
            (CATALOG / "materials" / r["id"] / f"{r['version']}.json").read_text(
                encoding="utf-8"
            )
        )
        for r in template["compatibleMaterials"]
    ]
    hardware = [
        json.loads(
            (CATALOG / "hardware" / r["id"] / f"{r['version']}.json").read_text(
                encoding="utf-8"
            )
        )
        for r in template["hardware"]
    ]
    lock = [
        {
            "kind": "template",
            "id": template["id"],
            "version": template["version"],
            "sha256": canonical_sha256(template),
        },
        *[
            {
                "kind": "material",
                "id": m["id"],
                "version": m["version"],
                "sha256": canonical_sha256(m),
            }
            for m in materials
        ],
        *[
            {
                "kind": "hardware",
                "id": h["id"],
                "version": h["version"],
                "sha256": canonical_sha256(h),
            }
            for h in hardware
        ],
    ]
    spec_hash = canonical_sha256(spec)
    return {
        "requestVersion": "0.1.0",
        "mode": "build",
        "identity": {
            "projectId": "prj_pages-showcase-01",
            "revisionId": "rev_pages-showcase-01",
            "buildId": "bld_pages-showcase-01",
            "buildKey": canonical_sha256(
                {"pages": "riser.monitor.v1", "spec": spec_hash}
            ),
            "inputSha256": canonical_sha256({"spec": spec, "lock": lock}),
            "specSha256": spec_hash,
        },
        "designSpec": spec,
        "template": template,
        "materials": materials,
        "hardware": hardware,
        "catalogLock": lock,
    }


def _verify_compiled_package(pkg_dir: Path) -> list[dict[str, Any]]:
    from fabrication.export.verify import verify_manifest, verify_package

    manifest_check, resolved = verify_manifest(pkg_dir)
    checks = [manifest_check]
    if resolved is not None:
        checks.extend(verify_package(pkg_dir, resolved))
    failed = [c for c in checks if c["status"] != "pass"]
    if failed:
        details = "; ".join(
            f"{c['checkId']}: {c['status']} ({c['explanation']})" for c in failed
        )
        raise RuntimeError(
            f"Showcase package failed independent verification: {details}"
        )
    return checks


def _write_deterministic_zip(pkg_dir: Path, zip_path: Path) -> None:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    # Place root LICENSE, LICENSE-HARDWARE (CERN-OHL-P-2.0 §§3-4), and NOTICE at the
    # archive root so standalone ZIP distribution carries all required notices while the
    # nested mycuts-riser-monitor-v1/ package stays untampered for manifest verification.
    entries: list[tuple[str, bytes]] = []
    for name in LICENSE_FILES:
        src = REPO / name
        if not src.is_file():
            raise FileNotFoundError(
                f"Required distribution license file missing: {src}"
            )
        entries.append((name, src.read_bytes()))
    for file_path in sorted(p for p in pkg_dir.rglob("*") if p.is_file()):
        rel = file_path.relative_to(pkg_dir).as_posix()
        entries.append((f"mycuts-riser-monitor-v1/{rel}", file_path.read_bytes()))

    with zipfile.ZipFile(
        zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9
    ) as zf:
        for arcname, payload in entries:
            info = zipfile.ZipInfo(
                filename=arcname,
                date_time=FIXED_ZIP_DATE,
            )
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, payload)


def _verify_sample_zip(zip_path: Path) -> None:
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        missing = [name for name in LICENSE_FILES if name not in names]
        if missing:
            raise RuntimeError(
                f"Sample ZIP {zip_path.name} is missing required license files: {', '.join(missing)}"
            )
        for name in LICENSE_FILES:
            expected = (REPO / name).read_bytes()
            if zf.read(name) != expected:
                raise RuntimeError(
                    f"Sample ZIP {zip_path.name} entry {name} does not match repository root"
                )


def _build_root_index_html(viewer_html: str, verified_count: int) -> str:
    """Adapts the verified package viewer for root-level hosting (`site/index.html`) so it works
    both at `/` and under GitHub Pages subpaths like `/mycuts/`, with Open Graph metadata and
    showcase download/schema links."""
    og_tags = "\n".join(
        [
            '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 32 32%27%3E%3Crect width=%2732%27 height=%2732%27 rx=%276%27 fill=%27%231e293b%27/%3E%3Cpath d=%27M7 13h18v4H7zm3 4h4v8h-4zm8 0h4v8h-4z%27 fill=%27%23eab676%27/%3E%3C/svg%3E">',
            '<meta name="description" content="Interactive 3D WebGL manufacturing package viewer for mycuts: parametric CNC sheet-furniture compiler, dogbone joinery, 2D sheet nesting, STEP/DXF exports, and local MCP server.">',
            '<meta property="og:type" content="website">',
            '<meta property="og:site_name" content="mycuts">',
            '<meta property="og:title" content="mycuts — Interactive 3D CNC Furniture Viewer &amp; Sample Package">',
            '<meta property="og:description" content="Explore a verified riser.monitor.v1 CNC manufacturing package in WebGL (17.6 mm measured ply, 6.35 mm bit, dogbone joinery, 2-piece fit test coupon, 2D nesting, and JSON Schemas).">',
            f'<meta property="og:url" content="{PAGES_BASE_URL}/">',
            f'<meta property="og:image" content="{PAGES_BASE_URL}/assets/og-preview.png">',
            '<meta property="og:image:width" content="1280">',
            '<meta property="og:image:height" content="640">',
            '<meta name="twitter:card" content="summary_large_image">',
            '<meta name="twitter:title" content="mycuts — Parametric CNC Sheet-Furniture Compiler">',
            '<meta name="twitter:description" content="Interactive 3D exploded WebGL viewer, dimensioned dogbone CNC drawings, 2D sheet nesting, and verified downloadable STEP/DXF sample package.">',
            f'<meta name="twitter:image" content="{PAGES_BASE_URL}/assets/og-preview.png">',
        ]
    )
    nav_style = (
        "  .showcase-links { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }\n"
        "  .showcase-link { text-decoration: none; font-size: 12px; font-weight: 600; "
        "color: var(--accent); background: var(--accent-soft); border: 1px solid #bfdbfe; "
        "border-radius: 6px; padding: 4px 10px; }\n"
        "  .showcase-link:hover { background: #dbeafe; }\n"
    )
    nav_html = (
        '<div class="showcase-links">'
        f'<span class="pill pill-ok" id="verify-badge">{verified_count}/{verified_count} PACKAGE CHECKS PASS</span>'
        f'<a class="showcase-link" href="./downloads/{SAMPLE_ZIP_NAME}" download>Download Sample ZIP</a>'
        '<a class="showcase-link" href="./schemas/">JSON Schemas (13)</a>'
        f'<a class="showcase-link" href="{REPO_URL}" target="_blank" rel="noopener">GitHub</a>'
        '<span style="font-size:12px;color:var(--muted);" id="status-line">'
        "Loading manufacturing package...</span>"
        "</div>"
    )

    html = viewer_html
    replacements = [
        (
            "<title>mycuts Viewer — riser.monitor.v1@0.1.0</title>",
            "<title>mycuts — Interactive 3D CNC Viewer (riser.monitor.v1@0.1.0)</title>\n"
            + og_tags,
        ),
        ("</style>", nav_style + "</style>"),
        (
            '<div style="font-size:12px;color:var(--muted);" id="status-line">Loading manufacturing package...</div>',
            nav_html,
        ),
        ('fetch("./part-map.json")', 'fetch("./preview/part-map.json")'),
        ('fetch("./assembly.glb")', 'fetch("./preview/assembly.glb")'),
        ('fetch("../bom.csv")', 'fetch("./bom.csv")'),
        ('fetch("../hardware.csv")', 'fetch("./hardware.csv")'),
        ('fetch("../checks.json")', 'fetch("./checks.json")'),
        ('src="../drawings/sheet-estimate.svg"', 'src="./drawings/sheet-estimate.svg"'),
        (
            'href="../drawings/sheet-estimate.svg"',
            'href="./drawings/sheet-estimate.svg"',
        ),
        ('img.src = "../" + info.files.svg;', 'img.src = "./" + info.files.svg;'),
        ('a.href = "../" + info.files.dxf;', 'a.href = "./" + info.files.dxf;'),
        ('a.href = "../" + info.files.step;', 'a.href = "./" + info.files.step;'),
        (
            'a.href = "../" + info.files.shaperSvg;',
            'a.href = "./" + info.files.shaperSvg;',
        ),
    ]
    for old, new in replacements:
        if old not in html:
            raise RuntimeError(f"Expected snippet not found in viewer.html: {old!r}")
        html = html.replace(old, new, 1)
    return html


def _render_schemas_index(schema_files: list[Path]) -> str:
    items = []
    for path in schema_files:
        doc = json.loads(path.read_text(encoding="utf-8"))
        name = escape(path.name)
        title = escape(str(doc.get("title", path.stem)))
        schema_id = escape(str(doc.get("$id", "")))
        items.append(
            f'<li><a href="./{name}"><code>{name}</code></a> — {title}'
            f'<div class="sid">{schema_id}</div></li>'
        )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>mycuts Canonical JSON Schemas</title>
<style>
  body {{ font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif; max-width: 820px; margin: 40px auto; padding: 0 20px; color: #111827; line-height: 1.5; }}
  a {{ color: #2563eb; text-decoration: none; font-weight: 600; }}
  a:hover {{ text-decoration: underline; }}
  code {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 13px; }}
  ul {{ list-style: none; padding: 0; }}
  li {{ border: 1px solid #e5e7eb; border-radius: 8px; padding: 12px 14px; margin-bottom: 10px; }}
  .sid {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 11px; color: #6b7280; margin-top: 4px; }}
</style>
</head>
<body>
<p><a href="../">&larr; Back to Interactive 3D Viewer</a></p>
<h1>mycuts Canonical JSON Schemas ({len(schema_files)})</h1>
<p>Shared Draft 2020-12 contract schemas used identically by TypeScript and Python.</p>
<ul>
{"".join(items)}
</ul>
</body>
</html>
"""


def build_site(out_dir: Path) -> dict[str, Any]:
    from fabrication.compiler.pipeline import compile_package

    out_dir = out_dir.resolve()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="mycuts-pages-") as tmp:
        pkg_dir = Path(tmp) / "riser-package"
        pkg_dir.mkdir()
        compile_result = compile_package(_build_riser_request(), pkg_dir)
        if not compile_result.get("ok"):
            raise RuntimeError(f"Compilation failed: {compile_result}")
        checks = _verify_compiled_package(pkg_dir)

        # Copy the entire verified package to the site root so relative viewer/package paths match.
        shutil.copytree(pkg_dir, out_dir, dirs_exist_ok=True)

        # Create root interactive index.html with Open Graph tags and showcase links.
        viewer_html = (pkg_dir / "preview" / "viewer.html").read_text(encoding="utf-8")
        (out_dir / "index.html").write_text(
            _build_root_index_html(viewer_html, len(checks)),
            encoding="utf-8",
            newline="\n",
        )

        # Create and re-open verified downloadable sample manufacturing package ZIP.
        zip_path = out_dir / "downloads" / SAMPLE_ZIP_NAME
        _write_deterministic_zip(pkg_dir, zip_path)
        _verify_sample_zip(zip_path)

    # Copy all 13 canonical JSON Schemas to site/schemas/.
    schemas_out = out_dir / "schemas"
    schemas_out.mkdir(parents=True, exist_ok=True)
    schema_files = sorted(SCHEMAS_DIR.glob("*.schema.json"))
    if len(schema_files) != 13:
        raise RuntimeError(f"Expected 13 canonical schemas, found {len(schema_files)}")
    for src in schema_files:
        shutil.copyfile(src, schemas_out / src.name)
    (schemas_out / "index.html").write_text(
        _render_schemas_index(schema_files), encoding="utf-8", newline="\n"
    )

    # Copy OG social preview image if generated.
    if OG_IMAGE_SRC.is_file():
        assets_out = out_dir / "assets"
        assets_out.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(OG_IMAGE_SRC, assets_out / "og-preview.png")

    # Disable Jekyll so GitHub Pages serves static assets verbatim.
    (out_dir / ".nojekyll").write_text("", encoding="utf-8", newline="\n")

    return {
        "ok": True,
        "outDir": str(out_dir),
        "verifiedChecks": len(checks),
        "schemasCopied": len(schema_files),
        "sampleZip": str(zip_path),
        "sampleZipBytes": zip_path.stat().st_size,
        "sampleZipLicenses": list(LICENSE_FILES),
        "ogImageIncluded": (out_dir / "assets" / "og-preview.png").is_file(),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build static GitHub Pages showcase for mycuts."
    )
    parser.add_argument(
        "--out", type=Path, default=Path("site"), help="Output directory"
    )
    args = parser.parse_args(argv)
    summary = build_site(args.out)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
