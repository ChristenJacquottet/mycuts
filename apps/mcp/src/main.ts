#!/usr/bin/env node
// Starts the stdio MCP server: node apps/mcp/src/main.ts --project <dir>
import { parseArgs } from "node:util";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { createServer } from "./server.ts";

const { values } = parseArgs({ options: { project: { type: "string" } }, strict: true });
if (!values.project) {
  process.stderr.write("Usage: mycuts-mcp --project <dir>\n");
  process.exit(2);
}

const server = createServer(values.project);
await server.connect(new StdioServerTransport());
process.stderr.write(`mycuts MCP server ready for ${values.project}\n`);
