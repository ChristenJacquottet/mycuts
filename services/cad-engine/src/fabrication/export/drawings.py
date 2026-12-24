"""Dimensioned per-part technical SVGs (`drawings/<part>.svg`) and 1:1 mm Shaper Origin color-coded
SVGs (`drawings/shaper/<part>.svg`), generated directly from the verified part DXF geometry."""

from collections import defaultdict
from html import escape
from pathlib import Path
from typing import Any

from fabrication.export.dxf_reader import read_drawing
from fabrication.export.settings import INSIDE_PROFILE_LAYER, OUTLINE_LAYER, number


def extract_dxf_paths(dxf_path: Path, length_mm: float, width_mm: float) -> dict[str, Any]:
    """Parses a part's DXF into SVG Y-down path data grouped by operation layer."""
    drawing = read_drawing(dxf_path)

    def paths(layer: str) -> list[str]:
        return [c.svg_path(width_mm) for c in drawing.contours.get(layer, [])]

    outer = paths(OUTLINE_LAYER)
    return {
        "length_mm": length_mm,
        "width_mm": width_mm,
        "outer_d": outer[0] if outer else "",
        "inside_ds": paths(INSIDE_PROFILE_LAYER),
        "pocket_ds": {
            layer: paths(layer)
            for layer in sorted(drawing.contours)
            if layer.startswith("CUT-POCKET-")
        },
        "circle_details": [
            {
                "layer": h.layer,
                "cx": h.x,
                "cy_svg": width_mm - h.y,
                "radius": h.radius,
                "through": h.layer.startswith("DRILL-THROUGH-"),
            }
            for h in drawing.holes
        ],
    }


