// Fast tests for `mycuts mcp-config` and the MCP entrypoint's CLI usage flags.
import { spawnSync } from "node:child_process";
import { mkdtempSync, realpathSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { isAbsolute, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { buildMcpConfig, formatMcpConfig, tomlString } from "../src/mcp-config.ts";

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
    const outside = realpathSync(mkdtempSync(join(tmpdir(), "mycuts-outside-")));
    const relativeProject = join("nested desk", "project");
    try {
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

      const codexOut = runCli(["mcp-config", relativeProject, "--client", "codex"], {
        cwd: outside,
      });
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
      expect(badClient.stderr).toContain("--client must be json, claude, claude-code");

      const cursorOut = runCli(["mcp-config", relativeProject, "--client", "cursor"], {
        cwd: outside,
      });
      expect(cursorOut.status, cursorOut.stderr).toBe(0);
      expect(JSON.parse(cursorOut.stdout).mcpServers.mycuts.args).toEqual([
        resolve(mcpEntry),
        "--project",
        resolve(outside, relativeProject),
      ]);

      const desktopJson = runCli(
        ["mcp-config", relativeProject, "--client", "claude-desktop", "--json"],
        {
          cwd: outside,
        },
      );
      expect(desktopJson.status, desktopJson.stderr).toBe(0);
      expect(JSON.parse(desktopJson.stdout).targetPathHint).toContain("claude_desktop_config.json");

      const claudeCodeOut = runCli(["mcp-config", relativeProject, "--client", "claude-code"], {
        cwd: outside,
      });
      expect(claudeCodeOut.status, claudeCodeOut.stderr).toBe(0);
      expect(JSON.parse(claudeCodeOut.stdout).type).toBe("stdio");

      const badName = runCli(["mcp-config", relativeProject, "--name", "bad.name"], {
        cwd: outside,
      });
      expect(badName.status).toBe(2);
      expect(badName.stderr).toContain("--name must use only");
    } finally {
      rmSync(outside, { recursive: true, force: true });
    }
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

  it("resolves relative MYCUTS_PYTHON/MYCUTS_CAD_ENGINE paths and supports --portable", () => {
    const cfg = buildMcpConfig("out/my-desk", {
      portable: true,
      env: {
        MYCUTS_PYTHON: "services/cad-engine/.venv/bin/python",
        MYCUTS_CAD_ENGINE: "./services/cad-engine",
      },
    });
    expect(cfg.server.command).toBe("node");
    expect(isAbsolute(cfg.server.env?.MYCUTS_PYTHON ?? "")).toBe(true);
    expect(isAbsolute(cfg.server.env?.MYCUTS_CAD_ENGINE ?? "")).toBe(true);
    expect(cfg.server.env?.MYCUTS_PYTHON).toBe(resolve("services/cad-engine/.venv/bin/python"));
    expect(cfg.server.env?.MYCUTS_CAD_ENGINE).toBe(resolve("./services/cad-engine"));

    const cliPortable = runCli(["mcp-config", "out/my-desk", "--portable"]);
    expect(cliPortable.status, cliPortable.stderr).toBe(0);
    expect(JSON.parse(cliPortable.stdout).mcpServers.mycuts.command).toBe("node");
  });

  it("escapes TOML basic strings per RFC (C0 controls, DEL U+007F, surrogate pairs, lone surrogates)", () => {
    expect(tomlString('C:\\dir\\a"b')).toBe('"C:\\\\dir\\\\a\\"b"');
    expect(tomlString("a\bb\tc\nd\fe\rf")).toBe('"a\\bb\\tc\\nd\\fe\\rf"');
    expect(tomlString("nul\x00esc\x1bdel\x7f")).toBe('"nul\\u0000esc\\u001bdel\\u007f"');
    // Valid astral code point (surrogate pair) passes through uncorrupted
    expect(tomlString("desk-\uD83E\uDEB5-ok")).toBe('"desk-\uD83E\uDEB5-ok"');
    // Lone high and lone low UTF-16 surrogates are invalid Unicode scalar values and must be rejected
    expect(() => tomlString("bad\uD800high")).toThrow(/lone UTF-16 surrogates/);
    expect(() => tomlString("bad\uDC00low")).toThrow(/lone UTF-16 surrogates/);
  });
});
