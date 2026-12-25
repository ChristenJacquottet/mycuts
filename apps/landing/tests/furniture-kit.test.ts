import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import {
  dividerMinWidth,
  examples,
  isSample,
  parseKit,
  sizes,
  standard,
} from "../src/furnitureKit";
import { cliSettings, kitBrief, quoteRequest } from "../src/kitBrief";
import { movedExplorerLink } from "../src/site";

const manifest = JSON.parse(
  readFileSync(
    new URL(
      "../../../packages/catalog/templates/riser.monitor.v1/0.2.0/manifest.json",
      import.meta.url,
    ),
    "utf8",
  ),
);

describe("the kit on the landing page", () => {
  it("offers exactly the sizes and defaults of the riser template", () => {
    for (const [name, min, max] of sizes) {
      const { minimum, maximum } = manifest.parameterSchema.properties[name];
      expect([name, min, max]).toEqual([name, minimum, maximum]);
    }
    const { width, depth, height, centerDivider, rearCableNotch } = manifest.parameterDefaults;
    expect(standard).toEqual({
      width,
      depth,
      height,
      divider: centerDivider,
      notch: rearCableNotch,
    });
  });

  it("reads sizes in words, in several units, and as dimensions", () => {
    expect(examples.map(([, text]) => parseKit(text).kit)).toEqual([
      { ...standard, width: 450, divider: false },
      standard,
      { ...standard, width: 800, depth: 260, height: 160 },
    ]);
    expect(parseKit('a shelf 30" wide, no cable notch').kit).toEqual({
      ...standard,
      width: 762,
      notch: false,
    });
    expect(parseKit("70 x 25 x 12 cm riser without a divider").kit).toEqual({
      width: 700,
      depth: 250,
      height: 120,
      divider: false,
      notch: true,
    });
    expect(parseKit(`${dividerMinWidth - 1} mm riser`).kit?.divider).toBe(false);
  });

  it("turns down other furniture and sizes the template cannot build", () => {
    expect(parseKit("a dining table").error).toContain("monitor riser");
    expect(parseKit("").error).toContain("monitor riser");
    expect(parseKit("a riser 2 m wide").error).toContain("between 450 and 1200 mm");
  });

  it("offers ready files only for the kits that were built", () => {
    expect(isSample(standard)).toBe(true);
    expect(isSample({ ...standard, width: 450, divider: false })).toBe(true);
    for (const change of [{ width: 910 }, { depth: 250 }, { notch: false }, { divider: false }])
      expect(isSample({ ...standard, ...change })).toBe(false);
  });

  it("writes texts that place no order and keep the prototype status", () => {
    const brief = kitBrief(standard, 2, "Menards");
    expect(brief).toContain(cliSettings(standard));
    expect(brief).toContain("Physical cut and load testing pending");
    expect(brief).toContain("No orders or bookings");
    expect(kitBrief(standard, 0, "Menards")).not.toContain("Menards");
    expect(quoteRequest(standard, 1, "Menards")).toContain("This is an estimate request only");
  });
});

it("forwards the kit explorer's old addresses and nothing else", () => {
  expect(movedExplorerLink("#riser-450/sheet")).toBe("./kits/#riser-450/sheet");
  expect(movedExplorerLink("#riser-900-thin-ply")).toBe("./kits/#riser-900-thin-ply");
  for (const own of ["", "#pricing", "#kit-parts", "#riser-/../x"])
    expect(movedExplorerLink(own)).toBeNull();
});
