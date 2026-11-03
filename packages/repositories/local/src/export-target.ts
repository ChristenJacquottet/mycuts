// Delivers a package to a local directory: written beside the destination, then renamed into
// place, so a reader never sees half a package (SPEC §11.1).
import { randomUUID } from "node:crypto";
import { mkdir, readdir, readFile, rename, rm, stat, writeFile } from "node:fs/promises";
import { dirname, join, resolve, sep } from "node:path";
import { DomainError, type ExportTarget } from "@mycuts/domain";
import { inside, listFiles } from "./repository.ts";

export interface LocalExportOptions {
  /** When set, destinations must lie inside this directory (MCP keeps paths in the project root, SPEC §15.2). */
  allowedRoot?: string;
  /** Relative destinations resolve against this directory. */
  baseDir?: string;
}

export class LocalExportTarget implements ExportTarget {
  private readonly allowedRoot: string | null;
  private readonly baseDir: string;

  constructor(options: LocalExportOptions = {}) {
    this.allowedRoot = options.allowedRoot ? resolve(options.allowedRoot) : null;
    this.baseDir = resolve(options.baseDir ?? process.cwd());
  }

  private resolveDestination(destination: string): string {
    const full = resolve(this.baseDir, destination);
    if (this.allowedRoot && !full.startsWith(this.allowedRoot + sep)) {
      throw new DomainError(
        "EXPORT_DESTINATION_INVALID",
        `Destinations must be inside ${this.allowedRoot}`,
        [{ field: "destination", message: "is outside the allowed root" }],
      );
    }
    return full;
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
