// Fast tests for the local loopback package viewer server (`mycuts view`) and containment.
import { mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import vm from "node:vm";
import { afterAll, describe, expect, it } from "vitest";
import { startViewerServer } from "../src/viewer-server.ts";

describe("mycuts view loopback HTTP server", () => {
  const work = mkdtempSync(join(tmpdir(), "mycuts-viewer-"));
  const pkg = join(work, "pkg");
  const outside = join(work, "outside");

  mkdirSync(join(pkg, "preview"), { recursive: true });
  mkdirSync(outside, { recursive: true });
  writeFileSync(join(pkg, "manifest.json"), JSON.stringify({ artifacts: [] }));
  writeFileSync(
    join(pkg, "preview", "viewer.html"),
    "<!doctype html><script>const x = 1;</script>",
  );
  writeFileSync(join(pkg, "preview", "part-map.json"), JSON.stringify({ nodes: {} }));
  writeFileSync(join(outside, "secret.txt"), "top-secret");
  symlinkSync(outside, join(pkg, "escape"), process.platform === "win32" ? "junction" : "dir");

  afterAll(() => {
    rmSync(work, { recursive: true, force: true });
  });

  it("serves package files with security headers, redirects /, and blocks traversal/symlinks", async () => {
    const handle = await startViewerServer(pkg, { port: 0 });
    try {
      const base = `http://127.0.0.1:${handle.port}`;
      const rootRes = await fetch(`${base}/`, { redirect: "manual" });
      expect(rootRes.status).toBe(302);
      expect(rootRes.headers.get("location")).toBe("/preview/viewer.html");

      const htmlRes = await fetch(`${base}/preview/viewer.html`);
      expect(htmlRes.status).toBe(200);
      expect(htmlRes.headers.get("x-content-type-options")).toBe("nosniff");
      expect(htmlRes.headers.get("content-security-policy")).toContain("default-src 'self'");
      const html = await htmlRes.text();
      const scriptMatch = html.match(/<script>([\s\S]*?)<\/script>/);
      expect(scriptMatch).toBeTruthy();
      expect(() => new vm.Script(scriptMatch?.[1] ?? "")).not.toThrow();

      // Traversal and symlink escape must be blocked (403)
      const trav = await fetch(`${base}/..%2foutside/secret.txt`);
      expect(trav.status).toBe(403);
      const sym = await fetch(`${base}/escape/secret.txt`);
      expect(sym.status).toBe(403);
    } finally {
      await handle.close();
    }
  });
});
