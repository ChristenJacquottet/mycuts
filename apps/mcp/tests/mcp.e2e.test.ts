// End to end through the stdio MCP server, driven by the official MCP client as an external
// agent would. The same project is then read by the CLI in a separate process: both interfaces
// see one design, because both call the same domain commands (ADR-001).
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import {
  getDefaultEnvironment,
  StdioClientTransport,
} from "@modelcontextprotocol/sdk/client/stdio.js";
import { afterAll, beforeAll, describe, expect, it } from "vitest";

const repo = fileURLToPath(new URL("../../../", import.meta.url));
const work = mkdtempSync(join(tmpdir(), "mycuts mcp "));
const dir = join(work, "desk project");
let client: Client;

async function call(name: string, args: Record<string, unknown> = {}) {
  const result = (await client.callTool({ name, arguments: args })) as {
    isError?: boolean;
    content: Array<{ type: string; text: string }>;
  };
  const body = JSON.parse(result.content[0]?.text ?? "null");
  return { isError: result.isError === true, body };
}

function cliJson(...args: string[]) {
  const done = spawnSync(
    process.execPath,
    [join(repo, "apps/cli/src/main.ts"), ...args, "--json"],
    { encoding: "utf8" },
  );
  expect(done.status, done.stderr).toBe(0);
  return JSON.parse(done.stdout);
}

beforeAll(async () => {
  const generated = spawnSync(
    process.execPath,
    [join(repo, "apps/cli/src/main.ts"), "mcp-config", dir],
    { encoding: "utf8", cwd: work },
  );
  expect(generated.status, generated.stderr).toBe(0);
  const entry = JSON.parse(generated.stdout).mcpServers.mycuts as {
    command: string;
    args: string[];
    env?: Record<string, string>;
  };

  client = new Client({ name: "mycuts-e2e", version: "0.0.0" });
  const env = {
    ...getDefaultEnvironment(),
    ...(entry.env ?? {}),
  };
  await client.connect(
    new StdioClientTransport({
      command: entry.command,
      args: entry.args,
      env,
      stderr: "pipe",
    }),
  );
});

afterAll(async () => {
  await client?.close();
});

