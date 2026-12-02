"""desk.plywood.flatpack.v1: self-supporting flatpack CNC plywood desk with dogbone tab-and-slot
joinery, portal trestle legs, structural modesty beam, and rear cable shelf. Zero customer drilling.
"""

from typing import Any, Literal

from fabrication.composition import (
    AuthoredStep,
    Composition,
    Cutout,
    Hole,
    Instance,
    Notch,
    PartDefinition,
    Resolution,
    Slot,
    Tab,
)
from fabrication.joints import Contribution, JointSpec, TabAndSlotJoint
from fabrication.protocol.request import Catalog, Diagnostic

TEMPLATE_ID = "desk.plywood.flatpack.v1"
VERSION = "0.1.0"

GROMMET = "grommet.cable.60mm"
GROMMET_DIAMETER = 60.0
LEG_Y_MARGIN = 45.0
LEG_TAB_WIDTH = 70.0
LEG_TAB_INSET = 75.0
MODESTY_OFFSET_FROM_LEG_BACK = 135.0
MODESTY_BODY_HEIGHT = 240.0
MODESTY_TOP_TAB_WIDTH = 90.0
MODESTY_END_TAB_WIDTH = 60.0
SHELF_OFFSET_FROM_LEG_BACK = 15.0
SHELF_DEPTH = 110.0
SHELF_TAB_WIDTH = 60.0
SHELF_DROP_BELOW_TOP = 140.0


def _unsupported(message: str, field: str) -> Diagnostic:
    return Diagnostic("UNSUPPORTED_CONFIGURATION", message, field)


def _fits(length: float, width: float, stock: dict[str, Any]) -> bool | None:
    sl, sw = stock["length"], stock["width"]
    if sl is None or sw is None:
        return None
    return (length <= sl and width <= sw) or (length <= sw and width <= sl)


def resolve(spec: dict[str, Any], catalog: Catalog) -> Resolution:
    p = spec["parameters"]
    selection = spec["materialSelection"]
    sheet = catalog.material(selection["profileId"], selection["profileVersion"])

    measured = selection["stockThicknessMeasuredMm"]
    ply = float(measured if measured is not None else sheet["nominalThicknessMm"])
    width = float(p["width"])
    depth = float(p["depth"])
    desk_height = float(p["deskHeight"])
    corner_radius = float(p["cornerRadius"])
    cutter = float(p["cutterDiameter"])
    cable_openings = str(p["cableOpenings"])

    leg_inset_x = max(80.0, round(width * 0.08, 1))
    x_leg_left = leg_inset_x
    x_leg_right = width - leg_inset_x - ply
    knee_span = x_leg_right - (x_leg_left + ply)
    leg_depth = depth - 2.0 * LEG_Y_MARGIN
    modesty_y = LEG_Y_MARGIN + MODESTY_OFFSET_FROM_LEG_BACK
    shelf_z = desk_height - ply - SHELF_DROP_BELOW_TOP

    out: dict[str, dict[str, Any]] = {}

    def put(name: str, value: Any, unit: str | None, basis: str, note: str) -> None:
        out[name] = {"value": value, "unit": unit, "basis": basis, "note": note}

    for name in (
        "width",
        "depth",
        "deskHeight",
        "cornerRadius",
        "cutterDiameter",
        "jointClearance",
    ):
        put(name, p[name], "mm", "specified", "From the design spec.")
    put("cableOpenings", cable_openings, None, "specified", "From the design spec.")
    put(
        "sheetThickness",
        ply,
        "mm",
        "measured" if measured is not None else "nominal",
        "Measured stock thickness from the design spec."
        if measured is not None
        else "Nominal thickness; rebuild with --measured-thickness-mm after measuring real sheet stock.",
    )
    put("workSurfaceHeight", desk_height, "mm", "derived", "Floor to top face of desktop.")
    put("legInsetX", leg_inset_x, "mm", "derived", "Desktop overhang past outer leg face.")
    put("kneeClearWidth", knee_span, "mm", "derived", "Clear span between inner faces of legs.")
    put("legDepth", leg_depth, "mm", "derived", "Front-to-back depth of each trestle leg frame.")
    put("modestyY", modesty_y, "mm", "derived", "Distance from rear desktop edge to modesty beam.")
    put("cableShelfZ", shelf_z, "mm", "derived", "Elevation of cable shelf underside above floor.")

    diagnostics: list[Diagnostic] = []
    if spec["accessories"]:
        diagnostics.append(
            _unsupported("This template has no accessory interface yet.", "accessories")
        )
    if knee_span < 550.0:
        diagnostics.append(
            _unsupported(
                f"Width {width:g} mm leaves only {knee_span:g} mm clear knee span between legs (minimum 550 mm).",
                "parameters.width",
            )
        )
    if leg_depth < 440.0:
        diagnostics.append(
            _unsupported(
                f"Depth {depth:g} mm gives a {leg_depth:g} mm leg frame, which is too shallow for the portal cutout and joinery.",
                "parameters.depth",
            )
        )
    if corner_radius > min(width, depth) / 4.0:
        diagnostics.append(
            _unsupported(
                f"Corner radius {corner_radius:g} mm is too large for desktop {width:g} x {depth:g} mm.",
                "parameters.cornerRadius",
            )
        )
    if cutter >= ply * 0.85:
        diagnostics.append(
            _unsupported(
                f"Cutter diameter {cutter:g} mm is too large for {ply:g} mm sheet slots.",
                "parameters.cutterDiameter",
            )
        )

    stock = sheet["stockSizeMm"]
    for part_id, length, part_width, field in (
        ("desktop", width, depth, "parameters.width"),
        ("leg-frame", leg_depth, desk_height, "parameters.deskHeight"),
        ("modesty-beam", knee_span + 2.0 * ply, MODESTY_BODY_HEIGHT + ply, "parameters.width"),
        ("cable-shelf", knee_span + 2.0 * ply, SHELF_DEPTH, "parameters.width"),
    ):
        if _fits(length, part_width, stock) is False:
            diagnostics.append(
                _unsupported(
                    f"The {part_id} ({length:g} x {part_width:g} mm) does not fit the {stock['length']:g} x {stock['width']:g} mm sheet.",
                    field,
                )
            )

    return Resolution(parameters=out, diagnostics=diagnostics)


