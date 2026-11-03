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
    "preview/assembly.glb": "preview-glb",
}
DEFERRED = "Deferred to the phase that has a physical kit to describe (SPEC §29.2)."
REQUIRED_NOT_PRESENT = [
    ("drawings/shop-drawings.pdf", "Dimensioned shop drawing set. " + DEFERRED),
    ("drawings/<part>.svg", "Per-part inspection drawings. " + DEFERRED),
    ("assembly/assembly-guide.pdf", "Rendered assembly guide. " + DEFERRED),
    ("assembly/illustrations/", "Assembly illustrations. " + DEFERRED),
    ("packaging/packing-plan.json", "Packing plan; needs a reviewed packaging recipe. " + DEFERRED),
    ("packaging/labels.pdf", "Part and hardware-bag labels. " + DEFERRED),
    (
        "preview/part-map.json",
        "Viewer part map; the viewer is deferred, and GLB node names carry part instance IDs meanwhile.",
    ),
]

STATUS_STATEMENT = (
    "Development package from an unqualified template. Its orderable parameter domain is empty. "
    "Software checks are not structural certification, supplier acceptance, or physical "
    "qualification. Required unknowns, including measured stock thickness and the frame "
    "interface, block manufacturing and ordering."
)


def readme(resolved: dict[str, Any]) -> str:
    identity = resolved["identity"]
    template = resolved["template"]
    blocked = [c for c in resolved["checks"] if c["status"] != "pass" and c["blocksGates"]]
    lines = [
        "# Manufacturing package (development)",
        "",
        f"**Status:** {STATUS_STATEMENT}",
        "",
        f"- Template: `{template['id']}@{template['version']}` (qualification: {resolved['qualification']['status']})",
        f"- Project `{identity['projectId']}`, revision `{identity['revisionId']}`, build `{identity['buildId']}`",
        f"- Build key: `{identity['buildKey']}`",
        "",
        "## Units and conventions",
        "",
        "- Lengths are millimetres. STEP declares millimetres; DXF sets `$INSUNITS = 4`.",
        "- Each part has its own coordinate system: x along its length, y along its width, z through its thickness. Face A is +z.",
        "- DXF files are production geometry only, drawn as seen from face A, at finished size with no cutter compensation applied.",
        "- DXF layers follow ADR-016: `CUT-PROFILE-OUTSIDE` for the outline, `DRILL-THROUGH-D<d>` for through holes. `resolved-design.json` lists every operation with its face, depth, and layer.",
        "- One file set per unique part; `bom.csv` gives quantities.",
        "- `preview/assembly.glb` is a preview in metres, Y-up. It is not a manufacturing file.",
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
        if p["files"]["dxf"]:
            parts_by_file[p["files"]["dxf"]] = p["partId"]
    artifacts = []
    for path in sorted(f for f in package.rglob("*") if f.is_file() and f.name != "manifest.json"):
        rel = path.relative_to(package).as_posix()
        data = path.read_bytes()
        role = ROLES.get(rel) or ("part-step" if rel.endswith(".step") else "part-dxf")
        units = (
            "mm" if role in ("part-step", "part-dxf") else "m" if role == "preview-glb" else None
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
