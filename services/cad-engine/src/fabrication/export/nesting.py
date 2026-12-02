"""Deterministic 2D sheet-nesting estimator (MaxRects Best Short Side Fit) and workshop SVG renderer.

Preserves ADR-008: this is an early material-use estimate only; the fabricator owns final CAM,
nesting, workholding, and toolpaths.
"""

from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any

from fabrication.export.drawings import extract_dxf_paths

DEFAULT_SHEET_LENGTH_MM = 2438.4  # 8 ft
DEFAULT_SHEET_WIDTH_MM = 1219.2  # 4 ft
DEFAULT_KERF_MM = 6.35  # 1/4 in router bit
DEFAULT_MARGIN_MM = 15.0

ADR_008_BANNER = "Nesting estimate only — shop owns final CAM, workholding, and toolpaths (ADR-008)"

_PALETTE = [
    ("#f3e3c8", "#9a6b2f"),
    ("#dcecf8", "#2b6cb0"),
    ("#dff3e4", "#2f7a4b"),
    ("#f6e0e6", "#9d3556"),
    ("#e9e2f8", "#5b42a8"),
    ("#f9ebd2", "#a86420"),
]


@dataclass(frozen=True)
class NestItem:
    part_id: str
    instance_id: str
    name: str
    length_mm: float
    width_mm: float
    grain: str | None
    dxf_path: Path | None = None


@dataclass(frozen=True)
class PlacedItem:
    item: NestItem
    sheet_index: int
    x_mm: float
    y_mm: float
    placed_length_mm: float
    placed_width_mm: float
    rotated: bool


@dataclass(frozen=True)
class SheetLayout:
    sheet_length_mm: float
    sheet_width_mm: float
    kerf_mm: float
    margin_mm: float
    sheet_count: int
    placements: tuple[PlacedItem, ...]
    total_part_area_mm2: float
    total_sheet_area_mm2: float
    utilization_pct: float
    waste_pct: float
    fits_compact_sheet: str | None


@dataclass
class _Rect:
    x: float
    y: float
    w: float
    h: float


class _MaxRectsBin:
    """Deterministic MaxRects 2D bin using Best Short Side Fit (BSSF)."""

    def __init__(self, width: float, height: float) -> None:
        self.width = width
        self.height = height
        self.free: list[_Rect] = [_Rect(0.0, 0.0, width, height)]

    def insert(self, w: float, h: float, allow_rotate: bool) -> tuple[float, float, bool] | None:
        best_score: tuple[float, float, float, float] | None = None
        best_rect: _Rect | None = None
        best_rot = False

        orientations: list[tuple[float, float, bool]] = [(w, h, False)]
        if allow_rotate and abs(w - h) > 1e-6:
            orientations.append((h, w, True))

        for rw, rh, rot in orientations:
            for free in self.free:
                if rw <= free.w + 1e-6 and rh <= free.h + 1e-6:
                    rem_x = free.w - rw
                    rem_y = free.h - rh
                    short_side = min(rem_x, rem_y)
                    long_side = max(rem_x, rem_y)
                    score = (
                        round(short_side, 4),
                        round(long_side, 4),
                        round(free.y, 4),
                        round(free.x, 4),
                    )
                    if best_score is None or score < best_score:
                        best_score = score
                        best_rect = _Rect(free.x, free.y, rw, rh)
                        best_rot = rot

        if best_rect is None:
            return None

        self._place(best_rect)
        return best_rect.x, best_rect.y, best_rot

    def _place(self, used: _Rect) -> None:
        next_free: list[_Rect] = []
        for f in self.free:
            if (
                used.x >= f.x + f.w - 1e-6
                or used.x + used.w <= f.x + 1e-6
                or used.y >= f.y + f.h - 1e-6
                or used.y + used.h <= f.y + 1e-6
            ):
                next_free.append(f)
                continue
            if used.x > f.x + 1e-6:
                next_free.append(_Rect(f.x, f.y, used.x - f.x, f.h))
            if used.x + used.w < f.x + f.w - 1e-6:
                next_free.append(_Rect(used.x + used.w, f.y, (f.x + f.w) - (used.x + used.w), f.h))
            if used.y > f.y + 1e-6:
                next_free.append(_Rect(f.x, f.y, f.w, used.y - f.y))
            if used.y + used.h < f.y + f.h - 1e-6:
                next_free.append(_Rect(f.x, used.y + used.h, f.w, (f.y + f.h) - (used.y + used.h)))

        # Prune rectangles strictly contained inside another free rectangle
        pruned: list[_Rect] = []
        for i, a in enumerate(next_free):
            contained = False
            for j, b in enumerate(next_free):
                if i == j:
                    continue
                if (
                    a.x >= b.x - 1e-6
                    and a.y >= b.y - 1e-6
                    and a.x + a.w <= b.x + b.w + 1e-6
                    and a.y + a.h <= b.y + b.h + 1e-6
                ):
                    contained = True
                    break
            if not contained:
                pruned.append(a)
        self.free = pruned


