// End to end through the real CLI: every step is a separate process, persisted state is read
// back from disk by a different process than wrote it, and exports are re-opened by both the
// TypeScript verifier and the Python engine (SPEC §29.3).
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const repo = fileURLToPath(new URL("../../../", import.meta.url));
const cli = join(repo, "apps/cli/src/main.ts");
const engineDir = process.env.MYCUTS_CAD_ENGINE ?? join(repo, "services/cad-engine");
const python =
  process.env.MYCUTS_PYTHON ??
  join(engineDir, process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python");

function run(...args: string[]) {
  const done = spawnSync(process.execPath, [cli, ...args], { encoding: "utf8", cwd: repo });
  return { code: done.status, stdout: done.stdout, stderr: done.stderr };
}

function json<T = any>(...args: string[]): T {
  const out = run(...args, "--json");
  expect(out.code, out.stderr).toBe(0);
  return JSON.parse(out.stdout) as T;
}

const readJson = (path: string) => JSON.parse(readFileSync(path, "utf8"));

describe("CLI workflow", () => {
  const work = mkdtempSync(join(tmpdir(), "mycuts-cli-"));
  const dir = join(work, "desk");

  it("configures, builds, inspects, and exports the reference desk, with state re-read from disk", () => {
    const created = json("init", dir, "--template", "desk.plywood.fixed.v1");
    const onDisk = readJson(join(dir, "revisions", `${created.revision.revisionId}.json`));
    expect(onDisk).toEqual(created.revision);
    expect(readJson(join(dir, "mycuts-project.json")).headRevisionId).toBe(
      created.revision.revisionId,
    );

    const rejected = run("configure", dir, "--width-mm", "1700");
    expect(rejected.code).toBe(1);
    expect(rejected.stderr).toContain("UNSUPPORTED_CONFIGURATION");
    expect(rejected.stderr).toContain("parameters.width");
    const ledge = run("configure", dir, "--ledge-front-mm", "40");
    expect(ledge.code).toBe(1);
    expect(ledge.stderr).toMatch(/rear ledge would be 22 mm deep/);
    expect(json("history", dir)).toHaveLength(1);

    const built = json("build", dir);
    expect(built.build.state).toBe("succeeded");
    const record = readJson(join(dir, "builds", built.build.buildId, "build.json"));
    expect(record).toEqual(built.build);

    const inspected = json("inspect", dir);
    expect(inspected.design.revision).toEqual(onDisk);
    expect(inspected.bom.parts.find((p: any) => p.partId === "floor").sizeMm).toEqual({
      length: 1614,
      width: 611,
      thickness: 18,
    });
    expect(
      inspected.bom.hardware.find((h: any) => h.hardwareId === "bracket.corner.38mm")
        .requiredQuantity,
    ).toBe(14);

    const validation = json("validate", dir);
    expect(validation.configuration.ok).toBe(true);
    expect(validation.gates.blockingOrder).toContain("qualification.template-status");
    expect(validation.checks.find((c: any) => c.checkId === "export.dxf-roundtrip").status).toBe(
      "pass",
    );

    const exported = json("export", dir, "--output", join(work, "package"));
    expect(exported.qualification).toBe("unqualified");
    expect(exported.requiredNotPresent.map((r: any) => r.path)).toContain(
      "drawings/shop-drawings.pdf",
    );
    const verified = json("verify", join(work, "package"));
    expect(verified.manifestSha256).toBe(exported.manifestSha256);
    expect(verified.qualification).toBe("unqualified");
    expect(verified.orderable).toBe(false);
    expect(verified.completeness).toBe("incomplete-development-package");
    expect(verified.geometryVerified).toBe(true);
    expect(verified.checks.every((c: any) => c.status === "pass")).toBe(true);
    expect(verified.checks.length).toBeGreaterThanOrEqual(6);
    expect(verified.requiredNotPresent.map((r: any) => r.path)).toContain(
      "drawings/shop-drawings.pdf",
    );
    expect(verified.statusStatement).toMatch(/unqualified/i);

    const verifiedHuman = run("verify", join(work, "package"));
    expect(verifiedHuman.code, verifiedHuman.stderr).toBe(0);
    expect(verifiedHuman.stdout).toMatch(/geometry and tables re-opened: \d+\/\d+ pass/);
    expect(verifiedHuman.stdout).toContain(
      "qualification: unqualified (orderable: no); incomplete-development-package",
    );

    const reopened = spawnSync(
      python,
      ["-m", "fabrication", "verify", "--package", join(work, "package")],
      {
        encoding: "utf8",
        cwd: engineDir,
      },
    );
    expect(reopened.status, reopened.stderr).toBe(0);
    const reopenedChecks = JSON.parse(reopened.stdout).checks;
    expect(reopenedChecks.length).toBeGreaterThanOrEqual(6);
    expect(reopenedChecks.every((c: any) => c.status === "pass")).toBe(true);

    const dxf = join(work, "package", "parts", "floor.dxf");
    const tamperedDxf = readFileSync(dxf, "utf8").replace("1614", "1615");
    writeFileSync(dxf, tamperedDxf);
    const tampered = run("verify", join(work, "package"));
    expect(tampered.code).toBe(1);
    expect(tampered.stderr).toContain("ARTIFACT_INTEGRITY");

    const pyTampered = spawnSync(
      python,
      ["-m", "fabrication", "verify", "--package", join(work, "package")],
      {
        encoding: "utf8",
        cwd: engineDir,
      },
    );
    expect(pyTampered.status, pyTampered.stderr).toBe(1);
    const pyTamperedBody = JSON.parse(pyTampered.stdout);
    expect(pyTamperedBody.ok).toBe(false);
    expect(
      pyTamperedBody.checks.find((c: any) => c.checkId === "export.dxf-roundtrip").status,
    ).toBe("fail");

    // Even if manifest.json is rewritten to match the tampered DXF bytes, default verify still
    // catches the geometry mismatch via independent CAD re-open (while --hashes-only skips it).
    const manifestPath = join(work, "package", "manifest.json");
    const manifest = readJson(manifestPath);
    const floorEntry = manifest.artifacts.find((a: any) => a.path === "parts/floor.dxf");
    const tamperedBytes = readFileSync(dxf);
    floorEntry.bytes = tamperedBytes.byteLength;
    floorEntry.sha256 = createHash("sha256").update(tamperedBytes).digest("hex");
    writeFileSync(manifestPath, JSON.stringify(manifest, null, 2));
    expect(run("verify", join(work, "package"), "--hashes-only").code).toBe(0);
    const rehashedTamper = run("verify", join(work, "package"));
    expect(rehashedTamper.code).toBe(1);
    expect(rehashedTamper.stderr).toContain("ARTIFACT_INTEGRITY");
    expect(rehashedTamper.stderr).toContain("export.dxf-roundtrip");
  });

  it("changes geometry, quantities, and assembly data consistently when a dimension changes", () => {
    const before = json("bom", dir);
    json("configure", dir, "--width-mm", "1500");
    json("build", dir);
    const after = json("bom", dir);
    const length = (bom: any, id: string) =>
      bom.parts.find((p: any) => p.partId === id).sizeMm.length;
    expect([
      length(after, "back"),
      length(after, "floor"),
      length(after, "rear-ledge"),
      length(after, "ledge-cleat"),
    ]).toEqual([1500, 1464, 1464, 1464]);
    expect(length(after, "side")).toBe(length(before, "side"));
    expect(after.hardware).toEqual(before.hardware);
    const ledge = json("inspect", dir, "--part", "rear-ledge");
    expect(
      ledge.operations.filter((o: any) => o.type === "drill").map((o: any) => o.centerMm[0]),
    ).toEqual([357, 1107]);
  });

  it("refuses a stale revision and replays a retried operation", () => {
    const history = json("history", dir);
    const stale = run(
      "configure",
      dir,
      "--depth-mm",
      "640",
      "--expected-revision",
      history[0].revisionId,
    );
    expect(stale.code).toBe(1);
    expect(stale.stderr).toContain("REVISION_CONFLICT");

    const first = json("configure", dir, "--depth-mm", "640", "--operation-id", "op-cli-retry");
    const retry = json("configure", dir, "--depth-mm", "640", "--operation-id", "op-cli-retry");
    expect(retry.replayed).toBe(true);
    expect(retry.revision).toEqual(first.revision);
    const reused = run("configure", dir, "--depth-mm", "630", "--operation-id", "op-cli-retry");
    expect(reused.code).toBe(1);
    expect(reused.stderr).toContain("IDEMPOTENCY_CONFLICT");
    expect(json("history", dir)).toHaveLength(history.length + 1);
  });

  it("refuses to export a revision that has not been built", () => {
    const out = run("export", dir, "--output", join(work, "unbuilt"));
    expect(out.code).toBe(1);
    expect(out.stderr).toContain("NO_SUCCESSFUL_BUILD");
  });

  it("builds, exports, and verifies riser.monitor.v1 with dogbone joinery, fit coupon, and 0.1.0 compat", () => {
    const riserDir = join(work, "riser");
    json("init", riserDir, "--template", "riser.monitor.v1");
    json("configure", riserDir, "--measured-thickness-mm", "17.6", "--cutter-diameter-mm", "6");
    const tooBig = run("configure", riserDir, "--cutter-diameter-mm", "12.7");
    expect(tooBig.code).toBe(1);
    expect(tooBig.stderr).toMatch(/12\.7 mm bit is too big .* Use [\d.]+ mm or smaller/);
    const built = json("build", riserDir);
    expect(built.build.state).toBe("succeeded");

    const validation = json("validate", riserDir);
    expect(
      validation.checks.find((c: any) => c.checkId === "assembly.no-customer-drilling").status,
    ).toBe("pass");
    expect(validation.checks.find((c: any) => c.checkId === "geometry.no-overlap").observed).toBe(
      0,
    );

    const riserPkg = join(work, "riser-pkg");
    const exported = json("export", riserDir, "--output", riserPkg);
    expect(exported.qualification).toBe("unqualified");
    const verified = json("verify", riserPkg);
    expect(verified.checks.every((c: any) => c.status === "pass")).toBe(true);
    expect(verified.checks.map((c: any) => c.checkId)).toContain("export.sheets-roundtrip");
    expect(readFileSync(join(riserPkg, "drawings", "sheet-estimate.svg"), "utf8")).toContain(
      "Suggested layout, not a toolpath",
    );
    const layout = json("inspect", riserDir).bom.sheetLayout;
    expect(layout).toMatchObject({ sheets: 1, cutterDiameterMm: 6, unplaced: [] });
    expect(layout.files).toEqual(["sheets/sheet-1-fit-coupon.dxf", "sheets/sheet-1.dxf"]);
    for (const file of layout.files) {
      const dxf = readFileSync(join(riserPkg, file), "utf8").replaceAll("\r\n", "\n");
      const entities = dxf.slice(dxf.indexOf("\n  2\nENTITIES\n"), dxf.indexOf("\n  2\nOBJECTS\n"));
      expect(entities).toContain("\n  0\nLWPOLYLINE\n");
      expect(entities).not.toMatch(/\n {2}0\n(?:LINE|ARC|SPLINE)\n/);
    }
    expect(run("inspect", riserDir).stdout).toContain("Sheets: 1 x 2 x 4 ft (quarter sheet)");
    expect(readFileSync(join(riserPkg, "preview", "viewer.html"), "utf8")).toContain(
      "NOT ORDERABLE",
    );

    // Backward-compatibility check: a strict legacy 0.1.0 package without drawings/viewer
    // passes BOTH TypeScript verifyPackageDir (`mycuts verify`) and Python `fabrication verify`.
    const legacyDir = join(work, "legacy-fixed-010");
    json("init", legacyDir, "--template", "desk.plywood.fixed.v1");
    json("build", legacyDir);
    const legacyPkg = join(work, "legacy-pkg-010");
    json("export", legacyDir, "--output", legacyPkg);

    rmSync(join(legacyPkg, "drawings"), { recursive: true, force: true });
    rmSync(join(legacyPkg, "sheets"), { recursive: true, force: true });
    rmSync(join(legacyPkg, "preview", "part-map.json"), { force: true });
    rmSync(join(legacyPkg, "preview", "viewer.html"), { force: true });
    const res = readJson(join(legacyPkg, "resolved-design.json"));
    const prov = readJson(join(legacyPkg, "provenance.json"));
    res.provenance.exportSettings.dxfConvention.version = "0.1.0";
    prov.exportSettings.dxfConvention.version = "0.1.0";
    delete res.nesting;
    for (const p of res.parts) {
      delete p.files.svg;
      delete p.files.shaperSvg;
    }
    writeFileSync(join(legacyPkg, "resolved-design.json"), `${JSON.stringify(res, null, 2)}\n`);
    writeFileSync(join(legacyPkg, "provenance.json"), `${JSON.stringify(prov, null, 2)}\n`);
    const manifest = readJson(join(legacyPkg, "manifest.json"));
    manifest.artifacts = manifest.artifacts.filter(
      (a: any) =>
        !a.path.startsWith("drawings/") &&
        !a.path.startsWith("sheets/") &&
        a.path !== "preview/part-map.json" &&
        a.path !== "preview/viewer.html",
    );
    for (const a of manifest.artifacts) {
      const bytes = readFileSync(join(legacyPkg, a.path));
      a.bytes = bytes.byteLength;
      a.sha256 = createHash("sha256").update(bytes).digest("hex");
    }
    writeFileSync(join(legacyPkg, "manifest.json"), `${JSON.stringify(manifest, null, 2)}\n`);

    const legacyVerified = json("verify", legacyPkg);
    expect(legacyVerified.checks.every((c: any) => c.status === "pass")).toBe(true);
  });
});
