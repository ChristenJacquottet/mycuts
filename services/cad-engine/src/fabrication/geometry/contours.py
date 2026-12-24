"""Closed 2D cut contours made of lines and arcs, independent of the CAD kernel.

A contour is what a router bit follows. This module reads contours back from DXF entities,
measures them, moves them onto a sheet, and answers one physical question: can a round bit of a
given radius touch every point of this edge without cutting into the part (ADR-022)?
"""

import math
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

Point = tuple[float, float]
WasteSide = Literal["outside", "inside"]

JOIN_TOLERANCE_MM = 1e-3
REACH_TOLERANCE_MM = 5e-3
_SAMPLE_STEP_MM = 1.0
_END_INSET_MM = 1e-3  # samples this close to a vertex expose sharp corners
_TANGENT_TOLERANCE_RAD = math.radians(0.5)


@dataclass(frozen=True)
class Segment:
    """A line (bulge 0) or arc. Bulge is DXF's: tan(sweep / 4), positive counter-clockwise."""

    start: Point
    end: Point
    bulge: float = 0.0

    @property
    def is_arc(self) -> bool:
        return abs(self.bulge) > 1e-9

    @property
    def sweep(self) -> float:
        """Signed included angle in radians; zero for a line."""
        return 4.0 * math.atan(self.bulge)

    @property
    def chord(self) -> float:
        return math.dist(self.start, self.end)

    @property
    def radius(self) -> float:
        return self.chord / (2.0 * math.sin(abs(self.sweep) / 2.0)) if self.is_arc else math.inf

    @property
    def center(self) -> Point:
        if not self.is_arc:
            raise ValueError("A line has no center")
        (x0, y0), (x1, y1) = self.start, self.end
        # Signed distance from the chord midpoint to the center along the chord's left normal.
        k = (1.0 - self.bulge**2) / (4.0 * self.bulge)
        return ((x0 + x1) / 2.0 - (y1 - y0) * k, (y0 + y1) / 2.0 + (x1 - x0) * k)

    @property
    def length(self) -> float:
        return self.radius * abs(self.sweep) if self.is_arc else self.chord

    def reversed(self) -> "Segment":
        return Segment(self.end, self.start, -self.bulge)

    def at(self, t: float) -> tuple[Point, Point]:
        """Point and unit tangent (direction of travel) at parameter t in 0..1."""
        (x0, y0), (x1, y1) = self.start, self.end
        if not self.is_arc:
            d = self.chord or 1.0
            return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t), ((x1 - x0) / d, (y1 - y0) / d)
        cx, cy = self.center
        r, sweep = self.radius, self.sweep
        angle = math.atan2(y0 - cy, x0 - cx) + sweep * t
        turn = math.copysign(1.0, sweep)
        return (
            (cx + r * math.cos(angle), cy + r * math.sin(angle)),
            (-math.sin(angle) * turn, math.cos(angle) * turn),
        )

    def extremes(self) -> list[Point]:
        """Endpoints plus any axis-extreme point an arc passes through."""
        points = [self.start, self.end]
        if self.is_arc:
            cx, cy = self.center
            r, sweep = self.radius, self.sweep
            a0 = math.atan2(self.start[1] - cy, self.start[0] - cx)
            for quarter in range(4):
                angle = quarter * math.pi / 2.0
                travelled = (angle - a0) % math.tau if sweep > 0 else (a0 - angle) % math.tau
                if 1e-9 < travelled < abs(sweep) - 1e-9:
                    points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
        return points


