// Generates TypeScript types and syncs bundled Python schemas from the canonical JSON Schemas (ADR-017).
//   node scripts/generate-contracts.ts          write TS types and bundled Python schemas
//   node scripts/generate-contracts.ts --check  fail if any generated/synced file has drifted
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { compile } from "json-schema-to-typescript";
import { schemaDir } from "../packages/design-schema/src/index.ts";

const outDir = fileURLToPath(
  new URL("../packages/design-schema/generated/typescript/", import.meta.url),
);
const pySchemaDir = fileURLToPath(
  new URL("../services/cad-engine/src/fabrication/protocol/_schemas/", import.meta.url),
);
const banner =
  "// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.";

const allSchemas = readdirSync(schemaDir)
  .filter((f) => f.endsWith(".schema.json"))
  .sort();
const files = allSchemas.filter((f) => f !== "common.schema.json");
const outputs = new Map<string, string>();
const titles = new Map<string, string>();
for (const file of files) {
  const schema = JSON.parse(readFileSync(join(schemaDir, file), "utf8"));
  const ts = await compile(schema, schema.title, {
    bannerComment: banner,
    additionalProperties: false,
    unreachableDefinitions: false,
    format: true,
    cwd: schemaDir,
    // Relative $refs resolve against the schema directory; nothing is fetched.
    $refOptions: { resolve: { http: false } },
  });
  outputs.set(file.replace(".schema.json", ".ts"), ts);
  titles.set(file.replace(".schema.json", ".ts"), schema.title);
}
outputs.set(
  "index.ts",
  `${banner}\n${[...titles].map(([f, t]) => `export type { ${t} } from "./${f}";`).join("\n")}\n`,
);

const pySchemas = new Map<string, string>();
for (const file of allSchemas) {
  pySchemas.set(file, readFileSync(join(schemaDir, file), "utf8").replaceAll("\r\n", "\n"));
}

if (process.argv.includes("--check")) {
  const drifted = [
    ...[...outputs]
      .filter(([f, ts]) => {
        try {
          return readFileSync(join(outDir, f), "utf8").replaceAll("\r\n", "\n") !== ts;
        } catch {
          return true;
        }
      })
      .map(([f]) => `ts:${f}`),
    ...[...pySchemas]
      .filter(([f, raw]) => {
        try {
          return readFileSync(join(pySchemaDir, f), "utf8").replaceAll("\r\n", "\n") !== raw;
        } catch {
          return true;
        }
      })
      .map(([f]) => `py:${f}`),
  ];
  if (drifted.length) {
    console.error(`Generated contracts drifted: ${drifted.join(", ")}. Run just generate.`);
    process.exit(1);
  }
} else {
  mkdirSync(pySchemaDir, { recursive: true });
  for (const [f, ts] of outputs) writeFileSync(join(outDir, f), ts);
  for (const [f, raw] of pySchemas) writeFileSync(join(pySchemaDir, f), raw);
  console.log(`Wrote ${outputs.size} TS files and synced ${pySchemas.size} bundled Python schemas`);
}
