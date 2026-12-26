// Opens the kit explorer of the built site in real Chrome at desktop and phone sizes, with and without WebGL,
// and checks what a visitor would notice.
//
//   node scripts/check-showcase.ts site [--shots <dir>]
import { mkdirSync } from "node:fs";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import { parseArgs } from "node:util";
import { launch, openPage, READY, serve, sleep, WITH_WEBGL, WITHOUT_WEBGL } from "./browser.ts";

const { positionals, values } = parseArgs({
  allowPositionals: true,
  options: { shots: { type: "string" } },
});
const folder = positionals[0] ?? "site";
if (values.shots) mkdirSync(values.shots, { recursive: true });

const SCREENS = [
  { name: "desktop", width: 1440, height: 900, touch: false },
  { name: "phone", width: 390, height: 844, touch: true },
  { name: "small-phone", width: 375, height: 667, touch: true },
  { name: "phone-sideways", width: 844, height: 390, touch: true },
];
const site = await serve(folder);
const explorer = `${site.url}kits/`;

async function check(port: string, screen: (typeof SCREENS)[number], webgl: boolean) {
  const label = `${screen.name}${webgl ? "" : ", no WebGL"}`;
  const page = await openPage(port, explorer);
  const wrong = page.problems;
  const expect = (ok: boolean, what: string) => ok || wrong.push(what);
  const shoot = async (name: string) => {
    if (!values.shots) return;
    const { data } = await page.send("Page.captureScreenshot", { format: "png" });
    const file = `${screen.name}${webgl ? "" : "-no-webgl"}-${name}.png`;
    await writeFile(join(values.shots, file), Buffer.from(data, "base64"));
  };
  /** Share of the 3D area that is not background. */
  const drawn = async () => {
    const clip = await page.run(
      `(() => { const b = document.getElementById("canvas").getBoundingClientRect(); return { x: b.x + scrollX, y: b.y + scrollY, width: b.width, height: b.height, scale: 0.5 }; })()`,
    );
    const { data } = await page.send("Page.captureScreenshot", { format: "png", clip });
    return page.run(`(async () => { const i = new Image(); i.src = "data:image/png;base64,${data}"; await i.decode();
      const c = new OffscreenCanvas(i.width, i.height).getContext("2d"); c.drawImage(i, 0, 0);
      const d = c.getImageData(0, 0, i.width, i.height).data; let n = 0;
      for (let k = 0; k < d.length; k += 4) if (d[k + 2] < d[k] - 12 || d[k + 2] > d[k] + 40) n++;
      return n / (d.length / 4); })()`);
  };

  await page.send("Emulation.setDeviceMetricsOverride", {
    width: screen.width,
    height: screen.height,
    deviceScaleFactor: screen.touch ? 2 : 1,
    mobile: screen.touch,
  });
  if (screen.touch) {
    await page.send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
  }
  const started = Date.now();
  await page.send("Page.navigate", { url: explorer });
  await sleep(100);
  const renderer = await page.run(READY);
  const seconds = (Date.now() - started) / 1000;
  expect(renderer === (webgl ? "webgl" : "software"), `drawn with ${renderer}`);
  const share = await drawn();
  expect(share > 0.04, `the model covers only ${(share * 100).toFixed(1)}% of its area`);
  await shoot("start");

  const parts = await page.run(`document.querySelectorAll("#part-buttons button").length`);
  expect(parts >= 6, `${parts} parts listed`);
  for (const tab of ["parts", "sheet", "list", "checks"]) {
    await page.run(`document.getElementById("tab-${tab}").click()`);
    // Not innerWidth: a phone zooms out to fit wide content, which would hide the problem.
    const extra = (await page.run(`document.documentElement.scrollWidth`)) - screen.width;
    expect(extra <= 0, `${tab} tab is ${extra} px too wide`);
    if (tab === "sheet") {
      await page.run(
        `Promise.all([...document.images].filter((i) => i.offsetParent).map((i) => i.decode()))`,
      );
      await page.run(`document.getElementById("tab-sheet").scrollIntoView()`);
      await shoot("sheet");
      await page.run(`scrollTo(0, 0)`);
    }
    const reachable =
      await page.run(`(() => { const p = document.getElementById("panel-${tab}"); p.lastElementChild.scrollIntoView({ block: "end" });
      const b = p.lastElementChild.getBoundingClientRect(); scrollTo(0, 0); return b.bottom <= innerHeight + 2; })()`);
    expect(reachable, `the end of the ${tab} tab cannot be scrolled into view`);
  }
  if (screen.touch) {
    const small = await page.run(
      `[...document.querySelectorAll("button, .button")].filter((b) => b.offsetParent && b.offsetHeight < 44).map((b) => b.textContent)`,
    );
    expect(small.length === 0, `too small to tap: ${small.join(", ")}`);

    const middle = await page.run(
      `(() => { scrollTo(0, 0); const b = document.getElementById("canvas").getBoundingClientRect(); return b.y + b.height / 2; })()`,
    );
    const swipe = (type: string, y?: number) =>
      page.send("Input.dispatchTouchEvent", {
        type,
        touchPoints: y === undefined ? [] : [{ x: screen.width / 2, y }],
      });
    await swipe("touchStart", middle);
    for (let i = 1; i <= 12; i++) {
      await swipe("touchMove", middle - i * 10);
      await sleep(16);
    }
    await swipe("touchEnd");
    await sleep(200);
    expect((await page.run(`scrollY`)) > 50, "swiping up on the model does not scroll the page");
    await page.run(`scrollTo(0, 0)`);
  }

  await page.run(
    `document.getElementById("tab-parts").click(); document.querySelector('[data-part="top-deck"]').click()`,
  );
  expect(
    (await page.run(`document.getElementById("part-detail").innerText`)).includes("900 × 240"),
    "the top deck's size is not shown",
  );
  await page.run(`document.querySelector('[data-part="top-deck"]').click()`);
  await page.run(`document.querySelector('[data-slug="riser-450"]').click()`);
  await page.run(READY);
  const state = await page.run(
    `({ hash: location.hash, zip: document.getElementById("sample-zip").getAttribute("href"), parts: document.querySelectorAll("#part-buttons button").length, text: document.getElementById("part-detail").innerText })`,
  );
  expect(state.hash === "#riser-450/parts", `address is ${state.hash}`);
  expect(state.zip.endsWith("mycuts-riser-450.zip"), `ZIP is ${state.zip}`);
  expect(state.parts === parts - 1, "the short riser still lists a divider");
  expect(state.text.includes("450 × 240"), "the short riser's size is not shown");

  await page.run(`document.getElementById("tab-sheet").click()`);
  await page.send("Page.reload");
  await sleep(100);
  await page.run(READY);
  const kept = await page.run(
    `location.hash === "#riser-450/sheet" && !document.getElementById("panel-sheet").hidden`,
  );
  expect(kept, "a reloaded link opens something else");
  const broken =
    await page.run(`(async () => { const bad = []; for (const a of document.querySelectorAll("a[href]")) {
    const url = new URL(a.getAttribute("href"), location); if (url.origin !== location.origin) continue;
    const r = await fetch(url); const size = (await r.arrayBuffer()).byteLength; if (!r.ok || !size) bad.push(a.textContent); } return bad; })()`);
  expect(broken.length === 0, `broken links: ${broken.join(", ")}`);
  page.close();
  return { label, seconds, share, wrong };
}

const results = (
  await Promise.all(
    [true, false].map(async (webgl) => {
      const browser = await launch(webgl ? WITH_WEBGL : WITHOUT_WEBGL);
      try {
        const found = [];
        for (const screen of webgl ? SCREENS : SCREENS.slice(0, 2)) {
          found.push(await check(browser.port, screen, webgl));
        }
        return found;
      } finally {
        await browser.close();
      }
    }),
  )
).flat();
site.close();
for (const { label, seconds, share, wrong } of results) {
  console.log(
    `${wrong.length ? "FAIL" : "ok  "} ${label}: ready in ${seconds.toFixed(1)} s, model fills ${(share * 100).toFixed(0)}%`,
  );
  for (const problem of new Set(wrong)) console.log(`       ${problem}`);
}
process.exitCode = results.some((r) => r.wrong.length) ? 1 : 0;