@dataclass(frozen=True)
class Contour:
    """A closed loop: each segment ends where the next begins, and the last meets the first."""

    segments: tuple[Segment, ...]

    @property
    def signed_area(self) -> float:
        area = 0.0
        for s in self.segments:
            area += (s.start[0] * s.end[1] - s.end[0] * s.start[1]) / 2.0
            if s.is_arc:
                area += s.radius**2 * (s.sweep - math.sin(s.sweep)) / 2.0
        return area

    @property
    def bounds(self) -> tuple[float, float, float, float]:
        points = [p for s in self.segments for p in s.extremes()]
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        return min(xs), min(ys), max(xs), max(ys)

    def counter_clockwise(self) -> "Contour":
        if self.signed_area >= 0:
            return self
        return Contour(tuple(s.reversed() for s in reversed(self.segments)))

    def placed(self, x: float, y: float, rotated: bool, width: float) -> "Contour":
        """Moves a part-local contour onto a sheet. A rotated part turns +90 degrees (counter-
        clockwise, never mirrored, so face A stays up) and its box corner lands on (x, y)."""

        def move(p: Point) -> Point:
            return (x + width - p[1], y + p[0]) if rotated else (x + p[0], y + p[1])

        return Contour(tuple(Segment(move(s.start), move(s.end), s.bulge) for s in self.segments))

    def points(self) -> list[tuple[float, float, float]]:
        """(x, y, bulge) vertices, the form a closed LWPOLYLINE stores."""
        return [(s.start[0], s.start[1], s.bulge) for s in self.segments]

    def svg_path(self, height: float) -> str:
        """SVG path data, flipping DXF's y-up into SVG's y-down over the given height."""

        def at(p: Point) -> str:
            return f"{p[0]:.3f} {height - p[1]:.3f}"

        out = [f"M {at(self.segments[0].start)}"]
        for s in self.segments:
            if s.is_arc:
                large, sweep = int(abs(s.sweep) > math.pi), int(s.bulge < 0)
                out.append(f"A {s.radius:.3f} {s.radius:.3f} 0 {large} {sweep} {at(s.end)}")
            else:
                out.append(f"L {at(s.end)}")
        return " ".join([*out, "Z"])


def closed(segments: Iterable[Segment]) -> Contour:
    """Builds a contour from ordered segments, refusing gaps instead of papering over them."""
    ordered = tuple(segments)
    if not ordered:
        raise ValueError("A contour needs at least one segment")
    for a, b in zip(ordered, (*ordered[1:], ordered[0]), strict=True):
        if math.dist(a.end, b.start) > JOIN_TOLERANCE_MM:
            raise ValueError(f"Contour is open: gap between {a.end} and {b.start}")
    return Contour(ordered)


def _loose_segment(entity: Any) -> Segment:
    if entity.dxftype() == "LINE":
        s, e = entity.dxf.start, entity.dxf.end
        return Segment((float(s[0]), float(s[1])), (float(e[0]), float(e[1])))
    cx, cy, r = float(entity.dxf.center[0]), float(entity.dxf.center[1]), float(entity.dxf.radius)
    a0, a1 = float(entity.dxf.start_angle), float(entity.dxf.end_angle)
    sweep = math.radians((a1 - a0) % 360.0 or 360.0)
    a0, a1 = math.radians(a0), math.radians(a1)
    return Segment(
        (cx + r * math.cos(a0), cy + r * math.sin(a0)),
        (cx + r * math.cos(a1), cy + r * math.sin(a1)),
        math.tan(sweep / 4.0),
    )


def _chain(segments: Sequence[Segment]) -> list[Contour]:
    """Joins loose LINE/ARC segments into loops, as packages before DXF 0.3.0 need."""

    def key(p: Point) -> Point:
        return (round(p[0], 3), round(p[1], 3))

    at: dict[Point, list[int]] = defaultdict(list)
    for i, s in enumerate(segments):
        at[key(s.start)].append(i)
        at[key(s.end)].append(i)
    if any(len(v) != 2 for v in at.values()):
        raise ValueError("not composed of closed contours")
    used: set[int] = set()
    loops = []
    for first in range(len(segments)):
        if first in used:
            continue
        used.add(first)
        loop = [segments[first]]
        while key(loop[-1].end) != key(loop[0].start):
            here = key(loop[-1].end)
            following = next(i for i in at[here] if i not in used)
            used.add(following)
            s = segments[following]
            loop.append(s if key(s.start) == here else s.reversed())
        loops.append(closed(loop))
    return loops


def read_contours(entities: Iterable[Any], *, joined_only: bool) -> list[Contour]:
    """Reads the closed contours from one DXF layer, counter-clockwise.

    joined_only accepts nothing but closed LWPOLYLINEs. Otherwise loose LINE and ARC entities are
    chained too. Raises ValueError when an entity or an opening would need manual CAM repair."""
    contours: list[Contour] = []
    loose: list[Segment] = []
    for entity in entities:
        kind = entity.dxftype()
        if kind == "LWPOLYLINE":
            if not entity.closed:
                raise ValueError("contains an open LWPOLYLINE")
            vertices = [(float(x), float(y), float(b)) for x, y, b in entity.get_points("xyb")]
            contours.append(
                closed(
                    Segment((x0, y0), (x1, y1), bulge)
                    for (x0, y0, bulge), (x1, y1, _) in zip(
                        vertices, (*vertices[1:], vertices[0]), strict=True
                    )
                )
            )
        elif kind in ("LINE", "ARC") and not joined_only:
            loose.append(_loose_segment(entity))
        else:
            wanted = "closed LWPOLYLINE" if joined_only else "LWPOLYLINE, LINE, or ARC"
            raise ValueError(f"contains {kind} where only {wanted} is allowed")
    contours += _chain(loose)
    return [c.counter_clockwise() for c in contours]


