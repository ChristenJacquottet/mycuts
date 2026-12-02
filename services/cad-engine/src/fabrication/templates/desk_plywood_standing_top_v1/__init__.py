"""desk.plywood.standing-top.v1: parametric CNC standing-desk top with Face-B blind M6 threaded
insert patterns (Uplift V2, FlexiSpot E7, or custom spacing), optional cable openings, and an
optional bolt-on rear monitor-arm reinforcement doubler plate. Zero customer drilling.
"""

from typing import Any, Literal

from fabrication.composition import (
    AuthoredStep,
    Composition,
    Hole,
    Instance,
    Notch,
    PartDefinition,
    Resolution,
)
from fabrication.joints import Contribution, JointSpec, ThreadedInsertJoint
from fabrication.joints.threaded_insert_mount import BOLT_M6, INSERT_M6
from fabrication.protocol.request import Catalog, Diagnostic

TEMPLATE_ID = "desk.plywood.standing-top.v1"
VERSION = "0.1.0"

GROMMET = "grommet.cable.60mm"
GROMMET_DIAMETER = 60.0
GROMMET_Y = 95.0
INSERT_PILOT_DIAMETER = 9.5
INSERT_PILOT_DEPTH = 13.0
M6_CLEARANCE_DIAMETER = 6.8
DOUBLER_LENGTH = 340.0
DOUBLER_WIDTH = 120.0
DOUBLER_Y_MIN = 55.0
DOUBLER_CORNER_RADIUS = 15.0


def _unsupported(message: str, field: str) -> Diagnostic:
    return Diagnostic("UNSUPPORTED_CONFIGURATION", message, field)


def _fits(length: float, width: float, stock: dict[str, Any]) -> bool | None:
    sl, sw = stock["length"], stock["width"]
    if sl is None or sw is None:
        return None
    return (length <= sl and width <= sw) or (length <= sw and width <= sl)


def _frame_spacing(preset: str, width: float, custom_spacing: float) -> float:
    if preset == "uplift-v2":
        return min(width - 240.0, 1180.0)
    if preset == "flexispot-e7":
        return min(width - 240.0, 1120.0)
    return custom_spacing


def _frame_holes(
    preset: str, width: float, depth: float, spacing: float
) -> list[tuple[str, float, float]]:
    cx = width / 2.0
    cy = depth / 2.0
    half_x = spacing / 2.0
    if preset == "uplift-v2":
        y_offsets = (-220.0, -80.0, 80.0, 220.0)
        holes = [
            (f"frame-left-{i + 1}", cx - half_x, cy + dy) for i, dy in enumerate(y_offsets)
        ] + [(f"frame-right-{i + 1}", cx + half_x, cy + dy) for i, dy in enumerate(y_offsets)]
        holes += [
            ("frame-crossbar-left", cx - 260.0, cy),
            ("frame-crossbar-right", cx + 260.0, cy),
        ]
        return holes
    if preset == "flexispot-e7":
        y_offsets = (-210.0, -70.0, 70.0, 210.0)
        holes = [
            (f"frame-left-{i + 1}", cx - half_x, cy + dy) for i, dy in enumerate(y_offsets)
        ] + [(f"frame-right-{i + 1}", cx + half_x, cy + dy) for i, dy in enumerate(y_offsets)]
        holes += [
            ("frame-center-left", cx - 240.0, cy),
            ("frame-center-right", cx + 240.0, cy),
        ]
        return holes
    y_offsets = (-200.0, -70.0, 70.0, 200.0)
    return [(f"frame-left-{i + 1}", cx - half_x, cy + dy) for i, dy in enumerate(y_offsets)] + [
        (f"frame-right-{i + 1}", cx + half_x, cy + dy) for i, dy in enumerate(y_offsets)
    ]


