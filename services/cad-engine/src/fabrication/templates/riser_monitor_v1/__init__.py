"""riser.monitor.v1: compact single-sheet slotted CNC plywood monitor riser / desk shelf with
dogbone tab-and-slot joinery, optional center divider, optional rear cable notch, and an included
2-piece CNC fit test coupon (ADR-021).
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
from fabrication.protocol.request import Catalog, Diagnostic

TEMPLATE_ID = "riser.monitor.v1"
VERSION = "0.1.0"

BACK_RAIL_Y = 32.0
NOTCH_DEPTH = 24.0
COUPON_GAP_X = 60.0
COUPON_SLOT_LENGTH = 110.0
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

    leg_inset_x = max(45.0, round(width * 0.08, 1))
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
    if center_divider and span < 340.0:
        diagnostics.append(
            _unsupported(
                f"Width {width:g} mm is too narrow for a center divider (needs at least 340 mm inner span).",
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
    if cutter >= ply * 0.85:
        diagnostics.append(
            _unsupported(
                f"Cutter diameter {cutter:g} mm is too large for {ply:g} mm sheet slots.",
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

    slot_thick = ply + 2.0 * clearance
    cy1 = BACK_RAIL_Y + ply + 14.0 + leg_tab_w / 2.0
    cy2 = depth - 24.0 - leg_tab_w / 2.0

    # Top deck
    deck_slots: list[Slot] = [
        Slot(
            "slot-leg-left-rear",
            (x_leg_left + ply / 2.0, cy1),
            slot_thick,
            leg_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.leg-left-deck",
        ),
        Slot(
            "slot-leg-left-front",
            (x_leg_left + ply / 2.0, cy2),
            slot_thick,
            leg_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.leg-left-deck",
        ),
        Slot(
            "slot-leg-right-rear",
            (x_leg_right + ply / 2.0, cy1),
            slot_thick,
            leg_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.leg-right-deck",
        ),
        Slot(
            "slot-leg-right-front",
            (x_leg_right + ply / 2.0, cy2),
            slot_thick,
            leg_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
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
                    dogbone_diameter_mm=cutter,
                    source_id="joint.divider-deck",
                ),
                Slot(
                    "slot-divider-front",
                    (width / 2.0, cy2),
                    slot_thick,
                    leg_tab_w + 2.0 * clearance,
                    dogbone_diameter_mm=cutter,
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
                corner_radius_mm=10.0,
            ),
        )

    # Side legs (qty 2)
    leg_tabs = (
        Tab("tab-top-rear", "top", cy1, leg_tab_w, ply, dogbone_diameter_mm=cutter),
        Tab("tab-top-front", "top", cy2, leg_tab_w, ply, dogbone_diameter_mm=cutter),
    )
    leg_slots = (
        Slot(
            "slot-back-rail",
            (BACK_RAIL_Y + ply / 2.0, rail_mid_z),
            slot_thick,
            rail_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.back-rail-legs",
        ),
    )
    leg_notches = (
        Notch(
            "foot-relief",
            "bottom",
            depth / 2.0,
            depth - 90.0,
            min(10.0, round((height - ply) * 0.12, 1)),
            corner_radius_mm=5.0,
        ),
    )

    # Back rail
    rail_len = span + 2.0 * ply
    rail_tabs = (
        Tab("tab-left", "left", rail_h / 2.0, rail_tab_w, ply, dogbone_diameter_mm=cutter),
        Tab("tab-right", "right", rail_h / 2.0, rail_tab_w, ply, dogbone_diameter_mm=cutter),
    )
    rail_slots: tuple[Slot, ...] = ()
    if center_divider:
        rail_slots = (
            Slot(
                "slot-divider-rear",
                (rail_len / 2.0, rail_h / 2.0),
                slot_thick,
                rail_tab_w + 2.0 * clearance,
                dogbone_diameter_mm=cutter,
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
            "length",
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
            action="Tap the back rail tenons into both side legs until flush.",
            tab_count=2,
            tab_width_mm=rail_tab_w,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
            slot_specs=_slot_specs("side-leg", leg_slots, "joint.back-rail-legs"),
        ),
        TabAndSlotJoint(
            "joint.leg-left-deck",
            ("leg-left", "top-deck"),
            mating="Left side leg top tenons seat flush in the left top-deck mortises.",
            action="Align the top deck over the left leg tenons and tap flush.",
            tab_count=2,
            tab_width_mm=leg_tab_w,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
            slot_specs=_slot_specs("top-deck", deck_slots, "joint.leg-left-deck"),
        ),
        TabAndSlotJoint(
            "joint.leg-right-deck",
            ("leg-right", "top-deck"),
            mating="Right side leg top tenons seat flush in the right top-deck mortises.",
            action="Align the top deck over the right leg tenons and tap flush.",
            tab_count=2,
            tab_width_mm=leg_tab_w,
            tab_depth_mm=ply,
            clearance_mm=clearance,
            cutter_diameter_mm=cutter,
            slot_specs=_slot_specs("top-deck", deck_slots, "joint.leg-right-deck"),
        ),
    ]

    if center_divider:
        div_len = depth - BACK_RAIL_Y
        div_tabs = (
            Tab("tab-rear-rail", "left", rail_mid_z, rail_tab_w, ply, dogbone_diameter_mm=cutter),
            Tab(
                "tab-top-rear", "top", cy1 - BACK_RAIL_Y, leg_tab_w, ply, dogbone_diameter_mm=cutter
            ),
            Tab(
                "tab-top-front",
                "top",
                cy2 - BACK_RAIL_Y,
                leg_tab_w,
                ply,
                dogbone_diameter_mm=cutter,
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
                "length",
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
                ),
            ]
        )

    steps: list[AuthoredStep] = []
    base_prereq: tuple[str, ...] = ()

    if include_coupon:
        coupon_x0 = width + COUPON_GAP_X
        coupon_y0 = 20.0
        coupon_slot = Slot(
            "slot-coupon-test",
            (COUPON_SLOT_LENGTH / 2.0, COUPON_WIDTH / 2.0),
            slot_thick,
            leg_tab_w + 2.0 * clearance,
            dogbone_diameter_mm=cutter,
            source_id="joint.fit-coupon-test",
        )
        coupon_tab = Tab(
            "tab-coupon-test",
            "top",
            COUPON_WIDTH / 2.0,
            leg_tab_w,
            ply,
            dogbone_diameter_mm=cutter,
        )
        parts.extend(
            [
                PartDefinition(
                    "fit-coupon-slot",
                    "CNC fit test coupon (mortise)",
                    "2-piece scrap test block verifying dogbone slot fit before cutting full parts",
                    "sheet-cnc",
                    sheet_ref,
                    COUPON_SLOT_LENGTH,
                    COUPON_WIDTH,
                    ply,
                    basis,
                    None,
                    (
                        Instance(
                            "fit-coupon-slot",
                            "x",
                            "z",
                            (coupon_x0, coupon_y0, COUPON_TAB_BODY_HEIGHT),
                        ),
                    ),
                    slots=(coupon_slot,),
                    corner_radius_mm=6.0,
                ),
                PartDefinition(
                    "fit-coupon-tab",
                    "CNC fit test coupon (tenon)",
                    "Matching dogbone tenon coupon verifying slip/mallet fit on your actual stock",
                    "sheet-cnc",
                    sheet_ref,
                    COUPON_WIDTH,
                    COUPON_TAB_BODY_HEIGHT + ply,
                    ply,
                    basis,
                    None,
                    (
                        Instance(
                            "fit-coupon-tab",
                            "y",
                            "x",
                            (coupon_x0 + COUPON_SLOT_LENGTH / 2.0 - ply / 2.0, coupon_y0, 0.0),
                        ),
                    ),
                    tabs=(coupon_tab,),
                ),
            ]
        )
        joints.append(
            TabAndSlotJoint(
                "joint.fit-coupon-test",
                ("fit-coupon-tab", "fit-coupon-slot"),
                mating="Scrap fit test tenon seats into the matching dogbone mortise block using the exact riser clearance and cutter radius.",
                action="Cut both fit coupon pieces from scrap stock first and test the dry mallet fit before cutting the riser parts.",
                tab_count=1,
                tab_width_mm=leg_tab_w,
                tab_depth_mm=ply,
                clearance_mm=clearance,
                cutter_diameter_mm=cutter,
                slot_specs=_slot_specs("fit-coupon-slot", (coupon_slot,), "joint.fit-coupon-test"),
                note="Included 2-piece CNC fit coupon (ADR-021).",
            )
        )
        steps.append(
            AuthoredStep(
                "step.test-fit-coupon",
                "Cut the 2-piece CNC fit test coupon (fit-coupon-slot + fit-coupon-tab) from scrap stock first and verify dry mallet fit before cutting the full riser.",
                ("fit-coupon-tab", "fit-coupon-slot"),
                ("joint.fit-coupon-test",),
                ("calipers", "rubber mallet"),
                "Test bench",
                (),
                "Tenon seats snugly into the dogbone slot with hand pressure or light mallet taps; if loose or binding, measure stock and rebuild with --measured-thickness-mm or --set jointClearance=...",
                notes=("Do not cut the main riser panels until the fit coupon passes.",),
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
                notes=("Pure tool-free dogbone joinery; optional wood glue after dry-fit check.",),
            ),
            AuthoredStep(
                "step.seat-top-deck",
                "Lower the top deck straight down onto all vertical tenons and tap flush.",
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
