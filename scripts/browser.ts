// Drives an installed Chrome over its own protocol, so checks and pictures need no extra package.
// CHROME=<path> picks the browser.
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync } from "node:fs";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { extname, join, resolve } from "node:path";

const TYPES: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".js": "text/javascript",
  ".css": "text/css",
  ".woff2": "font/woff2",
};

/** Serves a folder under /mycuts/, as GitHub Pages does, or under another prefix. */
export async function serve(folder: string, prefix = "/mycuts/") {
  const root = resolve(folder);
  const server = createServer((req, res) => {
    const path = decodeURIComponent(new URL(req.url ?? "/", "http://localhost").pathname);
    let file = resolve(root, `.${path.slice(prefix.length - 1)}`);
    if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
    if (!path.startsWith(prefix) || !file.startsWith(root) || !existsSync(file)) {
      res.writeHead(404).end();
      return;
    }
    res.writeHead(200, { "Content-Type": TYPES[extname(file)] ?? "application/octet-stream" });
    res.end(readFileSync(file));
  });
  await new Promise<void>((done) => server.listen(0, "127.0.0.1", done));
  const url = `http://127.0.0.1:${(server.address() as AddressInfo).port}${prefix}`;
  return { url, close: () => server.close() };
}

const chrome =
  process.env.CHROME ??
  [
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
  ].find((path) => existsSync(path));
if (!chrome) throw new Error("Chrome was not found. Set CHROME to its path.");

export const sleep = (ms: number) => new Promise((done) => setTimeout(done, ms));

export async function launch(flags: string[]) {
  const profile = mkdtempSync(join(tmpdir(), "mycuts-chrome-"));
  const child = spawn(
    chrome as string,
    ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${profile}`]
      .concat(["--no-first-run", "--hide-scrollbars"], flags)
      .concat(process.env.CI ? ["--no-sandbox"] : [], "about:blank"),
    { stdio: "ignore" },
  );
  const portFile = join(profile, "DevToolsActivePort");
  for (let i = 0; i < 150 && !existsSync(portFile); i++) await sleep(100);
  const port = readFileSync(portFile, "utf8").split("\n")[0] ?? "";
  return {
    port,
    async close() {
      const exited = new Promise((done) => child.once("exit", done));
      child.kill();
      await exited;
      try {
        rmSync(profile, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 });
      } catch {} // Windows may hold the temporary profile a little longer
    },
  };
}

/** Opens a tab. `problems` collects page and console errors, failed requests, and requests to
 * other sites. */
export async function openPage(port: string, home: string) {
  const opened = await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" });
  const target = (await opened.json()) as { webSocketDebuggerUrl: string };
  const socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((done) => socket.addEventListener("open", done, { once: true }));
  // biome-ignore lint/suspicious/noExplicitAny: Chrome protocol messages are untyped here
  const waiting = new Map<number, (message: any) => void>();
  const problems: string[] = [];
  let id = 0;
  socket.addEventListener("message", (event) => {
    const message = JSON.parse(String(event.data));
    if (message.id) waiting.get(message.id)?.(message);
    const { method, params } = message;
    if (method === "Runtime.exceptionThrown") problems.push(params.exceptionDetails.text);
    if (method === "Runtime.consoleAPICalled" && params.type === "error")
      problems.push(`console: ${params.args[0]?.value ?? params.args[0]?.description}`);
    if (method === "Network.responseReceived" && params.response.status >= 400)
      problems.push(`${params.response.status} ${params.response.url}`);
    if (method === "Network.requestWillBeSent" && !/^(data|blob|about):/.test(params.request.url)) {
      if (!params.request.url.startsWith(new URL(home).origin))
        problems.push(`outside request ${params.request.url}`);
    }
  });
  const send = (method: string, params: object = {}) =>
    // biome-ignore lint/suspicious/noExplicitAny: as above
    new Promise<any>((done, fail) => {
      waiting.set(++id, (m) => (m.error ? fail(new Error(m.error.message)) : done(m.result)));
      socket.send(JSON.stringify({ id, method, params }));
    });
  const run = async (expression: string) => {
    const out = await send("Runtime.evaluate", {
      expression,
      awaitPromise: true,
      returnByValue: true,
    });
    if (out.exceptionDetails)
      throw new Error(out.exceptionDetails.exception?.description ?? "page error");
    return out.result.value;
  };
  await Promise.all(["Page.enable", "Runtime.enable", "Network.enable"].map((m) => send(m)));
  return { send, run, problems, close: () => socket.close() };
}

/** Resolves with the renderer in use once the viewer has drawn a model. */
export const READY = `new Promise((done, fail) => { const t = Date.now(); (function look() {
  const ready = document.body?.dataset.ready;
  if (ready) requestAnimationFrame(() => requestAnimationFrame(() => done(ready)));
  else if (Date.now() - t > 20000) fail(new Error("the model did not load in 20 s"));
  else setTimeout(look, 50); })(); })`;

export const WITH_WEBGL = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"];
export const WITHOUT_WEBGL = ["--disable-3d-apis"];