def _pack(
    items: list[NestItem],
    sheet_length: float,
    sheet_width: float,
    kerf_mm: float,
    margin_mm: float,
) -> tuple[int, list[PlacedItem]] | None:
    usable_w = sheet_length - 2.0 * margin_mm + kerf_mm
    usable_h = sheet_width - 2.0 * margin_mm + kerf_mm
    if usable_w <= 0 or usable_h <= 0:
        return None

    ordered = sorted(
        items,
        key=lambda it: (
            -round(it.length_mm * it.width_mm, 3),
            -max(it.length_mm, it.width_mm),
            it.part_id,
            it.instance_id,
        ),
    )

    bins: list[_MaxRectsBin] = []
    placements: list[PlacedItem] = []

    for item in ordered:
        allow_rotate = item.grain is None
        req_w = item.width_mm + kerf_mm if item.grain == "width" else item.length_mm + kerf_mm
        req_h = item.length_mm + kerf_mm if item.grain == "width" else item.width_mm + kerf_mm
        forced_rot = item.grain == "width"

        placed: PlacedItem | None = None
        for idx, b in enumerate(bins):
            fit = b.insert(req_w, req_h, allow_rotate)
            if fit is not None:
                px, py, rot = fit
                is_rot = forced_rot or rot
                pl = item.width_mm if is_rot else item.length_mm
                pw = item.length_mm if is_rot else item.width_mm
                placed = PlacedItem(item, idx, margin_mm + px, margin_mm + py, pl, pw, is_rot)
                break
        if placed is None:
            b = _MaxRectsBin(usable_w, usable_h)
            fit = b.insert(req_w, req_h, allow_rotate)
            if fit is None:
                # Fallback if edge margin prevented a full-width part: allow zero margin
                return None
            px, py, rot = fit
            bins.append(b)
            is_rot = forced_rot or rot
            pl = item.width_mm if is_rot else item.length_mm
            pw = item.length_mm if is_rot else item.width_mm
            placed = PlacedItem(item, len(bins) - 1, margin_mm + px, margin_mm + py, pl, pw, is_rot)
        placements.append(placed)

    return len(bins), placements