def render_part_svg(
    part: dict[str, Any],
    operations: list[dict[str, Any]],
    dxf_path: Path,
) -> str:
    """Renders a crisp dimensioned technical SVG for a single sheet-CNC part (`drawings/<part>.svg`)."""
    size = part["nominalSizeMm"]
    length = float(size["length"])
    width = float(size["width"])
    thickness = float(size["thickness"])
    geom = extract_dxf_paths(dxf_path, length, width)

    max_draw_w = 700.0
    max_draw_h = 360.0
    scale = min(max_draw_w / max(length, 1.0), max_draw_h / max(width, 1.0))
    draw_w = length * scale
    draw_h = width * scale

    margin_left = 72.0
    margin_right = 110.0
    header_h = 88.0
    margin_top = 34.0
    dim_bottom = 66.0

    # Group operations cleanly for callout summary block
    part_ops = [op for op in operations if op["partId"] == part["partId"]]
    slot_ops = [op for op in part_ops if op["type"] in ("profile-inside", "pocket")]
    drill_ops = [op for op in part_ops if op["type"] == "drill"]

    callout_lines: list[str] = []
    if slot_ops:
        by_layer: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for op in slot_ops:
            by_layer[op["dxfLayer"]].append(op)
        for layer, grp in sorted(by_layer.items()):
            dogbones = sorted(
                {float(op["dogboneDiameterMm"]) for op in grp if op.get("dogboneDiameterMm")}
            )
            db_txt = f" (dogbone Ø{dogbones[0]:g} mm)" if dogbones else ""
            callout_lines.append(f"{len(grp)}× {layer}{db_txt}")
    if drill_ops:
        by_layer = defaultdict(list)
        for op in drill_ops:
            by_layer[op["dxfLayer"]].append(op)
        for layer, grp in sorted(by_layer.items()):
            d = grp[0]["diameterMm"]
            face = grp[0]["face"]
            depth = grp[0]["depthMm"]
            desc = "THRU" if grp[0]["through"] else f"BLIND Z{depth:g} mm Face {face}"
            callout_lines.append(f"{len(grp)}× Ø{d:g} mm {desc} [{layer}]")
    if not callout_lines:
        callout_lines.append("Perimeter profile cut only [CUT-PROFILE-OUTSIDE]")

    info_h = 46.0 + 18.0 * len(callout_lines)
    svg_w = max(760.0, round(margin_left + draw_w + margin_right, 1))
    ox = round((svg_w - draw_w - 30.0) / 2.0, 1)
    oy = round(header_h + margin_top, 1)
    svg_h = round(oy + draw_h + dim_bottom + info_h + 24.0, 1)

    grain = part.get("grainDirection") or "unspecified"
    qty = part["quantity"]
    mat = f"{part['material']['id']}@{part['material']['version']}"

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w:g}" height="{svg_h:g}" '
        f'viewBox="0 0 {svg_w:g} {svg_h:g}" font-family="ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif">',
        "  <defs>",
        '    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">',
        '      <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#334155"/>',
        "    </marker>",
        "  </defs>",
        f'  <rect width="{svg_w:g}" height="{svg_h:g}" fill="#f8fafc"/>',
        # Title block
        f'  <rect x="20" y="16" width="{svg_w - 40:g}" height="68" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>',
        f'  <text x="36" y="42" font-size="16" font-weight="700" fill="#0f172a">{escape(part["partId"])} — {escape(part["name"])}</text>',
        f'  <text x="36" y="64" font-size="12" fill="#475569">'
        f"Qty: {qty}  ·  Size: {number(length)} × {number(width)} × {number(thickness)} mm ({escape(part['thicknessBasis'])})  ·  "
        f"Grain: {escape(grain)}  ·  Material: {escape(mat)}</text>",
        # Drawing frame
        f'  <rect x="20" y="{header_h + 6:g}" width="{svg_w - 40:g}" height="{draw_h + dim_bottom + 24:g}" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>',
    ]

    # Actual scaled vector geometry
    combined_fill = " ".join([geom["outer_d"], *geom["inside_ds"]])
    lines.append(f'  <g transform="translate({ox:g},{oy:g}) scale({scale:.6f})">')
    if combined_fill:
        lines.append(
            f'    <path d="{combined_fill}" fill="#f4e6cf" fill-rule="evenodd" '
            f'stroke="#1e293b" stroke-width="{2.0 / scale:.3f}"/>'
        )
    for inside_d in geom["inside_ds"]:
        lines.append(
            f'    <path d="{inside_d}" fill="none" stroke="#2563eb" '
            f'stroke-width="{1.7 / scale:.3f}"/>'
        )
    for pocket_list in geom["pocket_ds"].values():
        for pd in pocket_list:
            lines.append(
                f'    <path d="{pd}" fill="#ede9fe" fill-opacity="0.55" stroke="#7c3aed" '
                f'stroke-width="{1.5 / scale:.3f}" stroke-dasharray="{6 / scale:.2f},{4 / scale:.2f}"/>'
            )
    for c in geom["circle_details"]:
        cx, cy, rad = c["cx"], c["cy_svg"], c["radius"]
        stroke = "#dc2626" if c["through"] else "#d97706"
        fill = "#ffffff" if c["through"] else "#fef3c7"
        dash = "" if c["through"] else f' stroke-dasharray="{4 / scale:.2f},{3 / scale:.2f}"'
        lines.append(
            f'    <circle cx="{cx:.3f}" cy="{cy:.3f}" r="{rad:.3f}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{1.7 / scale:.3f}"{dash}/>'
        )
        cross = max(rad * 0.45, 4.0 / scale)
        lines.append(
            f'    <line x1="{cx - cross:.3f}" y1="{cy:.3f}" x2="{cx + cross:.3f}" y2="{cy:.3f}" '
            f'stroke="{stroke}" stroke-width="{0.8 / scale:.3f}"/>'
        )
        lines.append(
            f'    <line x1="{cx:.3f}" y1="{cy - cross:.3f}" x2="{cx:.3f}" y2="{cy + cross:.3f}" '
            f'stroke="{stroke}" stroke-width="{0.8 / scale:.3f}"/>'
        )
    lines.append("  </g>")

    # Overall Length dimension line (bottom)
    dy_dim = oy + draw_h + 26.0
    lines.extend(
        [
            f'  <line x1="{ox:g}" y1="{oy + draw_h + 6:g}" x2="{ox:g}" y2="{dy_dim + 8:g}" stroke="#94a3b8" stroke-width="0.9"/>',
            f'  <line x1="{ox + draw_w:g}" y1="{oy + draw_h + 6:g}" x2="{ox + draw_w:g}" y2="{dy_dim + 8:g}" stroke="#94a3b8" stroke-width="0.9"/>',
            f'  <line x1="{ox + 4:g}" y1="{dy_dim:g}" x2="{ox + draw_w - 4:g}" y2="{dy_dim:g}" '
            'stroke="#334155" stroke-width="1.2" marker-start="url(#arrow)" marker-end="url(#arrow)"/>',
            f'  <rect x="{ox + draw_w / 2 - 44:g}" y="{dy_dim - 10:g}" width="88" height="20" rx="4" fill="#ffffff"/>',
            f'  <text x="{ox + draw_w / 2:g}" y="{dy_dim + 4:g}" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">{number(length)} mm</text>',
        ]
    )

    # Overall Width dimension line (right)
    dx_dim = ox + draw_w + 26.0
    lines.extend(
        [
            f'  <line x1="{ox + draw_w + 6:g}" y1="{oy:g}" x2="{dx_dim + 8:g}" y2="{oy:g}" stroke="#94a3b8" stroke-width="0.9"/>',
            f'  <line x1="{ox + draw_w + 6:g}" y1="{oy + draw_h:g}" x2="{dx_dim + 8:g}" y2="{oy + draw_h:g}" stroke="#94a3b8" stroke-width="0.9"/>',
            f'  <line x1="{dx_dim:g}" y1="{oy + 4:g}" x2="{dx_dim:g}" y2="{oy + draw_h - 4:g}" '
            'stroke="#334155" stroke-width="1.2" marker-start="url(#arrow)" marker-end="url(#arrow)"/>',
            f'  <text x="{dx_dim + 16:g}" y="{oy + draw_h / 2 + 4:g}" font-size="12" font-weight="700" fill="#0f172a">{number(width)} mm</text>',
        ]
    )

    # Operations & Layer Legend box
    box_y = oy + draw_h + dim_bottom + 10.0
    lines.append(
        f'  <rect x="20" y="{box_y:g}" width="{svg_w - 40:g}" height="{info_h:g}" rx="8" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>'
    )
    lines.append(
        f'  <text x="36" y="{box_y + 22:g}" font-size="11.5" font-weight="700" fill="#1e293b">CNC Operations (Face A view, finished size mm — no cutter compensation applied, ADR-016)</text>'
    )
    for idx, text in enumerate(callout_lines):
        lines.append(
            f'  <text x="40" y="{box_y + 42 + idx * 18:g}" font-size="11" fill="#334155">• {escape(text)}</text>'
        )
    lines.append("</svg>\n")
    return "\n".join(lines)


