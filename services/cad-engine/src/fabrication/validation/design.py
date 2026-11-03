"""Geometric, machining, fit, assembly, structural, and support checks for a composed design."""

from itertools import combinations
from typing import Any

from build123d import Solid

from fabrication.composition import Composition, PartDefinition
from fabrication.validation import check

OVERLAP_TOLERANCE_MM3 = 0.01  # the source's volume_tolerance_mm3
SIZE_TOLERANCE_MM = 1e-6


def _overlap_volume(a: Solid, b: Solid) -> float:
    ba, bb = a.bounding_box(), b.bounding_box()
    if (
        ba.max.X <= bb.min.X
        or bb.max.X <= ba.min.X
        or ba.max.Y <= bb.min.Y
        or bb.max.Y <= ba.min.Y
        or ba.max.Z <= bb.min.Z
        or bb.max.Z <= ba.min.Z
    ):
        return 0.0
    common = a.intersect(b)
    if not common:
        return 0.0
    return (
        float(sum(s.volume for s in common)) if isinstance(common, list) else float(common.volume)
    )


def geometry_checks(
    parts: list[PartDefinition], solids: dict[str, Solid], placed: dict[str, Solid]
) -> list[dict[str, Any]]:
    invalid = [p.part_id for p in parts if not solids[p.part_id].is_valid]
    wrong_size = []
    for p in parts:
        box = solids[p.part_id].bounding_box()
        size = (box.max.X - box.min.X, box.max.Y - box.min.Y, box.max.Z - box.min.Z)
        if any(
            abs(a - b) > SIZE_TOLERANCE_MM
            for a, b in zip(size, (p.length_mm, p.width_mm, p.thickness_mm), strict=True)
        ):
            wrong_size.append(p.part_id)
    overlaps, worst = [], 0.0
    for (ia, a), (ib, b) in combinations(sorted(placed.items()), 2):
        volume = _overlap_volume(a, b)
        worst = max(worst, volume)
        if volume >= OVERLAP_TOLERANCE_MM3:
            overlaps += [ia, ib]
    return [
        check(
            "geometry.valid-solids",
            "geometry",
            "fail" if invalid else "pass",
            "error" if invalid else "info",
            "part",
            "Every part is a valid closed solid."
            if not invalid
            else "Some parts are not valid solids.",
            affected=invalid,
            observed=len(parts) - len(invalid),
            expected=f"{len(parts)} valid solids",
            gates=["manufacturing"] if invalid else [],
        ),
        check(
            "geometry.part-dimensions",
            "geometry",
            "fail" if wrong_size else "pass",
            "error" if wrong_size else "info",
            "part",
            "Each solid's extents equal its resolved length, width, and thickness."
            if not wrong_size
            else "Some solids do not match their resolved dimensions.",
            affected=wrong_size,
            expected=f"within {SIZE_TOLERANCE_MM} mm",
            gates=["manufacturing"] if wrong_size else [],
        ),
        check(
            "geometry.no-overlap",
            "geometry",
            "fail" if overlaps else "pass",
            "error" if overlaps else "info",
            "assembly",
            "No two placed parts overlap; intentional contacts have zero volume."
            if not overlaps
            else "Placed parts overlap.",
            affected=sorted(set(overlaps)),
            observed=round(worst, 6),
            expected=f"pairwise overlap below {OVERLAP_TOLERANCE_MM3} mm3",
            gates=["manufacturing"] if overlaps else [],
        ),
    ]


def machining_checks(
    parts: list[PartDefinition], materials: dict[tuple[str, str], dict[str, Any]]
) -> list[dict[str, Any]]:
    out = []
    misfit, unknown = [], []
    for p in parts:
        if p.process != "sheet-cnc":
            continue
        stock = materials[(p.material["id"], p.material["version"])]["stockSizeMm"]
        sl, sw = stock["length"], stock["width"]
        if sl is None or sw is None:
            unknown.append(p.part_id)
        elif not (
            (p.length_mm <= sl and p.width_mm <= sw) or (p.length_mm <= sw and p.width_mm <= sl)
        ):
            misfit.append(p.part_id)
    status = "fail" if misfit else "unknown" if unknown else "pass"
    out.append(
        check(
            "machining.part-fits-stock",
            "machining",
            status,
            "error" if misfit else "info",
            "part",
            "Every sheet part fits the material profile's nominal sheet. Usable area after edge trim is not established, and nesting stays with the fabricator (ADR-008).",
            affected=misfit + unknown,
            expected="part within nominal sheet in either orientation",
            gates=["manufacturing"] if misfit else [],
        )
    )
    edge_distances = []
    for p in parts:
        for h in p.holes:
            r = h.diameter_mm / 2
            cx, cy = h.center_mm
            edge_distances.append(
                (
                    min(cx - r, p.length_mm - cx - r, cy - r, p.width_mm - cy - r),
                    f"{p.part_id}.{h.feature_id}",
                )
            )
    if edge_distances:
        smallest, where = min(edge_distances)
        out.append(
            check(
                "machining.hole-edge-distance",
                "machining",
                "review_required",
                "warning",
                "operation",
                f"Smallest web between a hole and a part edge is {smallest:g} mm. The minimum a shop will machine is shop-specific and not yet agreed.",
                affected=[where],
                observed=round(smallest, 3),
                expected="at or above the shop's agreed minimum web",
                gates=["manufacturing"],
            )
        )
    out.append(
        check(
            "machining.tolerances",
            "machining",
            "unknown",
            "blocker",
            "configuration",
            "No machining tolerance has been agreed with a shop. The source asks for about +/-0.5 mm on mating dimensions; that is a request, not an agreement.",
            expected="tolerances agreed with the fabricator",
            gates=["manufacturing"],
        )
    )
    return out