def resolve(spec: dict[str, Any], catalog: Catalog) -> Resolution:
    p = spec["parameters"]
    selection = spec["materialSelection"]
    sheet = catalog.material(selection["profileId"], selection["profileVersion"])

    measured = selection["stockThicknessMeasuredMm"]
    ply = float(measured if measured is not None else sheet["nominalThicknessMm"])
    width = float(p["width"])
    depth = float(p["depth"])
    corner_radius = float(p["cornerRadius"])
    cable_openings = str(p["cableOpenings"])
    preset = str(p["framePreset"])
    custom_spacing = float(p["customFrameSpacingMm"])
    monitor_clamp = bool(p["monitorClampZone"])
    spacing = _frame_spacing(preset, width, custom_spacing)
    frame_holes = _frame_holes(preset, width, depth, spacing)

    out: dict[str, dict[str, Any]] = {}

    def put(name: str, value: Any, unit: str | None, basis: str, note: str) -> None:
        out[name] = {"value": value, "unit": unit, "basis": basis, "note": note}

    for name in ("width", "depth", "cornerRadius", "customFrameSpacingMm"):
        put(name, p[name], "mm", "specified", "From the design spec.")
    put("cableOpenings", cable_openings, None, "specified", "From the design spec.")
    put("framePreset", preset, None, "specified", "From the design spec.")
    put("monitorClampZone", monitor_clamp, None, "specified", "From the design spec.")
    put(
        "sheetThickness",
        ply,
        "mm",
        "measured" if measured is not None else "nominal",
        "Measured stock thickness from the design spec."
        if measured is not None
        else "Nominal thickness; rebuild with --measured-thickness-mm before cutting blind bores.",
    )
    put("frameBracketSpacingMm", spacing, "mm", "derived", f"Center spacing for '{preset}' preset.")
    put(
        "frameInsertCount",
        len(frame_holes),
        None,
        "derived",
        "Face-B CNC blind M6 threaded insert pilot bores for the standing frame.",
    )

    diagnostics: list[Diagnostic] = []
    if spec["accessories"]:
        diagnostics.append(
            _unsupported("This template has no accessory interface yet.", "accessories")
        )
    if ply < INSERT_PILOT_DEPTH + 4.0:
        diagnostics.append(
            _unsupported(
                f"Sheet thickness {ply:g} mm is too thin for {INSERT_PILOT_DEPTH:g} mm blind M6 inserts (needs at least {INSERT_PILOT_DEPTH + 4.0:g} mm).",
                "materialSelection.stockThicknessMeasuredMm",
            )
        )
    if spacing > width - 160.0:
        diagnostics.append(
            _unsupported(
                f"Frame bracket spacing ({spacing:g} mm) is too wide for a {width:g} mm desktop (requires at least 80 mm margin per side).",
                "parameters.customFrameSpacingMm" if preset == "custom" else "parameters.width",
            )
        )
    if corner_radius > min(width, depth) / 4.0:
        diagnostics.append(
            _unsupported(
                f"Corner radius {corner_radius:g} mm is too large for desktop {width:g} x {depth:g} mm.",
                "parameters.cornerRadius",
            )
        )
    stock = sheet["stockSizeMm"]
    if _fits(width, depth, stock) is False:
        diagnostics.append(
            _unsupported(
                f"Desktop ({width:g} x {depth:g} mm) does not fit the {stock['length']:g} x {stock['width']:g} mm sheet.",
                "parameters.width",
            )
        )

    return Resolution(parameters=out, diagnostics=diagnostics)


