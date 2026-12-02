"""Renders publication-grade isometric 3D SVGs directly from verified mycuts assembly GLBs and
copies real generated 2D CNC drawings and nesting estimates into docs/gallery/.

Usage:
    services/cad-engine/.venv/Scripts/python.exe scripts/render-gallery.py
"""

import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path
from typing import Any, cast

import numpy as np
import trimesh

from fabrication.compiler.pipeline import compile_package
from fabrication.protocol.canonical import canonical_sha256

REPO = Path(__file__).resolve().parents[1]
CATALOG = REPO / "packages" / "catalog"
GALLERY = REPO / "docs" / "gallery"

# Warm Baltic-birch workshop palette (RGB 0..255) per part index
PART_COLORS = [
    (234, 203, 156),  # warm birch top
    (214, 177, 128),  # side birch
    (223, 189, 141),  # stretcher/rail
    (204, 165, 118),  # divider
    (186, 214, 238),  # fit coupon slot (cool workshop accent)
    (162, 196, 226),  # fit coupon tab (cool workshop accent)
]


def _make_request(template_id: str, fixture_rel: str) -> dict[str, Any]:
    tdir = CATALOG / "templates" / template_id / "0.1.0"
    template = json.loads((tdir / "manifest.json").read_text(encoding="utf-8"))
    spec = json.loads((tdir / fixture_rel).read_text(encoding="utf-8"))
    materials = [
        json.loads(
            (CATALOG / "materials" / r["id"] / f"{r['version']}.json").read_text(
                "utf-8"
            )
        )
        for r in template["compatibleMaterials"]
    ]
    hardware = [
        json.loads(
            (CATALOG / "hardware" / r["id"] / f"{r['version']}.json").read_text("utf-8")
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
            "projectId": "prj_gallery-render-01",
            "revisionId": "rev_gallery-render-01",
            "buildId": "bld_gallery-render-01",
            "buildKey": canonical_sha256({"gallery": template_id, "spec": spec_hash}),
            "inputSha256": canonical_sha256({"spec": spec, "lock": lock}),
            "specSha256": spec_hash,
        },
        "designSpec": spec,
        "template": template,
        "materials": materials,
        "hardware": hardware,
        "catalogLock": lock,
    }