def compose(spec: dict[str, Any], _catalog: Catalog, resolution: Resolution) -> Composition:
    v = {k: e["value"] for k, e in resolution.parameters.items()}
    ply = float(v["sheetThickness"])
    width = float(v["width"])
    depth = float(v["depth"])
    desk_height = float(v["deskHeight"])
    corner_radius = float(v["cornerRadius"])
    cutter = float(v["cutterDiameter"])
    clearance = float(v["jointClearance"])
    cable_openings = str(v["cableOpenings"])

    leg_inset_x = float(v["legInsetX"])
    x_leg_left = leg_inset_x
    x_leg_right = width - leg_inset_x - ply
    knee_span = float(v["kneeClearWidth"])
    leg_depth = float(v["legDepth"])
    modesty_y = float(v["modestyY"])
    shelf_z = float(v["cableShelfZ"])

    selection = spec["materialSelection"]
    sheet_ref = {"id": selection["profileId"], "version": selection["profileVersion"]}
    basis: Literal["nominal", "measured"] = (
        "measured" if selection["stockThicknessMeasuredMm"] is not None else "nominal"
    )

    # Desktop slots & cable holes
    leg_slot_y_rear = LEG_Y_MARGIN + LEG_TAB_INSET
    leg_slot_y_front = depth - LEG_Y_MARGIN - LEG_TAB_INSET
    modesty_tab_x1 = width / 2.0 - knee_span * 0.25
    modesty_tab_x2 = width / 2.0 + knee_span * 0.25
    slot_thick = ply + 2.0 * clearance

    desktop_slots = (
        Slot(
            "slot-leg-left-rear",
            (x_leg_left + ply / 2.0, leg_slot_y_rear),
            slot_thick,
            LEG_TAB_WIDTH + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.leg-left-desktop",
        ),
        Slot(
            "slot-leg-left-front",
            (x_leg_left + ply / 2.0, leg_slot_y_front),
            slot_thick,
            LEG_TAB_WIDTH + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.leg-left-desktop",
        ),
        Slot(
            "slot-leg-right-rear",
            (x_leg_right + ply / 2.0, leg_slot_y_rear),
            slot_thick,
            LEG_TAB_WIDTH + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.leg-right-desktop",
        ),
        Slot(
            "slot-leg-right-front",
            (x_leg_right + ply / 2.0, leg_slot_y_front),
            slot_thick,
            LEG_TAB_WIDTH + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.leg-right-desktop",
        ),
        Slot(
            "slot-modesty-left",
            (modesty_tab_x1, modesty_y + ply / 2.0),
            MODESTY_TOP_TAB_WIDTH + 2.0 * clearance,
            slot_thick,
            dogbone_diameter_mm=cutter,
            source_id="joint.modesty-desktop",
        ),
        Slot(
            "slot-modesty-right",
            (modesty_tab_x2, modesty_y + ply / 2.0),
            MODESTY_TOP_TAB_WIDTH + 2.0 * clearance,
            slot_thick,
            dogbone_diameter_mm=cutter,
            source_id="joint.modesty-desktop",
        ),
    )

    grommet_y = LEG_Y_MARGIN + SHELF_OFFSET_FROM_LEG_BACK + SHELF_DEPTH / 2.0
    desktop_holes: tuple[Hole, ...] = ()
    if cable_openings == "pair-60":
        desktop_holes = (
            Hole(
                "cable-grommet-left", GROMMET_DIAMETER, (width / 2.0 - knee_span * 0.30, grommet_y)
            ),
            Hole(
                "cable-grommet-right", GROMMET_DIAMETER, (width / 2.0 + knee_span * 0.30, grommet_y)
            ),
        )
    elif cable_openings == "center-60":
        desktop_holes = (Hole("cable-grommet-center", GROMMET_DIAMETER, (width / 2.0, grommet_y)),)

    # Portal trestle leg frame (qty 2)
    modesty_z_top_tab = desk_height - ply - 60.0
    modesty_z_bot_tab = desk_height - ply - 180.0
    cutout_y_bot = 85.0
    cutout_y_top = desk_height - ply - MODESTY_BODY_HEIGHT - 65.0
    cutout_h = cutout_y_top - cutout_y_bot
    cutout_w = leg_depth - 220.0

    leg_tabs = (
        Tab("tab-top-rear", "top", LEG_TAB_INSET, LEG_TAB_WIDTH, ply, dogbone_diameter_mm=cutter),
        Tab(
            "tab-top-front",
            "top",
            leg_depth - LEG_TAB_INSET,
            LEG_TAB_WIDTH,
            ply,
            dogbone_diameter_mm=cutter,
        ),
    )
    leg_slots = (
        Slot(
            "slot-modesty-upper",
            (MODESTY_OFFSET_FROM_LEG_BACK + ply / 2.0, modesty_z_top_tab),
            slot_thick,
            MODESTY_END_TAB_WIDTH + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.modesty-legs",
        ),
        Slot(
            "slot-modesty-lower",
            (MODESTY_OFFSET_FROM_LEG_BACK + ply / 2.0, modesty_z_bot_tab),
            slot_thick,
            MODESTY_END_TAB_WIDTH + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.modesty-legs",
        ),
        Slot(
            "slot-cable-shelf",
            (SHELF_OFFSET_FROM_LEG_BACK + SHELF_DEPTH / 2.0, shelf_z + ply / 2.0),
            SHELF_TAB_WIDTH + 2.0 * clearance,
            slot_thick,
            dogbone_diameter_mm=cutter,
            source_id="joint.cable-shelf-legs",
        ),
    )
    leg_cutouts = (
        Cutout(
            "portal-cutout",
            (leg_depth / 2.0, (cutout_y_bot + cutout_y_top) / 2.0),
            cutout_w,
            cutout_h,
            corner_radius_mm=min(35.0, cutout_w / 4.0, cutout_h / 4.0),
        ),
    )
    leg_notches = (
        Notch(
            "foot-arch",
            "bottom",
            leg_depth / 2.0,
            leg_depth - 200.0,
            30.0,
            corner_radius_mm=15.0,
        ),
    )

    # Modesty beam (vertical x-y orientation: local y=0 ("bottom") is assembly Z=desk_height)
    modesty_len = knee_span + 2.0 * ply
    modesty_h = MODESTY_BODY_HEIGHT + ply
    modesty_tabs = (
        Tab(
            "tab-top-left",
            "bottom",
            modesty_tab_x1 - x_leg_left,
            MODESTY_TOP_TAB_WIDTH,
            ply,
            dogbone_diameter_mm=cutter,
        ),
        Tab(
            "tab-top-right",
            "bottom",
            modesty_tab_x2 - x_leg_left,
            MODESTY_TOP_TAB_WIDTH,
            ply,
            dogbone_diameter_mm=cutter,
        ),
        Tab(
            "tab-left-upper",
            "left",
            ply + 60.0,
            MODESTY_END_TAB_WIDTH,
            ply,
            dogbone_diameter_mm=cutter,
        ),
        Tab(
            "tab-left-lower",
            "left",
            ply + 180.0,
            MODESTY_END_TAB_WIDTH,
            ply,
            dogbone_diameter_mm=cutter,
        ),
        Tab(
            "tab-right-upper",
            "right",
            ply + 60.0,
            MODESTY_END_TAB_WIDTH,
            ply,
            dogbone_diameter_mm=cutter,
        ),
        Tab(
            "tab-right-lower",
            "right",
            ply + 180.0,
            MODESTY_END_TAB_WIDTH,
            ply,
            dogbone_diameter_mm=cutter,
        ),
    )

    # Rear under-desk cable shelf
    shelf_tabs = (
        Tab(
            "tab-left", "left", SHELF_DEPTH / 2.0, SHELF_TAB_WIDTH, ply, dogbone_diameter_mm=cutter
        ),
        Tab(
            "tab-right",
            "right",
            SHELF_DEPTH / 2.0,
            SHELF_TAB_WIDTH,
            ply,
            dogbone_diameter_mm=cutter,
        ),
    )

    parts = [
        PartDefinition(
            "desktop",
            "Main desktop",
            "Primary work surface with dogbone mortise slots",
            "sheet-cnc",
            sheet_ref,
            width,
            depth,
            ply,
            basis,
            "length",
            (Instance("desktop", "x", "z", (0.0, 0.0, desk_height - ply)),),
            holes=desktop_holes,
            slots=desktop_slots,
            corner_radius_mm=corner_radius,
        ),
        PartDefinition(
            "leg-frame",
            "Portal trestle leg frame",
            "Self-supporting vertical leg with weight-saving cutout and top tenons",
            "sheet-cnc",
            sheet_ref,
            leg_depth,
            desk_height,
            ply,
            basis,
            "width",
            (
                Instance("leg-left", "y", "x", (x_leg_left, LEG_Y_MARGIN, 0.0)),
                Instance("leg-right", "y", "x", (x_leg_right, LEG_Y_MARGIN, 0.0)),
            ),
            slots=leg_slots,
            cutouts=leg_cutouts,
            tabs=leg_tabs,
            notches=leg_notches,
        ),
        PartDefinition(
            "modesty-beam",
            "Structural modesty stretcher",
            "Anti-racking cross-beam interlocking legs and desktop",
            "sheet-cnc",
            sheet_ref,
            modesty_len,
            modesty_h,
            ply,
            basis,
            "length",
            (
                Instance(
                    "modesty-beam",
                    "x",
                    "y",
                    (x_leg_left, modesty_y, desk_height - ply - MODESTY_BODY_HEIGHT),
                ),
            ),
            tabs=modesty_tabs,
        ),
        PartDefinition(
            "cable-shelf",
            "Under-desk cable shelf",
            "Rear power-strip and cable tray spanning between legs",
            "sheet-cnc",
            sheet_ref,
            modesty_len,
            SHELF_DEPTH,
            ply,
            basis,
            "length",
            (
                Instance(
                    "cable-shelf",
                    "x",
                    "z",
                    (x_leg_left, LEG_Y_MARGIN + SHELF_OFFSET_FROM_LEG_BACK, shelf_z),
                ),
            ),
            tabs=shelf_tabs,
        ),
    ]

    joints: list[JointSpec] = [
        TabAndSlotJoint(
            "joint.modesty-legs",
            ("modesty-beam", "leg-left", "leg-right"),
            mating="Modesty beam end tenons seat into the upper and lower rear dogbone slots of both legs.",
            action="Tap the modesty beam end tenons squarely into both trestle legs using a rubber mallet.",
            tab_count=4,
            tab_width_mm=MODESTY_END_TAB_WIDTH,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
            glue=True,
        ),
        TabAndSlotJoint(
            "joint.cable-shelf-legs",
            ("cable-shelf", "leg-left", "leg-right"),
            mating="Cable shelf end tenons engage the horizontal rear slots of both trestle legs.",
            action="Slide the cable shelf tenons into both trestle legs before seating the desktop.",
            tab_count=2,
            tab_width_mm=SHELF_TAB_WIDTH,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
        ),
        TabAndSlotJoint(
            "joint.leg-left-desktop",
            ("leg-left", "desktop"),
            mating="Left trestle leg top tenons pass flush through the left desktop dogbone mortises.",
            action="Lower the desktop onto the left leg top tenons and seat flush with a rubber mallet.",
            tab_count=2,
            tab_width_mm=LEG_TAB_WIDTH,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
            glue=True,
        ),
        TabAndSlotJoint(
            "joint.leg-right-desktop",
            ("leg-right", "desktop"),
            mating="Right trestle leg top tenons pass flush through the right desktop dogbone mortises.",
            action="Lower the desktop onto the right leg top tenons and seat flush with a rubber mallet.",
            tab_count=2,
            tab_width_mm=LEG_TAB_WIDTH,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
            glue=True,
        ),
        TabAndSlotJoint(
            "joint.modesty-desktop",
            ("modesty-beam", "desktop"),
            mating="Modesty beam top tenons seat flush into the rear desktop dogbone mortises.",
            action="Align the modesty beam top tenons with the rear desktop slots as the desktop seats down.",
            tab_count=2,
            tab_width_mm=MODESTY_TOP_TAB_WIDTH,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
            glue=True,
        ),
    ]

    extra: list[Contribution] = []
    if desktop_holes:
        extra.append(Contribution(GROMMET, len(desktop_holes), "feature.cable-openings"))

    steps = [
        AuthoredStep(
            "step.dry-fit-subframe",
            "Dry-fit the modesty beam and cable shelf between the left and right trestle legs on a flat floor.",
            ("leg-left", "leg-right", "modesty-beam", "cable-shelf"),
            ("joint.modesty-legs", "joint.cable-shelf-legs"),
            ("rubber mallet", "carpenter square"),
            "Legs upright on their feet",
            (),
            "All end tenons sit flush with the outer leg faces and both legs stand square.",
            notes=(
                "Verify slip fit before applying wood glue. Zero drilling or fasteners required.",
            ),
        ),
        AuthoredStep(
            "step.seat-desktop",
            "Lower the desktop straight down onto the leg and modesty-beam top tenons and tap flush.",
            ("desktop", "leg-left", "leg-right", "modesty-beam"),
            ("joint.leg-left-desktop", "joint.leg-right-desktop", "joint.modesty-desktop"),
            ("rubber mallet", "protective scrap pad"),
            "Desk upright",
            ("step.dry-fit-subframe",),
            "Desktop underside rests tightly on all tenon shoulders and tenon tops sit flush with the work surface.",
        ),
    ]
    if desktop_holes:
        steps.append(
            AuthoredStep(
                "step.fit-grommets",
                "Press a 60 mm cable grommet into each machined opening in the desktop.",
                ("desktop",),
                (),
                (),
                "Desk upright",
                ("step.seat-desktop",),
                "Cable grommets sit flush and align directly over the rear cable shelf.",
                extra_hardware=(GROMMET,),
            )
        )

    return Composition(
        resolution=resolution,
        parts=parts,
        joints=joints,
        extra_hardware=extra,
        steps=steps,
        people_required=2,
        support_mode="self-supporting",
    )
