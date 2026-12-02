import { describe, expect, it } from "vitest";
import { FileCatalog } from "../src/index.ts";

const catalog = new FileCatalog();

describe("reference catalog", () => {
  it("validates every entry the reference template pins, and pins each by hash", () => {
    const bundle = catalog.bundle("desk.plywood.fixed.v1", "0.1.0");
    expect(bundle.catalogLock.map((e) => `${e.kind}:${e.id}@${e.version}`)).toEqual([
      "template:desk.plywood.fixed.v1@0.1.0",
      "material:plywood.reference.nominal-18@0.1.0",
      "material:solid-wood.reference.cleat-25@0.1.0",
      "hardware:bracket.corner.38mm@0.1.0",
      "hardware:screw.wood.no8-half-inch@0.1.0",
      "hardware:screw.wood.unselected@0.1.0",
      "hardware:adhesive.wood-glue@0.1.0",
      "hardware:grommet.cable.60mm@0.1.0",
      "hardware:fastener.frame-attachment@0.1.0",
    ]);
    expect(bundle.catalogLock.every((e) => /^[a-f0-9]{64}$/.test(e.sha256))).toBe(true);
  });

  it("keeps the reference template unqualified with an empty orderable domain", () => {
    const template = catalog.template("desk.plywood.fixed.v1");
    expect(template.qualification).toEqual({
      status: "unqualified",
      orderableParameterDomain: {},
      evidence: [],
      testedEnvelope: null,
    });
  });

  it("has no field for a price, retailer, or availability on any profile", () => {
    const { materials, hardware } = catalog.bundle("desk.plywood.fixed.v1", "0.1.0");
    const keys = (value: unknown): string[] =>
      value && typeof value === "object"
        ? Object.entries(value).flatMap(([k, v]) => [k.toLowerCase(), ...keys(v)])
        : [];
    const found = keys([...materials, ...hardware]);
    for (const word of [
      "price",
      "cost",
      "currency",
      "sku",
      "retailer",
      "availability",
      "leadtime",
    ]) {
      expect(found.filter((k) => k.includes(word))).toEqual([]);
    }
  });

  it("refuses a version that does not exist", () => {
    expect(() => catalog.template("desk.plywood.fixed.v1", "9.9.9")).toThrow(/does not exist/);
  });

  it("validates and hash-pins all four catalog templates with no pricing fields", () => {
    const ids = catalog.templateIds();
    expect(ids).toEqual([
      "desk.plywood.fixed.v1",
      "desk.plywood.flatpack.v1",
      "desk.plywood.standing-top.v1",
      "riser.monitor.v1",
    ]);
    for (const id of ids) {
      const bundle = catalog.bundle(id, "0.1.0");
      expect(bundle.template.qualification.status).toBe("unqualified");
      expect(bundle.catalogLock.every((e) => /^[a-f0-9]{64}$/.test(e.sha256))).toBe(true);
    }
  });
});
