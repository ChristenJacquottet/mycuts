import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import {
  ContractValidator,
  canonicalJson,
  fixtureDir,
  type SchemaName,
  sha256Hex,
} from "../src/index.ts";

const validator = new ContractValidator();
const read = (path: string) => JSON.parse(readFileSync(path, "utf8"));
const cases = (kind: string) =>
  readdirSync(join(fixtureDir, kind))
    .filter((f) => f.endsWith(".json"))
    .map((f) => [f, f.split(".")[0] as SchemaName] as const);

describe("canonical fixtures (the same set Python validates)", () => {
  it.each(cases("accepted"))("accepts %s", (file, schema) => {
    expect(validator.validate(schema, read(join(fixtureDir, "accepted", file)))).toEqual({
      ok: true,
    });
  });

  it.each(cases("rejected"))("rejects %s", (file, schema) => {
    const result = validator.validate(schema, read(join(fixtureDir, "rejected", file)));
    expect(result.ok).toBe(false);
  });

  it("names the offending field when a client sets server-owned state", () => {
    const result = validator.validate(
      "design-spec",
      read(join(fixtureDir, "rejected", "design-spec.client-sets-orderable.json")),
    );
    expect(result).toEqual({
      ok: false,
      issues: [{ path: "orderable", message: "is not an allowed property" }],
    });
  });
});

describe("canonical serialization", () => {
  it("matches the vectors Python is held to", () => {
    const { values } = read(join(fixtureDir, "canonical", "values.json"));
    const expected = read(join(fixtureDir, "canonical", "expected.json"));
    expect(
      values.map((v: unknown) => ({
        canonical: canonicalJson(v),
        sha256: sha256Hex(canonicalJson(v)),
      })),
    ).toEqual(expected);
  });

  it("does not depend on key order", () => {
    expect(canonicalJson({ b: 1, a: { d: [1, 2], c: null } })).toBe(
      canonicalJson({ a: { c: null, d: [1, 2] }, b: 1 }),
    );
  });
});
