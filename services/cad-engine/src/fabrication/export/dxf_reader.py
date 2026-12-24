"""Reads one mycuts DXF back into contours and holes, grouped by operation layer."""

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import ezdxf

from fabrication.geometry.contours import Contour, read_contours


@dataclass(frozen=True)
class Hole:
    layer: str
    x: float
    y: float
    radius: float


@dataclass(frozen=True)
class Drawing:
    contours: dict[str, list[Contour]]
    holes: tuple[Hole, ...]


def read_drawing(path: Path, *, joined_only: bool = False) -> Drawing:
    """joined_only refuses anything but closed LWPOLYLINEs and CIRCLEs (convention 0.3.0 and up);
    otherwise the loose LINE and ARC outlines of older packages are chained into loops."""
    entities: dict[str, list[Any]] = defaultdict(list)
    holes = []
    for e in ezdxf.readfile(path).modelspace():
        if e.dxftype() == "CIRCLE":
            x, y = float(e.dxf.center[0]), float(e.dxf.center[1])
            holes.append(Hole(str(e.dxf.layer), x, y, float(e.dxf.radius)))
        else:
            entities[str(e.dxf.layer)].append(e)
    return Drawing(
        {layer: read_contours(es, joined_only=joined_only) for layer, es in entities.items()},
        tuple(sorted(holes, key=lambda h: (h.layer, round(h.x, 3), round(h.y, 3)))),
    )
