// Generates platform-resolved stdio MCP server configuration for local coding-agent clients.
// Paths are resolved absolutely so the config works regardless of the client's working directory
// and escapes Windows backslashes and spaces safely.
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";

export type McpClientFormat =
  | "json"
  | "claude"
  | "claude-code"
  | "claude-desktop"
  | "cursor"
  | "codex";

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
  targetPathHint?: string;
  server: McpServerConfig;
  mcpServers: Record<string, Omit<McpServerConfig, "type">>;
  toml: string;
}

export interface BuildMcpConfigOptions {
  client?: McpClientFormat;
  serverName?: string;
  nodePath?: string;
  /** Emit portable `"node"` instead of `process.execPath` when generating team-shared configs. */
  portable?: boolean;
  entryPath?: string;
  env?: NodeJS.ProcessEnv;
}

export const DEFAULT_MCP_SERVER_NAME = "mycuts";
export const MCP_SERVER_NAME_RE = /^[A-Za-z0-9_-]+$/;

const defaultEntryExt = import.meta.url.endsWith(".js") ? "js" : "ts";
const defaultEntryPath = fileURLToPath(
  new URL(`../../mcp/src/main.${defaultEntryExt}`, import.meta.url),
);

function resolveEnvPath(value: string): string {
  // Preserve Windows drive/UNC paths unchanged even when unit-tested on POSIX hosts.
  if (/^[A-Za-z]:[\\/]/.test(value) || value.startsWith("\\\\")) return value;
  return resolve(value);
}

function forwardedEnv(source: NodeJS.ProcessEnv): Record<string, string> | undefined {
  const out: Record<string, string> = {};
  for (const key of ["MYCUTS_PYTHON", "MYCUTS_CAD_ENGINE"] as const) {
    const value = source[key];
    if (typeof value === "string" && value.trim().length > 0) {
      out[key] = resolveEnvPath(value);
    }
  }
  return Object.keys(out).length ? out : undefined;
}

/**
 * RFC-compliant TOML v1.0.0 basic-string serializer: escapes quotes, backslashes, C0 controls
 * (`U+0000`–`U+001F`), and DEL (`U+007F`), preserves valid surrogate pairs, and rejects lone
 * UTF-16 surrogates (which are not Unicode scalar values).
 */
export function tomlString(value: string): string {
  let out = '"';
  for (let i = 0; i < value.length; i++) {
    const code = value.charCodeAt(i);
    if (code >= 0xd800 && code <= 0xdbff) {
      const next = i + 1 < value.length ? value.charCodeAt(i + 1) : 0;
      if (next >= 0xdc00 && next <= 0xdfff) {
        out += value.slice(i, i + 2);
        i += 1;
        continue;
      }
      throw new Error("TOML basic strings cannot contain lone UTF-16 surrogates");
    }
    if (code >= 0xdc00 && code <= 0xdfff) {
      throw new Error("TOML basic strings cannot contain lone UTF-16 surrogates");
    }
    switch (code) {
      case 0x08:
        out += "\\b";
        break;
      case 0x09:
        out += "\\t";
        break;
      case 0x0a:
        out += "\\n";
        break;
      case 0x0c:
        out += "\\f";
        break;
      case 0x0d:
        out += "\\r";
        break;
      case 0x22:
        out += '\\"';
        break;
      case 0x5c:
        out += "\\\\";
        break;
      default:
        if (code <= 0x1f || code === 0x7f) {
          out += `\\u${code.toString(16).padStart(4, "0")}`;
        } else {
          out += value.charAt(i);
        }
    }
  }
  return `${out}"`;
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

function targetPathHint(client: McpClientFormat): string | undefined {
  switch (client) {
    case "cursor":
      return ".cursor/mcp.json";
    case "claude-desktop":
      return process.platform === "win32"
        ? "%APPDATA%\\Claude\\claude_desktop_config.json"
        : "~/Library/Application Support/Claude/claude_desktop_config.json";
    case "codex":
      return "~/.codex/config.toml";
    default:
      return undefined;
  }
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
  const command = options.nodePath ?? (options.portable ? "node" : process.execPath);
  const env = forwardedEnv(options.env ?? process.env);
  const args = [entry, "--project", projectDir];
  const base: Omit<McpServerConfig, "type"> = {
    command,
    args,
    ...(env ? { env } : {}),
  };
  const server: McpServerConfig = { type: "stdio", ...base };
  const hint = targetPathHint(client);
  return {
    client,
    serverName,
    projectDir,
    entry,
    ...(hint ? { targetPathHint: hint } : {}),
    server,
    mcpServers: { [serverName]: base },
    toml: formatCodexToml(serverName, server),
  };
}

export function formatMcpConfig(config: McpConfigResult): string {
  switch (config.client) {
    case "json":
    case "cursor":
    case "claude-desktop":
      return JSON.stringify({ mcpServers: config.mcpServers }, null, 2);
    case "claude":
    case "claude-code":
      return JSON.stringify(config.server, null, 2);
    case "codex":
      return config.toml;
  }
}
