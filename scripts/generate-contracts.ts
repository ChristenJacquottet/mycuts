// Generates TypeScript types from the canonical JSON Schemas (ADR-017).
//   node scripts/generate-contracts.ts          write packages/design-schema/generated/typescript
//   node scripts/generate-contracts.ts --check  fail if the committed files have drifted
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { compile } from "json-schema-to-typescript";
import { schemaDir } from "../packages/design-schema/src/index.ts";

const outDir = fileURLToPath(
  new URL("../packages/design-schema/generated/typescript/", import.meta.url),
);
const banner =
  "// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.";

const files = readdirSync(schemaDir).filter(
  (f) => f.endsWith(".schema.json") && f !== "common.schema.json",
);
const outputs = new Map<string, string>();
const titles = new Map<string, string>();
for (const file of files.sort()) {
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

if (process.argv.includes("--check")) {
  const drifted = [...outputs].filter(([f, ts]) => {
    try {
      return readFileSync(join(outDir, f), "utf8").replaceAll("\r\n", "\n") !== ts;
    } catch {
      return true;
    }
  });
  if (drifted.length) {
    console.error(
      `Generated contracts drifted: ${drifted.map(([f]) => f).join(", ")}. Run just generate.`,
    );
    process.exit(1);
  }
} else {
  for (const [f, ts] of outputs) writeFileSync(join(outDir, f), ts);
  console.log(`Wrote ${outputs.size} files to ${outDir}`);
}
