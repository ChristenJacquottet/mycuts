"""Lays sheet-cut parts out on the smallest cut of stock that holds them (ADR-023).

Coordinates are millimetres with the sheet's lower-left corner at the origin, y up, and face grain
along the sheet's length. Every gap leaves room for the bit plus a stated clearance. When a part
cannot be placed with that room it is reported, never squeezed in. This is a suggested layout: the
person running the machine still owns hold-down, feeds, and toolpaths (ADR-008).
"""

from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any

from fabrication.export.dxf_reader import read_drawing
from fabrication.export.settings import EXPORT_SETTINGS, INSIDE_PROFILE_LAYER, OUTLINE_LAYER
from fabrication.geometry.contours import Contour, Point

DEFAULT_SHEET_LENGTH_MM = 2438.4  # 8 ft
DEFAULT_SHEET_WIDTH_MM = 1219.2  # 4 ft
DEFAULT_CUTTER_MM = 6.35  # assumed 1/4 in bit for templates that do not take one

NESTING_NOTICE = (
    "Suggested layout, not a toolpath: check size, hold-down, tabs, and feeds in your CAM (ADR-023)"
)

_PALETTE = [
    ("#f3e3c8", "#9a6b2f"),
    ("#dcecf8", "#2b6cb0"),
    ("#dff3e4", "#2f7a4b"),
    ("#f6e0e6", "#9d3556"),
    ("#e9e2f8", "#5b42a8"),
    ("#f9ebd2", "#a86420"),
]


def part_spacing(cutter_mm: float) -> float:
    """Gap between part outlines: one bit width plus clearance, so cutting one part cannot nick
    the next even when the stock or the bit is slightly off."""
    return cutter_mm + float(EXPORT_SETTINGS["nesting"]["toolClearanceMm"])


def edge_margin(cutter_mm: float) -> float:
    """Border kept free of parts, never narrower than the bit needs to stay on the sheet."""
    return max(float(EXPORT_SETTINGS["nesting"]["minimumEdgeMarginMm"]), part_spacing(cutter_mm))


@dataclass(frozen=True)
class Sheet:
    label: str
    length_mm: float
    width_mm: float


@dataclass(frozen=True)
class NestItem:
    part_id: str
    instance_id: str
    name: str
    length_mm: float
    width_mm: float
    grain: str | None
    dxf_path: Path | None = None
    test_piece: bool = False


@dataclass(frozen=True)
class PlacedItem:
    item: NestItem
    sheet_index: int
    x_mm: float
    y_mm: float
    rotated: bool

    @property
    def placed_length_mm(self) -> float:
        return self.item.width_mm if self.rotated else self.item.length_mm

    @property
    def placed_width_mm(self) -> float:
        return self.item.length_mm if self.rotated else self.item.width_mm

    def locate(self, p: Point) -> Point:
        """A part-local point on the sheet. Rotated parts turn +90 degrees and are never mirrored."""
        if self.rotated:
            return (self.x_mm + self.item.width_mm - p[1], self.y_mm + p[0])
        return (self.x_mm + p[0], self.y_mm + p[1])

    def place(self, contour: Contour) -> Contour:
        return contour.placed(self.x_mm, self.y_mm, self.rotated, self.item.width_mm)


@dataclass(frozen=True)
class SheetFile:
    """One DXF to run. Fit coupons get their own file on the same origin, so they can be cut
    first from the clamped sheet without cutting any furniture."""

    path: str
    sheet_index: int
    purpose: str
    placements: tuple[PlacedItem, ...]


