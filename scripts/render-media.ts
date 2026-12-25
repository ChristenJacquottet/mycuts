// Captures the README pictures, the hero GIF, and the link-preview card from real builds, so every
// picture matches the files people download. Needs Chrome, and ffmpeg for the GIF.
//
//   node scripts/render-media.ts site      (run `just showcase` first)
import { execFileSync } from "node:child_process";
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { launch, openPage, READY, serve, sleep, WITH_WEBGL } from "./browser.ts";

const siteFolder = resolve(process.argv[2] ?? "site");
const repo = resolve(import.meta.dirname, "..");
const assets = join(repo, "docs/assets");
const gallery = join(repo, "docs/gallery");
const drawings = join(siteFolder, "samples/riser-900/drawings");
const work = mkdtempSync(join(tmpdir(), "mycuts-media-"));
mkdirSync(join(work, "frames"));

const cli = (...args: string[]) =>
  execFileSync(process.execPath, [join(repo, "apps/cli/src/main.ts"), ...args], { stdio: "pipe" });
cli("init", join(work, "desk"), "--template", "desk.plywood.fixed.v1");
cli("build", join(work, "desk"));
cli("export", join(work, "desk"), "--output", join(work, "desk-package"));

const site = await serve(siteFolder);
const explorer = `${site.url}kits/`;
const desk = await serve(join(work, "desk-package"));
const browser = await launch(WITH_WEBGL);
const page = await openPage(browser.port, explorer);

const size = (width: number, height: number, deviceScaleFactor = 1) =>
  page.send("Emulation.setDeviceMetricsOverride", {
    width,
    height,
    deviceScaleFactor,
    mobile: false,
  });
const open = async (url: string) => {
  await page.send("Page.navigate", { url });
  await sleep(100);
  await page.run(READY);
};
const capture = async (clip?: object): Promise<Buffer> => {
  await page.run(`new Promise((d) => requestAnimationFrame(() => requestAnimationFrame(d)))`);
  const { data } = await page.send("Page.captureScreenshot", { format: "png", clip });
  return Buffer.from(data, "base64");
};
const press = (selector: string) => page.run(`document.querySelector('${selector}').click()`);
/** The 3D area alone, cut to the band the model fills. */
const model = async (top: number, height: number) => {
  await size(1600, 1000, 1.5);
  await sleep(200);
  await press('[data-view="angle"]');
  const box = await page.run(
    `(() => { const b = document.getElementById("canvas").getBoundingClientRect(); return { x: b.x, y: b.y + b.height * ${top}, width: b.width, height: b.height * ${height}, scale: 1 }; })()`,
  );
  return capture(box);
};

// Hero GIF: turn it, pull it apart, look at one part, see the cut sheet, change the size.
let frames = 0;
const frame = async (times = 1) => {
  const png = await capture();
  for (let i = 0; i < times; i++) {
    writeFileSync(join(work, "frames", `${String(frames++).padStart(4, "0")}.png`), png);
  }
};
const ease = (t: number) => t * t * (3 - 2 * t);
const mouse = (type: string, x: number, buttons: number) =>
  page.send("Input.dispatchMouseEvent", {
    type,
    x,
    y: 400,
    button: "left",
    buttons,
    clickCount: 1,
  });