def _render_glb_iso_svg(
    glb_path: Path,
    title: str,
    subtitle: str,
    badge: str,
    az_deg: float = 36.0,
    el_deg: float = 28.0,
    width_px: float = 760.0,
    height_px: float = 470.0,
) -> str:
    glb_sha = hashlib.sha256(glb_path.read_bytes()).hexdigest()[:12]
    scene = cast(trimesh.Scene, trimesh.load(glb_path, force="scene"))
    parents = scene.graph.transforms.parents

    # Build orthographic camera basis in glTF Y-up coordinates
    az = math.radians(az_deg)
    el = math.radians(el_deg)
    cam_dir = np.array(
        [math.cos(el) * math.sin(az), math.sin(el), math.cos(el) * math.cos(az)],
        dtype=np.float64,
    )
    cam_dir /= np.linalg.norm(cam_dir)
    up_ref = np.array([0.0, 1.0, 0.0], dtype=np.float64)
    right = np.cross(up_ref, cam_dir)
    right /= np.linalg.norm(right)
    up = np.cross(cam_dir, right)

    light_key = np.array([0.45, 0.82, 0.55], dtype=np.float64)
    light_key /= np.linalg.norm(light_key)
    light_fill = np.array([-0.65, 0.35, -0.40], dtype=np.float64)
    light_fill /= np.linalg.norm(light_fill)

    owner_names: list[str] = []
    geom_entries: list[tuple[str, np.ndarray, np.ndarray, np.ndarray]] = []
    all_verts_2d: list[np.ndarray] = []

    for node in sorted(scene.graph.nodes_geometry):
        owner = node
        while (
            owner in parents
            and parents[owner] != "assembly"
            and parents[owner] != "world"
        ):
            owner = parents[owner]
        if owner not in owner_names:
            owner_names.append(owner)
        matrix, gname = scene.graph[node]
        mesh = scene.geometry[gname]
        verts = trimesh.transform_points(mesh.vertices, matrix)
        faces = np.asarray(mesh.faces)
        # Project vertices
        u = verts @ right
        v = verts @ up
        d = verts @ cam_dir
        all_verts_2d.append(np.column_stack([u, v]))
        geom_entries.append((owner, verts, faces, np.column_stack([u, v, d])))

    color_by_owner = {
        name: PART_COLORS[i % len(PART_COLORS)]
        for i, name in enumerate(sorted(owner_names))
    }

    pts = np.vstack(all_verts_2d)
    min_u, min_v = pts.min(axis=0)
    max_u, max_v = pts.max(axis=0)
    span_u = max(float(max_u - min_u), 1e-4)
    span_v = max(float(max_v - min_v), 1e-4)

    header_h = 74.0
    footer_h = 34.0
    pad_x = 46.0
    pad_y = 26.0
    avail_w = width_px - 2.0 * pad_x
    avail_h = height_px - header_h - footer_h - 2.0 * pad_y
    scale = min(avail_w / span_u, avail_h / span_v)
    cx_u = (min_u + max_u) / 2.0
    cy_v = (min_v + max_v) / 2.0
    cx_px = width_px / 2.0
    cy_px = header_h + pad_y + avail_h / 2.0

    # Collect visible triangles sorted back-to-front by centroid depth
    tris: list[tuple[float, str, str]] = []
    for owner, verts, faces, proj in geom_entries:
        base_rgb = color_by_owner[owner]
        v0 = verts[faces[:, 0]]
        v1 = verts[faces[:, 1]]
        v2 = verts[faces[:, 2]]
        normals = np.cross(v1 - v0, v2 - v0)
        lens = np.linalg.norm(normals, axis=1)
        valid = lens > 1e-12
        normals = normals[valid] / lens[valid, None]
        f_valid = faces[valid]
        # Backface cull in camera view direction
        facing = normals @ cam_dir
        keep = facing > -1e-4
        normals = normals[keep]
        f_valid = f_valid[keep]

        # Subtle directional workshop shading
        k_dot = np.clip(normals @ light_key, 0.0, 1.0)
        f_dot = np.clip(normals @ light_fill, 0.0, 1.0)
        shade = 0.48 + 0.42 * k_dot + 0.14 * f_dot

        p0 = proj[f_valid[:, 0]]
        p1 = proj[f_valid[:, 1]]
        p2 = proj[f_valid[:, 2]]
        depths = (p0[:, 2] + p1[:, 2] + p2[:, 2]) / 3.0

        for idx in range(len(f_valid)):
            a, b_pt, c = p0[idx], p1[idx], p2[idx]
            ax = cx_px + (float(a[0]) - cx_u) * scale
            ay = cy_px - (float(a[1]) - cy_v) * scale
            bx = cx_px + (float(b_pt[0]) - cx_u) * scale
            by = cy_px - (float(b_pt[1]) - cy_v) * scale
            cx2 = cx_px + (float(c[0]) - cx_u) * scale
            cy2 = cy_px - (float(c[1]) - cy_v) * scale
            area_px = abs((bx - ax) * (cy2 - ay) - (cx2 - ax) * (by - ay)) * 0.5
            if area_px < 0.5:
                continue
            sh = float(shade[idx])
            r = min(255, int(base_rgb[0] * sh))
            g = min(255, int(base_rgb[1] * sh))
            b = min(255, int(base_rgb[2] * sh))
            fill = f"#{r:02x}{g:02x}{b:02x}"
            tris.append(
                (
                    float(depths[idx]),
                    f"M{ax:.1f} {ay:.1f}L{bx:.1f} {by:.1f}L{cx2:.1f} {cy2:.1f}Z",
                    fill,
                )
            )

    tris.sort(key=lambda item: item[0])

    # Build clean crisp SVG
    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_px:g}" height="{height_px:g}" '
        f'viewBox="0 0 {width_px:g} {height_px:g}" font-family="ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif">',
        "  <defs>",
        '    <radialGradient id="studioBg" cx="50%" cy="46%" r="65%">',
        '      <stop offset="0%" stop-color="#ffffff"/>',
        '      <stop offset="100%" stop-color="#eef2f6"/>',
        "    </radialGradient>",
        "  </defs>",
        f'  <rect width="{width_px:g}" height="{height_px:g}" rx="12" fill="url(#studioBg)" stroke="#dce2ea" stroke-width="1.2"/>',
        f'  <text x="24" y="34" font-size="18" font-weight="700" fill="#0f172a">{title}</text>',
        f'  <text x="24" y="55" font-size="12.5" fill="#475569">{subtitle}</text>',
        f'  <rect x="{width_px - 224:g}" y="18" width="200" height="24" rx="12" fill="#fef3c7" stroke="#f59e0b" stroke-width="1"/>',
        f'  <text x="{width_px - 124:g}" y="34" text-anchor="middle" font-size="10.5" font-weight="700" fill="#92400e">{badge}</text>',
        '  <g stroke-linejoin="round">',
    ]
    # Batch consecutive same-fill triangles in painter's order for compact SVG output
    i = 0
    while i < len(tris):
        fill = tris[i][2]
        batch = [tris[i][1]]
        i += 1
        while i < len(tris) and tris[i][2] == fill:
            batch.append(tris[i][1])
            i += 1
        lines.append(
            f'    <path d="{"".join(batch)}" fill="{fill}" stroke="{fill}" stroke-width="0.4"/>'
        )
    lines.append("  </g>")
    # Overlay crisp silhouette/feature edges for architectural drafting look
    edge_paths: list[str] = []
    for _, verts, faces, proj in geom_entries:
        tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
        angles = tm.face_adjacency_angles
        edges = tm.face_adjacency_edges
        sharp = edges[angles > math.radians(32.0)]
        for a, b in sharp:
            pa, pb = proj[a], proj[b]
            x1 = cx_px + (float(pa[0]) - cx_u) * scale
            y1 = cy_px - (float(pa[1]) - cy_v) * scale
            x2 = cx_px + (float(pb[0]) - cx_u) * scale
            y2 = cy_px - (float(pb[1]) - cy_v) * scale
            if math.hypot(x2 - x1, y2 - y1) >= 1.2:
                edge_paths.append(f"M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}")
    if edge_paths:
        lines.append(
            f'  <path d="{" ".join(edge_paths)}" stroke="#2c3a4b" stroke-opacity="0.34" stroke-width="0.7" fill="none"/>'
        )
    lines.append(
        f'  <text x="24" y="{height_px - 14:g}" font-size="10.5" fill="#64748b">'
        f"Rendered directly from verified assembly.glb (SHA-256 {glb_sha}…) · Unqualified prototype geometry · Not physically cut yet</text>"
    )
    lines.append("</svg>\n")
    return "\n".join(lines)


