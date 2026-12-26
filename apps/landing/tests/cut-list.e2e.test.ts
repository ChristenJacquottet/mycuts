// The landing page works out its cut list in the browser. This builds custom kits with the settings
// from the page's own brief, through the real CLI and compiler, and compares every size.
import { execFile } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";
import { afterAll, describe, expect, it } from "vitest";
import { type Kit, specs } from "../src/furnitureKit";
import { cliSettings } from "../src/kitBrief";

const cli = fileURLToPath(new URL("../../cli/src/main.ts", import.meta.url));
const work = mkdtempSync(join(tmpdir(), "mycuts-landing-"));
const run = (...args: string[]) => promisify(execFile)(process.execPath, [cli, ...args]);

type Part = {
  partId: string;
  quantity: number;
  nominalSizeMm: { length: number; width: number };
};
const inOrder = (rows: [number, number, number][]) =>
  rows
    .map(
      ([count, a, b]) => `${count} x ${Math.max(a, b).toFixed(1)} x ${Math.min(a, b).toFixed(1)}`,
    )
    .sort();

describe.concurrent("a custom kit's cut list matches the compiled parts", () => {
  afterAll(() => rmSync(work, { recursive: true, force: true }));

  // 613 mm and 97 mm put the leg inset and the rail gap between tenths of a millimetre.
  const kits: Kit[] = [
    { width: 613, depth: 255, height: 97, divider: true, notch: false },
    { width: 1200, depth: 340, height: 180, divider: false, notch: true },
  ];
  for (const kit of kits) {
    it(`${kit.width} x ${kit.depth} x ${kit.height} mm`, async () => {
      const [project, exported] = [join(work, `p${kit.width}`), join(work, `e${kit.width}`)];
      const settings = cliSettings(kit).split(" ");
      await run("init", project, "--template", "riser.monitor.v1", ...settings);
      await run("build", project);
      await run("export", project, "--output", exported);
      const { parts } = JSON.parse(readFileSync(join(exported, "resolved-design.json"), "utf8"));
      const compiled = (parts as Part[])
        .filter((p) => !p.partId.startsWith("fit-coupon"))
        .map((p): [number, number, number] => [
          p.quantity,
          p.nominalSizeMm.length,
          p.nominalSizeMm.width,
        ]);
      expect(inOrder(specs(kit).parts.map(([, count, a, b]) => [count, a, b]))).toEqual(
        inOrder(compiled),
      );
    });
  }
});
