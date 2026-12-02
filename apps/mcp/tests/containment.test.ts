// Fast unit tests for MCP projectSubdir containment against symlinks and Windows junctions.
import { mkdirSync, mkdtempSync, rmSync, symlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterAll, describe, expect, it } from "vitest";
import { projectSubdir } from "../src/server.ts";

describe("MCP projectSubdir containment", () => {
  const work = mkdtempSync(join(tmpdir(), "mycuts-mcp-contain-"));
  const root = join(work, "proj");
  const outside = join(work, "outside");

  mkdirSync(root, { recursive: true });
  mkdirSync(outside, { recursive: true });
  symlinkSync(outside, join(root, "link-out"), process.platform === "win32" ? "junction" : "dir");

  afterAll(() => {
    rmSync(work, { recursive: true, force: true });
  });

  it("blocks existing and non-existent paths traversing a symlink/junction outside the project root", () => {
    expect(projectSubdir(root, "export/pkg")).toBe(join(root, "export", "pkg"));
    expect(() => projectSubdir(root, "link-out")).toThrow(/must be inside/);
    expect(() => projectSubdir(root, "link-out/sub/pkg")).toThrow(/must be inside/);
    expect(() => projectSubdir(root, ".")).toThrow(/must be inside/);
    expect(() => projectSubdir(root, "../outside")).toThrow(/must be inside/);
  });
});
