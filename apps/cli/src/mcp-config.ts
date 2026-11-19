// Generates platform-resolved stdio MCP server configuration for local coding-agent clients.
// Paths are resolved absolutely so the config works regardless of the client's working directory
// and escapes Windows backslashes and spaces safely.
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

export type McpClientFormat = "json" | "claude" | "codex";

export interface McpServerConfig {
  type: "stdio";
  command: string;
  args: string[];
  env?: Record<string, string>;
}

export interface McpConfigResult {
  client: McpClientFormat;
  serverName: string;
  projectDir: string;
  entry: string;
  server: McpServerConfig;
  mcpServers: Record<string, Omit<McpServerConfig, "type">>;
  toml: string;
}

export interface BuildMcpConfigOptions {
  client?: McpClientFormat;
  serverName?: string;
  nodePath?: string;
  entryPath?: string;
  env?: NodeJS.ProcessEnv;
}

export const DEFAULT_MCP_SERVER_NAME = "mycuts";
export const MCP_SERVER_NAME_RE = /^[A-Za-z0-9_-]+$/;

const defaultEntryPath = fileURLToPath(new URL("../../mcp/src/main.ts", import.meta.url));

function forwardedEnv(source: NodeJS.ProcessEnv): Record<string, string> | undefined {
  const out: Record<string, string> = {};
  for (const key of ["MYCUTS_PYTHON", "MYCUTS_CAD_ENGINE"] as const) {
    const value = source[key];
    if (typeof value === "string" && value.length > 0) out[key] = value;
  }
  return Object.keys(out).length ? out : undefined;
}

function tomlString(value: string): string {
  // JSON double-quoted escaping is valid TOML basic-string syntax for paths, spaces, and quotes.
  return JSON.stringify(value);
}

function formatCodexToml(serverName: string, server: McpServerConfig): string {
  const lines = [
    `[mcp_servers.${serverName}]`,
    `command = ${tomlString(server.command)}`,
    `args = [${server.args.map(tomlString).join(", ")}]`,
  ];
  if (server.env && Object.keys(server.env).length > 0) {
    lines.push("", `[mcp_servers.${serverName}.env]`);
    for (const [key, value] of Object.entries(server.env)) {
      lines.push(`${key} = ${tomlString(value)}`);
    }
  }
  return lines.join("\n");
}

export function buildMcpConfig(dir: string, options: BuildMcpConfigOptions = {}): McpConfigResult {
  const client = options.client ?? "json";
  const serverName = options.serverName ?? DEFAULT_MCP_SERVER_NAME;
  if (!MCP_SERVER_NAME_RE.test(serverName)) {
    throw new Error(
      `Invalid MCP server name "${serverName}": use only ASCII letters, digits, hyphens, and underscores`,
    );
  }
  const projectDir = resolve(dir);
  const entry = resolve(options.entryPath ?? defaultEntryPath);
  const command = options.nodePath ?? process.execPath;
  const env = forwardedEnv(options.env ?? process.env);
  const args = [entry, "--project", projectDir];
  const base: Omit<McpServerConfig, "type"> = {
    command,
    args,
    ...(env ? { env } : {}),
  };
  const server: McpServerConfig = { type: "stdio", ...base };
  return {
    client,
    serverName,
    projectDir,
    entry,
    server,
    mcpServers: { [serverName]: base },
    toml: formatCodexToml(serverName, server),
  };
}

export function formatMcpConfig(config: McpConfigResult): string {
  switch (config.client) {
    case "json":
      return JSON.stringify({ mcpServers: config.mcpServers }, null, 2);
    case "claude":
      return JSON.stringify(config.server, null, 2);
    case "codex":
      return config.toml;
  }
}
