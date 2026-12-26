"""Interactive package viewer: `preview/part-map.json` and `preview/viewer.html`.

The page is `viewer.html` beside this module. It loads only files from its own package, draws with
WebGL or a small software renderer, and escapes every value that comes from a design.
"""

import json
import re
from html import escape
from importlib.resources import files
from typing import Any


def _assembled_box(transform: list[float], dims: tuple[float, float, float]) -> tuple[float, ...]:
    corners = [
        [
            sum(transform[r * 4 + c] * (dims[c] if (i >> c) & 1 else 0.0) for c in range(3))
            + transform[r * 4 + 3]
            for r in range(3)
        ]
        for i in range(8)
    ]
    return (
        *[min(p[k] for p in corners) for k in range(3)],
        *[max(p[k] for p in corners) for k in range(3)],
    )


def build_part_map(resolved: dict[str, Any]) -> dict[str, Any]:
    """Maps GLB node names (part instance IDs) to dimensions, operations, files, and clean
    exploded-view offset vectors in CAD millimetres."""
    ops_by_part: dict[str, list[dict[str, Any]]] = {}
    for op in resolved["operations"]:
        ops_by_part.setdefault(op["partId"], []).append(
            {
                "operationId": op["operationId"],
                "type": op["type"],
                "dxfLayer": op["dxfLayer"],
                "face": op["face"],
                "through": op["through"],
                "depthMm": op["depthMm"],
                "diameterMm": op["diameterMm"],
                "centerMm": op["centerMm"],
                "sizeMm": op.get("sizeMm"),
                "dogboneDiameterMm": op.get("dogboneDiameterMm"),
            }
        )

    boxes: dict[str, tuple[float, ...]] = {}
    all_pts: list[tuple[float, float, float]] = []
    for part in resolved["parts"]:
        size = part["nominalSizeMm"]
        dims = (float(size["length"]), float(size["width"]), float(size["thickness"]))
        for inst in part["instances"]:
            box = _assembled_box(inst["transform"], dims)
            boxes[inst["instanceId"]] = box
            all_pts.append((box[0], box[1], box[2]))
            all_pts.append((box[3], box[4], box[5]))

    if all_pts:
        asm_min = [min(p[i] for p in all_pts) for i in range(3)]
        asm_max = [max(p[i] for p in all_pts) for i in range(3)]
        asm_center = [(asm_min[i] + asm_max[i]) / 2.0 for i in range(3)]
        asm_span = [max(asm_max[i] - asm_min[i], 1.0) for i in range(3)]
    else:
        asm_center = [0.0, 0.0, 0.0]
        asm_span = [100.0, 100.0, 100.0]

    explode_scale = max(asm_span) * 0.24
    nodes: dict[str, dict[str, Any]] = {}
    for part in resolved["parts"]:
        part_ops = ops_by_part.get(part["partId"], [])
        for inst in part["instances"]:
            iid = inst["instanceId"]
            box = boxes[iid]
            centroid = [(box[i] + box[i + 3]) / 2.0 for i in range(3)]
            dx = (centroid[0] - asm_center[0]) / max(asm_span[0] * 0.5, 1.0)
            dy = (centroid[1] - asm_center[1]) / max(asm_span[1] * 0.5, 1.0)
            dz = (centroid[2] - asm_center[2]) / max(asm_span[2] * 0.5, 1.0)
            # Bias vertical separation cleanly so tops lift up and legs spread out
            explode = [
                round(dx * explode_scale * 0.75, 2),
                round(dy * explode_scale * 0.75, 2),
                round(dz * explode_scale * 1.05, 2),
            ]
            nodes[iid] = {
                "instanceId": iid,
                "partId": part["partId"],
                "name": part["name"],
                "role": part["role"],
                "process": part["process"],
                "material": part["material"],
                "nominalSizeMm": part["nominalSizeMm"],
                "thicknessBasis": part["thicknessBasis"],
                "grainDirection": part["grainDirection"],
                "quantity": part["quantity"],
                "massKg": part["massEstimate"]["kg"],
                "transform": inst["transform"],
                "centroidMm": [round(c, 2) for c in centroid],
                "explodeVectorMm": explode,
                "files": part["files"],
                "operations": part_ops,
            }

    return {
        "schemaVersion": "0.1.0",
        "template": resolved["template"],
        "identity": resolved["identity"],
        "qualification": resolved["qualification"],
        "units": "mm",
        "glbFile": "preview/assembly.glb",
        "sheetEstimateFile": "drawings/sheet-estimate.svg",
        "nodes": {k: nodes[k] for k in sorted(nodes)},
    }


def render_viewer_html(
    resolved: dict[str, Any], *, showcase: dict[str, Any] | None = None, head: str = ""
) -> str:
    """Fills `viewer.html`. With `showcase`, the page offers several exported packages, from
    `samples/` and `downloads/` under its `root`, instead of the one it sits in. `head` is
    trusted markup from the site builder."""
    template = resolved["template"]
    qualification = resolved["qualification"]
    label = f"{template['id']}@{template['version']}"
    status = f"{str(qualification['status']).upper()}"
    if not qualification["orderable"]:
        status += " · NOT ORDERABLE"
    if qualification["status"] == "unqualified":
        status = f"Prototype: no real cut or load test on record. {status}"
    values = {
        "TITLE": escape("mycuts: CNC furniture you can check" if showcase else f"{label} | mycuts"),
        "HEAD": head,
        "LABEL": escape(label),
        "HEADLINE": escape(status),
        "STATEMENT": escape(str(qualification["statement"])),
        "SHOWCASE": json.dumps(showcase, sort_keys=True).replace("<", "\\u003c"),
    }
    page = files("fabrication.export").joinpath("viewer.html").read_text(encoding="utf-8")
    # One pass, so a value that looks like a placeholder is never filled in turn.
    return re.sub(r"@@([A-Z]+)@@", lambda match: values[match[1]], page)
