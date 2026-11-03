"""desk.plywood.fixed.v1: the static carcass of the founder's transformer desk.

Every dimension below is ported from docs/reference/transformer-desk/build.py (the box() calls
for Back, SideL/SideR, Floor, RearLedge, and LedgeCleat) and BUILD.md steps 3-5 and 11. The
source frame is x along the width, y forward from the back's outer face, and z down from the
top of the back; here z runs up from the underside of the floor, so z_here = z_source + Slab.

Excluded with the mechanism (SPEC §4.5): lid top, apron, hinge, gas springs, strut studs,
lock-open supports, and with them the load-spreading rails and stud doublers, which mount on
the lid or reinforce gas-spring zones (ADR-019). `depth` is the overall footprint of the fixed
carcass; the source's Depth also spanned the lid's running gap and apron.
"""

from typing import Any, Literal

from fabrication.composition import (
    AuthoredStep,
    Composition,
    Hole,
    Instance,
    PartDefinition,
    Resolution,
)
from fabrication.joints.butt_corner_brace import BraceJoint, Contribution
from fabrication.protocol.request import Catalog, Diagnostic

TEMPLATE_ID = "desk.plywood.fixed.v1"
VERSION = "0.1.0"

CLEAT_MATERIAL = ("solid-wood.reference.cleat-25", "0.1.0")
GROMMET = "grommet.cable.60mm"
FRAME_FASTENER = "fastener.frame-attachment"

# BUILD.md step 5: "grommet centres nominally at x=412.5 and 1237.5, y=90 mm", "60 mm hole saw".
GROMMET_Y_FROM_BACK = 90.0
GROMMET_DIAMETER = 60.0
# BUILD.md step 4: "Keep side/floor brackets near y=70 and y=590"; the fixed parts end at y=629
# (BUILD.md step 3), so the front brace sits 39 mm behind the carcass front.
SIDE_FLOOR_BRACE_FROM_BACK = 70.0
SIDE_FLOOR_BRACE_FROM_FRONT = 39.0


def _unsupported(message: str, field: str) -> Diagnostic:
    return Diagnostic("UNSUPPORTED_CONFIGURATION", message, field)


def _fits(length: float, width: float, stock: dict[str, Any]) -> bool | None:
    sl, sw = stock["length"], stock["width"]
    if sl is None or sw is None:
        return None
    return (length <= sl and width <= sw) or (length <= sw and width <= sl)


