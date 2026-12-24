"""Resolves a compile request into a verified package directory (SPEC §11.1 steps 1-11).

Writes into out_dir, which must be empty: the caller owns staging and the atomic commit, so a
failure here never leaves a package that looks complete (SPEC §11.1, §17.5).
"""

import json
from pathlib import Path
from typing import Any

from fabrication.assembly.plan import compile_plan
from fabrication.compiler.resolve import resolve_request
from fabrication.composition import Composition, PartDefinition
from fabrication.export import drawings, geometry_files, nesting, package, tables, viewer
from fabrication.export.settings import (
    DXF_CONVENTION,
    EXPORT_SETTINGS,
    INSIDE_PROFILE_LAYER,
    OUTLINE_LAYER,
    drill_layer,
    pocket_layer,
)
from fabrication.export.verify import verify_package
from fabrication.geometry.parts import build_solid, placed, placement, summary
from fabrication.hardware import aggregate
from fabrication.identity import RULE_SET_VERSION, toolchain
from fabrication.joints import derive_joint, used_modules
from fabrication.protocol import schemas
from fabrication.protocol.canonical import canonical_sha256
from fabrication.protocol.request import Catalog, Diagnostic, RequestRejected
from fabrication.validation import design

QUALIFICATION = {
    "status": "unqualified",
    "orderable": False,
    "orderableParameterDomain": {},
    "statement": "Development output. The template is unqualified and its orderable parameter domain is empty. "
    "Software checks are not structural certification, supplier acceptance, or physical qualification (ADR-012).",
}


def _operations(part: PartDefinition) -> list[dict[str, Any]]:
    unknown_tolerance = {"status": "unknown", "note": "No tolerance agreed with a shop."}
    ops: list[dict[str, Any]] = [
        {
            "operationId": f"{part.part_id}.outline",
            "partId": part.part_id,
            "type": "profile-cut",
            "face": "A",
            "through": True,
            "depthMm": None,
            "diameterMm": None,
            "centerMm": None,
            "dxfLayer": OUTLINE_LAYER,
            "tolerance": unknown_tolerance,
            "source": {"kind": "outline", "id": part.part_id},
        }
    ]
    for slot in part.slots:
        if slot.source_kind == "joint":
            continue  # Joint-owned slots are emitted authoritatively by the joint module
        op_type = "profile-inside" if slot.through else "pocket"
        layer = (
            INSIDE_PROFILE_LAYER if slot.through else pocket_layer(slot.depth_mm or 0.0, slot.face)
        )
        entry: dict[str, Any] = {
            "operationId": f"{part.part_id}.{slot.feature_id}",
            "partId": part.part_id,
            "type": op_type,
            "face": slot.face,
            "through": slot.through,
            "depthMm": None if slot.through else slot.depth_mm,
            "diameterMm": None,
            "centerMm": [round(slot.center_mm[0], 4), round(slot.center_mm[1], 4)],
            "sizeMm": [round(slot.length_mm, 4), round(slot.width_mm, 4)],
            "dxfLayer": layer,
            "tolerance": unknown_tolerance,
            "source": {"kind": slot.source_kind, "id": slot.source_id or slot.feature_id},
        }
        if slot.dogbone_diameter_mm > 0:
            entry["dogboneDiameterMm"] = round(slot.dogbone_diameter_mm, 4)
        ops.append(entry)
    for cutout in part.cutouts:
        ops.append(
            {
                "operationId": f"{part.part_id}.{cutout.feature_id}",
                "partId": part.part_id,
                "type": "profile-inside",
                "face": "A",
                "through": True,
                "depthMm": None,
                "diameterMm": None,
                "centerMm": [round(cutout.center_mm[0], 4), round(cutout.center_mm[1], 4)],
                "sizeMm": [round(cutout.length_mm, 4), round(cutout.width_mm, 4)],
                "dxfLayer": INSIDE_PROFILE_LAYER,
                "tolerance": unknown_tolerance,
                "source": {"kind": cutout.source_kind, "id": cutout.source_id or cutout.feature_id},
            }
        )
    for hole in part.holes:
        if hole.source_kind == "joint":
            continue  # Joint-owned bores are emitted authoritatively by the joint module
        ops.append(
            {
                "operationId": f"{part.part_id}.{hole.feature_id}",
                "partId": part.part_id,
                "type": "drill",
                "face": hole.face,
                "through": hole.through,
                "depthMm": None if hole.through else hole.depth_mm,
                "diameterMm": hole.diameter_mm,
                "centerMm": [round(hole.center_mm[0], 4), round(hole.center_mm[1], 4)],
                "dxfLayer": drill_layer(hole.diameter_mm, hole.through, hole.depth_mm, hole.face),
                "tolerance": unknown_tolerance,
                "source": {"kind": hole.source_kind, "id": hole.source_id or hole.feature_id},
            }
        )
    return ops


