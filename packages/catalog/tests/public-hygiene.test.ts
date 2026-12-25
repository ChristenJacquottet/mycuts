// Repository-wide public hygiene checks: prevent internal paths, hostnames, and test-trial labels
// from leaking into tracked files, and verify every catalog template declares an explicit license.
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { FileCatalog } from "../src/index.ts";

const repoRoot = fileURLToPath(new URL("../../../", import.meta.url));

// Constructed dynamically so this test file itself does not contain the forbidden literals verbatim.
const FORBIDDEN_PATTERNS: Array<{ label: string; re: RegExp }> = [
  { label: "internal orca first-use path", re: new RegExp(`orca/${"first-use"}`, "i") },
  { label: "internal orca councils path", re: new RegExp(`orca/${"councils"}`, "i") },
  { label: "Windows workstation name", re: /\bdesktop-(?=[a-z]*\d)[a-z\d]{7}\b/i },
  { label: "home folder path", re: /(?:c:[\\/]+users[\\/]+|\/Users\/|\/home\/)[a-z\d]/i },
  {
    label: "email address",
    re: /[\w.+-]+@(?!example\.|(?:[\w-]+\.)*noreply\.)(?:[a-z\d-]+\.)+(?:com|net|org|io|co|dev)\b/i,
  },
  { label: "private feature branch name", re: new RegExp(`windows-mcp-${"first-use"}`, "i") },
  { label: "internal trial model label (Sonnet)", re: new RegExp(`Sonnet\\s+${"5\\.5"}`) },
  { label: "internal trial model label (Codex)", re: new RegExp(`Codex\\s+${"Terra"}`) },
];

const TEXT_EXTENSIONS = new Set([
  ".md",
  ".txt",
  ".json",
  ".ts",
  ".tsx",
  ".css",
  ".js",
  ".py",
  ".yml",
  ".yaml",
  ".toml",
  ".svg",
  ".html",
  ".csv",
]);

describe("public repository hygiene", () => {
  it("contains no internal workstation paths, hostnames, or trial labels in tracked text files", () => {
    const tracked = execFileSync("git", ["ls-files"], { cwd: repoRoot, encoding: "utf8" })
      .split(/\r?\n/)
      .filter(Boolean);

    const hits: string[] = [];
    for (const rel of tracked) {
      if (rel === "packages/catalog/tests/public-hygiene.test.ts") continue;
      const dot = rel.lastIndexOf(".");
      const ext = dot >= 0 ? rel.slice(dot).toLowerCase() : "";
      const isNamedText = [
        "justfile",
        "Dockerfile",
        "LICENSE",
        "LICENSE-HARDWARE",
        "NOTICE",
      ].includes(rel);
      if (!TEXT_EXTENSIONS.has(ext) && !isNamedText) continue;
      const fullPath = join(repoRoot, rel);
      if (!existsSync(fullPath)) continue;
      const content = readFileSync(fullPath, "utf8");
      for (const { label, re } of FORBIDDEN_PATTERNS) {
        if (re.test(content)) hits.push(`${rel}: matched ${label}`);
      }
    }
    expect(hits).toEqual([]);
  });

  it("declares an explicit open hardware license and honest qualification on every template", () => {
    const catalog = new FileCatalog();
    for (const id of catalog.templateIds()) {
      const manifest = catalog.template(id);
      expect(manifest.license, `${id} must declare a license`).toBe("CERN-OHL-P-2.0");
      expect(manifest.qualification.status).toBe("unqualified");
      expect(manifest.qualification.orderableParameterDomain).toEqual({});
    }
    const hwLicense = readFileSync(join(repoRoot, "LICENSE-HARDWARE"), "utf8");
    expect(hwLicense).toContain("CERN Open Hardware Licence Version 2 - Permissive");
  });
});
