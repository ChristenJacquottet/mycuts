#!/usr/bin/env node
// mycuts CLI: adapts arguments to the local SDK and prints results. No domain rules live here.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { parseArgs } from "node:util";
import { DomainError, type SpecChanges } from "@mycuts/domain";
import {
  LocalCadCompiler,
  LocalProject,
  templates,
  verifyPackageDir,
} from "@mycuts/fabrication-sdk";
import {
  formatBuild,
  formatDesign,
  formatExport,
  formatPart,
  formatValidation,
  formatVerify,
  type Printer,
} from "./format.ts";
import {
  buildMcpConfig,
  DEFAULT_MCP_SERVER_NAME,
  formatMcpConfig,
  MCP_SERVER_NAME_RE,
  type McpClientFormat,
} from "./mcp-config.ts";
import { openInBrowser, startViewerServer } from "./viewer-server.ts";

const USAGE = `mycuts — configure, build, inspect, and export desk designs locally.

Usage:
  mycuts templates                                 List templates and their status
  mycuts template-schema <template-id>             Show a template's parameters
  mycuts init <dir> --template <id> [edits]        Create a design project in <dir>
  mycuts configure <dir> [edits] [--expected-revision <id>]
                                                   Save a new revision with these edits
  mycuts build <dir>                               Compile the head revision
  mycuts inspect <dir> [--part <id>]               Show the design, or one part
  mycuts validate <dir>                            Show configuration and check results
  mycuts bom <dir>                                 Parts and hardware quantities
  mycuts history <dir>                             List revisions
  mycuts job <dir> <build-id>                      Show one build record
  mycuts export <dir> --output <dir>               Write the manufacturing package
  mycuts verify <package-dir> [--hashes-only]      Re-check hashes, schemas, and geometry/tables
  mycuts setup [--check]                           Verify or sync the local Python CAD engine
  mycuts view <project-or-package> [--port 8731] [--no-open]
                                                   Serve the interactive 3D & package viewer locally
  mycuts mcp-config <dir> [--client json|claude|claude-code|claude-desktop|cursor|codex] [--name <name>] [--portable]
                                                   Emit stdio MCP config with resolved paths

Edits:
  --width-mm <n>  --depth-mm <n>  --well-height-mm <n>  --running-gap-mm <n>
  --ledge-front-mm <n>  --cable-openings none|pair-60  --support-variant <name>
  --frame-top-mm <n|unknown>  --measured-thickness-mm <n|unknown>
  --cutter-diameter-mm <n>  --set <parameter>=<json>   any template parameter, e.g. --set width=900

Options:
  --json                 machine-readable output
  --hashes-only          for verify: check manifest hashes and schemas only (skip geometry round-trips)
  --operation-id <id>    make a create or edit idempotent on retry
`;

const options = {
  template: { type: "string" },
  version: { type: "string" },
  output: { type: "string" },
  part: { type: "string" },
  "expected-revision": { type: "string" },
  "operation-id": { type: "string" },
  "width-mm": { type: "string" },
  "depth-mm": { type: "string" },
  "well-height-mm": { type: "string" },
  "running-gap-mm": { type: "string" },
  "ledge-front-mm": { type: "string" },
  "cable-openings": { type: "string" },
  "support-variant": { type: "string" },
  "frame-top-mm": { type: "string" },
  "measured-thickness-mm": { type: "string" },
  "cutter-diameter-mm": { type: "string" },
  set: { type: "string", multiple: true },
  client: { type: "string" },
  name: { type: "string" },
  port: { type: "string" },
  "no-open": { type: "boolean", default: false },
  check: { type: "boolean", default: false },
  portable: { type: "boolean", default: false },
  "hashes-only": { type: "boolean", default: false },
  json: { type: "boolean", default: false },
  help: { type: "boolean", short: "h", default: false },
} as const;

class UsageError extends Error {}