@dataclass(frozen=True)
class SheetLayout:
    sheet: Sheet
    cutter_mm: float
    spacing_mm: float
    margin_mm: float
    sheet_count: int
    placements: tuple[PlacedItem, ...]
    unplaced: tuple[NestItem, ...]

    @property
    def coverage_pct(self) -> float:
        """Share of the sheet inside part bounding boxes. Not a yield: holes count as covered."""
        used = sum(p.item.length_mm * p.item.width_mm for p in self.placements)
        total = self.sheet_count * self.sheet.length_mm * self.sheet.width_mm
        return round(100.0 * used / total, 1) if total else 0.0

    @property
    def files(self) -> tuple[SheetFile, ...]:
        out = []
        for i in range(self.sheet_count):
            on_sheet = [p for p in self.placements if p.sheet_index == i]
            for purpose, suffix, wanted in (
                ("fit-coupon", "-fit-coupon", True),
                ("parts", "", False),
            ):
                group = tuple(p for p in on_sheet if p.item.test_piece is wanted)
                if group:
                    out.append(SheetFile(f"sheets/sheet-{i + 1}{suffix}.dxf", i, purpose, group))
        return tuple(out)

    def record(self) -> dict[str, Any]:
        """The layout as resolved-design.json states it, so a reader can recheck every gap."""
        return {
            "sheetLabel": self.sheet.label,
            "sheetSizeMm": {"length": self.sheet.length_mm, "width": self.sheet.width_mm},
            "sheetCount": self.sheet_count,
            "cutterDiameterMm": self.cutter_mm,
            "partSpacingMm": round(self.spacing_mm, 4),
            "edgeMarginMm": round(self.margin_mm, 4),
            "boundingBoxCoveragePct": self.coverage_pct,
            "files": [
                {
                    "path": f.path,
                    "sheetNumber": f.sheet_index + 1,
                    "purpose": f.purpose,
                    "instanceIds": [p.item.instance_id for p in f.placements],
                }
                for f in self.files
            ],
            "placements": [
                {
                    "instanceId": p.item.instance_id,
                    "partId": p.item.part_id,
                    "sheetNumber": p.sheet_index + 1,
                    "xMm": round(p.x_mm, 4),
                    "yMm": round(p.y_mm, 4),
                    "rotated": p.rotated,
                }
                for p in self.placements
            ],
            "unplacedInstanceIds": [i.instance_id for i in self.unplaced],
        }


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
    items: list[NestItem], sheet: Sheet, spacing: float, margin: float
) -> tuple[int, list[PlacedItem], list[NestItem]]:
    """Places what fits. Each part reserves its box plus one spacing on its right and top."""
    usable_w = sheet.length_mm - 2.0 * margin + spacing
    usable_h = sheet.width_mm - 2.0 * margin + spacing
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
    unplaced: list[NestItem] = []
    for item in ordered:
        turned = item.grain == "width"  # keeps the part's grain along the sheet's grain
        w, h = (item.width_mm, item.length_mm) if turned else (item.length_mm, item.width_mm)
        for index in range(len(bins) + 1):
            target = bins[index] if index < len(bins) else _MaxRectsBin(usable_w, usable_h)
            fit = target.insert(w + spacing, h + spacing, item.grain is None)
            if fit is None:
                continue
            if index == len(bins):
                bins.append(target)
            x, y, rotated = fit
            placements.append(PlacedItem(item, index, margin + x, margin + y, turned or rotated))
            break
        else:
            unplaced.append(item)
    return len(bins), placements, unplaced


def _feet(mm: float) -> str | None:
    feet = mm / 304.8
    return f"{round(feet)}" if abs(feet - round(feet)) < 0.01 else None


def sheet_options(stock_length_mm: float, stock_width_mm: float) -> list[Sheet]:
    """The stock sheet and the halves and quarters it is usually sold or broken down into,
    smallest first. All keep the grain along their length."""
    options = []
    for name, length, width in (
        ("quarter", stock_length_mm / 2.0, stock_width_mm / 2.0),
        ("half", stock_length_mm / 2.0, stock_width_mm),
        ("full", stock_length_mm, stock_width_mm),
    ):
        feet = (_feet(width), _feet(length))
        size = f"{feet[0]} x {feet[1]} ft" if all(feet) else f"{length:g} x {width:g} mm"
        options.append(Sheet(f"{size} ({name} sheet)", round(length, 4), round(width, 4)))
    return options