def resolve(spec: dict[str, Any], catalog: Catalog) -> Resolution:
    """Parameter resolution and relationship rules (SPEC §11.1 step 3). No geometry kernel."""
    p = spec["parameters"]
    selection = spec["materialSelection"]
    sheet = catalog.material(selection["profileId"], selection["profileVersion"])
    cleat = catalog.material(*CLEAT_MATERIAL)

    measured = selection["stockThicknessMeasuredMm"]
    ply = float(measured if measured is not None else sheet["nominalThicknessMm"])
    width, depth = float(p["width"]), float(p["depth"])
    well, gap, ledge_front = (
        float(p["wellHeight"]),
        float(p["runningGap"]),
        float(p["ledgeFrontFromBack"]),
    )
    cleat_section = float(cleat["nominalThicknessMm"])

    slab = well + 2 * ply
    inner_width = width - 2 * ply
    carcass_depth = depth - ply  # depth is the overall footprint: back plus floor (ADR-019)
    side_height = well + ply - gap
    ledge_depth = ledge_front - ply
    frame_top = p["frame"]["topHeightMm"]

    out: dict[str, dict[str, Any]] = {}

    def put(name: str, value: Any, unit: str | None, basis: str, note: str) -> None:
        out[name] = {"value": value, "unit": unit, "basis": basis, "note": note}

    for name in ("width", "depth", "wellHeight", "runningGap", "ledgeFrontFromBack"):
        put(name, p[name], "mm", "specified", "From the design spec.")
    put("cableOpenings", p["cableOpenings"], None, "specified", "From the design spec.")
    put("supportVariant", p["supportVariant"], None, "specified", "From the design spec.")
    put(
        "sheetThickness",
        ply,
        "mm",
        "measured" if measured is not None else "nominal",
        "Measured stock thickness from the design spec."
        if measured is not None
        else "Nominal, not measured. Thickness-sensitive geometry regenerates when a measurement is recorded.",
    )
    put("backHeight", slab, "mm", "derived", "Source Slab = Well + 2*Ply.")
    put(
        "innerWidth",
        inner_width,
        "mm",
        "derived",
        "Source InnerW = Width - 2*Ply; floor, ledge, and cleat length.",
    )
    put(
        "carcassDepth",
        carcass_depth,
        "mm",
        "derived",
        "Overall depth less the back. The source's Depth (650) also spanned the 3 mm running gap and the 18 mm apron of the excluded lid; its fixed parts end at 629 (ADR-019).",
    )
    put("sideHeight", side_height, "mm", "derived", "Source Well + Ply - Gap.")
    put(
        "ledgeDepth",
        ledge_depth,
        "mm",
        "derived",
        "Source HingeY - Ply, with HingeY carried as ledgeFrontFromBack.",
    )
    put("cleatSection", cleat_section, "mm", "nominal", "Source 25 x 25 mm supplier-cut cleat.")
    put(
        "workSurfaceHeight",
        frame_top + ply if frame_top is not None else None,
        "mm",
        "derived" if frame_top is not None else "unknown",
        "Source: work surface = frame height + one sheet thickness."
        if frame_top is not None
        else "Unknown until a specific frame's top height is measured (SPEC §4.6).",
    )
    if p["cableOpenings"] == "pair-60":
        put(
            "grommetCentresX",
            f"{width / 4:g}, {3 * width / 4:g}",
            "mm",
            "derived",
            "width/4 and 3*width/4 (ADR-018).",
        )

    diagnostics: list[Diagnostic] = []
    if p["supportVariant"] == "self-supporting":
        diagnostics.append(
            _unsupported(
                "The self-supporting variant is not designed yet; the source has no legs. Use 'frame-mounted' (SPEC §4.6, P0-02).",
                "parameters.supportVariant",
            )
        )
    if spec["accessories"]:
        diagnostics.append(
            _unsupported("This template has no accessory interface yet (SPEC §4.7).", "accessories")
        )
    if inner_width <= 0:
        diagnostics.append(
            _unsupported(
                f"Width {width:g} mm leaves no room between two {ply:g} mm sides.",
                "parameters.width",
            )
        )
    if side_height <= 0:
        diagnostics.append(
            _unsupported(
                "The well height leaves the sides with no height after the running gap.",
                "parameters.wellHeight",
            )
        )
    if well < cleat_section:
        diagnostics.append(
            _unsupported(
                f"The well height ({well:g} mm) must be at least the {cleat_section:g} mm cleat, which hangs below the ledge inside the well.",
                "parameters.wellHeight",
            )
        )
    if ledge_depth <= cleat_section:
        diagnostics.append(
            _unsupported(
                f"The rear ledge would be {ledge_depth:g} mm deep (ledgeFrontFromBack - sheet thickness); it must be deeper than the {cleat_section:g} mm cleat that carries it.",
                "parameters.ledgeFrontFromBack",
            )
        )
    if carcass_depth > 0 and ledge_front >= depth:
        diagnostics.append(
            _unsupported(
                f"The ledge front ({ledge_front:g} mm) must stay behind the floor's front edge ({depth:g} mm).",
                "parameters.ledgeFrontFromBack",
            )
        )
    brace_front = depth - SIDE_FLOOR_BRACE_FROM_FRONT
    if brace_front - SIDE_FLOOR_BRACE_FROM_BACK < 38.1 or brace_front + 19.05 > depth:
        diagnostics.append(
            _unsupported(
                f"Depth {depth:g} mm leaves no room for the source's two side-to-floor braces at {SIDE_FLOOR_BRACE_FROM_BACK:g} mm from the back and {SIDE_FLOOR_BRACE_FROM_FRONT:g} mm from the front.",
                "parameters.depth",
            )
        )

    stock = sheet["stockSizeMm"]
    sheet_parts = [
        ("back", width, slab, "parameters.width", "parameters.wellHeight"),
        ("side", carcass_depth, side_height, "parameters.depth", "parameters.wellHeight"),
        ("floor", inner_width, carcass_depth, "parameters.width", "parameters.depth"),
        (
            "rear-ledge",
            inner_width,
            ledge_depth,
            "parameters.width",
            "parameters.ledgeFrontFromBack",
        ),
    ]
    for part_id, length, part_width, length_field, width_field in sheet_parts:
        if length <= 0 or part_width <= 0:
            continue
        if _fits(length, part_width, stock) is False:
            longer, shorter = sorted(
                ((length, length_field), (part_width, width_field)), reverse=True
            )
            field = longer[1] if longer[0] > max(stock["length"], stock["width"]) else shorter[1]
            diagnostics.append(
                _unsupported(
                    f"The {part_id} ({length:g} x {part_width:g} mm) does not fit the {stock['length']:g} x {stock['width']:g} mm sheet.",
                    field,
                )
            )

    if p["cableOpenings"] == "pair-60":
        r = GROMMET_DIAMETER / 2
        clear_x = width / 4 - r >= ply
        clear_y = (
            GROMMET_Y_FROM_BACK - r >= ply + cleat_section
            and GROMMET_Y_FROM_BACK + r <= ledge_front
        )
        if not (clear_x and clear_y):
            diagnostics.append(
                _unsupported(
                    f"The two {GROMMET_DIAMETER:g} mm cable openings at y = {GROMMET_Y_FROM_BACK:g} mm do not fit inside the rear ledge clear of the cleat and sides. Choose 'none', or move the ledge front to at least {GROMMET_Y_FROM_BACK + r:g} mm.",
                    "parameters.cableOpenings",
                )
            )

    return Resolution(parameters=out, diagnostics=diagnostics)


