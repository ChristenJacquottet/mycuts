// stdio MCP server over one local project directory (SPEC §15.1-15.3). Tool handlers adapt
// arguments to the local SDK and return structured results; the domain does all the work.
// Diagnostics go to stderr so stdout stays protocol-clean.
import { isAbsolute, relative, resolve, sep } from "node:path";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { DomainError, type SpecChanges } from "@mycuts/domain";
import {
  type LocalOptions,
  LocalProject,
  templates,
  verifyPackageDir,
} from "@mycuts/fabrication-sdk";
import { z } from "zod";

const changesSchema = z
  .object({
    parameters: z
      .record(z.string(), z.unknown())
      .optional()
      .describe("Template parameters to change; see get_template_schema"),
    materialSelection: z
      .object({
        stockThicknessMeasuredMm: z
          .number()
          .positive()
          .nullable()
          .optional()
          .describe("Only a real measurement of the stock; null for unknown"),
        stockBatchId: z.string().nullable().optional(),
      })
      .optional(),
    requirements: z.record(z.string(), z.unknown()).optional(),
  })
  .describe("Edits merged into the current spec; every save is a new immutable revision");

const READ_ONLY = {
  readOnlyHint: true,
  destructiveHint: false,
  idempotentHint: true,
  openWorldHint: false,
} as const;
const LOCAL_WRITE = {
  readOnlyHint: false,
  destructiveHint: false,
  idempotentHint: true,
  openWorldHint: false,
} as const;

type Json = Record<string, unknown>;

function ok(value: unknown) {
  return {
    content: [{ type: "text" as const, text: JSON.stringify(value, null, 2) }],
    structuredContent: { result: value } as Json,
  };
}

function failure(error: unknown) {
  const payload =
    error instanceof DomainError
      ? error.toJSON()
      : {
          code: "INTERNAL_ERROR",
          message: error instanceof Error ? error.message : String(error),
          issues: [],
        };
  if (!(error instanceof DomainError))
    process.stderr.write(`mycuts-mcp: ${String((error as Error)?.stack ?? error)}\n`);
  return {
    isError: true,
    content: [{ type: "text" as const, text: JSON.stringify({ error: payload }, null, 2) }],
  };
}

async function guard(fn: () => Promise<unknown> | unknown) {
  try {
    return ok(await fn());
  } catch (error) {
    return failure(error);
  }
}

function projectSubdir(root: string, destination: string): string {
  if (!destination || typeof destination !== "string") {
    throw new DomainError("INVALID_INPUT", "destination is required", [
      { field: "destination", message: "is required" },
    ]);
  }
  const full = resolve(root, destination);
  const rel = relative(root, full);
  if (!rel || rel === "." || rel === ".." || rel.startsWith(`..${sep}`) || isAbsolute(rel)) {
    throw new DomainError("EXPORT_DESTINATION_INVALID", `Destinations must be inside ${root}`, [
      { field: "destination", message: "is outside the allowed root" },
    ]);
  }
  return full;
}