def nest_parts(
    items: list[NestItem],
    stock_length_mm: float = DEFAULT_SHEET_LENGTH_MM,
    stock_width_mm: float = DEFAULT_SHEET_WIDTH_MM,
    cutter_mm: float = DEFAULT_CUTTER_MM,
) -> SheetLayout:
    """Uses one quarter or half sheet when everything fits on it, otherwise full sheets."""
    spacing, margin = part_spacing(cutter_mm), edge_margin(cutter_mm)
    options = sheet_options(stock_length_mm, stock_width_mm)
    for sheet in options:
        count, placements, unplaced = _pack(items, sheet, spacing, margin)
        if sheet is options[-1] or (count <= 1 and not unplaced):
            break
    return SheetLayout(sheet, cutter_mm, spacing, margin, count, tuple(placements), tuple(unplaced))


_SHEET_PX = 880.0
_PAD = 56.0


def render_sheet_svg(layout: SheetLayout, template: dict[str, Any]) -> str:
    """Draws each sheet from the same placed contours the sheet DXFs contain. Pieces are numbered
    and named in a key below the sheet, so labels never collide on small parts."""
    sheet = layout.sheet
    scale = _SHEET_PX / sheet.length_mm
    sheet_h = sheet.width_mm * scale
    key_rows = [
        -(-sum(p.sheet_index == i for p in layout.placements) // 2)
        for i in range(layout.sheet_count)
    ]
    header = 150.0 + 20.0 * len(layout.unplaced)
    svg_w = _SHEET_PX + 2.0 * _PAD
    svg_h = header + sum(sheet_h + 84.0 + 22.0 * rows for rows in key_rows) + 30.0

    part_ids = sorted({p.item.part_id for p in layout.placements})
    colors = {pid: _PALETTE[i % len(_PALETTE)] for i, pid in enumerate(part_ids)}
    drawings = {
        p.item.part_id: read_drawing(p.item.dxf_path)
        for p in layout.placements
        if p.item.dxf_path is not None
    }
    plural = "sheet" if layout.sheet_count == 1 else "sheets"
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w:g}" height="{svg_h:g}" '
        f'viewBox="0 0 {svg_w:g} {svg_h:g}" font-family="ui-sans-serif, system-ui, -apple-system, Segoe UI, sans-serif">',
        f'  <rect width="{svg_w:g}" height="{svg_h:g}" fill="#f8fafc"/>',
        f'  <text x="{_PAD:g}" y="42" font-size="20" font-weight="700" fill="#0f172a">Cut sheet: {escape(template["id"])}@{escape(template["version"])}</text>',
        f'  <text x="{_PAD:g}" y="68" font-size="14" fill="#334155">{layout.sheet_count} {plural}, '
        f"{escape(sheet.label)}, {sheet.length_mm:g} x {sheet.width_mm:g} mm. "
        f"{len(layout.placements)} pieces, bounding-box coverage {layout.coverage_pct:g}%.</text>",
        f'  <text x="{_PAD:g}" y="90" font-size="14" fill="#334155">For a {layout.cutter_mm:g} mm bit: '
        f"{layout.spacing_mm:g} mm between parts, {layout.margin_mm:g} mm at the edges.</text>",
        f'  <text x="{_PAD:g}" y="114" font-size="13" font-weight="600" fill="#92400e">{escape(NESTING_NOTICE)}</text>',
    ]
    for i, item in enumerate(layout.unplaced):
        out.append(
            f'  <text x="{_PAD:g}" y="{134 + 20 * i:g}" font-size="13" font-weight="700" fill="#b91c1c">'
            f"Does not fit this stock with safe spacing: {escape(item.instance_id)} "
            f"({item.length_mm:g} x {item.width_mm:g} mm)</text>"
        )

    top = header
    for index in range(layout.sheet_count):
        placed = [p for p in layout.placements if p.sheet_index == index]
        out.append(
            f'  <text x="{_PAD:g}" y="{top - 10:g}" font-size="13" font-weight="700" fill="#1e293b">Sheet {index + 1} of {layout.sheet_count}</text>'
        )
        out.append(
            f'  <text x="{_PAD + _SHEET_PX:g}" y="{top - 10:g}" text-anchor="end" font-size="12" fill="#64748b">face grain runs left to right</text>'
        )
        out.append(f'  <g transform="translate({_PAD:g},{top:g}) scale({scale:.6f})">')
        out.append(
            f'    <rect width="{sheet.length_mm:g}" height="{sheet.width_mm:g}" fill="#efe6d5" stroke="#64748b" stroke-width="{1.5 / scale:.3f}"/>'
        )
        m = layout.margin_mm
        out.append(
            f'    <rect x="{m:g}" y="{m:g}" width="{sheet.length_mm - 2 * m:g}" height="{sheet.width_mm - 2 * m:g}" '
            f'fill="none" stroke="#94a3b8" stroke-width="{0.8 / scale:.3f}" stroke-dasharray="{5 / scale:.2f},{4 / scale:.2f}"/>'
        )
        for p in placed:
            fill, stroke = colors[p.item.part_id]
            drawing = drawings.get(p.item.part_id)
            if drawing is None:
                y = sheet.width_mm - p.y_mm - p.placed_width_mm
                out.append(
                    f'    <rect x="{p.x_mm:.3f}" y="{y:.3f}" width="{p.placed_length_mm:.3f}" height="{p.placed_width_mm:.3f}" '
                    f'fill="{fill}" stroke="{stroke}" stroke-width="{1.4 / scale:.3f}"/>'
                )
                continue
            paths = {
                layer: [p.place(c).svg_path(sheet.width_mm) for c in contours]
                for layer, contours in drawing.contours.items()
            }
            inside = paths.pop(INSIDE_PROFILE_LAYER, [])
            body = " ".join([*paths.pop(OUTLINE_LAYER, []), *inside])
            out.append(
                f'    <path d="{body}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}" stroke-width="{1.4 / scale:.3f}"/>'
            )
            for d in inside:
                out.append(
                    f'    <path d="{d}" fill="none" stroke="#2563eb" stroke-width="{1.1 / scale:.3f}"/>'
                )
            for pockets in paths.values():
                for d in pockets:
                    out.append(
                        f'    <path d="{d}" fill="#ede9fe" stroke="#7c3aed" stroke-width="{1.1 / scale:.3f}"/>'
                    )
            for hole in drawing.holes:
                x, y = p.locate((hole.x, hole.y))
                out.append(
                    f'    <circle cx="{x:.3f}" cy="{sheet.width_mm - y:.3f}" r="{hole.radius:.3f}" fill="#efe6d5" stroke="#dc2626" stroke-width="{1.2 / scale:.3f}"/>'
                )
        out.append("  </g>")
        for number, p in enumerate(placed, 1):
            x = _PAD + (p.x_mm + p.placed_length_mm / 2.0) * scale
            y = top + (sheet.width_mm - p.y_mm - p.placed_width_mm / 2.0) * scale
            out.append(
                f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="12" fill="#ffffff" fill-opacity="0.92" stroke="#334155" stroke-width="1"/>'
            )
            out.append(
                f'  <text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">{number}</text>'
            )
            row, column = divmod(number - 1, 2)
            grain = {"length": "grain along length", "width": "grain along width"}.get(
                p.item.grain or "", "any grain"
            )
            note = ", cut first" if p.item.test_piece else ""
            out.append(
                f'  <text x="{_PAD + column * _SHEET_PX / 2:g}" y="{top + sheet_h + 30 + 22 * row:g}" font-size="13" fill="#0f172a">'
                f'<tspan font-weight="700">{number}  {escape(p.item.instance_id)}</tspan>  '
                f"{p.item.length_mm:g} x {p.item.width_mm:g} mm, {grain}{note}</text>"
            )
        top += sheet_h + 84.0 + 22.0 * key_rows[index]
    out.append("</svg>\n")
    return "\n".join(out)
