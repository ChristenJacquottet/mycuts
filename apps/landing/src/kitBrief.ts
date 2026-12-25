import { type Kit, routeTitles, specs, steps } from "./furnitureKit";
import { installGuide } from "./site";

const sizeOf = ({ width, depth, height }: Kit) => `${width} × ${depth} × ${height} mm`;

const cutList = (kit: Kit) =>
  specs(kit).parts.map(
    ([name, n, a, b], i) =>
      `${"ABCD"[i]} · ${n} × ${name} (${+a.toFixed(1)} × ${+b.toFixed(1)} mm)`,
  );

/** The settings that make `mycuts` build exactly this kit. */
export const cliSettings = ({ width, depth, height, divider, notch }: Kit) =>
  `--set width=${width} --set depth=${depth} --set height=${height} --set centerDivider=${divider} --set rearCableNotch=${notch}`;

/** A text the visitor sends to a shop themselves. Nothing is sent or ordered from the page. */
export function quoteRequest(kit: Kit, route: number, supplier: string): string {
  return [
    "Quote request for one plywood monitor riser",
    "",
    `Could you quote CNC cutting for one ${sizeOf(kit)} monitor riser in nominal 18 mm plywood?`,
    ...cutList(kit),
    "Please include two fit test pieces and " +
      (kit.notch ? "a rear cable notch." : "no cable notch."),
    `I plan to source the plywood and wood glue from ${supplier}. What stock size do you recommend?`,
    "Please quote lead time and the cost to number the boards, pack them flat with the glue and test pieces, and deliver the kit.",
    route === 2
      ? "I plan to arrange assembly separately through Thumbtack."
      : "I will assemble the kit myself.",
    "",
    "This is an estimate request only. Please wait for final drawings, measured stock thickness and approval before cutting.",
  ].join("\n");
}

export function kitBrief(kit: Kit, route: number, supplier: string): string {
  const delivery = route > 0;
  const instructions = delivery
    ? [
        `Source plywood and wood glue from ${supplier}.`,
        "Ask a local CNC shop to cut the parts, number each board and pack the kit for delivery.",
        route === 2
          ? "Find a pro on Thumbtack to assemble and install the riser."
          : "Follow the illustrated assembly guide to build the riser.",
      ]
    : [
        "Supply your own plywood and glue. Review the CAD outlines and plan the toolpaths in CAM.",
        "Cut the test pieces first, then cut the boards and follow the assembly guide.",
      ];
  return [
    "mycuts / Monitor riser — developer preview",
    `${sizeOf(kit)} • 18 mm nominal plywood`,
    "Physical cut and load testing pending. Verify stock thickness and rebuild before cutting.",
    `Rear cable notch ${kit.notch ? "included" : "omitted"}`,
    "",
    ...cutList(kit),
    "Two test pieces, wood glue, no screws.",
    "",
    `Build option / ${routeTitles[route]}`,
    ...(delivery ? ["Service preview only. No orders or bookings."] : []),
    ...instructions,
    "",
    "Assembly",
    ...steps(kit, delivery).map(([title, note], i) => `${i + 1}. ${title} — ${note}`),
    "",
    "Generate a custom package with MyCuts",
    installGuide,
    "Template riser.monitor.v1",
    cliSettings(kit),
  ].join("\n");
}
