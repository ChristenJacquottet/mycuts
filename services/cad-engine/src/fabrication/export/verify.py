"""Re-opens exported files with independent readers and checks units, scale, identities,
exact feature coordinates/sizes in both STEP and DXF, tables, and drawings
(SPEC §11.1 step 10, §22.1 Exports, §29.3 condition 3)."""

import csv
import io
import json
import math
import struct
import xml.etree.ElementTree as ET
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any, cast

import ezdxf
import numpy as np
import trimesh
from build123d import Box, Pos, Solid, import_step

from fabrication.export.dxf_reader import Drawing, read_drawing
from fabrication.export.geometry_files import face_b_loops
from fabrication.export.manifest_verify import verify_manifest  # noqa: F401
from fabrication.export.nesting import NESTING_NOTICE
from fabrication.export.settings import (
    DXF_CONVENTION,
    GLTF_ROOT,
    INSIDE_PROFILE_LAYER,
    OUTLINE_LAYER,
    STOCK_LAYER,
    number,
)
from fabrication.geometry.contours import Contour, deviation
from fabrication.joints.fit import RELIEF_OFFSET_FACTOR
from fabrication.validation import check

LENGTH_TOLERANCE_MM = 1e-3
VOLUME_RELATIVE_TOLERANCE = 1e-6
GLB_TOLERANCE_M = 2e-3
CONTOUR_TOLERANCE_MM = 0.02  # far below any joint clearance, so a shifted slot cannot pass
MIN_SEGMENT_MM = 0.01
ROOT_ROTATION = (-math.sqrt(0.5), 0.0, 0.0, math.sqrt(0.5))  # Rx(-90 deg), x y z w


def _close(a: float, b: float, tolerance: float = LENGTH_TOLERANCE_MM) -> bool:
    return abs(a - b) <= tolerance


def _convention(resolved: dict[str, Any]) -> tuple[int, ...]:
    version = (
        resolved.get("provenance", {})
        .get("exportSettings", {})
        .get("dxfConvention", {})
        .get("version", DXF_CONVENTION["version"])
    )
    return tuple(int(n) for n in version.split("."))


def _match(found: list[Contour], expected: list[Contour]) -> list[Contour]:
    """Expected loops with no found loop within tolerance. Each found loop is used once."""
    remaining = list(found)
    missing = []
    for want in expected:
        hit = next(
            (
                i
                for i, got in enumerate(remaining)
                if all(
                    _close(a, b, CONTOUR_TOLERANCE_MM)
                    for a, b in zip(got.bounds, want.bounds, strict=True)
                )
                and deviation(got, want) <= CONTOUR_TOLERANCE_MM
            ),
            None,
        )
        if hit is None:
            missing.append(want)
        else:
            remaining.pop(hit)
    return missing


def _header_problems(path: Path, want: dict[str, str]) -> list[str]:
    header = ezdxf.readfile(path).header
    problems = []
    if header.get("$INSUNITS") != 4:
        problems.append(f"$INSUNITS is {header.get('$INSUNITS')}, not 4 (mm)")
    custom = dict(header.custom_vars)
    for key, value in want.items():
        if custom.get(key) != value:
            problems.append(f"header {key} is {custom.get(key)!r}, not {value!r}")
    return problems


def _expected_inside_box(op: dict[str, Any]) -> tuple[float, float, float, float] | None:
    """Computes expected (cx, cy, span_x, span_y) for an internal slot/cutout/pocket operation."""
    center = op.get("centerMm")
    size = op.get("sizeMm")
    if not center or not size:
        return None
    cx, cy = float(center[0]), float(center[1])
    length, width = float(size[0]), float(size[1])
    db = op.get("dogboneDiameterMm")
    if db and float(db) > 0:
        r = float(db) / 2.0
        offset = min(RELIEF_OFFSET_FACTOR * r, length * 0.35, width * 0.35)
        protrusion = max(0.0, r - offset)
        return cx, cy, length + 2.0 * protrusion, width + 2.0 * protrusion
    return cx, cy, length, width


