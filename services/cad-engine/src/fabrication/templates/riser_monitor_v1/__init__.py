"""riser.monitor.v1: slotted CNC plywood monitor riser / desk shelf with dogbone tab-and-slot
joinery, optional center divider, optional rear cable notch, and an optional fit coupon that tries
several clearances on the real stock (ADR-021, ADR-022).
"""

from typing import Any, Literal

from fabrication.composition import (
    AuthoredStep,
    Composition,
    Instance,
    Notch,
    PartDefinition,
    Resolution,
    Slot,
    Tab,
)
from fabrication.joints import JointSpec, MachinedSlotSpec, TabAndSlotJoint
from fabrication.joints.fit import (
    coupon_clearances,
    largest_cutter,
    min_inside_radius,
    relief_diameter,
    slot_width,
)
from fabrication.protocol.request import Catalog, Diagnostic

TEMPLATE_ID = "riser.monitor.v1"
VERSION = "0.2.0"

BACK_RAIL_Y = 32.0
NOTCH_DEPTH = 24.0
COUPON_GAP_X = 60.0
MIN_DIVIDER_SPAN = 340.0
MIN_LEG_INSET = 45.0
CABLE_NOTCH_RADIUS = 10.0
FOOT_RELIEF_RADIUS = 5.0
# The coupon's wide end marks its tightest slot, so the pieces need no engraving to read.
COUPON_TIGHT_END = 34.0
COUPON_WEB = 16.0
COUPON_WIDTH = 64.0
COUPON_TAB_BODY_HEIGHT = 42.0


def _unsupported(message: str, field: str) -> Diagnostic:
    return Diagnostic("UNSUPPORTED_CONFIGURATION", message, field)