export function createServer(projectDir: string, options: LocalOptions = {}) {
  const dir = resolve(projectDir);
  const local: LocalOptions = { ...options, exportRoot: dir, exportBaseDir: dir };
  const project = () => LocalProject.open(dir, local);
  const server = new McpServer({ name: "mycuts", version: "0.1.0" });

  server.registerTool(
    "list_templates",
    {
      title: "List templates",
      description:
        "Supported templates with their qualification status and limits. Nothing is orderable.",
      inputSchema: {},
      annotations: READ_ONLY,
    },
    () => guard(() => templates(local).list()),
  );

  server.registerTool(
    "get_template_schema",
    {
      title: "Get template schema",
      description:
        "Parameters a template accepts, their defaults and provenance, and its required unknowns. Bounds are the generation domain, not a qualified one.",
      inputSchema: { templateId: z.string(), version: z.string().optional() },
      annotations: READ_ONLY,
    },
    ({ templateId, version }) => guard(() => templates(local).schema(templateId, version)),
  );

  server.registerTool(
    "create_design",
    {
      title: "Create design",
      description: `Create the design project in ${dir} (created automatically if absent) from a template's defaults plus explicit changes. Call get_template_schema first for parameter names and defaults (for example, width and cableOpenings, which defaults to pair-60). Fails if the directory already holds a project. Pass operationId to make retries safe.`,
      inputSchema: {
        templateId: z.string(),
        templateVersion: z.string().optional(),
        changes: changesSchema.optional(),
        operationId: z
          .string()
          .optional()
          .describe(
            "Client-chosen ID; a retry with the same ID and payload returns the original result",
          ),
      },
      annotations: LOCAL_WRITE,
    },
    ({ templateId, templateVersion, changes, operationId }) =>
      guard(async () => {
        const created = await LocalProject.init(
          dir,
          {
            templateId,
            ...(templateVersion ? { templateVersion } : {}),
            changes: (changes ?? {}) as SpecChanges,
            ...(operationId ? { operationId } : {}),
          },
          local,
        );
        return {
          projectId: created.projectId,
          revision: created.revision,
          replayed: created.replayed,
        };
      }),
  );

  server.registerTool(
    "get_design",
    {
      title: "Get design",
      description:
        "Read a revision (the head by default), the project record, and its latest build summary.",
      inputSchema: { revisionId: z.string().optional() },
      annotations: READ_ONLY,
    },
    ({ revisionId }) => guard(async () => (await project()).get(revisionId)),
  );

  server.registerTool(
    "modify_design",
    {
      title: "Modify design",
      description:
        "Save a new revision with these changes. expectedRevisionId must be the current head, or the call fails with REVISION_CONFLICT instead of overwriting another change.",
      inputSchema: {
        expectedRevisionId: z.string(),
        changes: changesSchema,
        operationId: z.string().optional(),
      },
      annotations: LOCAL_WRITE,
    },
    ({ expectedRevisionId, changes, operationId }) =>
      guard(async () =>
        (await project()).modify({
          expectedRevisionId,
          changes: changes as SpecChanges,
          ...(operationId ? { operationId } : {}),
        }),
      ),
  );

  server.registerTool(
    "build_design",
    {
      title: "Build design",
      description:
        "Compile a revision (the head by default) with the local CAD engine. Returns the build record, whose buildId is also its job ID. Identical inputs reuse the earlier build.",
      inputSchema: { revisionId: z.string().optional() },
      annotations: { ...LOCAL_WRITE, idempotentHint: true },
    },
    ({ revisionId }) => guard(async () => (await project()).build(revisionId)),
  );

  server.registerTool(
    "get_job",
    {
      title: "Get job",
      description: "Read a build record: state, summary, diagnostics.",
      inputSchema: { buildId: z.string() },
      annotations: READ_ONLY,
    },
    ({ buildId }) => guard(async () => (await project()).job(buildId)),
  );

  server.registerTool(
    "validate_design",
    {
      title: "Validate design",
      description:
        "Configuration validity for the head revision, plus every check from its latest build and which manufacturing and order gates they block. Software checks are not physical qualification.",
      inputSchema: {},
      annotations: READ_ONLY,
    },
    () => guard(async () => (await project()).validate()),
  );

  server.registerTool(
    "inspect_part",
    {
      title: "Inspect part",
      description:
        "Dimensions, material, operations, joints, and related checks for one part or part instance from the latest successful build.",
      inputSchema: { partId: z.string(), revisionId: z.string().optional() },
      annotations: READ_ONLY,
    },
    ({ partId, revisionId }) =>
      guard(async () => (await project()).inspectPart(partId, revisionId)),
  );

  server.registerTool(
    "render_design",
    {
      title: "Render design",
      description:
        "Reference to the preview GLB (metres, +Y up, node names are part instance IDs). Returns a file location, not inline binary.",
      inputSchema: { revisionId: z.string().optional() },
      annotations: READ_ONLY,
    },
    ({ revisionId }) => guard(async () => (await project()).render(revisionId)),
  );

  server.registerTool(
    "generate_bom",
    {
      title: "Generate BOM",
      description:
        "Parts and hardware quantities from the latest successful build. Null quantities are required unknowns, not zero; no prices.",
      inputSchema: { revisionId: z.string().optional() },
      annotations: READ_ONLY,
    },
    ({ revisionId }) => guard(async () => (await project()).bom(revisionId)),
  );

  server.registerTool(
    "generate_assembly_guide",
    {
      title: "Generate assembly guide",
      description:
        "The authored assembly plan with exact parts and hardware counts. Untested with an unfamiliar assembler; no rendered guide yet.",
      inputSchema: { revisionId: z.string().optional() },
      annotations: READ_ONLY,
    },
    ({ revisionId }) => guard(async () => (await project()).assemblyGuide(revisionId)),
  );

  server.registerTool(
    "export_manufacturing_package",
    {
      title: "Export manufacturing package",
      description: `Copy the latest successful build's package to a new or empty directory inside ${dir}, then re-read every file against the manifest. Reports which documents are still required.`,
      inputSchema: { destination: z.string().describe("Directory relative to the project root") },
      annotations: { ...LOCAL_WRITE, idempotentHint: false },
    },
    ({ destination }) => guard(async () => (await project()).export(destination)),
  );

  server.registerTool(
    "verify_manufacturing_package",
    {
      title: "Verify manufacturing package",
      description: `Re-read an exported package directory inside ${dir}: checks every file against manifest.json, validates canonical schemas and provenance, and re-opens STEP, DXF, GLB, BOM, hardware, and assembly files independently. Reports unqualified status and missing required documents; never certifies physical fitness.`,
      inputSchema: {
        destination: z.string().describe("Exported package directory relative to the project root"),
      },
      annotations: READ_ONLY,
    },
    ({ destination }) =>
      guard(() =>
        verifyPackageDir(projectSubdir(dir, destination), {
          ...(local.cad ? { cad: local.cad } : {}),
        }),
      ),
  );

  return server;
}
