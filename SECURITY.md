# Security Policy

## Scope

mycuts runs locally via CLI and stdio MCP. Security-sensitive boundaries include:

- **Filesystem containment:** MCP server operations (`export_manufacturing_package`, `verify_manufacturing_package`) and local repository/viewer file reads must remain strictly confined to their configured project or package root, including across symlinks and Windows directory junctions.
- **Package integrity:** Exported manufacturing packages are hash-verified against `manifest.json`, validated against canonical JSON Schemas, and independently re-opened through the CAD engine (`STEP`, `DXF`, `GLB`, `BOM`, `hardware`, `assembly`, `drawings`) to detect tampering.
- **Subprocess and config safety:** Generated MCP configurations (`mycuts mcp-config`) must escape paths and control characters safely (JSON and RFC-compliant TOML) and never execute untrusted code.

## Supported versions

| Version | Supported |
| --- | --- |
| `0.1.x` / `main` | Yes |

## Reporting a vulnerability

Please do **not** open a public GitHub issue for security vulnerabilities.

Instead, report vulnerabilities privately through GitHub Security Advisories (the **Security -> Advisories -> Report a vulnerability** flow on the repository) or by contacting the repository maintainers directly. Include:

- A clear description of the issue and affected component (`apps/mcp`, `apps/cli`, `packages/*`, or `services/cad-engine`).
- Minimal reproduction steps or a proof-of-concept test case.
- The operating system, Node.js version, and Python version.

We aim to acknowledge reports within 5 business days and coordinate a fix and disclosure timeline with the reporter.