def _part_record(part: PartDefinition, solid: Any, catalog: Catalog) -> dict[str, Any]:
    geometry = summary(solid, part)
    density = catalog.material(part.material["id"], part.material["version"])["density"]
    kg = (
        geometry["volumeMm3"] * density["kgPerM3"] / 1e9 if density["kgPerM3"] is not None else None
    )
    return {
        "partId": part.part_id,
        "name": part.name,
        "role": part.role,
        "process": part.process,
        "material": dict(part.material),
        "nominalSizeMm": {
            "length": part.length_mm,
            "width": part.width_mm,
            "thickness": part.thickness_mm,
        },
        "thicknessBasis": part.thickness_basis,
        "manufacturingFace": "A",
        "grainDirection": part.grain,
        "edgeTreatment": None,
        "quantity": len(part.instances),
        "instances": [
            {"instanceId": i.instance_id, "transform": placement(part, i).matrix()}
            for i in part.instances
        ],
        "geometry": geometry,
        "files": {
            "step": f"parts/{part.part_id}.step",
            "dxf": f"parts/{part.part_id}.dxf" if part.process == "sheet-cnc" else None,
            "svg": f"drawings/{part.part_id}.svg" if part.process == "sheet-cnc" else None,
            "shaperSvg": f"drawings/shaper/{part.part_id}.svg"
            if part.process == "sheet-cnc"
            else None,
        },
        "massEstimate": {
            "kg": round(kg, 3) if kg is not None else None,
            "basis": f"Volume x {density['basis']}"
            if kg is not None
            else f"Unknown: {density['basis']}",
        },
    }


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _json(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def _refuse_defects(checks: list[dict[str, Any]]) -> None:
    """A part with broken geometry, an uncuttable corner, or an export that does not match it must
    never become a package. Other failures stay visible in checks.json, where gates handle them."""
    defects = [
        Diagnostic("CHECK_FAILED", f"{c['checkId']}: {c['explanation']}", None)
        for c in checks
        if c["status"] == "fail"
        and (c["layer"] in ("geometry", "export") or c["checkId"] == "machining.cutter-reach")
    ]
    if defects:
        raise RequestRejected(defects)


def compile_package(request: dict[str, Any], out_dir: Path) -> dict[str, Any]:
    if request["mode"] != "build":
        raise RequestRejected([Diagnostic("INVALID_REQUEST", "compile needs mode 'build'", "mode")])
    identity = request["identity"]
    if None in (
        identity["revisionId"],
        identity["buildId"],
        identity["buildKey"],
        identity["inputSha256"],
    ):
        raise RequestRejected(
            [
                Diagnostic(
                    "INVALID_REQUEST",
                    "A build needs revision, build, key, and input identity",
                    "identity",
                )
            ]
        )
    if any(out_dir.iterdir()):
        raise RequestRejected([Diagnostic("INVALID_REQUEST", f"{out_dir} is not empty", None)])

    spec = request["designSpec"]
    catalog, impl, resolution = resolve_request(request)
    comp: Composition = impl.compose(spec, catalog, resolution)

    derived = [derive_joint(j, catalog.hardware_profile) for j in comp.joints]
    contributions = [c for d in derived for c in d.contributions] + comp.extra_hardware
    hardware_lines = aggregate(contributions, catalog)
    plan, plan_issues, reconcile_issues = compile_plan(comp, contributions, hardware_lines)

    solids = {p.part_id: build_solid(p) for p in comp.parts}
    instances = {
        i.instance_id: placed(solids[p.part_id], p, i) for p in comp.parts for i in p.instances
    }
    operations = [op for p in comp.parts for op in _operations(p)] + [
        op for d in derived for op in d.operations
    ]
    parts = [_part_record(p, solids[p.part_id], catalog) for p in comp.parts]

    contours = {
        p.part_id: geometry_files.part_contours(solids[p.part_id], p)
        for p in comp.parts
        if p.process == "sheet-cnc"
    }
    chosen_cutter = resolution.parameters.get("cutterDiameterMm")
    cutter_mm = float(chosen_cutter["value"]) if chosen_cutter else nesting.DEFAULT_CUTTER_MM

    hardware_profiles = {h["id"]: h for h in catalog.hardware.values()}
    checks = (
        [
            {
                "checkId": "parametric.generation-domain",
                "ruleVersion": RULE_SET_VERSION,
                "layer": "parametric",
                "status": "pass",
                "severity": "info",
                "scope": "configuration",
                "affectedIds": [],
                "observed": None,
                "expected": "parameters inside the template's generation domain and relationship rules",
                "evidenceRef": None,
                "explanation": "The configuration satisfies the template's parameter schema and relationship rules. This is the generation domain, not an orderable or qualified one.",
                "blocksGates": [],
            }
        ]
        + design.geometry_checks(comp.parts, solids, instances)
        + design.machining_checks(comp.parts, catalog.materials, operations)
        + design.cutter_checks(comp.parts, contours, cutter_mm, chosen=chosen_cutter is not None)
        + design.fit_checks(spec, comp, hardware_profiles)
        + design.support_checks(spec, comp)
        + design.assembly_checks(comp, derived, operations, plan_issues, reconcile_issues)
        + design.qualification_checks()
    )

    _refuse_defects(checks)

    template_ref = {
        "id": catalog.template["id"],
        "version": catalog.template["version"],
        "sha256": canonical_sha256(catalog.template),
    }
    provenance = {
        "schemaVersion": "0.1.0",
        "projectId": identity["projectId"],
        "revisionId": identity["revisionId"],
        "buildId": identity["buildId"],
        "buildKey": identity["buildKey"],
        "inputSha256": identity["inputSha256"],
        "specSha256": identity["specSha256"],
        "template": template_ref,
        "catalog": sorted(request["catalogLock"], key=lambda e: (e["kind"], e["id"], e["version"])),
        "jointModules": used_modules(comp.joints) or list(catalog.template["jointModules"]),
        "ruleSetVersion": RULE_SET_VERSION,
        "toolchain": toolchain(),
        "exportSettings": EXPORT_SETTINGS,
    }
    resolved = {
        "schemaVersion": "0.1.0",
        "identity": {
            "projectId": identity["projectId"],
            "revisionId": identity["revisionId"],
            "buildId": identity["buildId"],
            "buildKey": identity["buildKey"],
            "specSha256": identity["specSha256"],
        },
        "template": template_ref,
        "qualification": QUALIFICATION,
        "units": "mm",
        "coordinateSystem": "right-handed-z-up",
        "parameters": resolution.parameters,
        "parts": parts,
        "operations": operations,
        "joints": [d.record for d in derived],
        "hardware": hardware_lines,
        "assemblyPlan": plan,
        "packingPlan": None,
        "checks": checks,
        "provenance": provenance,
    }

    # Exports (step 9), then re-open them from disk (step 10).
    dxf_identity = {
        "MYCUTS_PART_ID": "",
        "MYCUTS_PROJECT_ID": identity["projectId"],
        "MYCUTS_REVISION_ID": identity["revisionId"],
        "MYCUTS_BUILD_ID": identity["buildId"],
        "MYCUTS_DXF_CONVENTION": f"{DXF_CONVENTION['id']}@{DXF_CONVENTION['version']}",
        "MYCUTS_QUALIFICATION": "unqualified",
    }
    (out_dir / "parts").mkdir()
    (out_dir / "drawings" / "shaper").mkdir(parents=True)
    (out_dir / "preview").mkdir()
    nest_items: list[nesting.NestItem] = []
    sheet_stock: tuple[float, float] = (
        nesting.DEFAULT_SHEET_LENGTH_MM,
        nesting.DEFAULT_SHEET_WIDTH_MM,
    )
    for record, part in zip(parts, comp.parts, strict=True):
        geometry_files.write_step(solids[part.part_id], out_dir / record["files"]["step"])
        if record["files"]["dxf"]:
            dxf_out = out_dir / record["files"]["dxf"]
            part_ops = [op for op in operations if op["partId"] == part.part_id]
            geometry_files.write_dxf(
                solids[part.part_id],
                part_ops,
                {**dxf_identity, "MYCUTS_PART_ID": part.part_id},
                dxf_out,
                part=part,
            )
            _write(
                out_dir / record["files"]["svg"],
                drawings.render_part_svg(record, operations, dxf_out),
            )
            _write(
                out_dir / record["files"]["shaperSvg"],
                drawings.render_shaper_origin_svg(record, operations, dxf_out),
            )
            stock = catalog.material(part.material["id"], part.material["version"])["stockSizeMm"]
            if stock["length"] is not None and stock["width"] is not None:
                sheet_stock = (float(stock["length"]), float(stock["width"]))
            for inst in part.instances:
                nest_items.append(
                    nesting.NestItem(
                        part_id=part.part_id,
                        instance_id=inst.instance_id,
                        name=part.name,
                        length_mm=part.length_mm,
                        width_mm=part.width_mm,
                        grain=part.grain,
                        dxf_path=dxf_out,
                        test_piece=part.test_piece,
                    )
                )
    if nest_items:
        layout = nesting.nest_parts(nest_items, *sheet_stock, cutter_mm)
        checks.append(design.layout_check(layout))
        resolved["nesting"] = layout.record()
        (out_dir / "sheets").mkdir()
        for file in layout.files:
            sheet_identity = {
                **{k: v for k, v in dxf_identity.items() if k != "MYCUTS_PART_ID"},
                "MYCUTS_SHEET": f"{file.sheet_index + 1} of {layout.sheet_count}",
                "MYCUTS_PURPOSE": file.purpose,
                "MYCUTS_CUTTER_DIAMETER_MM": f"{layout.cutter_mm:g}",
            }
            geometry_files.write_sheet_dxf(layout, file, sheet_identity, out_dir / file.path)
        _write(
            out_dir / "drawings" / "sheet-estimate.svg",
            nesting.render_sheet_svg(layout, template_ref),
        )
    geometry_files.write_glb(
        [instances[k] for k in sorted(instances)], out_dir / "preview" / "assembly.glb"
    )
    part_map = viewer.build_part_map(resolved)
    _write(out_dir / "preview" / "part-map.json", _json(part_map))
    _write(out_dir / "preview" / "viewer.html", viewer.render_viewer_html(resolved, part_map))
    _write(out_dir / "bom.csv", tables.bom_csv(parts))
    _write(out_dir / "hardware.csv", tables.hardware_csv(hardware_lines))
    _write(out_dir / "assembly" / "assembly-plan.json", _json(plan))

    resolved["checks"] = checks + verify_package(out_dir, resolved)
    _refuse_defects(resolved["checks"])
    found = schemas.issues("resolved-design", resolved)
    if found:
        raise RuntimeError(f"Compiler produced an invalid resolved design: {found[:5]}")

    _write(out_dir / "design-spec.json", _json(spec))
    _write(out_dir / "resolved-design.json", _json(resolved))
    _write(out_dir / "checks.json", _json(resolved["checks"]))
    _write(out_dir / "provenance.json", _json(provenance))
    _write(out_dir / "README.md", package.readme(resolved))
    manifest = package.manifest(out_dir, resolved)
    found = schemas.issues("artifact-manifest", manifest)
    if found:
        raise RuntimeError(f"Compiler produced an invalid manifest: {found[:5]}")
    _write(out_dir / "manifest.json", _json(manifest))

    statuses = {s: 0 for s in ("pass", "fail", "unknown", "not_applicable", "review_required")}
    for c in resolved["checks"]:
        statuses[c["status"]] += 1
    return {
        "ok": True,
        "summary": {
            "checks": statuses,
            "parts": len(parts),
            "partInstances": len(instances),
            "hardwareLines": len(hardware_lines),
            "artifacts": len(manifest["artifacts"]) + 1,
        },
        "diagnostics": [],
    }
