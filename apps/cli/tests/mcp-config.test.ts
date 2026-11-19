// Fast tests for `mycuts mcp-config` and the MCP entrypoint's CLI usage flags.
import { spawnSync } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { isAbsolute, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { buildMcpConfig, formatMcpConfig } from "../src/mcp-config.ts";

const repo = fileURLToPath(new URL("../../../", import.meta.url));
const cli = join(repo, "apps/cli/src/main.ts");
const mcpEntry = join(repo, "apps/mcp/src/main.ts");

function runCli(args: string[], opts: { cwd?: string; env?: NodeJS.ProcessEnv } = {}) {
  return spawnSync(process.execPath, [cli, ...args], {
    encoding: "utf8",
    cwd: opts.cwd ?? repo,
    env: opts.env ?? process.env,
  });
}

describe("mcp-config", () => {
  it("resolves absolute paths and formats json, claude, and codex configs cleanly", () => {
    const project = join(tmpdir(), "mycuts cfg space", "my desk");
    const env = {
      MYCUTS_PYTHON: "C:\\custom\\python.exe",
      MYCUTS_CAD_ENGINE: "C:\\custom\\cad-engine",
    };

    const jsonCfg = buildMcpConfig(project, {
      client: "json",
      serverName: "mycuts-desk",
      nodePath: "C:\\Program Files\\nodejs\\node.exe",
      entryPath: mcpEntry,
      env,
    });
    expect(isAbsolute(jsonCfg.projectDir)).toBe(true);
    expect(isAbsolute(jsonCfg.entry)).toBe(true);
    expect(JSON.parse(formatMcpConfig(jsonCfg))).toEqual({
      mcpServers: {
        "mycuts-desk": {
          command: "C:\\Program Files\\nodejs\\node.exe",
          args: [resolve(mcpEntry), "--project", resolve(project)],
          env,
        },
      },
    });

    const claudeCfg = buildMcpConfig(project, {
      client: "claude",
      nodePath: "C:\\Program Files\\nodejs\\node.exe",
      entryPath: mcpEntry,
      env: {},
    });
    expect(JSON.parse(formatMcpConfig(claudeCfg))).toEqual({
      type: "stdio",
      command: "C:\\Program Files\\nodejs\\node.exe",
      args: [resolve(mcpEntry), "--project", resolve(project)],
    });

    const codexCfg = buildMcpConfig(project, {
      client: "codex",
      serverName: "mycuts_local",
      nodePath: "C:\\Program Files\\nodejs\\node.exe",
      entryPath: mcpEntry,
      env,
    });
    const toml = formatMcpConfig(codexCfg);
    expect(toml).toContain("[mcp_servers.mycuts_local]");
    expect(toml).toContain(`command = ${JSON.stringify("C:\\Program Files\\nodejs\\node.exe")}`);
    expect(toml).toContain(
      `args = [${JSON.stringify(resolve(mcpEntry))}, "--project", ${JSON.stringify(resolve(project))}]`,
    );
    expect(toml).toContain("[mcp_servers.mycuts_local.env]");
    expect(toml).toContain(`MYCUTS_PYTHON = ${JSON.stringify(env.MYCUTS_PYTHON)}`);
  });

  it("works from an external working directory via the CLI and validates options", () => {
    const outside = mkdtempSync(join(tmpdir(), "mycuts-outside-"));
    const relativeProject = join("nested desk", "project");

    const jsonOut = runCli(["mcp-config", relativeProject], { cwd: outside });
    expect(jsonOut.status, jsonOut.stderr).toBe(0);
    const parsed = JSON.parse(jsonOut.stdout);
    expect(parsed.mcpServers.mycuts.command).toBe(process.execPath);
    expect(parsed.mcpServers.mycuts.args).toEqual([
      resolve(mcpEntry),
      "--project",
      resolve(outside, relativeProject),
    ]);

    const claudeOut = runCli(["mcp-config", relativeProject, "--client", "claude"], {
      cwd: outside,
    });
    expect(claudeOut.status, claudeOut.stderr).toBe(0);
    expect(JSON.parse(claudeOut.stdout)).toMatchObject({
      type: "stdio",
      command: process.execPath,
      args: [resolve(mcpEntry), "--project", resolve(outside, relativeProject)],
    });

    const codexOut = runCli(["mcp-config", relativeProject, "--client", "codex"], { cwd: outside });
    expect(codexOut.status, codexOut.stderr).toBe(0);
    expect(codexOut.stdout).toContain("[mcp_servers.mycuts]");

    const structured = runCli(["mcp-config", relativeProject, "--json"], { cwd: outside });
    expect(structured.status, structured.stderr).toBe(0);
    expect(JSON.parse(structured.stdout)).toMatchObject({
      client: "json",
      serverName: "mycuts",
      projectDir: resolve(outside, relativeProject),
      entry: resolve(mcpEntry),
    });

    const badClient = runCli(["mcp-config", relativeProject, "--client", "unknown"], {
      cwd: outside,
    });
    expect(badClient.status).toBe(2);
    expect(badClient.stderr).toContain("--client must be json, claude, or codex");

    const badName = runCli(["mcp-config", relativeProject, "--name", "bad.name"], { cwd: outside });
    expect(badName.status).toBe(2);
    expect(badName.stderr).toContain("--name must use only");
  });

  it("handles --help and invalid flags cleanly in apps/mcp/src/main.ts", () => {
    const help = spawnSync(process.execPath, [mcpEntry, "--help"], { encoding: "utf8" });
    expect(help.status).toBe(0);
    expect(help.stdout).toContain("Usage: mycuts-mcp --project <dir>");

    const missing = spawnSync(process.execPath, [mcpEntry], { encoding: "utf8" });
    expect(missing.status).toBe(2);
    expect(missing.stderr).toContain("Usage: mycuts-mcp --project <dir>");

    const unknown = spawnSync(process.execPath, [mcpEntry, "--bogus"], { encoding: "utf8" });
    expect(unknown.status).toBe(2);
    expect(unknown.stderr).toContain("Usage: mycuts-mcp --project <dir>");
  });
});