def verify_step(
    package: Path,
    part: dict[str, Any],
    operations: list[dict[str, Any]] | None = None,
    shape: Any = None,
) -> list[str]:
    path = package / part["files"]["step"]
    problems = []
    text = path.read_text(encoding="utf-8", errors="replace")
    if ".MILLI." not in text:
        problems.append("STEP does not declare millimetres")
    if f"'{part['partId']}'" not in text:
        problems.append("STEP product name does not carry the part ID")
    shape = shape if shape is not None else import_step(path)
    expected = part["geometry"]
    if abs(shape.volume - expected["volumeMm3"]) > max(
        1.0, expected["volumeMm3"] * VOLUME_RELATIVE_TOLERANCE
    ):
        problems.append(f"re-imported volume {shape.volume} != {expected['volumeMm3']}")
    box = shape.bounding_box()
    got = (box.min.X, box.min.Y, box.min.Z, box.max.X, box.max.Y, box.max.Z)
    if not all(_close(a, b, 1e-2) for a, b in zip(got, expected["boundingBoxMm"], strict=True)):
        problems.append(f"re-imported bounding box {got} != {expected['boundingBoxMm']}")

    # Independently probe the re-imported 3D STEP solid at every declared hole/slot/pocket center
    # to prove the feature was genuinely cut from the B-rep solid at the declared coordinates & depth.
    if operations is not None:
        thickness = float(part["nominalSizeMm"]["thickness"])
        part_ops = [
            op
            for op in operations
            if op["partId"] == part["partId"]
            and op["type"] in ("drill", "profile-inside", "pocket")
            and op.get("centerMm") is not None
        ]
        for op in part_ops:
            cx, cy = float(op["centerMm"][0]), float(op["centerMm"][1])
            if op["through"]:
                z_probe = thickness / 2.0
            else:
                depth = float(op["depthMm"] or 0.0)
                z_probe = thickness - depth / 2.0 if op["face"] == "A" else depth / 2.0
            probe = Pos(cx, cy, z_probe) * Box(0.8, 0.8, 0.8)
            overlap = shape.intersect(probe)
            vol = (
                float(sum(s.volume for s in overlap))
                if isinstance(overlap, list)
                else float(overlap.volume)
                if overlap
                else 0.0
            )
            if vol > 1e-3:
                problems.append(
                    f"STEP solid still contains material at {op['operationId']} center ({cx:g}, {cy:g}, z={z_probe:g})"
                )
    return problems