def nest_parts(
    items: list[NestItem],
    sheet_length_mm: float = DEFAULT_SHEET_LENGTH_MM,
    sheet_width_mm: float = DEFAULT_SHEET_WIDTH_MM,
    kerf_mm: float = DEFAULT_KERF_MM,
    margin_mm: float = DEFAULT_MARGIN_MM,
) -> SheetLayout:
    """Packs sheet-CNC part instances onto standard sheets deterministically."""
    if not items:
        return SheetLayout(
            sheet_length_mm=sheet_length_mm,
            sheet_width_mm=sheet_width_mm,
            kerf_mm=kerf_mm,
            margin_mm=margin_mm,
            sheet_count=0,
            placements=(),
            total_part_area_mm2=0.0,
            total_sheet_area_mm2=0.0,
            utilization_pct=0.0,
            waste_pct=0.0,
            fits_compact_sheet=None,
        )

    packed = _pack(items, sheet_length_mm, sheet_width_mm, kerf_mm, margin_mm)
    eff_margin = margin_mm
    if packed is None:
        eff_margin = 0.0
        packed = _pack(items, sheet_length_mm, sheet_width_mm, kerf_mm, 0.0)
    if packed is None:
        # Final fallback: pack with 0 kerf & 0 margin if part is near full sheet size
        packed = _pack(items, sheet_length_mm, sheet_width_mm, 0.0, 0.0)
    if packed is None:
        raise ValueError("Unable to nest parts into the declared sheet stock size")

    sheet_count, placements = packed
    part_area = sum(p.item.length_mm * p.item.width_mm for p in placements)
    sheet_area = sheet_count * sheet_length_mm * sheet_width_mm
    util = round(100.0 * part_area / sheet_area, 1) if sheet_area > 0 else 0.0
    waste = round(max(0.0, 100.0 - util), 1)

    compact: str | None = None
    for label, cw, ch in (
        ("1220 x 610 mm (2x4 ft)", 1220.0, 610.0),
        ("1220 x 1220 mm (4x4 ft)", 1220.0, 1220.0),
    ):
        trial = _pack(items, cw, ch, kerf_mm, margin_mm)
        if trial is not None and trial[0] == 1:
            compact = label
            break

    return SheetLayout(
        sheet_length_mm=sheet_length_mm,
        sheet_width_mm=sheet_width_mm,
        kerf_mm=kerf_mm,
        margin_mm=eff_margin,
        sheet_count=sheet_count,
        placements=tuple(placements),
        total_part_area_mm2=round(part_area, 1),
        total_sheet_area_mm2=round(sheet_area, 1),
        utilization_pct=util,
        waste_pct=waste,
        fits_compact_sheet=compact,
    )