def fit_checks(
    spec: dict[str, Any], comp: Composition, hardware: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    measured = spec["materialSelection"]["stockThicknessMeasuredMm"]
    thickness = comp.resolution.parameters["sheetThickness"]["value"]
    bracket = hardware.get("bracket.corner.38mm", {}).get("specification", {})
    return [
        check(
            "material.measured-thickness",
            "fit",
            "unknown" if measured is None else "review_required",
            "blocker",
            "configuration",
            f"Geometry uses the nominal {thickness:g} mm. The source: 'nominal 3/4 inch is not 18 mm'. Measure the purchased stock and rebuild."
            if measured is None
            else f"Geometry uses a recorded measurement of {measured:g} mm. A person must confirm it was taken from the stock being cut.",
            observed=measured,
            expected="a measured thickness of the stock being cut",
            gates=["manufacturing", "order"],
        ),
        check(
            "fit.bracket-pattern",
            "fit",
            "unknown",
            "blocker",
            "hardware",
            "The corner brace's thickness, hole count, and hole size are unmeasured, so screw count and length cannot be derived.",
            affected=["bracket.corner.38mm"],
            observed=bracket.get("holesPerLeg"),
            expected="a selected brace with a measured hole pattern",
            gates=["manufacturing", "order"],
        ),
        check(
            "fit.fastener-engagement",
            "fit",
            "unknown",
            "blocker",
            "hardware",
            "Screw projection against an 18 mm face minus bracket thickness is unverified; the source requires a scrap test so no point breaks through.",
            affected=["screw.wood.no8-half-inch", "screw.wood.unselected"],
            expected="verified engagement without break-through",
            gates=["manufacturing", "order"],
        ),
    ]


def support_checks(spec: dict[str, Any], comp: Composition) -> list[dict[str, Any]]:
    frame = spec["parameters"]["frame"]
    height = comp.resolution.parameters["workSurfaceHeight"]["value"]
    missing = [
        k
        for k in ("topHeightMm", "minimumHeightMm", "maximumDesktopMassKg", "attachmentPattern")
        if frame[k] is None
    ]
    return [
        check(
            "support.frame-interface",
            "assembly",
            "unknown",
            "blocker",
            "configuration",
            "The carcass mounts to a separately purchased frame whose attachment pattern, height range, and permitted desktop mass are unknown until a specific frame is measured (SPEC §4.6).",
            affected=[f"parameters.frame.{k}" for k in missing],
            expected="a measured frame",
            gates=["order"],
        ),
        check(
            "support.work-surface-height",
            "parametric",
            "unknown" if height is None else "pass",
            "info",
            "configuration",
            "Work-surface height is frame top height plus one sheet thickness; it is unknown until the frame is measured."
            if height is None
            else f"Work-surface height is {height:g} mm: the recorded frame top height plus one sheet thickness.",
            observed=height,
            expected="frame top height + sheet thickness",
        ),
    ]


def assembly_checks(plan_issues: list[str], reconcile_issues: list[str]) -> list[dict[str, Any]]:
    return [
        check(
            "assembly.dependency-graph",
            "assembly",
            "fail" if plan_issues else "pass",
            "error" if plan_issues else "info",
            "assembly",
            "Steps form an acyclic graph; every joint is assembled exactly once and every part instance is used."
            if not plan_issues
            else "; ".join(plan_issues),
            gates=["manufacturing"] if plan_issues else [],
        ),
        check(
            "assembly.hardware-reconciles",
            "assembly",
            "fail" if reconcile_issues else "pass",
            "error" if reconcile_issues else "info",
            "hardware",
            "Hardware counts in the assembly plan equal the hardware lines derived from the joints. Unknown counts stay unknown in both."
            if not reconcile_issues
            else "; ".join(reconcile_issues),
            gates=["manufacturing"] if reconcile_issues else [],
        ),
        check(
            "assembly.no-customer-drilling",
            "assembly",
            "fail",
            "blocker",
            "joint",
            "The ported joint marks and drills brace holes at assembly. SPEC §13.3 forbids a paid kit customer from drilling; a kit needs factory-installed fittings, which is a design change to the joint module.",
            expected="no cutting, drilling, or sanding by the customer",
            gates=["order"],
        ),
    ]


def qualification_checks() -> list[dict[str, Any]]:
    return [
        check(
            "structural.review",
            "structural",
            "review_required",
            "blocker",
            "configuration",
            "No structural review, load test, stability check, or racking assessment exists. The source's own check is geometry only, explicitly not structural certification.",
            expected="professional review and physical tests (SPEC §12.4)",
            gates=["order"],
        ),
        check(
            "qualification.template-status",
            "physical",
            "review_required",
            "blocker",
            "configuration",
            "The template is unqualified and its orderable parameter domain is empty (SPEC §4.3). No software result changes that (ADR-012).",
            expected="documented qualification envelope covering this configuration",
            gates=["order"],
        ),
    ]