def compose(spec: dict[str, Any], _catalog: Catalog, resolution: Resolution) -> Composition:
    v = {k: e["value"] for k, e in resolution.parameters.items()}
    ply = float(v["sheetThickness"])
    width = float(v["width"])
    depth = float(v["depth"])
    corner_radius = float(v["cornerRadius"])
    cable_openings = str(v["cableOpenings"])
    preset = str(v["framePreset"])
    spacing = float(v["frameBracketSpacingMm"])
    monitor_clamp = bool(v["monitorClampZone"])

    selection = spec["materialSelection"]
    sheet_ref = {"id": selection["profileId"], "version": selection["profileVersion"]}
    basis: Literal["nominal", "measured"] = (
        "measured" if selection["stockThicknessMeasuredMm"] is not None else "nominal"
    )

    desktop_holes: list[Hole] = []
    desktop_notches: list[Notch] = []
    grommet_count = 0

    if cable_openings == "pair-60":
        desktop_holes.extend(
            [
                Hole("cable-grommet-left", GROMMET_DIAMETER, (width / 4.0, GROMMET_Y)),
                Hole("cable-grommet-right", GROMMET_DIAMETER, (3.0 * width / 4.0, GROMMET_Y)),
            ]
        )
        grommet_count = 2
    elif cable_openings == "center-60":
        desktop_holes.append(
            Hole("cable-grommet-center", GROMMET_DIAMETER, (width / 2.0, GROMMET_Y))
        )
        grommet_count = 1
    elif cable_openings == "rear-notch":
        desktop_notches.append(
            Notch("rear-cable-notch", "bottom", width / 2.0, 220.0, 45.0, corner_radius_mm=15.0)
        )

    frame_holes = _frame_holes(preset, width, depth, spacing)
    for fid, hx, hy in frame_holes:
        desktop_holes.append(
            Hole(
                fid,
                INSERT_PILOT_DIAMETER,
                (hx, hy),
                face="B",
                through=False,
                depth_mm=INSERT_PILOT_DEPTH,
                source_kind="template-feature",
                source_id=f"frame-preset.{preset}",
            )
        )

    desktop_z0 = ply if monitor_clamp else 0.0
    doubler_x0 = width / 2.0 - DOUBLER_LENGTH / 2.0
    doubler_bolts_local = (
        (35.0, 30.0),
        (DOUBLER_LENGTH - 35.0, 30.0),
        (35.0, DOUBLER_WIDTH - 30.0),
        (DOUBLER_LENGTH - 35.0, DOUBLER_WIDTH - 30.0),
    )

    joints: list[JointSpec] = []
    parts: list[PartDefinition] = []

    if monitor_clamp:
        doubler_positions_asm = []
        for idx, (lx, ly) in enumerate(doubler_bolts_local, start=1):
            ax = doubler_x0 + lx
            ay = DOUBLER_Y_MIN + ly
            doubler_positions_asm.append((ax, ay, desktop_z0))
            desktop_holes.append(
                Hole(
                    f"doubler-insert-{idx}",
                    INSERT_PILOT_DIAMETER,
                    (ax, ay),
                    face="B",
                    through=False,
                    depth_mm=INSERT_PILOT_DEPTH,
                    source_kind="joint",
                    source_id="joint.monitor-doubler-mount",
                )
            )
        doubler_holes: list[Hole] = [
            Hole(
                f"bolt-clearance-{idx}",
                M6_CLEARANCE_DIAMETER,
                (lx, ly),
                face="A",
                through=True,
                source_kind="joint",
                source_id="joint.monitor-doubler-mount",
            )
            for idx, (lx, ly) in enumerate(doubler_bolts_local, start=1)
        ]
        if cable_openings == "center-60":
            doubler_holes.append(
                Hole(
                    "cable-passthrough-center",
                    GROMMET_DIAMETER,
                    (DOUBLER_LENGTH / 2.0, GROMMET_Y - DOUBLER_Y_MIN),
                    face="A",
                    through=True,
                )
            )

        joints.append(
            ThreadedInsertJoint(
                "joint.monitor-doubler-mount",
                ("desktop", "monitor-doubler"),
                mating="Monitor-arm reinforcement doubler bolts flush against Face B of the desktop in the rear center clamp zone.",
                action="Thread 4 M6 flanged inserts into Face B of the desktop, align the doubler plate, and fasten with 4 M6x20 machine bolts.",
                insert_count=4,
                hole_diameter_mm=INSERT_PILOT_DIAMETER,
                hole_depth_mm=INSERT_PILOT_DEPTH,
                through=False,
                face="B",
                positions_mm=tuple(doubler_positions_asm),
                include_bolts=True,
                note="Reinforces the rear center monitor-arm clamp zone.",
            )
        )

    parts.append(
        PartDefinition(
            "desktop",
            "Standing-desk desktop",
            "Primary rounded work surface with CNC Face-B M6 insert bores",
            "sheet-cnc",
            sheet_ref,
            width,
            depth,
            ply,
            basis,
            "length",
            (Instance("desktop", "x", "z", (0.0, 0.0, desktop_z0)),),
            holes=tuple(desktop_holes),
            notches=tuple(desktop_notches),
            corner_radius_mm=corner_radius,
        )
    )

    if monitor_clamp:
        parts.append(
            PartDefinition(
                "monitor-doubler",
                "Monitor-arm reinforcement doubler",
                "Underside rear clamp-zone load-spreading plate",
                "sheet-cnc",
                sheet_ref,
                DOUBLER_LENGTH,
                DOUBLER_WIDTH,
                ply,
                basis,
                "length",
                (Instance("monitor-doubler", "x", "z", (doubler_x0, DOUBLER_Y_MIN, 0.0)),),
                holes=tuple(doubler_holes),
                corner_radius_mm=DOUBLER_CORNER_RADIUS,
            )
        )

    extra: list[Contribution] = [
        Contribution(INSERT_M6, len(frame_holes), f"frame-preset.{preset}"),
        Contribution(BOLT_M6, len(frame_holes), f"frame-preset.{preset}"),
    ]
    if grommet_count:
        extra.append(Contribution(GROMMET, grommet_count, "feature.cable-openings"))

    steps: list[AuthoredStep] = []
    prev: tuple[str, ...] = ()

    if monitor_clamp:
        steps.append(
            AuthoredStep(
                "step.install-doubler",
                "Place the desktop face-down on a clean pad, drive 4 M6 threaded inserts into the rear doubler bores, and bolt the monitor-arm reinforcement doubler flush with 4 M6x20 bolts.",
                ("desktop", "monitor-doubler"),
                ("joint.monitor-doubler-mount",),
                ("6 mm hex key", "4 mm hex key"),
                "Desktop face-down (Face B up)",
                (),
                "Doubler plate sits flush with all 4 bolts snug; zero drilling required.",
            )
        )
        prev = ("step.install-doubler",)

    steps.append(
        AuthoredStep(
            "step.mount-standing-frame",
            f"Drive {len(frame_holes)} M6 threaded inserts into the CNC-machined '{preset}' frame bores on Face B, align the standing-desk frame brackets, and fasten with {len(frame_holes)} M6x20 machine bolts.",
            ("desktop",),
            (),
            ("6 mm hex key", "4 mm hex key"),
            "Desktop face-down (Face B up)",
            prev,
            "All frame bracket slots align cleanly over the M6 inserts and bolts tighten without bottoming out.",
            extra_hardware=(INSERT_M6, BOLT_M6),
            notes=(
                f"Verify the '{preset}' reference hole spacing against your physical frame before cutting.",
            ),
        )
    )
    prev = ("step.mount-standing-frame",)

    if grommet_count:
        steps.append(
            AuthoredStep(
                "step.fit-grommets",
                "Flip the assembled desk upright and press a 60 mm cable grommet into each machined opening.",
                ("desktop",),
                (),
                (),
                "Desk upright",
                prev,
                "All cable grommets sit flush in the desktop.",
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
        support_mode="standing-frame-preset",
    )
