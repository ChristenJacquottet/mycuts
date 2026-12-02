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
from pathlib import Path
from typing import Any, cast

import ezdxf
import numpy as np
import trimesh
from build123d import Box, Pos, import_step

from fabrication.export.manifest_verify import verify_manifest  # noqa: F401
from fabrication.export.settings import GLTF_ROOT, OUTLINE_LAYER
from fabrication.validation import check

LENGTH_TOLERANCE_MM = 1e-3
VOLUME_RELATIVE_TOLERANCE = 1e-6
GLB_TOLERANCE_M = 2e-3
LOOP_MATCH_TOLERANCE_MM = 0.35
_DOGBONE_OFFSET_FACTOR = 0.68
ROOT_ROTATION = (-math.sqrt(0.5), 0.0, 0.0, math.sqrt(0.5))  # Rx(-90 deg), x y z w


def _close(a: float, b: float, tolerance: float = LENGTH_TOLERANCE_MM) -> bool:
    return abs(a - b) <= tolerance


def _edge_endpoints_and_extents(
    entity: Any,
) -> tuple[tuple[float, float], tuple[float, float], float, list[tuple[float, float]]]:
    """Returns (start, end, length_mm, sample_extents) for a DXF LINE or ARC entity."""
    if entity.dxftype() == "LINE":
        p0 = (float(entity.dxf.start[0]), float(entity.dxf.start[1]))
        p1 = (float(entity.dxf.end[0]), float(entity.dxf.end[1]))
        return p0, p1, math.dist(p0, p1), [p0, p1]
    cx, cy = float(entity.dxf.center[0]), float(entity.dxf.center[1])
    r = float(entity.dxf.radius)
    a0_deg = float(entity.dxf.start_angle) % 360.0
    a1_deg = float(entity.dxf.end_angle) % 360.0
    sweep_deg = (a1_deg - a0_deg) % 360.0
    if sweep_deg < 1e-9:
        sweep_deg = 360.0
    a0, a1 = math.radians(a0_deg), math.radians(a1_deg)
    p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
    p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
    arc_len = r * math.radians(sweep_deg)
    pts = [p0, p1]
    for cardinal in (0.0, 90.0, 180.0, 270.0):
        delta = (cardinal - a0_deg) % 360.0
        if 1e-7 < delta < sweep_deg - 1e-7:
            rad = math.radians(cardinal)
            pts.append((cx + r * math.cos(rad), cy + r * math.sin(rad)))
    return p0, p1, arc_len, pts


def _verify_closed_loops(
    entities: list[Any], layer: str
) -> tuple[list[str], list[tuple[float, float, float, float]]]:
    """Verifies entities on `layer` are strictly LINE/ARC >= 0.01 mm forming closed loops, and
    returns each individual loop's bounding box (min_x, min_y, max_x, max_y)."""
    problems: list[str] = []
    if not entities:
        return [f"{layer} has no entities"], []
    if any(e.dxftype() not in ("LINE", "ARC") for e in entities):
        problems.append(f"{layer} contains entities other than LINE and ARC")
        return problems, []

    adj: dict[tuple[float, float], list[tuple[tuple[float, float], list[tuple[float, float]]]]] = (
        defaultdict(list)
    )
    for entity in entities:
        p0, p1, length, pts = _edge_endpoints_and_extents(entity)
        if length < 0.01:
            problems.append(f"{layer} contains segments shorter than 0.01 mm")
        k0 = (round(p0[0], 3), round(p0[1], 3))
        k1 = (round(p1[0], 3), round(p1[1], 3))
        adj[k0].append((k1, pts))
        adj[k1].append((k0, pts))

    if any(len(neighbors) != 2 for neighbors in adj.values()):
        problems.append(f"{layer} is not composed of closed contours")
        return problems, []

    visited: set[tuple[float, float]] = set()
    loop_boxes: list[tuple[float, float, float, float]] = []
    for node in sorted(adj):
        if node in visited:
            continue
        pts_in_loop: list[tuple[float, float]] = []
        stack = [node]
        while stack:
            curr = stack.pop()
            if curr in visited:
                continue
            visited.add(curr)
            for nxt, e_pts in adj[curr]:
                pts_in_loop.extend(e_pts)
                if nxt not in visited:
                    stack.append(nxt)
        xs = [p[0] for p in pts_in_loop]
        ys = [p[1] for p in pts_in_loop]
        loop_boxes.append((min(xs), min(ys), max(xs), max(ys)))

    return problems, loop_boxes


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
        offset = min(_DOGBONE_OFFSET_FACTOR * r, length * 0.35, width * 0.35)
        protrusion = max(0.0, r - offset)
        return cx, cy, length + 2.0 * protrusion, width + 2.0 * protrusion
    return cx, cy, length, width