def compose(spec: dict[str, Any], catalog: Catalog, resolution: Resolution) -> Composition:
    """The part and joint graph (SPEC §11.1 step 4). Call only when resolution has no diagnostics."""
    v = {k: e["value"] for k, e in resolution.parameters.items()}
    ply, width, depth = v["sheetThickness"], float(v["width"]), float(v["depth"])
    slab, inner, carcass_depth = v["backHeight"], v["innerWidth"], v["carcassDepth"]
    cleat = v["cleatSection"]
    gap = float(v["runningGap"])
    selection = spec["materialSelection"]
    sheet_ref = {"id": selection["profileId"], "version": selection["profileVersion"]}
    basis: Literal["nominal", "measured"] = (
        "measured" if selection["stockThicknessMeasuredMm"] is not None else "nominal"
    )

    holes: tuple[Hole, ...] = ()
    if v["cableOpenings"] == "pair-60":
        holes = tuple(
            Hole(f"cable-opening-{side}", GROMMET_DIAMETER, (x - ply, GROMMET_Y_FROM_BACK - ply))
            for side, x in (("left", width / 4), ("right", 3 * width / 4))
        )

    parts = [
        PartDefinition(
            "back",
            "Fixed back",
            "Rear closure and stiffener",
            "sheet-cnc",
            sheet_ref,
            width,
            slab,
            ply,
            basis,
            None,
            (Instance("back", "x", "y", (0, 0, 0)),),
        ),
        PartDefinition(
            "side",
            "Fixed side",
            "End closure and load path",
            "sheet-cnc",
            sheet_ref,
            carcass_depth,
            v["sideHeight"],
            ply,
            basis,
            None,
            (
                Instance("side-left", "y", "x", (0, ply, 0)),
                Instance("side-right", "y", "x", (width - ply, ply, 0)),
            ),
        ),
        PartDefinition(
            "floor",
            "Working floor",
            "Main horizontal surface",
            "sheet-cnc",
            sheet_ref,
            inner,
            carcass_depth,
            ply,
            basis,
            "length",
            (Instance("floor", "x", "z", (ply, ply, 0)),),
        ),
        PartDefinition(
            "rear-ledge",
            "Fixed rear ledge",
            "Rear support, cleat-backed",
            "sheet-cnc",
            sheet_ref,
            inner,
            v["ledgeDepth"],
            ply,
            basis,
            None,
            (Instance("rear-ledge", "x", "z", (ply, ply, slab - ply)),),
            holes,
        ),
        PartDefinition(
            "ledge-cleat",
            "Ledge cleat",
            "Carries the rear ledge",
            "supplier-cut-stock",
            {"id": CLEAT_MATERIAL[0], "version": CLEAT_MATERIAL[1]},
            inner,
            cleat,
            cleat,
            "stock-section",
            "length",
            (Instance("ledge-cleat", "x", "z", (ply, ply, slab - ply - cleat)),),
        ),
    ]

    def side_floor(side: str, x: float) -> BraceJoint:
        return BraceJoint(
            f"joint.{side}-floor",
            (side, "floor"),
            mating="The side's inner face butts the floor's end edge; their lower edges align with the floor bottom.",
            action="Clamp square, mark the brace holes, drill shallow pilots, glue, and screw the braces to both faces.",
            braces=2,
            brace_positions_mm=(
                (x, SIDE_FLOOR_BRACE_FROM_BACK, ply),
                (x, depth - SIDE_FLOOR_BRACE_FROM_FRONT, ply),
            ),
            glue=True,
            note="Source: 'Keep side/floor brackets near y=70 and y=590', with the carcass front at 629; carried as 70 mm from the back and 39 mm from the front.",
        )

    def side_back(side: str) -> BraceJoint:
        return BraceJoint(
            f"joint.{side}-back",
            (side, "back"),
            mating="The side butts the back's inner face.",
            action="Clamp square, mark the brace holes, drill shallow pilots, glue, and screw the braces to both faces.",
            braces=2,
            glue=True,
            note="Source: '4 to side/back', carried as two per side. Positions are not given.",
        )

    def ledge_side(side: str) -> BraceJoint:
        return BraceJoint(
            f"joint.ledge-{side}",
            ("rear-ledge", side),
            mating="The ledge end sits one running gap above the side's top edge.",
            action="Fit one brace between the ledge underside and the side's inner face.",
            braces=1,
            fit_kind="running-gap",
            clearance_mm=gap,
            note="Source: 'add 2 side braces', read as one brace per side joining the ledge to the side (ADR-018).",
        )

    joints = [
        BraceJoint(
            "joint.back-floor",
            ("back", "floor"),
            mating="The floor's back edge butts the back's inner face.",
            action="Clamp square, mark the brace holes, drill shallow pilots, glue, and screw the braces to both faces.",
            braces=4,
            glue=True,
            note="Source: 'Allocate 4 braces to back/floor'. Positions are not given.",
        ),
        side_floor("side-left", ply),
        side_floor("side-right", width - ply),
        side_back("side-left"),
        side_back("side-right"),
        BraceJoint(
            "joint.cleat-back",
            ("ledge-cleat", "back"),
            mating="The cleat is glued and screwed to the back's inner face, its top at the ledge underside.",
            action="Clamp, drill pilots, then glue and screw the cleat to the back.",
            direct_screws=True,
            glue=True,
            note="Source BUILD.md step 5.",
        ),
        BraceJoint(
            "joint.ledge-cleat",
            ("rear-ledge", "ledge-cleat"),
            mating="The ledge rests on the cleat, its top flush with the back's top edge.",
            action="Rest the ledge on the cleat, drill pilots, and fasten down into the cleat.",
            direct_screws=True,
            note="Source BUILD.md step 5.",
        ),
        ledge_side("side-left"),
        ledge_side("side-right"),
    ]

    extra = [Contribution(FRAME_FASTENER, None, "support.frame-mounted")]
    if holes:
        extra.insert(0, Contribution(GROMMET, len(holes), "feature.cable-openings"))

    box = ("back", "floor", "side-left", "side-right")
    steps = [
        AuthoredStep(
            "step.dry-fit-box",
            "Dry-fit the back, floor, and both sides on a flat protected surface. Clamp with scrap pads.",
            box,
            (),
            ("2 clamps", "tape measure", "square"),
            "Floor down, back edge against the back panel",
            (),
            "Both diagonals measure equal.",
            notes=(
                "Sides butt against the back; their lower edges align with the floor bottom (BUILD.md step 3).",
            ),
        ),
        AuthoredStep(
            "step.fasten-box",
            "Fasten the box with face-mounted corner braces and glue.",
            box,
            (
                "joint.back-floor",
                "joint.side-left-floor",
                "joint.side-right-floor",
                "joint.side-left-back",
                "joint.side-right-back",
            ),
            ("drill", "2-3 mm pilot bit", "screwdriver bit", "2 clamps", "tape depth mark"),
            "Floor down",
            ("step.dry-fit-box",),
            "Diagonals still equal; no screw point breaks through a face.",
            notes=(
                "Brackets attach to panel faces, not plywood edges.",
                "Needs a helper while the first brackets go in.",
                "Drilling at assembly conflicts with SPEC §13.3 for a paid kit; see check assembly.no-customer-drilling.",
            ),
        ),
        AuthoredStep(
            "step.install-cleat",
            "Glue and screw the cleat to the back's inner face with its top at the ledge underside.",
            ("ledge-cleat", "back"),
            ("joint.cleat-back",),
            ("drill", "pilot bit", "screwdriver bit", "2 clamps"),
            "Floor down",
            ("step.fasten-box",),
            "Cleat ends stay inside the sides; its top sits one sheet thickness below the back's top edge.",
        ),
        AuthoredStep(
            "step.install-ledge",
            "Rest the rear ledge on the cleat, brace it at each side, and fasten down into the cleat.",
            ("rear-ledge", "ledge-cleat", "side-left", "side-right"),
            ("joint.ledge-cleat", "joint.ledge-side-left", "joint.ledge-side-right"),
            ("drill", "pilot bit", "screwdriver bit"),
            "Floor down",
            ("step.install-cleat",),
            "Ledge top is flush with the back's top edge.",
        ),
    ]
    last = "step.install-ledge"
    if holes:
        steps.append(
            AuthoredStep(
                "step.fit-grommets",
                "Press a cable grommet into each opening in the rear ledge.",
                ("rear-ledge",),
                (),
                (),
                "Floor down",
                ("step.install-ledge",),
                "Both grommets are seated flush.",
                extra_hardware=(GROMMET,),
                notes=(
                    "The openings are machined with the ledge; the source drilled them with a 60 mm hole saw at assembly.",
                ),
            )
        )
        last = "step.fit-grommets"
    steps.append(
        AuthoredStep(
            "step.attach-frame",
            "Centre the frame beneath the floor and fasten it with the frame manufacturer's specified fasteners.",
            ("floor",),
            (),
            (),
            "Floor down on the frame arms",
            (last,),
            "The floor is supported by both frame arms.",
            extra_hardware=(FRAME_FASTENER,),
            notes=(
                "Blocked: the frame's attachment pattern, height range, and permitted desktop mass are unknown until a specific frame is measured.",
                "Do not drill into an electric column or mechanism (BUILD.md step 11).",
            ),
        )
    )

    return Composition(
        resolution=resolution,
        parts=parts,
        joints=joints,
        extra_hardware=extra,
        steps=steps,
        people_required=2,
    )
