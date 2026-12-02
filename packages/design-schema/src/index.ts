// Canonical wire contract: loads the JSON Schemas both languages validate against, and the
// canonical serialization that every identity hash is computed over (ADR-017, ADR-020).
import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { Ajv2020, type ErrorObject, type ValidateFunction } from "ajv/dist/2020.js";

export const SCHEMA_VERSION = "0.1.0";
export const schemaDir = fileURLToPath(new URL("../schemas/", import.meta.url));
export const fixtureDir = fileURLToPath(new URL("../fixtures/", import.meta.url));

const ID_BASE = "https://christenjacquottet.github.io/mycuts/schemas/";

export const schemaNames = [
  "artifact-manifest",
  "assembly-plan",
  "build",
  "check-result",
  "common",
  "compile-request",
  "design-revision",
  "design-spec",
  "hardware-profile",
  "material-profile",
  "provenance",
  "resolved-design",
  "template-manifest",
] as const;
export type SchemaName = (typeof schemaNames)[number];

export interface ContractIssue {
  /** Dotted path into the validated value, empty for the root. */
  path: string;
  message: string;
}

export type ValidationResult = { ok: true } | { ok: false; issues: ContractIssue[] };

function loadSchemaFiles(): Record<string, object> {
  const files = readdirSync(schemaDir).filter((f) => f.endsWith(".schema.json"));
  return Object.fromEntries(
    files.map((f) => [
      f.replace(".schema.json", ""),
      JSON.parse(readFileSync(schemaDir + f, "utf8")),
    ]),
  );
}

/** Compiled validators for every canonical schema, plus ad hoc ones such as a template's parameterSchema. */
export class ContractValidator {
  private readonly ajv = new Ajv2020({ allErrors: true, strict: true, allowUnionTypes: true });
  private readonly compiled = new Map<SchemaName, ValidateFunction>();

  constructor() {
    const files = loadSchemaFiles();
    for (const name of schemaNames) {
      const schema = files[name];
      if (!schema) throw new Error(`Missing canonical schema ${name}.schema.json in ${schemaDir}`);
      this.ajv.addSchema(schema);
    }
  }

  validate(name: SchemaName, value: unknown): ValidationResult {
    let fn = this.compiled.get(name);
    if (!fn) {
      const found = this.ajv.getSchema(`${ID_BASE}${name}.schema.json`);
      if (!found) throw new Error(`Schema ${name} is not registered`);
      fn = found;
      this.compiled.set(name, fn);
    }
    return toResult(fn, value);
  }

  /** Validates against an embedded schema, such as a template manifest's parameterSchema. */
  validateWith(schema: object, value: unknown, pathPrefix = ""): ValidationResult {
    return toResult(this.ajv.compile(schema), value, pathPrefix);
  }
}

function toResult(fn: ValidateFunction, value: unknown, pathPrefix = ""): ValidationResult {
  if (fn(value)) return { ok: true };
  return { ok: false, issues: (fn.errors ?? []).map((e) => toIssue(e, pathPrefix)) };
}

function toIssue(error: ErrorObject, pathPrefix: string): ContractIssue {
  const segments = error.instancePath.split("/").filter(Boolean);
  if (error.keyword === "additionalProperties") {
    segments.push(String((error.params as { additionalProperty: string }).additionalProperty));
  }
  if (error.keyword === "required") {
    segments.push(String((error.params as { missingProperty: string }).missingProperty));
  }
  const path = [pathPrefix, ...segments].filter(Boolean).join(".");
  const detail =
    error.keyword === "additionalProperties"
      ? "is not an allowed property"
      : error.keyword === "required"
        ? "is required (use null for an unknown value)"
        : (error.message ?? "is invalid");
  return { path, message: detail };
}

/**
 * Canonical serialization: object keys sorted by code unit, no whitespace, numbers in
 * ECMAScript shortest round-trip form. The Python engine implements the same rules in
 * fabrication.protocol.canonical, and a shared test holds the two to identical hashes.
 */
export function canonicalJson(value: unknown): string {
  if (value === null || typeof value === "boolean" || typeof value === "string") {
    return JSON.stringify(value);
  }
  if (typeof value === "number") {
    if (!Number.isFinite(value)) throw new Error("Non-finite numbers have no canonical form");
    return JSON.stringify(Object.is(value, -0) ? 0 : value);
  }
  if (Array.isArray(value)) return `[${value.map(canonicalJson).join(",")}]`;
  if (typeof value === "object") {
    const entries = Object.entries(value as Record<string, unknown>)
      .filter(([, v]) => v !== undefined)
      .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0));
    return `{${entries.map(([k, v]) => `${JSON.stringify(k)}:${canonicalJson(v)}`).join(",")}}`;
  }
  throw new Error(`Value of type ${typeof value} has no canonical form`);
}

export function sha256Hex(data: string | Uint8Array): string {
  return createHash("sha256").update(data).digest("hex");
}

export function canonicalSha256(value: unknown): string {
  return sha256Hex(canonicalJson(value));
}