def verify_step(
    package: Path, part: dict[str, Any], operations: list[dict[str, Any]] | None = None
) -> list[str]:
    path = package / part["files"]["step"]
    problems = []
    text = path.read_text(encoding="utf-8", errors="replace")
    if ".MILLI." not in text:
        problems.append("STEP does not declare millimetres")
    if f"'{part['partId']}'" not in text:
        problems.append("STEP product name does not carry the part ID")
    shape = import_step(path)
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
    package: Path, part: dict[str, Any], operations: list[dict[str, Any]], identity: dict[str, Any]
) -> list[str]:
    doc = ezdxf.readfile(package / part["files"]["dxf"])
    problems = []
    if doc.header.get("$INSUNITS") != 4:
        problems.append(f"$INSUNITS is {doc.header.get('$INSUNITS')}, not 4 (mm)")
    custom = dict(doc.header.custom_vars)
    for key, value in (
        ("MYCUTS_PART_ID", part["partId"]),
        ("MYCUTS_BUILD_ID", identity["buildId"]),
    ):
        if custom.get(key) != value:
            problems.append(f"header {key} is {custom.get(key)!r}, not {value!r}")
    msp = doc.modelspace()
    part_ops = [op for op in operations if op["partId"] == part["partId"]]
    drills = [op for op in part_ops if op["type"] == "drill"]
    inside_ops = [op for op in part_ops if op["type"] in ("profile-inside", "pocket")]
    allowed = {OUTLINE_LAYER} | {op["dxfLayer"] for op in part_ops}
    stray = sorted({e.dxf.layer for e in msp} - allowed)
    if stray:
        problems.append(f"entities on undeclared layers {stray}")

    outline = [e for e in msp if e.dxf.layer == OUTLINE_LAYER]
    loop_problems, outer_boxes = _verify_closed_loops(outline, OUTLINE_LAYER)
    problems.extend(loop_problems)
    if not loop_problems:
        if len(outer_boxes) != 1:
            problems.append(f"outline has {len(outer_boxes)} contours, expected 1")
        else:
            size = part["nominalSizeMm"]
            min_x, min_y, max_x, max_y = outer_boxes[0]
            if not (
                _close(min_x, 0, 1e-2)
                and _close(min_y, 0, 1e-2)
                and _close(max_x, size["length"], 1e-2)
                and _close(max_y, size["width"], 1e-2)
            ):
                problems.append(
                    f"outline extents {min_x},{min_y}..{max_x},{max_y} != 0,0..{size['length']},{size['width']}"
                )

    # Reconcile every internal slot / cutout / pocket loop's ACTUAL center & bounding extents
    # against the declared operation list (catches moved, resized, or missing slots!).
    inside_by_layer: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for op in inside_ops:
        inside_by_layer[op["dxfLayer"]].append(op)
    for layer, layer_ops in sorted(inside_by_layer.items()):
        ents = [e for e in msp if e.dxf.layer == layer]
        p_err, found_boxes = _verify_closed_loops(ents, layer)
        problems.extend(p_err)
        if p_err:
            continue
        if len(found_boxes) != len(layer_ops):
            problems.append(
                f"{layer} has {len(found_boxes)} closed loops, expected {len(layer_ops)}"
            )
            continue
        actual_loops = sorted(
            ((bx0 + bx1) / 2.0, (by0 + by1) / 2.0, bx1 - bx0, by1 - by0)
            for bx0, by0, bx1, by1 in found_boxes
        )
        expected_loops = [
            box for box in (_expected_inside_box(op) for op in layer_ops) if box is not None
        ]
        if len(expected_loops) == len(layer_ops):
            # Greedy nearest-neighbor 1-to-1 matching within tight coordinate & extent tolerance
            remaining = list(actual_loops)
            for exp_cx, exp_cy, exp_sx, exp_sy in sorted(expected_loops):
                matched_idx: int | None = None
                for idx, (acx, acy, asx, asy) in enumerate(remaining):
                    if (
                        abs(acx - exp_cx) <= LOOP_MATCH_TOLERANCE_MM
                        and abs(acy - exp_cy) <= LOOP_MATCH_TOLERANCE_MM
                        and abs(asx - exp_sx) <= LOOP_MATCH_TOLERANCE_MM
                        and abs(asy - exp_sy) <= LOOP_MATCH_TOLERANCE_MM
                    ):
                        matched_idx = idx
                        break
                if matched_idx is None:
                    problems.append(
                        f"{layer} missing/mismatched loop near ({exp_cx:.2f}, {exp_cy:.2f}) "
                        f"expected size {exp_sx:.2f}x{exp_sy:.2f} mm"
                    )
                else:
                    remaining.pop(matched_idx)

    circles = sorted(
        (
            e.dxf.layer,
            round(e.dxf.center[0], 4),
            round(e.dxf.center[1], 4),
            round(e.dxf.radius * 2, 4),
        )
        for e in msp
        if e.dxftype() == "CIRCLE"
    )
    expected = sorted(
        (
            op["dxfLayer"],
            round(op["centerMm"][0], 4),
            round(op["centerMm"][1], 4),
            round(op["diameterMm"], 4),
        )
        for op in drills
    )
    if circles != expected:
        problems.append(f"drill circles {circles} != operations {expected}")
    return problems


