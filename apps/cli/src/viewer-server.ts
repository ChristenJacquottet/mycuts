// Safe loopback-only HTTP server for inspecting an exported manufacturing package or project's
// latest build in the browser (`mycuts view <project-or-package> [--port 8731] [--no-open]`).
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { readFile, stat } from "node:fs/promises";
import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { extname, join, resolve } from "node:path";
import { DomainError } from "@mycuts/domain";
import { LocalProject, resolveContainedSubdir } from "@mycuts/fabrication-sdk";

const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml; charset=utf-8",
  ".glb": "model/gltf-binary",
  ".csv": "text/csv; charset=utf-8",
  ".dxf": "image/vnd.dxf",
  ".step": "model/step",
  ".md": "text/markdown; charset=utf-8",
};

const CSP =
  "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'";

export interface ViewerHandle {
  server: Server;
  port: number;
  url: string;
  packageDir: string;
  close(): Promise<void>;
}

/** Resolves either an exported package directory or a project directory (latest succeeded build). */
export async function resolveViewPackageDir(inputPath: string): Promise<string> {
  const dir = resolve(inputPath);
  if (existsSync(join(dir, "manifest.json")) && existsSync(join(dir, "preview", "viewer.html"))) {
    return dir;
  }
  if (existsSync(join(dir, "mycuts-project.json"))) {
    const project = await LocalProject.open(dir);
    const design = await project.get();
    if (!design.latestBuild?.packagePath || design.latestBuild.state !== "succeeded") {
      throw new DomainError(
        "NO_SUCCESSFUL_BUILD",
        `Project ${dir} has no successful build yet. Run \`mycuts build\` first.`,
      );
    }
    const pkgDir = resolveContainedSubdir(dir, design.latestBuild.packagePath, dir);
    if (!existsSync(join(pkgDir, "preview", "viewer.html"))) {
      throw new DomainError(
        "NOT_FOUND",
        `Package ${pkgDir} does not contain preview/viewer.html. Rebuild with mycuts >=0.1.0.`,
      );
    }
    return pkgDir;
  }
  throw new DomainError(
    "NOT_FOUND",
    `${dir} is neither an exported manufacturing package nor a mycuts project directory.`,
  );
}

export async function startViewerServer(
  inputPath: string,
  options: { port?: number } = {},
): Promise<ViewerHandle> {
  const packageDir = await resolveViewPackageDir(inputPath);
  const requestedPort = options.port ?? 8731;

  const server = createServer(async (req, res) => {
    const method = req.method ?? "GET";
    if (method !== "GET" && method !== "HEAD") {
      res.writeHead(405, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("Method Not Allowed");
      return;
    }
    let pathname = "/";
    try {
      pathname = decodeURIComponent(new URL(req.url ?? "/", "http://127.0.0.1").pathname);
    } catch {
      res.writeHead(400, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("Bad Request");
      return;
    }
    if (pathname === "/" || pathname === "/index.html") {
      res.writeHead(302, { Location: "/preview/viewer.html" });
      res.end();
      return;
    }
    const rel = pathname.replace(/^\/+/, "");
    let target: string;
    try {
      target = resolveContainedSubdir(packageDir, rel, packageDir);
    } catch {
      res.writeHead(403, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("Forbidden");
      return;
    }
    try {
      const info = await stat(target);
      if (!info.isFile()) {
        res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
        res.end("Not Found");
        return;
      }
      const body = await readFile(target);
      const mime = MIME[extname(target).toLowerCase()] ?? "application/octet-stream";
      res.writeHead(200, {
        "Content-Type": mime,
        "Content-Length": String(body.byteLength),
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Content-Security-Policy": CSP,
      });
      res.end(method === "HEAD" ? undefined : body);
    } catch {
      res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
      res.end("Not Found");
    }
  });

  await new Promise<void>((done, fail) => {
    server.once("error", fail);
    server.listen(requestedPort, "127.0.0.1", () => {
      server.off("error", fail);
      done();
    });
  });

  const addr = server.address() as AddressInfo;
  const url = `http://127.0.0.1:${addr.port}/preview/viewer.html`;
  return {
    server,
    port: addr.port,
    url,
    packageDir,
    close: () =>
      new Promise<void>((done, fail) => {
        server.close((err) => (err ? fail(err) : done()));
      }),
  };
}

export function openInBrowser(url: string): void {
  const cmd =
    process.platform === "win32"
      ? ["cmd", ["/c", "start", "", url]]
      : process.platform === "darwin"
        ? ["open", [url]]
        : ["xdg-open", [url]];
  const child = spawn(cmd[0] as string, cmd[1] as string[], {
    detached: true,
    stdio: "ignore",
  });
  child.unref();
}
