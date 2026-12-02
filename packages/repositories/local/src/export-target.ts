// Delivers a package to a local directory: written beside the destination, then renamed into
// place, so a reader never sees half a package (SPEC §11.1).
import { randomUUID } from "node:crypto";
import { realpathSync } from "node:fs";
import { mkdir, readdir, readFile, rename, rm, stat, writeFile } from "node:fs/promises";
import { basename, dirname, isAbsolute, join, relative, resolve, sep } from "node:path";
import { DomainError, type ExportTarget } from "@mycuts/domain";
import { inside, listFiles } from "./repository.ts";

export interface LocalExportOptions {
  /** When set, destinations must lie inside this directory (MCP keeps paths in the project root, SPEC §15.2). */
  allowedRoot?: string;
  /** Relative destinations resolve against this directory. */
  baseDir?: string;
}

/**
 * Resolves a path through symlinks/junctions even when trailing leaf segments do not yet exist:
 * walks up to the nearest existing ancestor, resolves its real path, and re-attaches the remaining
 * leaf segments.
 */
export function canonicalizePath(targetPath: string): string {
  const abs = resolve(targetPath);
  const missing: string[] = [];
  let current = abs;
  for (;;) {
    try {
      const real = realpathSync(current);
      return missing.length ? join(real, ...missing.reverse()) : real;
    } catch (error) {
      const code = (error as NodeJS.ErrnoException)?.code;
      if (code !== "ENOENT" && code !== "ENOTDIR") throw error;
      const parent = dirname(current);
      if (parent === current) {
        return missing.length ? join(current, ...missing.reverse()) : current;
      }
      missing.push(basename(current));
      current = parent;
    }
  }
}

function normalizeForComparison(p: string): string {
  return process.platform === "win32" ? p.toLowerCase() : p;
}

function isStrictlyInside(root: string, candidate: string): boolean {
  const rel = relative(normalizeForComparison(root), normalizeForComparison(candidate));
  return Boolean(
    rel && rel !== "." && rel !== ".." && !rel.startsWith(`..${sep}`) && !isAbsolute(rel),
  );
}

/**
 * Resolves `destination` relative to `baseDir` (defaulting to `allowedRoot`) and guarantees via
 * `fs.realpathSync` that neither lexical traversal nor directory symlinks/junctions escape
 * `allowedRoot` (including when the target leaf does not yet exist).
 */
export function resolveContainedSubdir(
  allowedRoot: string,
  destination: string,
  baseDir: string = allowedRoot,
): string {
  if (!destination || typeof destination !== "string") {
    throw new DomainError("INVALID_INPUT", "destination is required", [
      { field: "destination", message: "is required" },
    ]);
  }
  const rootAbs = resolve(allowedRoot);
  const full = resolve(baseDir, destination);
  const realRoot = canonicalizePath(rootAbs);
  const realFull = canonicalizePath(full);
  if (!isStrictlyInside(rootAbs, full) || !isStrictlyInside(realRoot, realFull)) {
    throw new DomainError("EXPORT_DESTINATION_INVALID", `Destinations must be inside ${rootAbs}`, [
      { field: "destination", message: "is outside the allowed root" },
    ]);
  }
  return full;
}

export class LocalExportTarget implements ExportTarget {
  private readonly allowedRoot: string | null;
  private readonly baseDir: string;

  constructor(options: LocalExportOptions = {}) {
    this.allowedRoot = options.allowedRoot ? resolve(options.allowedRoot) : null;
    this.baseDir = resolve(options.baseDir ?? process.cwd());
  }

  private resolveDestination(destination: string): string {
    if (this.allowedRoot) {
      return resolveContainedSubdir(this.allowedRoot, destination, this.baseDir);
    }
    return resolve(this.baseDir, destination);
  }

  async deliver(
    destination: string,
    files: Array<{ path: string; bytes: Uint8Array }>,
  ): Promise<string> {
    const target = this.resolveDestination(destination);
    try {
      const info = await stat(target);
      if (!info.isDirectory() || (await readdir(target)).length > 0) {
        throw new DomainError(
          "EXPORT_DESTINATION_INVALID",
          `${target} must be absent or an empty directory`,
          [{ field: "destination", message: "is not empty" }],
        );
      }
      await rm(target, { recursive: true });
    } catch (error) {
      if (error instanceof DomainError) throw error;
      if ((error as NodeJS.ErrnoException).code !== "ENOENT") throw error;
    }
    const partial = join(dirname(target), `.${randomUUID()}.partial`);
    try {
      for (const file of files) {
        const out = inside(partial, file.path);
        await mkdir(dirname(out), { recursive: true });
        await writeFile(out, file.bytes);
      }
      await mkdir(dirname(target), { recursive: true });
      await rename(partial, target);
    } finally {
      await rm(partial, { recursive: true, force: true });
    }
    return target;
  }

  async readBack(destination: string, path: string): Promise<Uint8Array> {
    return readFile(inside(this.resolveDestination(destination), path));
  }

  async list(destination: string): Promise<string[]> {
    return listFiles(this.resolveDestination(destination));
  }
}