def verify_dxf(
    package: Path,
    part: dict[str, Any],
    operations: list[dict[str, Any]],
    identity: dict[str, Any],
    *,
    joined_only: bool = True,
    solid: Solid | None = None,
) -> list[str]:
    """Checks one part DXF against its declared operations and, when given, against the solid
    re-imported from its STEP file, so the two manufacturing formats cannot disagree."""
    path = package / part["files"]["dxf"]
    problems = _header_problems(
        path, {"MYCUTS_PART_ID": part["partId"], "MYCUTS_BUILD_ID": identity["buildId"]}
    )
    try:
        drawing = read_drawing(path, joined_only=joined_only)
    except ValueError as error:
        return [*problems, f"DXF contours cannot be used as they are: {error}"]

    part_ops = [op for op in operations if op["partId"] == part["partId"]]
    allowed = {OUTLINE_LAYER} | {op["dxfLayer"] for op in part_ops}
    stray = sorted(({*drawing.contours} | {h.layer for h in drawing.holes}) - allowed)
    if stray:
        problems.append(f"entities on undeclared layers {stray}")
    for layer, contours in sorted(drawing.contours.items()):
        if any(s.length < MIN_SEGMENT_MM for c in contours for s in c.segments):
            problems.append(f"{layer} contains segments shorter than {MIN_SEGMENT_MM} mm")

    outline = drawing.contours.get(OUTLINE_LAYER, [])
    if len(outline) != 1:
        problems.append(f"outline has {len(outline)} contours, expected 1")
    else:
        size = part["nominalSizeMm"]
        want = (0.0, 0.0, size["length"], size["width"])
        if not all(_close(a, b, 1e-2) for a, b in zip(outline[0].bounds, want, strict=True)):
            problems.append(f"outline extents {outline[0].bounds} != {want}")

    inside_ops: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for op in part_ops:
        if op["type"] in ("profile-inside", "pocket"):
            inside_ops[op["dxfLayer"]].append(op)
    for layer, layer_ops in sorted(inside_ops.items()):
        found = [
            ((x0 + x1) / 2.0, (y0 + y1) / 2.0, x1 - x0, y1 - y0)
            for x0, y0, x1, y1 in (c.bounds for c in drawing.contours.get(layer, []))
        ]
        if len(found) != len(layer_ops):
            problems.append(f"{layer} has {len(found)} closed loops, expected {len(layer_ops)}")
            continue
        for op in layer_ops:
            box = _expected_inside_box(op)
            if box is None:
                continue
            hit = next(
                (
                    f
                    for f in found
                    if all(_close(a, b, CONTOUR_TOLERANCE_MM) for a, b in zip(f, box, strict=True))
                ),
                None,
            )
            if hit is None:
                problems.append(
                    f"{layer} missing/mismatched loop near ({box[0]:.2f}, {box[1]:.2f}) "
                    f"expected size {box[2]:.2f}x{box[3]:.2f} mm"
                )
            else:
                found.remove(hit)

    circles = sorted(
        (h.layer, round(h.x, 4), round(h.y, 4), round(h.radius * 2, 4)) for h in drawing.holes
    )
    expected = sorted(
        (
            op["dxfLayer"],
            round(op["centerMm"][0], 4),
            round(op["centerMm"][1], 4),
            round(op["diameterMm"], 4),
        )
        for op in part_ops
        if op["type"] == "drill"
    )
    if circles != expected:
        problems.append(f"drill circles {circles} != operations {expected}")

    if solid is not None and not problems:
        solid_outline, openings = face_b_loops(solid)
        on_face_b = [
            c
            for layer, contours in drawing.contours.items()
            if layer == INSIDE_PROFILE_LAYER or layer.endswith("-FACE-B")
            for c in contours
        ]
        if _match(outline, [solid_outline]):
            problems.append("DXF outline differs from the STEP solid")
        if len(on_face_b) != len(openings) or _match(on_face_b, openings):
            problems.append("DXF openings differ from the STEP solid")
    return problems