# --- Router-bit reach ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Reach:
    """How far a bit would cut into the part while following a contour, and where."""

    gouge_mm: float
    at: Point | None

    @property
    def ok(self) -> bool:
        return self.gouge_mm <= REACH_TOLERANCE_MM


def distances(contour: Contour, points: Sequence[Point] | np.ndarray) -> np.ndarray:
    """Exact distance from each point to the nearest place on the contour."""
    p = np.asarray(points, dtype=float).reshape(-1, 2)
    best = np.full(len(p), np.inf)
    for s in contour.segments:
        a, b = np.array(s.start), np.array(s.end)
        if s.is_arc:
            offset = p - np.array(s.center)
            a0 = math.atan2(s.start[1] - s.center[1], s.start[0] - s.center[0])
            angle = np.arctan2(offset[:, 1], offset[:, 0])
            travelled = np.mod(angle - a0 if s.sweep > 0 else a0 - angle, math.tau)
            on_arc = np.abs(np.hypot(offset[:, 0], offset[:, 1]) - s.radius)
            to_ends = np.minimum(np.hypot(*(p - a).T), np.hypot(*(p - b).T))
            best = np.minimum(best, np.where(travelled <= abs(s.sweep), on_arc, to_ends))
        else:
            ab = b - a
            t = np.clip(((p - a) @ ab) / max(float(ab @ ab), 1e-18), 0.0, 1.0)
            best = np.minimum(best, np.hypot(*(p - (a + t[:, None] * ab)).T))
    return best


def deviation(a: Contour, b: Contour) -> float:
    """Largest distance between two loops, measured from each to the other."""
    here, there = ([p for p, _ in _samples(c)] for c in (a, b))
    return float(max(distances(b, here).max(), distances(a, there).max()))


def _samples(contour: Contour) -> Iterable[tuple[Point, Point]]:
    for s in contour.segments:
        inset = min(_END_INSET_MM / max(s.length, 1e-9), 0.5)
        count = max(3, math.ceil(s.length / _SAMPLE_STEP_MM) + 1)
        for t in np.linspace(inset, 1.0 - inset, count):
            yield s.at(float(t))


def reach(contour: Contour, waste: WasteSide, tool_radius_mm: float) -> Reach:
    """Puts the bit tangent to every point of the edge, on the waste side, and measures how far it
    overlaps the part anywhere else. A bit too big for a corner, slot, or notch must overlap."""
    # On a counter-clockwise loop the inside is to the left of travel.
    side = 1.0 if waste == "inside" else -1.0
    edge = list(_samples(contour.counter_clockwise()))
    centers = [
        (p[0] - side * t[1] * tool_radius_mm, p[1] + side * t[0] * tool_radius_mm) for p, t in edge
    ]
    overlap = tool_radius_mm - distances(contour, centers)
    worst = int(np.argmax(overlap))
    gouge = max(0.0, float(overlap[worst]))
    return Reach(gouge, edge[worst][0] if gouge > REACH_TOLERANCE_MM else None)


def tightest_inside_radius(contour: Contour, waste: WasteSide) -> float | None:
    """Smallest corner radius the bit has to fit into: 0 for a sharp inside corner, None when the
    edge has no inside corner at all."""
    loop = contour.counter_clockwise().segments
    side = 1.0 if waste == "inside" else -1.0
    radii = [s.radius for s in loop if s.is_arc and s.bulge * side > 0]
    for a, b in zip(loop, (*loop[1:], loop[0]), strict=True):
        (ux, uy), (vx, vy) = a.at(1.0)[1], b.at(0.0)[1]
        turn = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        if turn * side > _TANGENT_TOLERANCE_RAD:
            radii.append(0.0)
    return min(radii) if radii else None


def largest_bit_diameter(contour: Contour, waste: WasteSide, limit_mm: float = 25.4) -> float:
    """Largest bit that follows the whole edge, rounded down to 0.1 mm, up to limit_mm."""
    low, high = 0.0, limit_mm / 2.0
    if reach(contour, waste, high).ok:
        return limit_mm
    while high - low > 0.01:
        middle = (low + high) / 2.0
        if reach(contour, waste, middle).ok:
            low = middle
        else:
            high = middle
    return math.floor(low * 2.0 * 10.0 + 1e-6) / 10.0