def resolve(spec: dict[str, Any], catalog: Catalog) -> Resolution:
    p = spec["parameters"]
    selection = spec["materialSelection"]
    sheet = catalog.material(selection["profileId"], selection["profileVersion"])

    measured = selection["stockThicknessMeasuredMm"]
    ply = float(measured if measured is not None else sheet["nominalThicknessMm"])
    width = float(p["width"])
    depth = float(p["depth"])
    height = float(p["height"])
    corner_radius = float(p["cornerRadius"])
    center_divider = bool(p["centerDivider"])
    rear_notch = bool(p["rearCableNotch"])
    include_coupon = bool(p["includeFitCoupon"])
    cutter = float(p["cutterDiameterMm"])
    slot = slot_width(ply, float(p["jointClearance"]))

    leg_inset_x = max(MIN_LEG_INSET, round(width * 0.08, 1))
    x_leg_left = leg_inset_x
    x_leg_right = width - leg_inset_x - ply
    span = x_leg_right - (x_leg_left + ply)
    clear_under = height - ply
    rail_z0 = round(min(18.0, clear_under * 0.2), 1)
    rail_h = clear_under - rail_z0
    leg_tab_w = round(min(44.0, max(24.0, (depth - 90.0) * 0.35)), 1)
    rail_tab_w = round(min(42.0, max(20.0, rail_h - 18.0)), 1)

    out: dict[str, dict[str, Any]] = {}

    def put(name: str, value: Any, unit: str | None, basis: str, note: str) -> None:
        out[name] = {"value": value, "unit": unit, "basis": basis, "note": note}

    for name in ("width", "depth", "height", "cornerRadius", "cutterDiameterMm", "jointClearance"):
        put(name, p[name], "mm", "specified", "From the design spec.")
    put("centerDivider", center_divider, None, "specified", "From the design spec.")
    put("rearCableNotch", rear_notch, None, "specified", "From the design spec.")
    put("includeFitCoupon", include_coupon, None, "specified", "From the design spec.")
    put(
        "sheetThickness",
        ply,
        "mm",
        "measured" if measured is not None else "nominal",
        "Measured stock thickness from the design spec."
        if measured is not None
        else "Nominal thickness; measure stock with calipers and rebuild with --measured-thickness-mm.",
    )
    put("workSurfaceHeight", height, "mm", "derived", "Desk surface to top face of monitor deck.")
    put("clearUnderHeight", clear_under, "mm", "derived", "Clear storage height beneath the deck.")
    put("legInsetX", leg_inset_x, "mm", "derived", "Cantilevered deck overhang outside each leg.")
    put("innerSpan", span, "mm", "derived", "Clear width between inner leg faces.")
    put("backRailZ0", rail_z0, "mm", "derived", "Cable gap beneath the rear stabilizer rail.")
    put("backRailHeight", rail_h, "mm", "derived", "Height of the rear stabilizer rail.")
    put("legTabWidth", leg_tab_w, "mm", "derived", "Width of each leg top tenon.")
    put("slotWidth", slot, "mm", "derived", "Stock thickness plus clearance on both sides.")
    put(
        "cornerReliefDiameter",
        relief_diameter(cutter),
        "mm",
        "derived",
        "Slightly larger than the bit, so CAM gets an arc it can follow.",
    )
    put("railTabWidth", rail_tab_w, "mm", "derived", "Height of back-rail end tenons.")

    diagnostics: list[Diagnostic] = []
    if spec["accessories"]:
        diagnostics.append(
            _unsupported("This template has no accessory interface yet.", "accessories")
        )
    if clear_under < 48.0:
        diagnostics.append(
            _unsupported(
                f"Height {height:g} mm with {ply:g} mm stock leaves only {clear_under:g} mm under the deck (minimum 48 mm).",
                "parameters.height",
            )
        )
    if span < 260.0:
        diagnostics.append(
            _unsupported(
                f"Width {width:g} mm leaves only {span:g} mm clear span between legs (minimum 260 mm).",
                "parameters.width",
            )
        )
    if center_divider and span < MIN_DIVIDER_SPAN:
        needed = MIN_DIVIDER_SPAN + 2.0 * MIN_LEG_INSET + 2.0 * ply
        diagnostics.append(
            _unsupported(
                f"Width {width:g} mm is too narrow for a center divider. Set centerDivider=false, or make the riser at least {needed:g} mm wide.",
                "parameters.centerDivider",
            )
        )
    if corner_radius > min(width, depth) / 4.0:
        diagnostics.append(
            _unsupported(
                f"Corner radius {corner_radius:g} mm is too large for deck {width:g} x {depth:g} mm.",
                "parameters.cornerRadius",
            )
        )
    largest = largest_cutter(slot)
    if cutter > largest:
        diagnostics.append(
            _unsupported(
                f"A {cutter:g} mm bit is too big for the {slot:g} mm slots: the corner reliefs would leave no flat edge to locate the tenons. "
                f"Use {largest:g} mm or smaller; 6.35 mm (1/4 in) is the usual choice.",
                "parameters.cutterDiameterMm",
            )
        )

    return Resolution(parameters=out, diagnostics=diagnostics)


