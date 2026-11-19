#!/usr/bin/env node
// Starts the stdio MCP server: node apps/mcp/src/main.ts --project <dir>
import { parseArgs } from "node:util";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { createServer } from "./server.ts";

const USAGE = `Usage: mycuts-mcp --project <dir>

Starts the local stdio MCP server scoped to one project directory.
The directory does not need to exist yet; create_design creates it.
Generate client config with: node apps/cli/src/main.ts mcp-config <dir>
`;

let values: { project?: string; help?: boolean };
try {
  ({ values } = parseArgs({
    options: {
      project: { type: "string" },
      help: { type: "boolean", short: "h", default: false },
    },
    strict: true,
  }));
} catch (error) {
  process.stderr.write(`${(error as Error).message}\n\n${USAGE}`);
  process.exit(2);
}

if (values.help) {
  process.stdout.write(USAGE);
  process.exit(0);
}
if (!values.project) {
  process.stderr.write(USAGE);
  process.exit(2);
}

const server = createServer(values.project);
await server.connect(new StdioServerTransport());
process.stderr.write(`mycuts MCP server ready for ${values.project}\n`);