def render_shaper_origin_svg(
    part: dict[str, Any],
    operations: list[dict[str, Any]],
    dxf_path: Path,
) -> str:
    """Renders a 1:1 millimetre Shaper Origin color-coded SVG (`drawings/shaper/<part>.svg`).

    Shaper Origin color convention:
      - Black fill/stroke (#000000): Exterior profile cut (through)
      - White fill, black stroke (#ffffff / #000000): Interior profile / through-hole cut
      - Gray fill/stroke (#7f7f7f): Pocket / blind drill (carries shaper:cutDepth)
      - Blue stroke, no fill (#0068ff): Non-cutting alignment/stock guide
    """
    size = part["nominalSizeMm"]
    length = float(size["length"])
    width = float(size["width"])
    thickness = float(size["thickness"])
    geom = extract_dxf_paths(dxf_path, length, width)

    depth_by_layer: dict[str, float] = {}
    for op in operations:
        if op["partId"] == part["partId"] and op.get("depthMm") is not None:
            depth_by_layer[op["dxfLayer"]] = float(op["depthMm"])

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'xmlns:shaper="http://www.shapertools.com/namespaces/shaper" '
        f'width="{number(length)}mm" height="{number(width)}mm" viewBox="0 0 {number(length)} {number(width)}">',
        f"  <!-- EXPERIMENTAL Shaper Origin 1:1 mm export (untested on physical Origin hardware): {escape(part['partId'])} ({number(length)} x {number(width)} x {number(thickness)} mm) -->",
        # Non-cutting reference guide (stock bounding box)
        '  <g id="guides">',
        f'    <rect x="0" y="0" width="{number(length)}" height="{number(width)}" fill="none" stroke="#0068ff" stroke-width="0.25" shaper:cutType="guide"/>',
        "  </g>",
        # Exterior cut (black)
        '  <g id="exterior-cut">',
    ]
    if geom["outer_d"]:
        lines.append(
            f'    <path d="{geom["outer_d"]}" fill="#000000" stroke="#000000" stroke-width="0.2" '
            f'shaper:cutType="exterior" shaper:cutDepth="{number(thickness)}mm"/>'
        )
    lines.append("  </g>")

    # Interior through-cuts (white with black outline)
    lines.append('  <g id="interior-cuts">')
    for inside_d in geom["inside_ds"]:
        lines.append(
            f'    <path d="{inside_d}" fill="#ffffff" stroke="#000000" stroke-width="0.2" '
            f'shaper:cutType="interior" shaper:cutDepth="{number(thickness)}mm"/>'
        )
    for c in geom["circle_details"]:
        if c["through"]:
            lines.append(
                f'    <circle cx="{c["cx"]:.3f}" cy="{c["cy_svg"]:.3f}" r="{c["radius"]:.3f}" '
                f'fill="#ffffff" stroke="#000000" stroke-width="0.2" '
                f'shaper:cutType="interior" shaper:cutDepth="{number(thickness)}mm"/>'
            )
    lines.append("  </g>")

    # Blind pockets and blind drills (gray with cutDepth)
    lines.append('  <g id="pockets-and-blind-drills">')
    for layer, pocket_list in geom["pocket_ds"].items():
        d_mm = depth_by_layer.get(layer, thickness / 2.0)
        for pd in pocket_list:
            lines.append(
                f'    <path d="{pd}" fill="#7f7f7f" stroke="#7f7f7f" stroke-width="0.2" '
                f'shaper:cutType="pocket" shaper:cutDepth="{d_mm:g}mm"/>'
            )
    for c in geom["circle_details"]:
        if not c["through"]:
            d_mm = depth_by_layer.get(c["layer"], thickness / 2.0)
            lines.append(
                f'    <circle cx="{c["cx"]:.3f}" cy="{c["cy_svg"]:.3f}" r="{c["radius"]:.3f}" '
                f'fill="#7f7f7f" stroke="#7f7f7f" stroke-width="0.2" '
                f'shaper:cutType="pocket" shaper:cutDepth="{d_mm:g}mm"/>'
            )
    lines.append("  </g>")
    lines.append("</svg>\n")
    return "\n".join(lines)