const pull = async (from: number, to: number, steps: number) => {
  for (let i = 1; i <= steps; i++) {
    const value = from + (to - from) * ease(i / steps);
    await page.run(
      `(() => { const e = document.getElementById("explode"); e.value = ${value}; e.dispatchEvent(new Event("input")); })()`,
    );
    await frame();
  }
};
await size(1200, 675);
await open(explorer);
await frame(8);
await mouse("mousePressed", 340, 1);
for (let i = 1; i <= 14; i++) {
  await mouse("mouseMoved", 340 - 105 * ease(i / 14), 1);
  await frame();
}
await mouse("mouseReleased", 235, 0);
await pull(0, 100, 16);
await frame(5);
await press('[data-part="leg-left"]');
await sleep(300);
await frame(14);
await press('[data-part="leg-left"]');
await pull(100, 0, 12);
await press("#tab-sheet");
await sleep(300);
await frame(20);
await press('[data-slug="riser-450"]');
await sleep(100);
await page.run(READY);
await sleep(300);
await frame(18);
execFileSync("ffmpeg", [
  ..."-v error -y -framerate 12 -i".split(" "),
  join(work, "frames", "%04d.png"),
  "-vf",
  "scale=900:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
  join(assets, "hero-mycuts-viewer.gif"),
]);

// Gallery
await press('[data-slug="riser-900"]');
await sleep(100);
await page.run(READY);
const riser = await model(0.24, 0.56);
writeFileSync(join(gallery, "riser-monitor-3d.png"), riser);
await open(`${desk.url}preview/viewer.html`);
writeFileSync(join(gallery, "desk-fixed-3d.png"), await model(0.24, 0.56));
for (const [from, to] of [
  ["sheet-estimate.svg", "riser-sheet-nesting.svg"],
  ["top-deck.svg", "riser-dogbone-top-deck.svg"],
  ["fit-coupon-slot.svg", "riser-fit-coupon.svg"],
] as const) {
  copyFileSync(join(drawings, from), join(gallery, to));
}

// Link-preview card: the model and the stock sheet, cut out of its drawing.
const svg = readFileSync(join(drawings, "sheet-estimate.svg"), "utf8");
const at = svg.match(
  /translate\(([\d.]+),([\d.]+)\) scale\(([\d.]+)\)">\s*<rect width="([\d.]+)" height="([\d.]+)"/,
);
if (!at) throw new Error("The sheet drawing no longer starts with its stock rectangle.");
const [x = 0, y = 0, scale = 1, width = 0, height = 0] = at.slice(1).map(Number);
const sheet = svg.replace(
  /width="[^"]*" height="[^"]*" viewBox="[^"]*"/,
  `width="${width * scale}" height="${height * scale}" viewBox="${x} ${y} ${width * scale} ${height * scale}"`,
);
const image = (type: string, bytes: Buffer) =>
  `<img src="data:${type};base64,${bytes.toString("base64")}">`;
await size(1280, 640);
await page.send("Page.setDocumentContent", {
  frameId: (await page.send("Page.getFrameTree")).frameTree.frame.id,
  html: `<!doctype html><meta charset="utf-8"><style>
    * { box-sizing: border-box; margin: 0 }
    body { width: 1280px; height: 640px; padding: 44px 48px; background: #eef2f6; color: #111827; font-family: "Segoe UI", system-ui, sans-serif; display: grid; grid-template: auto 1fr / 700px 1fr; gap: 26px 36px }
    header { grid-column: 1 / 3; display: flex; justify-content: space-between; align-items: flex-start }
    h1 { font-size: 52px; line-height: 1.08; letter-spacing: -.02em }
    p { font-size: 25px; color: #374151; margin-top: 12px }
    b { background: #fef3c7; border: 1px solid #f59e0b; color: #7c2d12; border-radius: 8px; padding: 8px 14px; font-size: 19px; font-weight: 600 }
    div { align-self: center } img { width: 100%; display: block }
  </style>
  <header><section><h1>mycuts</h1><p>Ask your AI agent for plywood furniture. Get CNC files you can check.</p></section><b>Developer preview: not cut yet</b></header>
  <div>${image("image/png", riser)}</div><div>${image("image/svg+xml", Buffer.from(sheet))}</div>`,
});
await sleep(500);
writeFileSync(join(assets, "og-preview.png"), await capture());

page.close();
await browser.close();
site.close();
desk.close();
rmSync(work, { recursive: true, force: true });
console.log(`Wrote pictures to ${assets} and ${gallery}`);
