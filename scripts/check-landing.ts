// Opens the built landing page in real Chrome and walks through it as a visitor would: shape a kit,
// open the box, choose a build option, read and download the assembly guide, and follow the links.
//
//   node scripts/check-landing.ts site [--shots <dir>]
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parseArgs } from "node:util";
import { inflateSync } from "node:zlib";
import { launch, openPage, READY, serve, sleep, WITH_WEBGL } from "./browser.ts";

const { positionals, values } = parseArgs({
  allowPositionals: true,
  options: { shots: { type: "string" } },
});
const folder = positionals[0] ?? "site";
if (values.shots) mkdirSync(values.shots, { recursive: true });

// One screen is served from a domain root, the others from a project path as on GitHub Pages.
const SCREENS = [
  { name: "desktop", width: 1440, height: 900, touch: false, calm: false, prefix: "/mycuts/" },
  { name: "phone", width: 390, height: 844, touch: true, calm: false, prefix: "/mycuts/" },
  { name: "narrow, reduced motion", width: 320, height: 568, touch: true, calm: true, prefix: "/" },
];
const KEYS = { Escape: 27, ArrowLeft: 37, ArrowRight: 39 };
const STEPS = ["Test the fit", "Join the base", "Lower the deck", "Glue the joints"];

/** The text of each page of a PDF made by pdf-lib with its standard fonts. */
function pdfPages(file: string): string[] {
  const bytes = readFileSync(file);
  const pages: string[] = [];
  for (let at = bytes.indexOf("stream\n"); at >= 0; at = bytes.indexOf("stream\n", at + 1)) {
    if (bytes.subarray(at - 3, at).toString() === "end") continue;
    let content = "";
    try {
      content = inflateSync(bytes.subarray(at + 7)).toString("latin1");
    } catch {
      continue; // not a compressed stream
    }
    const text = [...content.matchAll(/<([0-9A-F]+)> Tj/g)].map((m) =>
      Buffer.from(m[1] ?? "", "hex").toString("latin1"),
    );
    if (text.length) pages.push(text.join(" "));
  }
  return pages;
}

/** Part sizes the compiler wrote for a sample, as the page lists them. */
function compiledSizes(slug: string): string[] {
  const { parts } = JSON.parse(
    readFileSync(join(folder, "samples", slug, "resolved-design.json"), "utf8"),
  );
  return parts
    .filter((p: { partId: string }) => !p.partId.startsWith("fit-coupon"))
    .map(
      (p: { quantity: number; nominalSizeMm: { length: number; width: number } }) =>
        `${p.quantity}: ${[p.nominalSizeMm.length, p.nominalSizeMm.width].sort((a, b) => b - a).join(" x ")}`,
    )
    .sort();
}

