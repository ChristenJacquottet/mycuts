"""Geometric, machining, fit, assembly, structural, and support checks for a composed design."""

from collections.abc import Sequence
from itertools import combinations
from typing import Any

from build123d import Solid

from fabrication.composition import Composition, PartDefinition
from fabrication.export.nesting import SheetLayout
from fabrication.export.settings import OUTLINE_LAYER
from fabrication.geometry.contours import (
    Contour,
    WasteSide,
    largest_bit_diameter,
    reach,
    tightest_inside_radius,
)
from fabrication.joints import (
    BraceJoint,
    Derived,
    TabAndSlotJoint,
    requires_customer_drilling,
)
from fabrication.joints.fit import FIT_NOTES, fit_class
from fabrication.validation import check

OVERLAP_TOLERANCE_MM3 = 0.05  # intentional flush contact has zero volume
SIZE_TOLERANCE_MM = 1e-3
DEEP_CUT_RATIO = 4.0  # assumption: deeper than this, small bits flex enough to deserve a warning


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


def cutter_checks(
    parts: list[PartDefinition],
    contours: dict[str, list[tuple[str, Contour]]],
    cutter_mm: float,
    chosen: bool,
) -> list[dict[str, Any]]:
    """Whether the bit fits every inside corner, slot, and notch, and what it has to cut through."""
    bit = f"{cutter_mm:g} mm bit" if chosen else f"{cutter_mm:g} mm bit (assumed)"
    blocked, limits, corners = [], [], []
    for part_id, loops in sorted(contours.items()):
        for layer, contour in loops:
            waste: WasteSide = "outside" if layer == OUTLINE_LAYER else "inside"
            corner = tightest_inside_radius(contour, waste)
            if corner is not None:
                corners.append(corner)
            if not reach(contour, waste, cutter_mm / 2.0).ok:
                blocked.append(part_id)
                limits.append(largest_bit_diameter(contour, waste))
    thickness = max((p.thickness_mm for p in parts if p.process == "sheet-cnc"), default=0.0)
    ratio = thickness / cutter_mm
    return [
        check(
            "machining.cutter-reach",
            "machining",
            "fail" if blocked else "pass",
            "error" if blocked else "info",
            "part",
            f"A {bit} follows every cut edge without cutting into a part."
            if not blocked
            else f"A {bit} cannot reach part of {', '.join(sorted(set(blocked)))}. "
            f"The largest bit that can is {min(limits):g} mm.",
            affected=sorted(set(blocked)),
            observed=round(min(corners), 3) if corners else None,
            expected=f"every inside corner radius at or above {cutter_mm / 2.0:g} mm",
            gates=["manufacturing"] if blocked else [],
        ),
        check(
            "machining.cutter-cutting-length",
            "machining",
            "review_required",
            "warning",
            "configuration",
            f"The {bit} must cut {thickness:g} mm deep, {ratio:.1f} times its diameter. Confirm its cutting length is longer than that."
            + (
                " Thin bits flex and break at this depth; prefer a larger bit."
                if ratio > DEEP_CUT_RATIO
                else ""
            ),
            observed=round(ratio, 2),
            expected="cutting length longer than the stock is thick",
            gates=["manufacturing"],
        ),
    ]


def layout_check(layout: SheetLayout) -> dict[str, Any]:
    missing = [i.instance_id for i in layout.unplaced]
    return check(
        "machining.sheet-layout",
        "machining",
        "fail" if missing else "pass",
        "error" if missing else "info",
        "configuration",
        f"{len(missing)} piece(s) do not fit {layout.sheet.length_mm:g} x {layout.sheet.width_mm:g} mm stock with "
        f"{layout.margin_mm:g} mm edges and are on no sheet file. Use larger stock or a smaller design."
        if missing
        else f"All {len(layout.placements)} pieces fit {layout.sheet_count} x {layout.sheet.label} with "
        f"{layout.spacing_mm:g} mm between parts and {layout.margin_mm:g} mm at the edges for a {layout.cutter_mm:g} mm bit.",
        affected=missing,
        observed=layout.sheet_count,
        expected="every piece placed with room for the bit",
        gates=["manufacturing"] if missing else [],
    )


def machining_checks(
    parts: list[PartDefinition],
    materials: dict[tuple[str, str], dict[str, Any]],
    operations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    out = []
    material_of = {
        p.part_id: materials[(p.material["id"], p.material["version"])]
        for p in parts
        if p.process == "sheet-cnc"  # supplier-cut stock never meets the router
    }
    unsupported = sorted(
        {
            op["partId"]
            for op in operations
            if op["partId"] in material_of
            and op["type"] not in material_of[op["partId"]]["supportedOperations"]
        }
    )
    out.append(
        check(
            "machining.supported-operations",
            "machining",
            "fail" if unsupported else "pass",
            "error" if unsupported else "info",
            "part",
            "Every router operation is one the sheet material's profile lists."
            if not unsupported
            else "Some cuts are not listed in the material profile's supported operations.",
            affected=unsupported,
            expected="operation types within the material profile's supportedOperations",
            gates=["manufacturing"] if unsupported else [],
        )
    )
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
            "Every sheet part fits the material profile's nominal sheet. Usable area after edge trim is not established.",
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
            "No machining tolerance has been agreed with a shop. Confirm mating tolerances with your fabricator before cutting.",
            expected="tolerances agreed with the fabricator",
            gates=["manufacturing"],
        )
    )
    return out