function number(flag: string, raw: string): number {
  const value = Number(raw);
  if (raw.trim() === "" || !Number.isFinite(value))
    throw new UsageError(`--${flag} needs a number, got "${raw}"`);
  return value;
}

function numberOrUnknown(flag: string, raw: string): number | null {
  return raw === "unknown" ? null : number(flag, raw);
}

type Values = ReturnType<typeof parse>["values"];

function parse(argv: string[]) {
  return parseArgs({ args: argv, options, allowPositionals: true, strict: true });
}

function changesFrom(values: Values): SpecChanges {
  const parameters: Record<string, unknown> = {};
  const changes: SpecChanges = {};
  const numeric: Array<[keyof Values, string]> = [
    ["width-mm", "width"],
    ["depth-mm", "depth"],
    ["well-height-mm", "wellHeight"],
    ["running-gap-mm", "runningGap"],
    ["ledge-front-mm", "ledgeFrontFromBack"],
    ["cutter-diameter-mm", "cutterDiameterMm"],
  ];
  for (const [flag, name] of numeric) {
    const raw = values[flag];
    if (typeof raw === "string") parameters[name] = number(String(flag), raw);
  }
  if (values["cable-openings"] !== undefined) parameters.cableOpenings = values["cable-openings"];
  if (values["support-variant"] !== undefined)
    parameters.supportVariant = values["support-variant"];
  if (values["frame-top-mm"] !== undefined) {
    parameters.frame = { topHeightMm: numberOrUnknown("frame-top-mm", values["frame-top-mm"]) };
  }
  for (const entry of values.set ?? []) {
    const eq = entry.indexOf("=");
    if (eq < 1) throw new UsageError(`--set needs <parameter>=<json>, got "${entry}"`);
    const raw = entry.slice(eq + 1);
    let value: unknown;
    try {
      value = JSON.parse(raw);
    } catch {
      value = raw;
    }
    parameters[entry.slice(0, eq)] = value;
  }
  if (Object.keys(parameters).length) changes.parameters = parameters;
  if (values["measured-thickness-mm"] !== undefined) {
    changes.materialSelection = {
      stockThicknessMeasuredMm: numberOrUnknown(
        "measured-thickness-mm",
        values["measured-thickness-mm"],
      ),
    };
  }
  return changes;
}

function positional(positionals: string[], index: number, name: string): string {
  const value = positionals[index];
  if (!value) throw new UsageError(`Missing <${name}>`);
  return value;
}