def compose(spec: dict[str, Any], _catalog: Catalog, resolution: Resolution) -> Composition:
    v = {k: e["value"] for k, e in resolution.parameters.items()}
    ply = float(v["sheetThickness"])
    width = float(v["width"])
    depth = float(v["depth"])
    height = float(v["height"])
    corner_radius = float(v["cornerRadius"])
    center_divider = bool(v["centerDivider"])
    rear_notch = bool(v["rearCableNotch"])
    include_coupon = bool(v["includeFitCoupon"])
    cutter = float(v["cutterDiameterMm"])
    clearance = float(v["jointClearance"])

    leg_inset_x = float(v["legInsetX"])
    x_leg_left = leg_inset_x
    x_leg_right = width - leg_inset_x - ply
    span = float(v["innerSpan"])
    rail_z0 = float(v["backRailZ0"])
    rail_h = float(v["backRailHeight"])
    rail_mid_z = rail_z0 + rail_h / 2.0
    leg_tab_w = float(v["legTabWidth"])
    rail_tab_w = float(v["railTabWidth"])

    selection = spec["materialSelection"]
    sheet_ref = {"id": selection["profileId"], "version": selection["profileVersion"]}
    basis: Literal["nominal", "measured"] = (
        "measured" if selection["stockThicknessMeasuredMm"] is not None else "nominal"
    )

    slot_thick = float(v["slotWidth"])
    relief = float(v["cornerReliefDiameter"])
    inside_radius = min_inside_radius(cutter)
    foot_radius = max(FOOT_RELIEF_RADIUS, inside_radius)
    cy1 = BACK_RAIL_Y + ply + 14.0 + leg_tab_w / 2.0
    cy2 = depth - 24.0 - leg_tab_w / 2.0

    # Top deck
    deck_slots: list[Slot] = [
        Slot(
            "slot-leg-left-rear",
            (x_leg_left + ply / 2.0, cy1),
            slot_thick,
            leg_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=relief,
            source_id="joint.leg-left-deck",
        ),
        Slot(
            "slot-leg-left-front",
            (x_leg_left + ply / 2.0, cy2),
            slot_thick,
            leg_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=relief,
            source_id="joint.leg-left-deck",
        ),
        Slot(
            "slot-leg-right-rear",
            (x_leg_right + ply / 2.0, cy1),
            slot_thick,
            leg_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=relief,
            source_id="joint.leg-right-deck",
        ),
        Slot(
            "slot-leg-right-front",
            (x_leg_right + ply / 2.0, cy2),
            slot_thick,
            leg_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=relief,
            source_id="joint.leg-right-deck",
        ),
    ]
    if center_divider:
        deck_slots.extend(
            [
                Slot(
                    "slot-divider-rear",
                    (width / 2.0, cy1),
                    slot_thick,
                    leg_tab_w + 2.0 * clearance,
                    dogbone_diameter_mm=relief,
                    source_id="joint.divider-deck",
                ),
                Slot(
                    "slot-divider-front",
                    (width / 2.0, cy2),
                    slot_thick,
                    leg_tab_w + 2.0 * clearance,
                    dogbone_diameter_mm=relief,
                    source_id="joint.divider-deck",
                ),
            ]
        )

    deck_notches: tuple[Notch, ...] = ()
    if rear_notch:
        notch_w = round(min(140.0, span * 0.35), 1)
        deck_notches = (
            Notch(
                "rear-cable-notch",
                "bottom",
                width / 2.0,
                notch_w,
                NOTCH_DEPTH,
                corner_radius_mm=max(CABLE_NOTCH_RADIUS, inside_radius),
            ),
        )

    # Side legs (qty 2)
    leg_tabs = (
        Tab("tab-top-rear", "top", cy1, leg_tab_w, ply, dogbone_diameter_mm=relief),
        Tab("tab-top-front", "top", cy2, leg_tab_w, ply, dogbone_diameter_mm=relief),
    )
    leg_slots = (
        Slot(
            "slot-back-rail",
            (BACK_RAIL_Y + ply / 2.0, rail_mid_z),
            slot_thick,
            rail_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=relief,
            source_id="joint.back-rail-legs",
        ),
    )
    leg_notches = (
        Notch(
            "foot-relief",
            "bottom",
            depth / 2.0,
            depth - 90.0,
            max(foot_radius, min(10.0, round((height - ply) * 0.12, 1))),
            corner_radius_mm=foot_radius,
        ),
    )

    # Back rail
    rail_len = span + 2.0 * ply
    rail_tabs = (
        Tab("tab-left", "left", rail_h / 2.0, rail_tab_w, ply, dogbone_diameter_mm=relief),
        Tab("tab-right", "right", rail_h / 2.0, rail_tab_w, ply, dogbone_diameter_mm=relief),
    )
    rail_slots: tuple[Slot, ...] = ()
    if center_divider:
        rail_slots = (
            Slot(
                "slot-divider-rear",
                (rail_len / 2.0, rail_h / 2.0),
                slot_thick,
                rail_tab_w + 2.0 * clearance,
                dogbone_diameter_mm=relief,
                source_id="joint.divider-rail",
            ),
        )

    parts = [
        PartDefinition(
            "top-deck",
            "Monitor riser top deck",
            "Elevated monitor shelf with dogbone mortises",
            "sheet-cnc",
            sheet_ref,
            width,
            depth,
            ply,
            basis,
            "length",
            (Instance("top-deck", "x", "z", (0.0, 0.0, height - ply)),),
            slots=tuple(deck_slots),
            notches=deck_notches,
            corner_radius_mm=corner_radius,
        ),
        PartDefinition(
            "side-leg",
            "Slotted side leg",
            "Vertical support leg with top tenons and rear rail mortise",
            "sheet-cnc",
            sheet_ref,
            depth,
            height,
            ply,
            basis,
            "width",  # vertical once assembled, along the tenons and the load
            (
                Instance("leg-left", "y", "x", (x_leg_left, 0.0, 0.0)),
                Instance("leg-right", "y", "x", (x_leg_right, 0.0, 0.0)),
            ),
            slots=leg_slots,
            tabs=leg_tabs,
            notches=leg_notches,
        ),
        PartDefinition(
            "back-rail",
            "Rear stabilizer rail",
            "Anti-racking back tie bar interlocking legs and divider",
            "sheet-cnc",
            sheet_ref,
            rail_len,
            rail_h,
            ply,
            basis,
            "length",
            (Instance("back-rail", "x", "y", (x_leg_left, BACK_RAIL_Y, rail_z0)),),
            slots=rail_slots,
            tabs=rail_tabs,
        ),
    ]

    def _slot_specs(
        part_id: str, slots: list[Slot] | tuple[Slot, ...], joint_id: str
    ) -> tuple[MachinedSlotSpec, ...]:
        return tuple(
            MachinedSlotSpec(
                part_id=part_id,
                feature_id=s.feature_id,
                center_mm=s.center_mm,
                length_mm=s.length_mm,
                width_mm=s.width_mm,
                dogbone_diameter_mm=s.dogbone_diameter_mm,
                through=s.through,
                depth_mm=s.depth_mm,
                face=s.face,
            )
            for s in slots
            if s.source_id == joint_id
        )

    joints: list[JointSpec] = [
        TabAndSlotJoint(
            "joint.back-rail-legs",
            ("back-rail", "leg-left", "leg-right"),
            mating="Back rail end tenons seat into the rear dogbone slots of both side legs.",
            action="Seat the back rail tenons in both side legs until flush.",
            tab_count=2,
            tab_width_mm=rail_tab_w,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
            slot_specs=_slot_specs("side-leg", leg_slots, "joint.back-rail-legs"),
            glue=True,
        ),
        TabAndSlotJoint(
            "joint.leg-left-deck",
            ("leg-left", "top-deck"),
            mating="Left side leg top tenons seat flush in the left top-deck mortises.",
            action="Lower the top deck onto the left leg tenons and seat it flush.",
            tab_count=2,
            tab_width_mm=leg_tab_w,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
            slot_specs=_slot_specs("top-deck", deck_slots, "joint.leg-left-deck"),
            glue=True,
        ),
        TabAndSlotJoint(
            "joint.leg-right-deck",
            ("leg-right", "top-deck"),
            mating="Right side leg top tenons seat flush in the right top-deck mortises.",
            action="Lower the top deck onto the right leg tenons and seat it flush.",
            tab_count=2,
            tab_width_mm=leg_tab_w,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
            slot_specs=_slot_specs("top-deck", deck_slots, "joint.leg-right-deck"),
            glue=True,
        ),
    ]

    if center_divider:
        div_len = depth - BACK_RAIL_Y
        div_tabs = (
            Tab("tab-rear-rail", "left", rail_mid_z, rail_tab_w, ply, dogbone_diameter_mm=relief),
            Tab(
                "tab-top-rear", "top", cy1 - BACK_RAIL_Y, leg_tab_w, ply, dogbone_diameter_mm=relief
            ),
            Tab(
                "tab-top-front",
                "top",
                cy2 - BACK_RAIL_Y,
                leg_tab_w,
                ply,
                dogbone_diameter_mm=relief,
            ),
        )
        parts.append(
            PartDefinition(
                "center-divider",
                "Center bay divider",
                "Mid-span support and dual-bay under-shelf divider",
                "sheet-cnc",
                sheet_ref,
                div_len,
                height,
                ply,
                basis,
                "width",  # follows the two deck tenons; the single rail tenon is cross-grain
                (
                    Instance(
                        "center-divider", "y", "x", (width / 2.0 - ply / 2.0, BACK_RAIL_Y, 0.0)
                    ),
                ),
                tabs=div_tabs,
            )
        )
        joints.extend(
            [
                TabAndSlotJoint(
                    "joint.divider-rail",
                    ("center-divider", "back-rail"),
                    mating="Center divider rear tenon locks into the central dogbone slot of the back rail.",
                    action="Insert the center divider rear tenon into the back rail before locking both legs.",
                    tab_count=1,
                    tab_width_mm=rail_tab_w,
                    tab_depth_mm=ply,
                    clearance_mm=clearance,
                    cutter_diameter_mm=cutter,
                    slot_specs=_slot_specs("back-rail", rail_slots, "joint.divider-rail"),
                    glue=True,
                ),
                TabAndSlotJoint(
                    "joint.divider-deck",
                    ("center-divider", "top-deck"),
                    mating="Center divider top tenons seat flush in the center top-deck mortises.",
                    action="Seat the top deck over the center divider tenons together with the side legs.",
                    tab_count=2,
                    tab_width_mm=leg_tab_w,
                    tab_depth_mm=ply,
                    clearance_mm=clearance,
                    cutter_diameter_mm=cutter,
                    slot_specs=_slot_specs("top-deck", deck_slots, "joint.divider-deck"),
                    glue=True,
                ),
            ]
        )

    steps: list[AuthoredStep] = []
    base_prereq: tuple[str, ...] = ()

    if include_coupon:
        coupon_x0 = width + COUPON_GAP_X
        coupon_y0 = 20.0
        coupon_slots: list[Slot] = []
        x = COUPON_TIGHT_END
        tab_x = x
        for c in coupon_clearances(clearance):
            w = slot_width(ply, c)
            if c == round(clearance, 3):
                tab_x = x + w / 2.0
            coupon_slots.append(
                Slot(
                    f"slot-clearance-{c:.3f}".replace(".", "-"),
                    (x + w / 2.0, COUPON_WIDTH / 2.0),
                    w,
                    leg_tab_w + 2.0 * c,
                    dogbone_diameter_mm=relief,
                    source_id="joint.fit-coupon-test",
                )
            )
            x += w + COUPON_WEB
        coupon_length = round(x, 1)
        ladder = ", ".join(f"{c:g}" for c in coupon_clearances(clearance))
        coupon_tab = Tab(
            "tab-coupon-test",
            "top",
            COUPON_WIDTH / 2.0,
            leg_tab_w,
            ply,
            dogbone_diameter_mm=relief,
        )
        parts.extend(
            [
                PartDefinition(
                    "fit-coupon-slot",
                    "Fit coupon, slots",
                    f"Test piece with one slot per clearance: {ladder} mm per side, tightest at the wide end",
                    "sheet-cnc",
                    sheet_ref,
                    coupon_length,
                    COUPON_WIDTH,
                    ply,
                    basis,
                    "length",  # same as the top deck
                    (
                        Instance(
                            "fit-coupon-slot",
                            "x",
                            "z",
                            (coupon_x0, coupon_y0, COUPON_TAB_BODY_HEIGHT),
                        ),
                    ),
                    slots=tuple(coupon_slots),
                    corner_radius_mm=6.0,
                    test_piece=True,
                ),
                PartDefinition(
                    "fit-coupon-tab",
                    "Fit coupon, tenon",
                    "Test piece with the same tenon as the riser legs, to try in each slot",
                    "sheet-cnc",
                    sheet_ref,
                    COUPON_WIDTH,
                    COUPON_TAB_BODY_HEIGHT + ply,
                    ply,
                    basis,
                    "width",  # same as the side legs
                    (
                        Instance(
                            "fit-coupon-tab",
                            "y",
                            "x",
                            (coupon_x0 + tab_x - ply / 2.0, coupon_y0, 0.0),
                        ),
                    ),
                    tabs=(coupon_tab,),
                    test_piece=True,
                ),
            ]
        )
        joints.append(
            TabAndSlotJoint(
                "joint.fit-coupon-test",
                ("fit-coupon-tab", "fit-coupon-slot"),
                mating="The test tenon is tried in each slot. It is shown in the slot that uses the riser's own clearance.",
                action="Try the tenon in every slot, starting at the loose end, and note the clearance that fits best.",
                tab_count=1,
                tab_width_mm=leg_tab_w,
                tab_depth_mm=ply,
                clearance_mm=clearance,
                cutter_diameter_mm=cutter,
                slot_specs=_slot_specs("fit-coupon-slot", coupon_slots, "joint.fit-coupon-test"),
                note=f"Coupon slots, from the wide end: {ladder} mm per side (ADR-022).",
            )
        )
        steps.append(
            AuthoredStep(
                "step.test-fit-coupon",
                "Cut the two fit coupon pieces first, from the same sheet, and try the tenon in every slot.",
                ("fit-coupon-tab", "fit-coupon-slot"),
                ("joint.fit-coupon-test",),
                ("calipers", "rubber mallet"),
                "Test bench",
                (),
                f"The slots are {ladder} mm per side, tightest at the wide end. Pick the tightest one the tenon enters without force. If that is not {clearance:g} mm, rebuild with --set jointClearance=<that value>.",
                notes=(
                    "Do not cut the riser until one slot fits. If none does, measure the stock and the bit again.",
                ),
            )
        )
        base_prereq = ("step.test-fit-coupon",)

    subframe_parts = (
        ("leg-left", "leg-right", "back-rail", "center-divider")
        if center_divider
        else ("leg-left", "leg-right", "back-rail")
    )
    subframe_joints = (
        ("joint.divider-rail", "joint.back-rail-legs")
        if center_divider
        else ("joint.back-rail-legs",)
    )
    deck_parts = (
        ("top-deck", "leg-left", "leg-right", "center-divider")
        if center_divider
        else ("top-deck", "leg-left", "leg-right")
    )
    deck_joints = (
        ("joint.leg-left-deck", "joint.leg-right-deck", "joint.divider-deck")
        if center_divider
        else ("joint.leg-left-deck", "joint.leg-right-deck")
    )

    steps.extend(
        [
            AuthoredStep(
                "step.assemble-base",
                "Interlock the back rail"
                + (" and center divider" if center_divider else "")
                + " between the left and right side legs.",
                subframe_parts,
                subframe_joints,
                ("rubber mallet",),
                "Legs upright on a flat desk surface",
                base_prereq,
                "All tenons sit flush with the outer leg faces and the base stands square without wobble.",
                notes=(
                    "Dry-fit everything first, then glue. No test shows these joints hold without glue.",
                ),
            ),
            AuthoredStep(
                "step.seat-top-deck",
                "Lower the top deck straight down onto all vertical tenons and seat it flush.",
                deck_parts,
                deck_joints,
                ("rubber mallet",),
                "Riser upright",
                ("step.assemble-base",),
                "Every tenon sits flush with the top deck surface and all shoulders close tightly.",
            ),
        ]
    )

    return Composition(
        resolution=resolution,
        parts=parts,
        joints=joints,
        extra_hardware=[],
        steps=steps,
        people_required=1,
        support_mode="self-supporting",
    )
