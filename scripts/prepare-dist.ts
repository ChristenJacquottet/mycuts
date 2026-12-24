// Finalizes compiled dist/ output for standalone unscoped `mycuts` npm packaging:
// copies canonical JSON Schemas and catalog assets alongside compiled JS and rewrites
// internal `@mycuts/*` workspace specifiers to relative ESM paths.
import {
  cpSync,
  existsSync,
  readdirSync,
  readFileSync,
  rmSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { dirname, join, posix, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

const repoRoot = fileURLToPath(new URL("../", import.meta.url));
const distRoot = join(repoRoot, "dist");

const WORKSPACE_TARGETS: Record<string, string> = {
  "@mycuts/design-schema": join(distRoot, "packages/design-schema/src/index.js"),
  "@mycuts/design-schema/types": join(
    distRoot,
    "packages/design-schema/generated/typescript/index.js",
  ),
  "@mycuts/catalog": join(distRoot, "packages/catalog/src/index.js"),
  "@mycuts/domain": join(distRoot, "packages/domain/src/index.js"),
  "@mycuts/repository-local": join(distRoot, "packages/repositories/local/src/index.js"),
  "@mycuts/fabrication-sdk": join(distRoot, "packages/fabrication-sdk/src/index.js"),
};

function walkJsFiles(dir: string, out: string[] = []): string[] {
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    const info = statSync(full);
    if (info.isDirectory()) walkJsFiles(full, out);
    else if (entry.endsWith(".js")) out.push(full);
  }
  return out;
}

function toRelativeSpecifier(fromFile: string, toFile: string): string {
  const rel = relative(dirname(fromFile), toFile).split(sep).join(posix.sep);
  return rel.startsWith(".") ? rel : `./${rel}`;
}

// Before compiling (`--clean`): drop earlier output, so files deleted from the source are not
// published. Everything else in dist/, such as wheels and media, is left alone.
if (process.argv.includes("--clean")) {
  for (const generated of ["apps", "packages"]) {
    rmSync(join(distRoot, generated), { recursive: true, force: true });
  }
  process.exit();
}

// 0. Remove any nested `.gitignore` dropped by `uv build --out-dir dist` so `npm pack`
// includes compiled files listed in package.json `files` (root `.gitignore` already ignores `/dist/`).
const nestedGitignore = join(distRoot, ".gitignore");
if (existsSync(nestedGitignore)) rmSync(nestedGitignore);

// 1. Copy runtime JSON Schemas and catalog data next to compiled JS modules.
cpSync(
  join(repoRoot, "packages/design-schema/schemas"),
  join(distRoot, "packages/design-schema/schemas"),
  { recursive: true },
);
for (const subdir of ["templates", "materials", "hardware"]) {
  cpSync(join(repoRoot, "packages/catalog", subdir), join(distRoot, "packages/catalog", subdir), {
    recursive: true,
  });
}

// 2. Rewrite internal workspace specifiers so `dist/apps/{cli,mcp}/src/main.js` run standalone.
const specPattern = /(["'])(@mycuts\/[a-z0-9-]+(?:\/[a-z0-9-]+)?)\1/g;
let rewrittenFiles = 0;
for (const file of walkJsFiles(distRoot)) {
  const source = readFileSync(file, "utf8");
  const updated = source.replace(specPattern, (match, quote: string, spec: string) => {
    const target = WORKSPACE_TARGETS[spec];
    if (!target) return match;
    return `${quote}${toRelativeSpecifier(file, target)}${quote}`;
  });
  if (updated !== source) {
    writeFileSync(file, updated, "utf8");
    rewrittenFiles += 1;
  }
}

console.log(`Prepared dist/ assets and rewrote workspace imports in ${rewrittenFiles} files`);