def verify_sheets(package: Path, resolved: dict[str, Any]) -> dict[str, list[str]]:
    """Re-opens every nested sheet and re-measures it: right pieces, right shapes, nothing outside
    the edge margin, and at least the stated gap between every two parts."""
    nesting = resolved["nesting"]
    problems: dict[str, list[str]] = {"layout": []}
    layout = problems["layout"]
    parts = {p["partId"]: p for p in resolved["parts"] if p["process"] == "sheet-cnc"}
    placements = {p["instanceId"]: p for p in nesting["placements"]}
    wanted = sorted(i["instanceId"] for p in parts.values() for i in p["instances"])
    if sorted([*placements, *nesting["unplacedInstanceIds"]]) != wanted:
        layout.append("sheet placements do not account for every piece exactly once")
    cutter, spacing = nesting["cutterDiameterMm"], nesting["partSpacingMm"]
    chosen = resolved["parameters"].get("cutterDiameterMm")
    if chosen is not None and chosen["value"] != cutter:
        layout.append(f"laid out for a {cutter} mm bit, but the design uses {chosen['value']} mm")
    if min(spacing, nesting["edgeMarginMm"]) < cutter:
        layout.append("the gap between parts or at the sheet edge is narrower than the bit")
    length, width = nesting["sheetSizeMm"]["length"], nesting["sheetSizeMm"]["width"]
    margin = nesting["edgeMarginMm"] - CONTOUR_TOLERANCE_MM

    sources: dict[str, Drawing] = {}
    outlines: dict[int, list[tuple[float, float, float, float]]] = defaultdict(list)
    seen: list[str] = []
    for file in nesting["files"]:
        found = problems.setdefault(file["path"], [])
        path = package / file["path"]
        found += _header_problems(path, {"MYCUTS_BUILD_ID": resolved["identity"]["buildId"]})
        try:
            sheet = read_drawing(path, joined_only=True)
        except ValueError as error:
            found.append(f"DXF contours cannot be used as they are: {error}")
            continue
        stock = sheet.contours.pop(STOCK_LAYER, [])
        if [tuple(round(v, 3) for v in c.bounds) for c in stock] != [
            (0.0, 0.0, round(length, 3), round(width, 3))
        ]:
            found.append(f"stock rectangle is not {length} x {width} mm at the origin")

        want: dict[str, list[Contour]] = defaultdict(list)
        want_holes = []
        for instance_id in file["instanceIds"]:
            seen.append(instance_id)
            at = placements[instance_id]
            part = parts[at["partId"]]
            if at["partId"] not in sources:
                try:
                    sources[at["partId"]] = read_drawing(
                        package / part["files"]["dxf"], joined_only=True
                    )
                except ValueError as error:
                    found.append(f"{part['files']['dxf']} cannot be compared: {error}")
                    sources[at["partId"]] = Drawing({}, ())
            source, x, y = sources[at["partId"]], at["xMm"], at["yMm"]
            box_width = part["nominalSizeMm"]["width"]
            for layer, contours in source.contours.items():
                want[layer] += [c.placed(x, y, at["rotated"], box_width) for c in contours]
            for h in source.holes:
                hx, hy = (x + box_width - h.y, y + h.x) if at["rotated"] else (x + h.x, y + h.y)
                want_holes.append((h.layer, round(hx, 3), round(hy, 3), round(h.radius, 3)))
        got_holes = [
            (h.layer, round(h.x, 3), round(h.y, 3), round(h.radius, 3)) for h in sheet.holes
        ]
        if set(sheet.contours) != set(want) or any(
            len(sheet.contours[layer]) != len(loops) or _match(sheet.contours[layer], loops)
            for layer, loops in want.items()
        ):
            found.append("contours differ from the part DXFs at their recorded placements")
        if sorted(got_holes) != sorted(want_holes):
            found.append("holes differ from the part DXFs at their recorded placements")
        outlines[file["sheetNumber"]] += [c.bounds for c in sheet.contours.get(OUTLINE_LAYER, [])]
    if sorted(seen) != sorted(placements):
        layout.append("sheet files do not contain every placed piece exactly once")

    for sheet_number, boxes in sorted(outlines.items()):
        for x0, y0, x1, y1 in boxes:
            if min(x0, y0, length - x1, width - y1) < margin:
                layout.append(
                    f"sheet {sheet_number}: a part crosses the {nesting['edgeMarginMm']} mm edge"
                )
        for a, b in combinations(boxes, 2):
            gap = max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3])
            if gap < spacing - CONTOUR_TOLERANCE_MM:
                layout.append(
                    f"sheet {sheet_number}: two parts are {gap:.2f} mm apart, not {spacing} mm"
                )
    return problems


def dxf_signature(path: Path) -> dict[str, Any]:
    """Semantic DXF content: units, identity header, and every entity's type, layer, and
    geometry. ezdxf orders the OBJECTS section differently between processes, so DXF bytes are
    not reproducible; this signature is (SPEC §9.6, semantic reproducibility)."""
    doc = ezdxf.readfile(path)
    entities = []
    e: Any
    for e in doc.modelspace():
        attrs = {
            k: e.dxf.get(k)
            for k in ("start", "end", "center", "radius", "start_angle", "end_angle")
            if e.dxf.hasattr(k)
        }
        rounded: dict[str, Any] = {
            k: [round(c, 5) for c in v] if hasattr(v, "__iter__") else round(v, 5)
            for k, v in attrs.items()
        }
        if e.dxftype() == "LWPOLYLINE":
            rounded["closed"] = e.closed
            rounded["vertices"] = [[round(c, 5) for c in v] for v in e.get_points("xyb")]
        entities.append([e.dxftype(), e.dxf.layer, sorted(rounded.items())])
    return {
        "units": doc.header.get("$INSUNITS"),
        "custom": sorted(dict(doc.header.custom_vars).items()),
        "entities": sorted(entities, key=repr),
    }