def main() -> None:
    GALLERY.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="mycuts-gallery-") as tmp:
        root = Path(tmp)

        riser_out = root / "riser"
        riser_out.mkdir()
        compile_package(
            _make_request(
                "riser.monitor.v1", "fixtures/accepted/default-900.design-spec.json"
            ),
            riser_out,
        )
        (GALLERY / "riser-monitor-3d.svg").write_text(
            _render_glb_iso_svg(
                riser_out / "preview" / "assembly.glb",
                "riser.monitor.v1 — Slotted CNC Monitor Riser + 2-Piece Fit Coupon",
                "900 × 240 × 110 mm · Dogbone tab-and-slot joinery (Ø6.35 mm bit) · Zero customer drilling",
                "UNQUALIFIED · PROTOTYPE",
                az_deg=34.0,
                el_deg=26.0,
            ),
            encoding="utf-8",
            newline="\n",
        )
        shutil.copyfile(
            riser_out / "drawings" / "sheet-estimate.svg",
            GALLERY / "riser-sheet-nesting.svg",
        )
        shutil.copyfile(
            riser_out / "drawings" / "top-deck.svg",
            GALLERY / "riser-dogbone-top-deck.svg",
        )
        shutil.copyfile(
            riser_out / "drawings" / "fit-coupon-slot.svg",
            GALLERY / "riser-fit-coupon.svg",
        )

        desk_out = root / "desk"
        desk_out.mkdir()
        compile_package(
            _make_request(
                "desk.plywood.fixed.v1",
                "fixtures/accepted/reference-development-only.design-spec.json",
            ),
            desk_out,
        )
        (GALLERY / "desk-fixed-3d.svg").write_text(
            _render_glb_iso_svg(
                desk_out / "preview" / "assembly.glb",
                "desk.plywood.fixed.v1 — Reference Fixed Plywood Carcass",
                "1650 × 629 × 146 mm · Ported reference geometry · 5 plywood pieces + 1 cleat + Ø60 mm grommets",
                "UNQUALIFIED · REFERENCE",
                az_deg=38.0,
                el_deg=30.0,
            ),
            encoding="utf-8",
            newline="\n",
        )
    print(f"Rendered gallery SVGs into {GALLERY}")


if __name__ == "__main__":
    main()
