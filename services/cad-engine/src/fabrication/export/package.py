"""Package README and artifact manifest. The manifest is written last and hashes every file;
documents the intended workflow still needs are declared, never implied (SPEC §14.1)."""

from pathlib import Path
from typing import Any

from fabrication.protocol.canonical import sha256_hex

MEDIA_TYPES = {
    ".json": "application/json",
    ".csv": "text/csv",
    ".md": "text/markdown",
    ".step": "model/step",
    ".dxf": "image/vnd.dxf",
    ".glb": "model/gltf-binary",
    ".svg": "image/svg+xml",
    ".html": "text/html; charset=utf-8",
}
ROLES = {
    "README.md": "readme",
    "design-spec.json": "design-spec",
    "resolved-design.json": "resolved-design",
    "checks.json": "checks",
    "provenance.json": "provenance",
    "bom.csv": "bom",
    "hardware.csv": "hardware",
    "assembly/assembly-plan.json": "assembly-plan",
    "drawings/sheet-estimate.svg": "sheet-estimate-svg",
    "preview/assembly.glb": "preview-glb",
    "preview/part-map.json": "preview-part-map",
    "preview/viewer.html": "preview-viewer",
}
DEFERRED = "Deferred to the phase that has a physical kit to describe (SPEC §29.2)."
REQUIRED_NOT_PRESENT = [
    ("drawings/shop-drawings.pdf", "Dimensioned shop drawing set. " + DEFERRED),
    ("assembly/assembly-guide.pdf", "Rendered assembly guide. " + DEFERRED),
    ("assembly/illustrations/", "Assembly illustrations. " + DEFERRED),
    ("packaging/packing-plan.json", "Packing plan; needs a reviewed packaging recipe. " + DEFERRED),
    ("packaging/labels.pdf", "Part and hardware-bag labels. " + DEFERRED),
]

STATUS_STATEMENT = (
    "Development package from an unqualified template. Its orderable parameter domain is empty. "
    "Software checks are not structural certification, supplier acceptance, or physical "
    "qualification. Required unknowns, including measured stock thickness and tolerances, "
    "block manufacturing and ordering."
)


def _artifact_role(rel: str) -> str:
    if rel in ROLES:
        return ROLES[rel]
    if rel.endswith(".step"):
        return "part-step"
    if rel.startswith("sheets/") and rel.endswith(".dxf"):
        return "sheet-dxf"
    if rel.endswith(".dxf"):
        return "part-dxf"
    if rel.startswith("drawings/shaper/") and rel.endswith(".svg"):
        return "part-shaper-svg"
    if rel.startswith("drawings/") and rel.endswith(".svg"):
        return "part-svg"
    raise ValueError(f"Unclassified artifact path in package: {rel}")


def _sheet_lines(resolved: dict[str, Any]) -> list[str]:
    nesting = resolved.get("nesting")
    if not nesting:
        return []
    files = ", ".join(f"`{f['path']}`" for f in nesting["files"])
    lines = [
        f"- Nested sheets ({files}): {nesting['sheetCount']} x {nesting['sheetLabel']}, laid out for a "
        f"{nesting['cutterDiameterMm']:g} mm bit with {nesting['partSpacingMm']:g} mm between parts and "
        f"{nesting['edgeMarginMm']:g} mm at the edges. Files for one sheet share the same origin.",
    ]
    if nesting["unplacedInstanceIds"]:
        lines.append(
            f"- **Not on any sheet:** {', '.join(nesting['unplacedInstanceIds'])}. They do not fit the stock with that spacing."
        )
    return lines