def _glb_json(path: Path) -> dict[str, Any]:
    blob = path.read_bytes()
    magic, _, _ = struct.unpack("<4sII", blob[:12])
    if magic != b"glTF":
        raise ValueError("not a binary glTF")
    length, kind = struct.unpack("<I4s", blob[12:20])
    if kind != b"JSON":
        raise ValueError("first GLB chunk is not JSON")
    return json.loads(blob[20 : 20 + length])


def verify_glb(package: Path, resolved: dict[str, Any]) -> list[str]:
    path = package / "preview" / "assembly.glb"
    problems = []
    gltf = _glb_json(path)
    nodes = gltf["nodes"]
    roots = [nodes[i] for i in gltf["scenes"][gltf.get("scene", 0)]["nodes"]]
    if len(roots) != 1 or roots[0].get("name") != GLTF_ROOT:
        problems.append("GLB does not have a single root node named 'assembly'")
    elif not all(
        _close(a, b, 1e-9)
        for a, b in zip(roots[0].get("rotation", (0, 0, 0, 1)), ROOT_ROTATION, strict=True)
    ):
        problems.append(f"root rotation {roots[0].get('rotation')} is not Rx(-90 deg)")
    expected = {
        instance["instanceId"]: instance
        for part in resolved["parts"]
        for instance in part["instances"]
    }
    names = {n.get("name") for n in nodes} - {GLTF_ROOT}
    if names != set(expected):
        problems.append(f"GLB node names {sorted(names)} != part instances {sorted(expected)}")
        return problems
    scene = cast(trimesh.Scene, trimesh.load(path, force="scene"))
    parents = scene.graph.transforms.parents
    meshes: dict[str, list[str]] = {name: [] for name in expected}
    for node in scene.graph.nodes_geometry:
        owner = node
        while owner not in meshes and owner in parents:
            owner = parents[owner]
        if owner in meshes:
            meshes[owner].append(node)
    for part in resolved["parts"]:
        size = part["nominalSizeMm"]
        for instance in part["instances"]:
            nodes = meshes[instance["instanceId"]]
            if not nodes:
                problems.append(f"{instance['instanceId']} has no mesh in the GLB")
                continue
            points = []
            for node in nodes:
                matrix, geometry = scene.graph[node]
                points.append(trimesh.transform_points(scene.geometry[geometry].vertices, matrix))
            got = np.vstack(points)
            assembled = _assembled_box(
                instance["transform"], (size["length"], size["width"], size["thickness"])
            )
            want_min = (assembled[0] / 1000, assembled[2] / 1000, -assembled[4] / 1000)
            want_max = (assembled[3] / 1000, assembled[5] / 1000, -assembled[1] / 1000)
            got_min, got_max = got.min(axis=0), got.max(axis=0)
            if not all(
                _close(a, b, GLB_TOLERANCE_M)
                for a, b in zip((*got_min, *got_max), (*want_min, *want_max), strict=True)
            ):
                problems.append(
                    f"{instance['instanceId']} GLB bounds {got_min}..{got_max} != {want_min}..{want_max} m"
                )
    return problems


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