async function check(screen: (typeof SCREENS)[number]) {
  const site = await serve(folder, screen.prefix);
  const browser = await launch(WITH_WEBGL);
  const saved = mkdtempSync(join(tmpdir(), "mycuts-saved-"));
  const page = await openPage(browser.port, site.url);
  const wrong = page.problems;
  const expect = (ok: boolean, what: string) => ok || wrong.push(what);
  const click = (selector: string) =>
    page.run(`(() => { const e = document.querySelector(${JSON.stringify(selector)});
      if (!e) throw new Error("nothing matches " + ${JSON.stringify(selector)}); e.click(); })()`);
  const text = (selector: string): Promise<string> =>
    page.run(`document.querySelector(${JSON.stringify(selector)})?.innerText ?? ""`);
  /** Waits for a condition in the page, and reports it when it never comes true. */
  const until = async (condition: string, what: string) => {
    for (let i = 0; i < 60; i++) {
      if (await page.run(`Boolean(${condition})`)) return;
      await sleep(50);
    }
    wrong.push(what);
  };
  const shoot = async (name: string, selector?: string) => {
    if (!values.shots) return;
    if (selector)
      await page.run(`document.querySelector("${selector}").scrollIntoView({ block: "start" })`);
    await sleep(350);
    const { data } = await page.send("Page.captureScreenshot", { format: "png" });
    const file = `landing-${screen.name.split(",")[0]}-${name}.png`;
    await writeFile(join(values.shots, file), Buffer.from(data, "base64"));
  };
  const open = async (path = "") => {
    await page.send("Page.navigate", { url: "about:blank" });
    await page.send("Page.navigate", { url: site.url + path });
    await until(`document.querySelector("h1") && document.fonts.status === "loaded"`, "no page");
  };
  const press = async (key: keyof typeof KEYS) => {
    for (const type of ["keyDown", "keyUp"])
      await page.send("Input.dispatchKeyEvent", {
        type,
        key,
        code: key,
        windowsVirtualKeyCode: KEYS[key],
      });
  };
  const fitsWidth = async (where: string) => {
    const extra = (await page.run(`document.documentElement.scrollWidth`)) - screen.width;
    expect(extra <= 0, `${where} is ${extra} px too wide`);
  };
  const drawing = (): Promise<string> =>
    page.run(`document.querySelector("#kit-view canvas").toDataURL()`);
  const amount = (n: number) => `document.querySelector("#kit-view output").value === "${n}%"`;
  const describe = async (words: string) => {
    await page.run(`(() => { const t = document.querySelector("textarea");
      Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set.call(t, ${JSON.stringify(words)});
      t.dispatchEvent(new Event("input", { bubbles: true })); })()`);
    await click("form button[type=submit]");
  };
  const listed = (): Promise<string[]> =>
    page.run(`[...document.querySelectorAll("#kit-files > div:not(.fk-mono)")].map((row) => {
      const [, size, count] = [...row.children].map((c) => c.innerText.trim());
      return count + ": " + size.split(" × ").map(Number).sort((a, b) => b - a).join(" x "); }).sort()`);
  const file = (link: string): Promise<string> =>
    page.run(`fetch(document.querySelector(${JSON.stringify(link)}).href).then((r) => r.text())`);

  try {
    await page.send("Emulation.setDeviceMetricsOverride", {
      width: screen.width,
      height: screen.height,
      deviceScaleFactor: screen.touch ? 2 : 1,
      mobile: screen.touch,
    });
    if (screen.touch)
      await page.send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 5 });
    if (screen.calm)
      await page.send("Emulation.setEmulatedMedia", {
        features: [{ name: "prefers-reduced-motion", value: "reduce" }],
      });
    await page.send("Browser.setDownloadBehavior", { behavior: "allow", downloadPath: saved });

    // Plans: the exploded riser, and the part sizes of the files on this site.
    await open();
    await fitsWidth("the page");
    const fonts = await page.run(`[...document.fonts].filter((f) => f.status === "loaded").length`);
    expect(fonts === 3, `${fonts} of 3 fonts loaded`);
    expect((await text("#kit-view figcaption")).includes("RISER"), "Fig. 01 is not the riser");
    await until(amount(76), "the riser is not shown apart");
    await shoot("plans");
    const before = await drawing();
    await page.run(`document.querySelector("#kit-view canvas").focus()`);
    await press("ArrowRight");
    await sleep(100);
    expect((await drawing()) !== before, "arrow keys do not turn the drawing");
    for (const [example, slug] of [
      ["Compact", "riser-450"],
      ["Two bays", "riser-900"],
    ] as const) {
      await page.run(
        `[...document.querySelectorAll(".fk-examples button")].find((b) => b.innerText === "${example}").click()`,
      );
      await sleep(50);
      const [page_, compiled] = [await listed(), compiledSizes(slug)];
      expect(page_.join() === compiled.join(), `${slug} lists ${page_}, compiled ${compiled}`);
      const zip = await page.run(
        `fetch(document.querySelector(".fk-kit a[download]").href).then(async (r) => r.url.split("/").pop() + " " + String.fromCharCode(...new Uint8Array(await r.arrayBuffer()).slice(0, 2)))`,
      );
      expect(zip === `mycuts-${slug}.zip PK`, `${example} downloads ${zip}`);
      const explorer = await page.run(`document.querySelector("nav .fk-outline").href`);
      expect(explorer === `${site.url}kits/#${slug}/parts`, `the playground opens ${explorer}`);
    }

    // A size of one's own has no ready files, and the page must not offer another size's.
    await describe("a sofa");
    expect((await text("[role=alert]")).includes("monitor riser"), "a sofa is not turned down");
    await describe("A desk shelf 700 mm wide, 260 mm deep and 130 mm tall, without a cable notch");
    await sleep(50);
    const kit = "700 × 260 × 130 mm";
    expect((await text("#kit-brief")).toLowerCase().includes(kit), "the described kit is not used");
    expect(
      !(await page.run(`document.querySelector('.furniture a[href*="downloads/"]')`)),
      "a custom kit offers a sample's files",
    );
    const plans = await file(".fk-exports .fk-cta");
    expect(
      plans.includes("--set width=700 --set depth=260 --set height=130") &&
        plans.includes("Physical cut and load testing pending"),
      "the brief lacks the kit's settings or its prototype status",
    );

    // The same kit as a flat pack: the box arrives, opens, and closes.
    await click('.fk-levels button[aria-label="Flat-pack kit"]');
    expect((await text("#kit-view figcaption")).includes("FLAT-PACK"), "Fig. 01 is not the box");
    if (screen.calm) expect(await page.run(amount(100)), "the box still moves with reduced motion");
    await until(amount(100), "the box does not open");
    await shoot("open-box", screen.touch ? "#kit-view" : ".furniture");
    const opened = await drawing();
    await click(".fk-slider button:first-of-type");
    await until(amount(0), "the box does not close");
    expect((await drawing()) !== opened, "the closed box looks like the open one");
    await shoot("closed-box");
    await click(".fk-slider button:last-of-type");
    await until(amount(100), "the box does not open again");
    expect((await text("#kit-brief")).includes("700"), "the flat pack lost the kit's size");

    // Fig. 03: suppliers, the separate installer, and texts that promise no order.
    await click('.fk-suppliers button[aria-label="Menards"]');
    await click("#kit-route-2 .fk-route-choice");
    await sleep(50);
    expect((await page.run(`location.search`)) === "?kit=installed", "the address lost the route");
    const request = await file(".fk-exports .fk-request[download]");
    expect(
      ["700 × 260 × 130 mm", "Menards", "estimate request only", "separately"].every((part) =>
        request.includes(part),
      ),
      "the quote request lacks the kit, the supplier, or its limits",
    );
    expect(
      await page.run(
        `document.querySelector('.fk-exports a[href^="https://www.thumbtack.com/"]')?.target === "_blank"`,
      ),
      "no separate Thumbtack link",
    );
    const options = await text("#kit-services");
    for (const limit of ["No orders or bookings are placed", "doesn’t imply a partnership"])
      expect(options.includes(limit), `Fig. 03 no longer says “${limit}”`);
    await page.run(`Promise.all([...document.images].map((i) => i.decode()))`);
    await shoot("options", "#kit-services");
    await fitsWidth("Fig. 03");

    // Panels keep the kit, close with Escape, and lead back to a build option.
    for (const [id, words] of [
      ["pricing", "Separate quote"],
      ["install", "just setup"],
      ["mcp", "codex mcp add mycuts"],
    ] as const) {
      await click(`.fk-links a[href="#${id}"]`);
      await until(`document.querySelector(".fk-info").open`, `${id} does not open`);
      await until(
        `document.querySelector(".fk-info").innerText.includes(${JSON.stringify(words)})`,
        `${id} does not say “${words}”`,
      );
      const shown = await text(".fk-info");
      if (id === "pricing") expect(shown.includes("700 × 260"), "pricing shows another kit");
      expect(
        await page.run(
          `(() => { const b = document.querySelector(".fk-info"); return b.scrollWidth <= b.clientWidth; })()`,
        ),
        `${id} scrolls sideways`,
      );
      await shoot(id);
      await press("Escape");
      await until(`!document.querySelector(".fk-info").open`, `Escape does not close ${id}`);
      await until(`location.hash === ""`, `${id} stays in the address`);
    }
    await click('.fk-links a[href="#pricing"]');
    await until(`document.querySelector(".fk-info").open`, "pricing does not open twice");
    await page.run(
      `[...document.querySelectorAll(".fk-fee button")].find((b) => b.innerText.includes("Plan a kit")).click()`,
    );
    await sleep(50);
    expect(
      (await page.run(`location.search + location.hash`)) === "?kit=box#kit-route-1",
      "“Plan a kit” does not lead to the flat pack",
    );
    expect((await text("#kit-brief")).includes("700"), "pricing lost the kit's size");

    // The assembly guide, page by page, then enlarged, then as a file.
    const guide = "#assembly-guide > .fk-guide";
    for (const [i, title] of STEPS.entries()) {
      const sheet = await text(`${guide} .fk-sheet`);
      expect(
        sheet.includes(title) && sheet.includes(`0${i + 1} / 04`),
        `guide page ${i + 1} is not “${title}”`,
      );
      if (i < 3) await click(`${guide} .fk-step-actions button:last-child`);
    }
    await shoot("guide", "#assembly-guide");
    await click(`${guide} .fk-zoom`);
    await until(`document.querySelector(".fk-manual dialog").open`, "the guide does not enlarge");
    await press("ArrowLeft");
    await sleep(50);
    expect((await text(".fk-manual dialog")).includes(STEPS[2] ?? ""), "arrow keys do not page");
    await shoot("guide-large");
    await press("Escape");
    await until(`!document.querySelector(".fk-manual dialog").open`, "the guide does not close");
    await click(`${guide} .fk-pdf`);
    const pdf = join(saved, "mycuts-riser-700x260x130-assembly.pdf");
    for (let i = 0; i < 200 && !existsSync(pdf); i++) await sleep(50);
    expect(existsSync(pdf), `no guide PDF, only ${readdirSync(saved)}`);
    if (existsSync(pdf)) {
      const pages = pdfPages(pdf);
      expect(pages.length === 4, `the PDF has ${pages.length} pages`);
      for (const [i, title] of STEPS.entries())
        expect(
          [title, kit, `0${i + 1} / 04`, "PROTOTYPE"].every((part) => pages[i]?.includes(part)),
          `PDF page ${i + 1} lacks its title, size, number, or prototype label`,
        );
      if (values.shots) await writeFile(join(values.shots, "guide.pdf"), readFileSync(pdf));
    }
    await shoot("footer", ".fk-end");

    if (screen.touch) {
      await page.run(`document.querySelector("#kit-view").scrollIntoView({ block: "center" })`);
      const from = await page.run(
        `(() => { const b = document.querySelector("#kit-view canvas").getBoundingClientRect(); return { x: b.x + b.width / 2, y: b.y + b.height / 2, scroll: scrollY }; })()`,
      );
      const swipe = async (dx: number, dy: number) => {
        for (let i = 0; i <= 12; i++) {
          await page.send("Input.dispatchTouchEvent", {
            type: i ? "touchMove" : "touchStart",
            touchPoints: [{ x: from.x + i * dx, y: from.y + i * dy }],
          });
          await sleep(16);
        }
        await page.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
        await sleep(200);
      };
      const facing = await drawing();
      await swipe(8, 0);
      expect((await drawing()) !== facing, "swiping sideways does not turn the drawing");
      await swipe(0, -10);
      expect(
        (await page.run(`scrollY`)) > from.scroll + 50,
        "swiping up on the drawing does not scroll the page",
      );
    }

    // Links on the page, links from elsewhere, and links from before this page existed.
    const broken = await page.run(`(async () => { const bad = [];
      for (const a of document.querySelectorAll("a[href]")) {
        const url = new URL(a.href);
        if (url.origin !== location.origin) continue;
        const id = url.hash.slice(1);
        if (url.pathname === location.pathname) {
          if (id && !["pricing", "install", "mcp"].includes(id) && !document.getElementById(id)) bad.push(a.innerText);
        } else if (!(await fetch(url)).ok) bad.push(a.innerText);
      } return bad; })()`);
    expect(broken.length === 0, `broken links: ${broken.join(", ")}`);
    await open("?kit=box#mcp");
    await until(`document.querySelector(".fk-info").open`, "a link to #mcp does not open it");
    expect((await text("#kit-view figcaption")).includes("FLAT-PACK"), "?kit=box shows plans");
    await open("#kit-brief");
    await until(`scrollY > 500`, "a link to a section does not scroll there");
    await page.send("Page.navigate", { url: "about:blank" });
    await page.send("Page.navigate", { url: `${site.url}#riser-450/sheet` });
    await until(`location.pathname.endsWith("/kits/")`, "an old kit link stays on the front page");
    await page.run(READY);
    expect(
      (await page.run(`location.hash + document.getElementById("panel-sheet").hidden`)) ===
        "#riser-450/sheetfalse",
      "an old kit link opens something else",
    );
  } catch (error) {
    wrong.push(error instanceof Error ? error.message : String(error));
  } finally {
    page.close();
    await browser.close();
    site.close();
    rmSync(saved, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
  }
  return { name: `${screen.name}, served at ${screen.prefix}`, wrong };
}

const results = await Promise.all(SCREENS.map(check));
for (const { name, wrong } of results) {
  console.log(`${wrong.length ? "FAIL" : "ok  "} landing page, ${name}`);
  for (const problem of new Set(wrong)) console.log(`       ${problem}`);
}
process.exitCode = results.some((r) => r.wrong.length) ? 1 : 0;