async function run(argv: string[], print: Printer): Promise<number> {
  const { values, positionals } = parse(argv);
  const [command] = positionals;
  if (values.help || !command) {
    print.text(USAGE);
    return command ? 0 : 2;
  }
  const opId = values["operation-id"] ? { operationId: values["operation-id"] } : {};

  switch (command) {
    case "templates": {
      const list = templates().list();
      print.result(list, () =>
        list
          .map(
            (t) =>
              `${t.id}@${t.version}  ${t.name}\n  qualification: ${t.qualification}; orderable: no`,
          )
          .join("\n"),
      );
      return 0;
    }
    case "template-schema": {
      const schema = templates().schema(positional(positionals, 1, "template-id"), values.version);
      print.result(schema, () => JSON.stringify(schema, null, 2));
      return 0;
    }
    case "init": {
      if (!values.template) throw new UsageError("init needs --template <id>");
      const created = await LocalProject.init(positional(positionals, 1, "dir"), {
        templateId: values.template,
        ...(values.version ? { templateVersion: values.version } : {}),
        changes: changesFrom(values),
        ...opId,
      });
      print.result(
        { projectId: created.projectId, revision: created.revision, replayed: created.replayed },
        () =>
          `Created ${created.project.dir}\n  project ${created.projectId}\n  revision 1 ${created.revision.revisionId}`,
      );
      return 0;
    }
    case "configure": {
      const project = await LocalProject.open(positional(positionals, 1, "dir"));
      const changes = changesFrom(values);
      if (!Object.keys(changes).length) throw new UsageError("configure needs at least one edit");
      const expected = values["expected-revision"] ?? (await project.get()).project.headRevisionId;
      const result = await project.modify({ expectedRevisionId: expected, changes, ...opId });
      print.result(
        result,
        () =>
          `${result.replayed ? "Already saved" : "Saved"} revision ${result.revision.revisionNumber} ${result.revision.revisionId} (parent ${result.revision.parentRevisionId})`,
      );
      return 0;
    }
    case "build": {
      const project = await LocalProject.open(positional(positionals, 1, "dir"));
      print.progress("Building (the CAD engine runs locally; this takes a few seconds)...");
      const result = await project.build();
      print.result(result, () => formatBuild(result.build, result.reused));
      return result.build.state === "succeeded" ? 0 : 3;
    }
    case "inspect": {
      const project = await LocalProject.open(positional(positionals, 1, "dir"));
      if (values.part) {
        const part = await project.inspectPart(values.part);
        print.result(part, () => formatPart(part));
      } else {
        const design = await project.get();
        const bom = design.latestBuild?.state === "succeeded" ? await project.bom() : null;
        print.result({ design, bom }, () => formatDesign(design, bom));
      }
      return 0;
    }
    case "validate": {
      const project = await LocalProject.open(positional(positionals, 1, "dir"));
      const result = await project.validate();
      print.result(result, () => formatValidation(result));
      return result.configuration.ok ? 0 : 1;
    }
    case "bom": {
      const project = await LocalProject.open(positional(positionals, 1, "dir"));
      const bom = await project.bom();
      print.result(bom, () => formatDesign(null, bom));
      return 0;
    }
    case "history": {
      const project = await LocalProject.open(positional(positionals, 1, "dir"));
      const history = await project.history();
      print.result(history, () =>
        history
          .map(
            (r) =>
              `${r.revisionNumber}  ${r.revisionId}  ${r.createdAt}  parent ${r.parentRevisionId ?? "-"}`,
          )
          .join("\n"),
      );
      return 0;
    }
    case "job": {
      const project = await LocalProject.open(positional(positionals, 1, "dir"));
      const build = await project.job(positional(positionals, 2, "build-id"));
      print.result(build, () => formatBuild(build, false));
      return 0;
    }
    case "export": {
      if (!values.output) throw new UsageError("export needs --output <dir>");
      const project = await LocalProject.open(positional(positionals, 1, "dir"));
      const result = await project.export(values.output);
      print.result(result, () => formatExport(result));
      return 0;
    }
    case "verify": {
      const result = await verifyPackageDir(positional(positionals, 1, "package-dir"), {
        geometry: !values["hashes-only"],
      });
      print.result(result, () => formatVerify(result));
      return 0;
    }
    case "view": {
      const target = positional(positionals, 1, "project-or-package");
      const port = values.port !== undefined ? number("port", values.port) : 8731;
      if (!Number.isInteger(port) || port < 0 || port > 65535) {
        throw new UsageError(`--port must be an integer between 0 and 65535, got "${values.port}"`);
      }
      const handle = await startViewerServer(target, { port });
      print.result(
        { url: handle.url, port: handle.port, packageDir: handle.packageDir },
        () =>
          `mycuts viewer running at ${handle.url}\n  package: ${handle.packageDir}\n  Press Ctrl+C to stop.`,
      );
      if (!values["no-open"] && !values.json && process.stdout.isTTY) {
        openInBrowser(handle.url);
      }
      await new Promise<void>((done) => {
        const stop = () => {
          void handle.close().finally(done);
        };
        process.once("SIGINT", stop);
        process.once("SIGTERM", stop);
      });
      return 0;
    }
    case "setup": {
      let cad = new LocalCadCompiler();
      const checkCad = async () => {
        try {
          const info = await cad.describe();
          return { ok: true as const, info };
        } catch (error) {
          return { ok: false as const, error };
        }
      };
      let state = await checkCad();
      if (!state.ok && !values.check && existsSync(cad.engineDir)) {
        print.progress(
          `Setting up the Python CAD engine in ${cad.engineDir} via \`uv sync --frozen\`...`,
        );
        const synced = spawnSync("uv", ["sync", "--directory", cad.engineDir, "--frozen"], {
          stdio: "inherit",
        });
        if (synced.status !== 0) {
          throw new DomainError(
            "COMPILER_UNAVAILABLE",
            "`uv sync` failed while setting up the CAD engine. Ensure `uv` is installed (https://docs.astral.sh/uv/) or run `just setup`.",
          );
        }
        cad = new LocalCadCompiler(); // finds the environment `uv sync` just created
        state = await checkCad();
      }
      if (!state.ok) {
        if (values.check) {
          const msg = state.error instanceof Error ? state.error.message : String(state.error);
          print.result(
            { ok: false, node: process.version, engineDir: cad.engineDir, message: msg },
            () => `CAD engine not ready (Node ${process.version}):\n  ${msg}`,
          );
          return 1;
        }
        throw state.error;
      }
      const payload = {
        ok: true,
        node: process.version,
        engineDir: cad.engineDir,
        toolchain: state.info.toolchain,
        ruleSetVersion: state.info.ruleSetVersion,
      };
      print.result(payload, () => {
        const tc = state.info.toolchain as {
          compilerVersion?: string;
          python?: string;
          packages?: Record<string, string>;
        };
        return [
          `mycuts local environment is ready:`,
          `  Node.js ${process.version}`,
          `  mycuts-cad-engine ${tc.compilerVersion ?? "unknown"} (Python ${tc.python ?? "unknown"}, build123d ${tc.packages?.build123d ?? "unknown"})`,
        ].join("\n");
      });
      return 0;
    }
    case "mcp-config": {
      const allowedClients = new Set<McpClientFormat>([
        "json",
        "claude",
        "claude-code",
        "claude-desktop",
        "cursor",
        "codex",
      ]);
      const rawClient = values.client ?? "json";
      if (!allowedClients.has(rawClient as McpClientFormat)) {
        throw new UsageError(
          `--client must be json, claude, claude-code, claude-desktop, cursor, or codex, got "${rawClient}"`,
        );
      }
      const serverName = values.name ?? DEFAULT_MCP_SERVER_NAME;
      if (!MCP_SERVER_NAME_RE.test(serverName)) {
        throw new UsageError(
          `--name must use only ASCII letters, digits, hyphens, and underscores, got "${serverName}"`,
        );
      }
      const config = buildMcpConfig(positional(positionals, 1, "dir"), {
        client: rawClient as McpClientFormat,
        serverName,
        portable: values.portable,
      });
      print.result(config, () => formatMcpConfig(config));
      return 0;
    }
    default:
      throw new UsageError(`Unknown command "${command}"`);
  }
}

async function main() {
  const argv = process.argv.slice(2);
  const json = argv.includes("--json");
  const print: Printer = {
    text: (s) => process.stdout.write(`${s}\n`),
    progress: (s) => {
      if (!json) process.stderr.write(`${s}\n`);
    },
    result: (value, human) =>
      process.stdout.write(`${json ? JSON.stringify(value, null, 2) : human()}\n`),
  };
  try {
    process.exitCode = await run(argv, print);
  } catch (error) {
    if (
      error instanceof UsageError ||
      (error as NodeJS.ErrnoException).code?.startsWith?.("ERR_PARSE_ARGS")
    ) {
      process.stderr.write(`${(error as Error).message}\n\n${USAGE}`);
      process.exitCode = 2;
    } else if (error instanceof DomainError) {
      if (json) process.stdout.write(`${JSON.stringify({ error: error.toJSON() }, null, 2)}\n`);
      process.stderr.write(`Error ${error.code}: ${error.message}\n`);
      for (const issue of error.issues)
        process.stderr.write(`  - ${issue.field ?? "(design)"}: ${issue.message}\n`);
      process.exitCode = 1;
    } else {
      throw error;
    }
  }
}

await main();