def verify_tables(package: Path, resolved: dict[str, Any]) -> list[str]:
    problems = []
    bom = list(csv.DictReader(io.StringIO((package / "bom.csv").read_text(encoding="utf-8"))))
    by_part = {row["part_id"]: row for row in bom}
    if set(by_part) != {p["partId"] for p in resolved["parts"]}:
        problems.append("bom.csv parts differ from the resolved parts")
    if len(by_part) != len(bom):
        problems.append("bom.csv lists a part more than once")
    for p in resolved["parts"]:
        row = by_part.get(p["partId"])
        if row and (
            int(row["quantity"]) != len(p["instances"]) or int(row["quantity"]) != p["quantity"]
        ):
            problems.append(f"bom.csv quantity for {p['partId']} does not match its instances")
        for side in ("length", "width", "thickness"):
            if row and not _close(float(row[f"{side}_mm"]), p["nominalSizeMm"][side]):
                problems.append(f"bom.csv {side} for {p['partId']} does not match the part")
    hardware = list(
        csv.DictReader(io.StringIO((package / "hardware.csv").read_text(encoding="utf-8")))
    )
    rows = {row["hardware_id"]: row for row in hardware}
    if len(rows) != len(hardware):
        problems.append("hardware.csv lists an item more than once")
    for line in resolved["hardware"]:
        row = rows.pop(line["hardwareId"], None)
        want = "unknown" if line["requiredQuantity"] is None else str(line["requiredQuantity"])
        if row is None or row["quantity"] != want:
            problems.append(
                f"hardware.csv {line['hardwareId']} quantity {row and row['quantity']} != {want}"
            )
    if rows:
        problems.append(f"hardware.csv has unexpected rows {sorted(rows)}")
    plan = json.loads((package / "assembly" / "assembly-plan.json").read_text(encoding="utf-8"))
    if plan != resolved["assemblyPlan"]:
        problems.append("assembly-plan.json differs from the resolved assembly plan")
    return problems


def verify_drawings(package: Path, resolved: dict[str, Any]) -> list[str]:
    """Verifies per-part SVGs, Shaper Origin SVGs, and sheet-estimate.svg. Backward-compatible
    with legacy 0.1.0 packages that predate generated drawings."""
    problems: list[str] = []
    convention = _convention(resolved)
    has_drawings = convention >= (0, 2, 0)
    sheet_parts = [p for p in resolved["parts"] if p["process"] == "sheet-cnc"]
    for part in sheet_parts:
        size = part["nominalSizeMm"]
        svg_rel = part["files"].get("svg")
        if svg_rel:
            svg_path = package / svg_rel
            if not svg_path.is_file():
                problems.append(f"{svg_rel} is missing")
            else:
                try:
                    root = ET.fromstring(svg_path.read_text(encoding="utf-8"))
                    if not root.tag.endswith("svg") or not root.attrib.get("viewBox"):
                        problems.append(f"{svg_rel} is not a valid SVG with viewBox")
                except ET.ParseError as exc:
                    problems.append(f"{svg_rel} XML parse error: {exc}")
        elif has_drawings:
            problems.append(f"{part['partId']} is missing files.svg declaration")

        shaper_rel = part["files"].get("shaperSvg")
        if shaper_rel:
            shaper_path = package / shaper_rel
            if not shaper_path.is_file():
                problems.append(f"{shaper_rel} is missing")
            else:
                try:
                    root = ET.fromstring(shaper_path.read_text(encoding="utf-8"))
                    want_w = f"{number(size['length'])}mm"
                    want_h = f"{number(size['width'])}mm"
                    if root.attrib.get("width") != want_w or root.attrib.get("height") != want_h:
                        problems.append(
                            f"{shaper_rel} size {root.attrib.get('width')}x{root.attrib.get('height')} != {want_w}x{want_h}"
                        )
                except ET.ParseError as exc:
                    problems.append(f"{shaper_rel} XML parse error: {exc}")
        elif has_drawings:
            problems.append(f"{part['partId']} is missing files.shaperSvg declaration")

    nest_path = package / "drawings" / "sheet-estimate.svg"
    if sheet_parts and (has_drawings or nest_path.exists()):
        if not nest_path.is_file():
            problems.append("drawings/sheet-estimate.svg is missing")
        else:
            text = nest_path.read_text(encoding="utf-8")
            try:
                root = ET.fromstring(text)
                if not root.tag.endswith("svg") or not root.attrib.get("viewBox"):
                    problems.append("drawings/sheet-estimate.svg is not a valid SVG")
            except ET.ParseError as exc:
                problems.append(f"drawings/sheet-estimate.svg XML parse error: {exc}")
            notice = NESTING_NOTICE if convention >= (0, 3, 0) else "Nesting estimate only"
            if notice not in text:
                problems.append("drawings/sheet-estimate.svg is missing its layout notice")
            for part in sheet_parts:
                for inst in part["instances"]:
                    if inst["instanceId"] not in text:
                        problems.append(
                            f"drawings/sheet-estimate.svg does not include instance {inst['instanceId']}"
                        )

    part_map_path = package / "preview" / "part-map.json"
    viewer_path = package / "preview" / "viewer.html"
    if has_drawings or part_map_path.exists():
        if not part_map_path.is_file():
            problems.append("preview/part-map.json is missing")
        else:
            try:
                pm = json.loads(part_map_path.read_text(encoding="utf-8"))
                expected_iids = {
                    inst["instanceId"] for p in resolved["parts"] for inst in p["instances"]
                }
                got_iids = set(pm.get("nodes", {}).keys()) if isinstance(pm, dict) else set()
                if got_iids != expected_iids:
                    problems.append(
                        f"preview/part-map.json nodes {sorted(got_iids)} != {sorted(expected_iids)}"
                    )
            except Exception as exc:  # noqa: BLE001
                problems.append(f"preview/part-map.json is invalid JSON ({exc})")
    if has_drawings or viewer_path.exists():
        if not viewer_path.is_file():
            problems.append("preview/viewer.html is missing")
        else:
            html_text = viewer_path.read_text(encoding="utf-8")
            if "./assembly.glb" not in html_text or "./part-map.json" not in html_text:
                problems.append(
                    "preview/viewer.html does not reference assembly.glb and part-map.json"
                )
            if "NOT ORDERABLE" not in html_text:
                problems.append("preview/viewer.html is missing the unqualified status banner")
    return problems


