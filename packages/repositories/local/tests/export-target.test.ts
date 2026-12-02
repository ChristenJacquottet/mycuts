// Regression tests for symlink/junction containment in LocalExportTarget and resolveContainedSubdir.
import { mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { DomainError } from "@mycuts/domain";
import { afterAll, describe, expect, it } from "vitest";
import { LocalExportTarget, resolveContainedSubdir } from "../src/index.ts";

describe("export containment hardening (symlink/junction escape prevention)", () => {
  const work = mkdtempSync(join(tmpdir(), "mycuts-containment-"));
  const root = join(work, "project");
  const outside = join(work, "outside");
  const linkInside = join(root, "escape-link");

  mkdirSync(root, { recursive: true });
  mkdirSync(outside, { recursive: true });
  symlinkSync(outside, linkInside, process.platform === "win32" ? "junction" : "dir");

  afterAll(() => {
    rmSync(work, { recursive: true, force: true });
  });

  it("allows normal subdirectories inside the project root (existing and not-yet-created)", () => {
    const nested = resolveContainedSubdir(root, "exports/pkg-1");
    expect(nested).toBe(join(root, "exports", "pkg-1"));
  });

  it("rejects root itself, lexical parent traversal, and sibling prefix spoofing", () => {
    for (const bad of [".", "..", "../outside", `../project-sibling`, outside]) {
      expect(() => resolveContainedSubdir(root, bad)).toThrow(DomainError);
      try {
        resolveContainedSubdir(root, bad);
      } catch (error) {
        expect((error as DomainError).code).toBe("EXPORT_DESTINATION_INVALID");
      }
    }
  });

  it("rejects an existing directory symlink/junction pointing outside the project root", async () => {
    expect(() => resolveContainedSubdir(root, "escape-link")).toThrow(DomainError);

    const target = new LocalExportTarget({ allowedRoot: root, baseDir: root });
    await expect(
      target.deliver("escape-link", [{ path: "a.txt", bytes: new Uint8Array([1]) }]),
    ).rejects.toMatchObject({ code: "EXPORT_DESTINATION_INVALID" });
  });

  it("rejects a non-existent leaf path beneath a symlink/junction pointing outside the root", async () => {
    expect(() => resolveContainedSubdir(root, "escape-link/new-package")).toThrow(DomainError);
    expect(() => resolveContainedSubdir(root, "escape-link/deep/nested/pkg")).toThrow(DomainError);

    const target = new LocalExportTarget({ allowedRoot: root, baseDir: root });
    await expect(
      target.deliver("escape-link/new-package", [{ path: "a.txt", bytes: new Uint8Array([1]) }]),
    ).rejects.toMatchObject({ code: "EXPORT_DESTINATION_INVALID" });
    writeFileSync(join(outside, "secret.txt"), "secret");
    await expect(target.readBack("escape-link", "secret.txt")).rejects.toMatchObject({
      code: "EXPORT_DESTINATION_INVALID",
    });
  });
});