describe("stdio MCP workflow", () => {
  it("advertises the local design tools and no general execution tool", async () => {
    const { tools } = await client.listTools();
    expect(tools.map((t) => t.name).sort()).toEqual([
      "build_design",
      "create_design",
      "export_manufacturing_package",
      "generate_assembly_guide",
      "generate_bom",
      "get_design",
      "get_job",
      "get_template_schema",
      "inspect_part",
      "list_templates",
      "modify_design",
      "render_design",
      "validate_design",
      "verify_manufacturing_package",
    ]);
    expect(tools.find((t) => t.name === "inspect_part")?.annotations?.readOnlyHint).toBe(true);
    expect(
      tools.find((t) => t.name === "verify_manufacturing_package")?.annotations?.readOnlyHint,
    ).toBe(true);
  });

  it("creates, edits, builds, inspects, and exports the same project the CLI reads", async () => {
    const templates = await call("list_templates");
    expect(templates.body[0]).toMatchObject({
      id: "desk.plywood.fixed.v1",
      qualification: "unqualified",
      orderable: false,
    });

    const created = await call("create_design", {
      templateId: "desk.plywood.fixed.v1",
      operationId: "op-mcp-create",
    });
    expect(created.isError).toBe(false);
    const again = await call("create_design", {
      templateId: "desk.plywood.fixed.v1",
      operationId: "op-mcp-create",
    });
    expect(again.body.replayed).toBe(true);
    const head = created.body.revision.revisionId;

    const invalid = await call("modify_design", {
      expectedRevisionId: head,
      changes: { parameters: { supportVariant: "self-supporting" } },
    });
    expect(invalid.isError).toBe(true);
    expect(invalid.body.error.code).toBe("UNSUPPORTED_CONFIGURATION");
    expect(invalid.body.error.issues[0].field).toBe("parameters.supportVariant");

    const modified = await call("modify_design", {
      expectedRevisionId: head,
      changes: { parameters: { depth: 640, frame: { topHeightMm: 712 } } },
      operationId: "op-mcp-depth",
    });
    expect(modified.body.revision.revisionNumber).toBe(2);
    const conflict = await call("modify_design", {
      expectedRevisionId: head,
      changes: { parameters: { depth: 630 } },
    });
    expect(conflict.body.error.code).toBe("REVISION_CONFLICT");

    const built = await call("build_design");
    expect(built.body.build.state).toBe("succeeded");
    const job = await call("get_job", { buildId: built.body.build.buildId });
    expect(job.body).toEqual(built.body.build);

    const validation = await call("validate_design");
    expect(
      validation.body.checks.find((c: any) => c.checkId === "support.work-surface-height").observed,
    ).toBe(730);
    const side = await call("inspect_part", { partId: "side-left" });
    expect(side.body.part.nominalSizeMm).toEqual({ length: 622, width: 125, thickness: 18 });
    const render = await call("render_design");
    expect(render.body.artifact).toMatchObject({
      path: "preview/assembly.glb",
      units: "m",
      upAxis: "+Y",
    });
    const guide = await call("generate_assembly_guide");
    expect(guide.body.assemblyPlan.steps.map((s: any) => s.stepId)).toContain("step.attach-frame");

    const bom = await call("generate_bom");
    const cli = cliJson("bom", dir);
    expect(cli).toEqual(bom.body);

    const outside = await call("export_manufacturing_package", {
      destination: join(work, "elsewhere"),
    });
    expect(outside.body.error.code).toBe("EXPORT_DESTINATION_INVALID");
    const exported = await call("export_manufacturing_package", { destination: "export" });
    expect(exported.isError).toBe(false);
    expect(cliJson("verify", join(dir, "export")).manifestSha256).toBe(
      exported.body.manifestSha256,
    );

    const verifyOutside = await call("verify_manufacturing_package", {
      destination: join(work, "elsewhere"),
    });
    expect(verifyOutside.isError).toBe(true);
    expect(verifyOutside.body.error.code).toBe("EXPORT_DESTINATION_INVALID");

    const verifySelf = await call("verify_manufacturing_package", { destination: "." });
    expect(verifySelf.isError).toBe(true);
    expect(verifySelf.body.error.code).toBe("EXPORT_DESTINATION_INVALID");

    const verified = await call("verify_manufacturing_package", { destination: "export" });
    expect(verified.isError).toBe(false);
    expect(verified.body).toMatchObject({
      manifestSha256: exported.body.manifestSha256,
      qualification: "unqualified",
      orderable: false,
      completeness: "incomplete-development-package",
      geometryVerified: true,
    });
    expect(verified.body.checks.length).toBeGreaterThanOrEqual(6);
    expect(verified.body.checks.every((c: any) => c.status === "pass")).toBe(true);

    // Corruption check via MCP: byte tamper caught by manifest hash, and re-hashed semantic
    // tamper still caught by independent CAD round-trip verification.
    const exportedDxf = join(dir, "export", "parts", "floor.dxf");
    writeFileSync(exportedDxf, readFileSync(exportedDxf, "utf8").replace("1614", "1615"));
    const hashTampered = await call("verify_manufacturing_package", { destination: "export" });
    expect(hashTampered.isError).toBe(true);
    expect(hashTampered.body.error.code).toBe("ARTIFACT_INTEGRITY");

    const manifestPath = join(dir, "export", "manifest.json");
    const manifest = JSON.parse(readFileSync(manifestPath, "utf8"));
    const floorEntry = manifest.artifacts.find((a: any) => a.path === "parts/floor.dxf");
    const tamperedBytes = readFileSync(exportedDxf);
    floorEntry.bytes = tamperedBytes.byteLength;
    floorEntry.sha256 = createHash("sha256").update(tamperedBytes).digest("hex");
    writeFileSync(manifestPath, JSON.stringify(manifest, null, 2));
    const semanticTampered = await call("verify_manufacturing_package", { destination: "export" });
    expect(semanticTampered.isError).toBe(true);
    expect(semanticTampered.body.error.code).toBe("ARTIFACT_INTEGRITY");
    expect(
      semanticTampered.body.error.issues.some((i: any) => i.field === "export.dxf-roundtrip"),
    ).toBe(true);
  });
});