def verify_package(package: Path, resolved: dict[str, Any]) -> list[dict[str, Any]]:
    """Export checks for a package on disk. Every file is read back from disk."""
    identity = resolved["identity"]
    step_problems: dict[str, list[str]] = {}
    dxf_problems: dict[str, list[str]] = {}
    joined_only = _convention(resolved) >= (0, 3, 0)
    for part in resolved["parts"]:
        shape = import_step(package / part["files"]["step"])
        step_problems[part["partId"]] = verify_step(package, part, resolved["operations"], shape)
        if part["files"]["dxf"]:
            dxf_problems[part["partId"]] = verify_dxf(
                package,
                part,
                resolved["operations"],
                identity,
                joined_only=joined_only,
                solid=shape.solid(),
            )
    glb_problems = verify_glb(package, resolved)
    table_problems = verify_tables(package, resolved)
    drawing_problems = verify_drawings(package, resolved)

    def result(
        check_id: str, problems: dict[str, list[str]] | list[str], what: str, scope: str
    ) -> dict[str, Any]:
        failing = sorted(k for k, v in problems.items() if v) if isinstance(problems, dict) else []
        details = (
            [f"{k}: {m}" for k, v in problems.items() for m in v]
            if isinstance(problems, dict)
            else problems
        )
        ok = not details
        return check(
            check_id,
            "export",
            "pass" if ok else "fail",
            "info" if ok else "error",
            scope,
            f"{what} re-opened from disk and matched." if ok else "; ".join(details),
            affected=failing,
            observed=len(problems) if isinstance(problems, dict) else None,
            expected="units, scale, identities, and required content match the resolved design",
            gates=[] if ok else ["manufacturing"],
        )

    sheet_checks = []
    if resolved.get("nesting"):
        sheet_checks.append(
            result(
                "export.sheets-roundtrip",
                verify_sheets(package, resolved),
                "Every nested sheet DXF was",
                "artifact",
            )
        )
    elif joined_only and dxf_problems:
        drawing_problems.append("resolved-design.json has no nested sheet layout")

    return [
        result("export.step-roundtrip", step_problems, "Every STEP file was", "artifact"),
        result("export.dxf-roundtrip", dxf_problems, "Every DXF file was", "artifact"),
        result("export.glb-roundtrip", glb_problems, "The preview GLB was", "artifact"),
        result(
            "export.tables-reconcile",
            table_problems,
            "bom.csv, hardware.csv, and the assembly plan were",
            "artifact",
        ),
        result(
            "export.drawings-roundtrip",
            drawing_problems,
            "Dimensioned part SVGs, Shaper Origin SVGs, and sheet-estimate.svg were",
            "artifact",
        ),
        *sheet_checks,
    ]