def render_sheet_estimate_svg(
    layout: SheetLayout,
    resolved: dict[str, Any],
    package_dir: Path,
) -> str:
    """Renders a crisp, deterministic workshop SVG showing all nested sheets and cut outlines."""
    template = resolved["template"]
    scale = 0.36  # px per mm -> 2438.4 mm = ~878 px wide
    pad_x = 56.0
    header_h = 112.0
    banner_h = 34.0
    sheet_gap = 56.0
    footer_h = 44.0

    sheet_px_w = layout.sheet_length_mm * scale
    sheet_px_h = layout.sheet_width_mm * scale
    svg_w = round(sheet_px_w + 2.0 * pad_x, 1)
    sheets_n = max(1, layout.sheet_count)
    svg_h = round(
        header_h
        + banner_h
        + sheets_n * sheet_px_h
        + max(0, sheets_n - 1) * sheet_gap
        + footer_h
        + 24.0,
        1,
    )

    unique_parts = sorted({p.item.part_id for p in layout.placements})
    colors = {pid: _PALETTE[i % len(_PALETTE)] for i, pid in enumerate(unique_parts)}
    dxf_cache: dict[str, dict[str, Any]] = {}
    for p in layout.placements:
        if p.item.part_id not in dxf_cache and p.item.dxf_path and p.item.dxf_path.is_file():
            dxf_cache[p.item.part_id] = extract_dxf_paths(
                p.item.dxf_path, p.item.length_mm, p.item.width_mm
            )

    lines: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w:g}" height="{svg_h:g}" '
        f'viewBox="0 0 {svg_w:g} {svg_h:g}" font-family="ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif">',
        f'  <rect width="{svg_w:g}" height="{svg_h:g}" fill="#f8fafc"/>',
        # Header card
        f'  <rect x="20" y="16" width="{svg_w - 40:g}" height="82" rx="10" fill="#ffffff" stroke="#e2e8f0" stroke-width="1"/>',
        f'  <text x="38" y="44" font-size="18" font-weight="700" fill="#0f172a">2D Sheet Nesting Estimate — {escape(template["id"])}@{escape(template["version"])}</text>',
        f'  <text x="38" y="66" font-size="12.5" fill="#475569">'
        f"Sheets: {layout.sheet_count} × ({layout.sheet_length_mm:g} × {layout.sheet_width_mm:g} mm)  ·  "
        f"Pieces: {len(layout.placements)}  ·  Utilization: {layout.utilization_pct:g}%  ·  "
        f"Waste: {layout.waste_pct:g}%  ·  Kerf: {layout.kerf_mm:g} mm  ·  Margin: {layout.margin_mm:g} mm</text>",
    ]
    compact_note = (
        f"Also fits on a single {layout.fits_compact_sheet} hobby sheet."
        if layout.fits_compact_sheet
        else "Standard 4×8 ft sheet layout (grain constraints preserved where declared)."
    )
    lines.append(
        f'  <text x="38" y="85" font-size="11.5" fill="#64748b">{escape(compact_note)}</text>'
    )
    # ADR-008 banner
    lines.extend(
        [
            f'  <rect x="20" y="108" width="{svg_w - 40:g}" height="28" rx="6" fill="#fef3c7" stroke="#f59e0b" stroke-width="1"/>',
            f'  <text x="{svg_w / 2:g}" y="126" text-anchor="middle" font-size="12" font-weight="600" fill="#92400e">{escape(ADR_008_BANNER)}</text>',
        ]
    )

    for sheet_idx in range(layout.sheet_count):
        ox = pad_x
        oy = header_h + banner_h + 18.0 + sheet_idx * (sheet_px_h + sheet_gap)
        sheet_items = [p for p in layout.placements if p.sheet_index == sheet_idx]
        s_area = sum(p.item.length_mm * p.item.width_mm for p in sheet_items)
        s_util = round(100.0 * s_area / (layout.sheet_length_mm * layout.sheet_width_mm), 1)

        lines.append(
            f'  <text x="{ox:g}" y="{oy - 8:g}" font-size="12.5" font-weight="700" fill="#1e293b">'
            f"Sheet {sheet_idx + 1} of {layout.sheet_count} — {len(sheet_items)} piece(s), {s_util:g}% used</text>"
        )
        # Sheet wood backdrop
        lines.append(
            f'  <rect x="{ox:g}" y="{oy:g}" width="{sheet_px_w:g}" height="{sheet_px_h:g}" '
            'fill="#efe6d5" stroke="#64748b" stroke-width="1.5"/>'
        )
        # Ruler ticks every 500 mm
        tick = 500.0
        while tick < layout.sheet_length_mm:
            tx = ox + tick * scale
            lines.append(
                f'  <line x1="{tx:g}" y1="{oy:g}" x2="{tx:g}" y2="{oy + sheet_px_h:g}" '
                'stroke="#cbd5e1" stroke-width="0.6" stroke-dasharray="3,4"/>'
            )
            lines.append(
                f'  <text x="{tx:g}" y="{oy + sheet_px_h + 14:g}" text-anchor="middle" '
                f'font-size="9.5" fill="#64748b">{int(tick)}</text>'
            )
            tick += 500.0
        # Edge margin dashed line
        if layout.margin_mm > 0:
            mpx = layout.margin_mm * scale
            lines.append(
                f'  <rect x="{ox + mpx:g}" y="{oy + mpx:g}" '
                f'width="{sheet_px_w - 2 * mpx:g}" height="{sheet_px_h - 2 * mpx:g}" '
                'fill="none" stroke="#94a3b8" stroke-width="0.8" stroke-dasharray="5,4"/>'
            )

        # Render nested parts with actual cut geometry
        for p in sheet_items:
            fill, stroke = colors[p.item.part_id]
            px = ox + p.x_mm * scale
            py = oy + p.y_mm * scale
            pw = p.placed_length_mm * scale
            ph = p.placed_width_mm * scale

            geom = dxf_cache.get(p.item.part_id)
            if geom and geom["outer_d"]:
                if p.rotated:
                    # Rotate part (length, width) by +90 deg clockwise into (width, length)
                    tx_str = f"translate({px + pw:g},{py:g}) rotate(90) scale({scale:g})"
                else:
                    tx_str = f"translate({px:g},{py:g}) scale({scale:g})"
                combined = " ".join([geom["outer_d"], *geom["inside_ds"]])
                lines.append(f'  <g transform="{tx_str}">')
                lines.append(
                    f'    <path d="{combined}" fill="{fill}" fill-rule="evenodd" '
                    f'stroke="{stroke}" stroke-width="{1.4 / scale:.3f}"/>'
                )
                for inside_d in geom["inside_ds"]:
                    lines.append(
                        f'    <path d="{inside_d}" fill="none" stroke="#2563eb" '
                        f'stroke-width="{1.1 / scale:.3f}"/>'
                    )
                for cx, cy, rad, is_through in geom["circles"]:
                    c_stroke = "#dc2626" if is_through else "#d97706"
                    c_fill = "#efe6d5" if is_through else "none"
                    lines.append(
                        f'    <circle cx="{cx:.3f}" cy="{cy:.3f}" r="{rad:.3f}" '
                        f'fill="{c_fill}" stroke="{c_stroke}" stroke-width="{1.2 / scale:.3f}"/>'
                    )
                lines.append("  </g>")
            else:
                lines.append(
                    f'  <rect x="{px:g}" y="{py:g}" width="{pw:g}" height="{ph:g}" '
                    f'fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
                )

            # Part label centered inside bounding box
            cx_lbl = px + pw / 2.0
            cy_lbl = py + ph / 2.0
            rot_tag = " ↻90°" if p.rotated else ""
            grain_tag = " ⇄" if p.item.grain else ""
            font_sz = 10.5 if min(pw, ph) >= 48 else 8.5
            lines.append(
                f'  <text x="{cx_lbl:g}" y="{cy_lbl - 2:g}" text-anchor="middle" '
                f'font-size="{font_sz:g}" font-weight="700" fill="#0f172a">'
                f"{escape(p.item.instance_id)}{grain_tag}</text>"
            )
            lines.append(
                f'  <text x="{cx_lbl:g}" y="{cy_lbl + 11:g}" text-anchor="middle" '
                f'font-size="{max(7.5, font_sz - 1.5):g}" fill="#334155">'
                f"{p.item.length_mm:g}×{p.item.width_mm:g} mm{rot_tag}</text>"
            )

        # Sheet overall dimension labels
        lines.append(
            f'  <text x="{ox + sheet_px_w / 2:g}" y="{oy + sheet_px_h + 28:g}" text-anchor="middle" '
            f'font-size="10.5" font-weight="600" fill="#475569">{layout.sheet_length_mm:g} mm (length)</text>'
        )
        lines.append(
            f'  <text x="{ox - 24:g}" y="{oy + sheet_px_h / 2:g}" text-anchor="middle" '
            f'transform="rotate(-90 {ox - 24:g} {oy + sheet_px_h / 2:g})" '
            f'font-size="10.5" font-weight="600" fill="#475569">{layout.sheet_width_mm:g} mm (width)</text>'
        )

    # Legend footer
    fy = svg_h - 22.0
    lines.append(
        f'  <text x="24" y="{fy:g}" font-size="10.5" fill="#64748b">'
        "Legend: Charcoal/tinted = CUT-PROFILE-OUTSIDE  ·  Blue = CUT-PROFILE-INSIDE (dogbone slots &amp; cutouts)  ·  "
        "Red = DRILL-THROUGH  ·  Amber = DRILL-BLIND  ·  ⇄ = grain-constrained</text>"
    )
    lines.append("</svg>\n")
    return "\n".join(lines)