def readme(resolved: dict[str, Any]) -> str:
    identity = resolved["identity"]
    template = resolved["template"]
    blocked = [c for c in resolved["checks"] if c["status"] != "pass" and c["blocksGates"]]
    lines = [
        "# Manufacturing package (development)",
        "",
        f"**Status:** {STATUS_STATEMENT}",
        "",
        f"- Template: `{template['id']}@{template['version']}` (qualification: {resolved['qualification']['status']}; design license: CERN-OHL-P-2.0, full text in the mycuts repository's `LICENSE-HARDWARE`)",
        f"- Project `{identity['projectId']}`, revision `{identity['revisionId']}`, build `{identity['buildId']}`",
        f"- Build key: `{identity['buildKey']}`",
        "",
        "## Units and conventions",
        "",
        "- Lengths are millimetres. STEP declares millimetres; DXF sets `$INSUNITS = 4`.",
        "- Each part has its own coordinate system: x along its length, y along its width, z through its thickness. Face A is +z.",
        "- DXF files are production geometry only, drawn as seen from face A, at finished size with no cutter compensation applied.",
        "- DXF layers follow ADR-016 v0.3.0: `CUT-PROFILE-OUTSIDE` for outer outlines, `CUT-PROFILE-INSIDE` for through-slots and cutouts, `CUT-POCKET-INSIDE-Z<depth>-FACE-<A|B>` for blind pockets, `DRILL-THROUGH-D<d>` and `DRILL-BLIND-D<d>-Z<depth>-FACE-<A|B>` for drilled holes.",
        "- `drawings/<part>.svg` provides dimensioned per-part inspection views; `drawings/shaper/<part>.svg` provides experimental 1:1 mm Shaper Origin color-coded vectors (not yet tested on physical Origin hardware); `drawings/sheet-estimate.svg` is a picture of the suggested sheet layout.",
        "- Every contour is one closed polyline; its arcs are true arcs. `REFERENCE-STOCK-DO-NOT-CUT` on the sheet files is the edge of the stock, there for alignment only.",
        *_sheet_lines(resolved),
        "- One file set per unique part; `bom.csv` gives quantities.",
        "- `preview/assembly.glb` is a preview in metres, Y-up. It is not a manufacturing file.",
        "",
        "## Before you cut",
        "",
        "Nobody has cut or load-tested this design yet. These files contain shapes, not toolpaths: your CAM and your judgment supply the rest.",
        "",
        "1. Measure the sheet with calipers in several places and rebuild with that thickness.",
        "2. Cut the fit coupon first, if this design has one, and use the clearance that fits. Rebuild if it differs.",
        "3. Confirm your bit's cutting length exceeds the stock thickness, and that its real diameter matches the design.",
        "4. Plan hold-down, and tabs or an onion skin so freed parts cannot move into the bit.",
        "5. Set feeds, speeds, and depth per pass for your machine and bit. Nothing here supplies them.",
        "6. Preview every toolpath in CAM: outlines outside the line, openings inside. Then run an air cut.",
        "7. Wear eye and hearing protection, collect the dust, and stay with the machine.",
        "",
        "## Open items that block manufacturing or ordering",
        "",
    ]
    lines += [f"- `{c['checkId']}` ({c['status']}): {c['explanation']}" for c in blocked]
    lines += ["", "## Documents still required", ""]
    lines += [f"- `{path}`: {reason}" for path, reason in REQUIRED_NOT_PRESENT]
    return "\n".join(lines) + "\n"


def manifest(package: Path, resolved: dict[str, Any]) -> dict[str, Any]:
    parts_by_file = {}
    for p in resolved["parts"]:
        parts_by_file[p["files"]["step"]] = p["partId"]
        for key in ("dxf", "svg", "shaperSvg"):
            if p["files"].get(key):
                parts_by_file[p["files"][key]] = p["partId"]
    artifacts = []
    for path in sorted(f for f in package.rglob("*") if f.is_file() and f.name != "manifest.json"):
        rel = path.relative_to(package).as_posix()
        data = path.read_bytes()
        role = _artifact_role(rel)
        units = (
            "mm"
            if role
            in (
                "part-step",
                "part-dxf",
                "sheet-dxf",
                "part-svg",
                "part-shaper-svg",
                "sheet-estimate-svg",
            )
            else "m"
            if role == "preview-glb"
            else None
        )
        artifacts.append(
            {
                "path": rel,
                "role": role,
                "mediaType": MEDIA_TYPES[path.suffix],
                "bytes": len(data),
                "sha256": sha256_hex(data),
                "partId": parts_by_file.get(rel),
                "units": units,
            }
        )
    identity = resolved["identity"]
    return {
        "schemaVersion": "0.1.0",
        "identity": {
            "projectId": identity["projectId"],
            "revisionId": identity["revisionId"],
            "buildId": identity["buildId"],
            "buildKey": identity["buildKey"],
            "template": resolved["template"],
        },
        "qualification": resolved["qualification"],
        "completeness": "incomplete-development-package",
        "statusStatement": STATUS_STATEMENT,
        "artifacts": artifacts,
        "requiredNotPresent": [{"path": p, "reason": r} for p, r in REQUIRED_NOT_PRESENT],
    }