def _tenon_grain_check(parts: list[PartDefinition]) -> dict[str, Any]:
    """Tenons are strongest with the face grain running out along them, not across them."""
    crossed = [
        f"{p.part_id}.{t.feature_id}"
        for p in parts
        for t in p.tabs
        if p.grain != ("width" if t.edge in ("top", "bottom") else "length")
    ]
    return check(
        "fit.tenon-grain",
        "fit",
        "review_required" if crossed else "pass",
        "warning" if crossed else "info",
        "part",
        "Face grain runs along every tenon."
        if not crossed
        else f"Face grain runs across {', '.join(crossed)}: the part has tenons in two directions, and its grain follows the others. Only the cross plies run along this one, so do not rely on it to carry load.",
        affected=crossed,
        expected="face grain along each tenon's projection",
    )


def fit_checks(
    spec: dict[str, Any], comp: Composition, hardware: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    measured = spec["materialSelection"]["stockThicknessMeasuredMm"]
    thickness = comp.resolution.parameters["sheetThickness"]["value"]
    out = [
        check(
            "material.measured-thickness",
            "fit",
            "unknown" if measured is None else "review_required",
            "blocker",
            "configuration",
            f"Geometry uses the nominal {thickness:g} mm. Measure the actual sheet stock before machining and rebuild with --measured-thickness-mm."
            if measured is None
            else f"Geometry uses a recorded measurement of {measured:g} mm. Confirm it was taken from the stock being cut.",
            observed=measured,
            expected="a measured thickness of the stock being cut",
            gates=["manufacturing", "order"],
        )
    ]

    has_braces = any(isinstance(j, BraceJoint) for j in comp.joints)
    tab_joints = [j for j in comp.joints if isinstance(j, TabAndSlotJoint)]

    if has_braces:
        bracket = hardware.get("bracket.corner.38mm", {}).get("specification", {})
        out.extend(
            [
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
        )

    if tab_joints:
        min_clear = min(j.clearance_mm for j in tab_joints)
        coupon = any(p.test_piece for p in comp.parts)
        advice = (
            "Cut the included fit coupon from the same sheet first"
            if coupon
            else "This design has no fit coupon; set includeFitCoupon=true and cut one from the same sheet first"
        )
        out.append(
            check(
                "fit.dogbone-tab-slot-clearance",
                "fit",
                "review_required",
                "warning",
                "joint",
                f"Slots are {min_clear:g} mm per side ({2 * min_clear:g} mm in total) wider than the stock. {FIT_NOTES[fit_class(min_clear)]} This is a starting point, not a tested fit. {advice}.",
                affected=[j.joint_id for j in tab_joints],
                observed=round(min_clear, 3),
                expected="a fit confirmed on a physical coupon",
                gates=["manufacturing"],
            )
        )
        out.append(_tenon_grain_check(comp.parts))
    return out


def support_checks(spec: dict[str, Any], comp: Composition) -> list[dict[str, Any]]:
    if comp.support_mode == "self-supporting":
        height = comp.resolution.parameters.get("workSurfaceHeight", {}).get("value")
        return [
            check(
                "support.self-supporting",
                "assembly",
                "pass",
                "info",
                "configuration",
                "Design includes its own CNC-machined legs/supports and stands without an external frame. Physical load and racking resistance still require structural review.",
                expected="complete self-supporting geometry",
            ),
            check(
                "support.work-surface-height",
                "parametric",
                "pass" if height is not None else "unknown",
                "info",
                "configuration",
                f"Resolved top surface height is {height:g} mm from base to top face."
                if height is not None
                else "Top surface height is unresolved.",
                observed=height,
                expected="explicit resolved surface height in mm",
            ),
        ]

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


def assembly_checks(
    comp: Composition,
    derived_joints: Sequence[Derived],
    operations: list[dict[str, Any]],
    plan_issues: list[str],
    reconcile_issues: list[str],
) -> list[dict[str, Any]]:
    needs_drilling = requires_customer_drilling(comp.joints)
    part_ids = {p.part_id for p in comp.parts}
    op_ids = {op["operationId"] for op in operations}
    unmachined_joints: list[str] = []
    machined_joint_op_count = 0

    for d in derived_joints:
        jid = d.record["jointId"]
        if not d.operations:
            unmachined_joints.append(jid)
            continue
        for op in d.operations:
            if op["partId"] not in part_ids or op["operationId"] not in op_ids:
                unmachined_joints.append(jid)
                break
        machined_joint_op_count += len(d.operations)

    # Single-part templates with no inter-part joints must still carry CNC mounting bores
    standalone_drills = sum(1 for op in operations if op["type"] == "drill")
    all_factory_machined = (
        not needs_drilling
        and not unmachined_joints
        and (machined_joint_op_count > 0 if derived_joints else standalone_drills > 0)
    )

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
            "pass" if all_factory_machined else "fail",
            "info" if all_factory_machined else "blocker",
            "joint",
            (
                f"All joinery slots, dogbone reliefs, and mounting bores ({machined_joint_op_count} joint ops, {standalone_drills} CNC bores) are explicitly derived and CNC-machined; no customer drilling is required at assembly (SPEC §13.3)."
                if all_factory_machined
                else "The ported joint marks and drills brace holes at assembly. SPEC §13.3 forbids a paid kit customer from drilling; a kit needs factory-installed fittings, which is a design change to the joint module."
                if needs_drilling
                else f"Joints without derived CNC machining operations: {', '.join(unmachined_joints) or 'none'}."
            ),
            affected=[] if all_factory_machined else unmachined_joints,
            observed=machined_joint_op_count if derived_joints else standalone_drills,
            expected="every joint derives explicit CNC-machined operations with no customer drilling",
            gates=[] if all_factory_machined else ["order"],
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
            "No structural review, load test, stability check, or racking assessment exists. Software checks are geometry only and are explicitly not structural certification.",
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
