// Building, editing, and validating a DesignSpec. Schema rules come from the canonical schema
// and the template's parameterSchema; relationship rules come from the compiler (one source).
import { ContractValidator, canonicalSha256, SCHEMA_VERSION } from "@mycuts/design-schema";
import type { CompileRequest, DesignSpec, TemplateManifest } from "@mycuts/design-schema/types";
import { DomainError, type FieldIssue } from "./errors.ts";
import type { Ports } from "./ports.ts";

const validator = new ContractValidator();

/** Client-editable parts of a spec. Template identity is fixed for a project. */
export interface SpecChanges {
  parameters?: Record<string, unknown>;
  materialSelection?: Partial<DesignSpec["materialSelection"]>;
  finishSelection?: DesignSpec["finishSelection"];
  equipment?: DesignSpec["equipment"];
  accessories?: DesignSpec["accessories"];
  requirements?: Partial<DesignSpec["requirements"]>;
}

const isPlainObject = (v: unknown): v is Record<string, unknown> =>
  typeof v === "object" && v !== null && !Array.isArray(v);

/** Deep merge for objects; arrays and scalars replace. Undefined leaves a value unchanged. */
export function mergeDeep<T>(base: T, patch: unknown): T {
  if (!isPlainObject(base) || !isPlainObject(patch))
    return (patch === undefined ? base : patch) as T;
  const out: Record<string, unknown> = { ...base };
  for (const [k, v] of Object.entries(patch)) out[k] = k in out ? mergeDeep(out[k], v) : v;
  return out as T;
}

export function initialSpec(template: TemplateManifest, changes: SpecChanges): DesignSpec {
  const sheet = template.compatibleMaterials[0];
  const finish = template.finishes[0];
  if (!sheet || !finish) {
    throw new DomainError(
      "CATALOG_VERSION_MISSING",
      `Template ${template.id} declares no material or finish`,
    );
  }
  const base: DesignSpec = {
    schemaVersion: SCHEMA_VERSION as "0.1.0",
    template: { id: template.id, version: template.version },
    units: "mm",
    coordinateSystem: "right-handed-z-up",
    parameters: structuredClone(template.parameterDefaults),
    materialSelection: {
      profileId: sheet.id,
      profileVersion: sheet.version,
      stockThicknessMeasuredMm: null,
      stockBatchId: null,
    },
    finishSelection: { profileId: finish.id, version: finish.version },
    accessories: [],
    equipment: [],
    requirements: {
      loadCaseSetId: null,
      assemblyToolPreference: "minimal",
      maximumPackagedPartLengthMm: null,
    },
  };
  return applyChanges(base, changes);
}

export function applyChanges(spec: DesignSpec, changes: SpecChanges): DesignSpec {
  if (!isPlainObject(changes)) throw new DomainError("INVALID_INPUT", "changes must be an object");
  const allowed = [
    "parameters",
    "materialSelection",
    "finishSelection",
    "equipment",
    "accessories",
    "requirements",
  ];
  const unknown = Object.keys(changes).filter((k) => !allowed.includes(k));
  if (unknown.length) {
    throw new DomainError(
      "INVALID_INPUT",
      `These fields cannot be changed: ${unknown.join(", ")}`,
      unknown.map((field) => ({ field, message: "is not client-editable" })),
    );
  }
  return mergeDeep(spec, changes);
}

/** Schema and template-parameter validation. Throws with every issue found. */
export function validateSpecShape(spec: DesignSpec, template: TemplateManifest): void {
  const issues: FieldIssue[] = [];
  const shape = validator.validate("design-spec", spec);
  if (!shape.ok)
    issues.push(...shape.issues.map((i) => ({ field: i.path || null, message: i.message })));
  if (isPlainObject(spec.parameters)) {
    const params = validator.validateWith(template.parameterSchema, spec.parameters, "parameters");
    if (!params.ok) {
      const described = template.parameterSchema.properties as
        | Record<string, { description?: string }>
        | undefined;
      issues.push(
        ...params.issues.map((i) => {
          const about = described?.[i.path.split(".")[1] ?? ""]?.description;
          return { field: i.path || null, message: about ? `${i.message}. ${about}` : i.message };
        }),
      );
    }
  }
  if (issues.length) {
    const code = issues.every((i) => i.field?.startsWith("parameters"))
      ? "UNSUPPORTED_CONFIGURATION"
      : "INVALID_INPUT";
    throw new DomainError(code, describeIssues(issues), issues);
  }
}

export function describeIssues(issues: FieldIssue[]): string {
  return issues.map((i) => (i.field ? `${i.field} ${i.message}` : i.message)).join("; ");
}

export function compileRequest(
  ports: Pick<Ports, "catalog">,
  spec: DesignSpec,
  mode: CompileRequest["mode"],
  identity: Partial<CompileRequest["identity"]> & { projectId: string },
): CompileRequest {
  const bundle = ports.catalog.bundle(spec.template.id, spec.template.version);
  const [first, ...rest] = bundle.materials;
  if (!first)
    throw new DomainError(
      "CATALOG_VERSION_MISSING",
      `Template ${spec.template.id} pins no material`,
    );
  return {
    requestVersion: "0.1.0",
    mode,
    identity: {
      projectId: identity.projectId,
      revisionId: identity.revisionId ?? null,
      buildId: identity.buildId ?? null,
      buildKey: identity.buildKey ?? null,
      inputSha256: identity.inputSha256 ?? null,
      specSha256: canonicalSha256(spec),
    },
    designSpec: spec,
    template: bundle.template,
    materials: [first, ...rest],
    hardware: bundle.hardware,
    catalogLock: bundle.catalogLock,
  };
}

/** Full validation for a proposed spec: shape, template parameters, and compiler rules. */
export async function validateSpec(
  ports: Pick<Ports, "catalog" | "compiler">,
  spec: DesignSpec,
  projectId: string,
): Promise<void> {
  const template = ports.catalog.template(spec.template.id, spec.template.version);
  validateSpecShape(spec, template);
  const result = await ports.compiler.resolve(
    compileRequest(ports, spec, "resolve", { projectId }),
  );
  if (!result.ok) {
    const issues = result.diagnostics.map((d) => ({ field: d.field, message: d.message }));
    const code = result.diagnostics.some((d) => d.code === "UNSUPPORTED_CONFIGURATION")
      ? "UNSUPPORTED_CONFIGURATION"
      : result.diagnostics.some((d) => d.code.startsWith("CATALOG_"))
        ? "CATALOG_HASH_MISMATCH"
        : "INVALID_INPUT";
    throw new DomainError(code, describeIssues(issues), issues);
  }
}