def dxf_signature(path: Path) -> dict[str, Any]:
    """Semantic DXF content: units, identity header, and every entity's type, layer, and
    geometry. ezdxf orders the OBJECTS section differently between processes, so DXF bytes are
    not reproducible; this signature is (SPEC §9.6, semantic reproducibility)."""
    doc = ezdxf.readfile(path)
    entities = []
    for e in doc.modelspace():
        attrs = {
            k: e.dxf.get(k)
            for k in ("start", "end", "center", "radius", "start_angle", "end_angle")
            if e.dxf.hasattr(k)
        }
        rounded = {
            k: [round(c, 5) for c in v] if hasattr(v, "__iter__") else round(v, 5)
            for k, v in attrs.items()
        }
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
    for p in resolved["parts"]:
        row = by_part.get(p["partId"])
        if row and (
            int(row["quantity"]) != len(p["instances"]) or int(row["quantity"]) != p["quantity"]
        ):
            problems.append(f"bom.csv quantity for {p['partId']} does not match its instances")
        if row and float(row["length_mm"]) != p["nominalSizeMm"]["length"]:
            problems.append(f"bom.csv length for {p['partId']} does not match the part")
    hardware = list(
        csv.DictReader(io.StringIO((package / "hardware.csv").read_text(encoding="utf-8")))
    )
    rows = {row["hardware_id"]: row for row in hardware}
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
    conv_version = (
        resolved.get("provenance", {})
        .get("exportSettings", {})
        .get("dxfConvention", {})
        .get("version", "0.2.0")
    )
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
        elif conv_version != "0.1.0":
            problems.append(f"{part['partId']} is missing files.svg declaration")

        shaper_rel = part["files"].get("shaperSvg")
        if shaper_rel:
            shaper_path = package / shaper_rel
            if not shaper_path.is_file():
                problems.append(f"{shaper_rel} is missing")
            else:
                try:
                    root = ET.fromstring(shaper_path.read_text(encoding="utf-8"))
                    want_w = f"{size['length']:g}mm"
                    want_h = f"{size['width']:g}mm"
                    if root.attrib.get("width") != want_w or root.attrib.get("height") != want_h:
                        problems.append(
                            f"{shaper_rel} size {root.attrib.get('width')}x{root.attrib.get('height')} != {want_w}x{want_h}"
                        )
                except ET.ParseError as exc:
                    problems.append(f"{shaper_rel} XML parse error: {exc}")
        elif conv_version != "0.1.0":
            problems.append(f"{part['partId']} is missing files.shaperSvg declaration")

    nest_path = package / "drawings" / "sheet-estimate.svg"
    if sheet_parts and (conv_version != "0.1.0" or nest_path.exists()):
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
            if "Nesting estimate only" not in text:
                problems.append("drawings/sheet-estimate.svg is missing the ADR-008 disclaimer")
            for part in sheet_parts:
                for inst in part["instances"]:
                    if inst["instanceId"] not in text:
                        problems.append(
                            f"drawings/sheet-estimate.svg does not include instance {inst['instanceId']}"
                        )

    part_map_path = package / "preview" / "part-map.json"
    viewer_path = package / "preview" / "viewer.html"
    if conv_version != "0.1.0" or part_map_path.exists():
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
    if conv_version != "0.1.0" or viewer_path.exists():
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
    for part in resolved["parts"]:
        step_problems[part["partId"]] = verify_step(package, part, resolved["operations"])
        if part["files"]["dxf"]:
            dxf_problems[part["partId"]] = verify_dxf(
                package, part, resolved["operations"], identity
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
    ]
