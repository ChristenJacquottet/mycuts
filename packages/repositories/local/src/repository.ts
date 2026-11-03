// Local filesystem repository (SPEC §17.5): one project per directory, immutable revision JSON,
// build records, a catalog lock, and package directories. Every write goes through a temporary
// file and an atomic rename; a single-writer lock file serializes processes, and an in-process
// queue serializes concurrent calls inside one process (an MCP server, for example).
//
// <root>/
//   mycuts-project.json            project record; the commit point of a create
//   catalog.lock.json              catalog entries and hashes pinned at creation
//   revisions/<revisionId>.json    immutable
//   operations/<sha256(opId)>.json idempotency records
//   builds/<buildId>/build.json    build record
//   builds/<buildId>/package/      committed package, immutable
//   .mycuts/lock                   single-writer lock: {pid, hostname, acquiredAt}
//   .mycuts/staging/, .mycuts/tmp/ scratch space, cleared on recovery
import { AsyncLocalStorage } from "node:async_hooks";
import { randomUUID } from "node:crypto";
import { constants } from "node:fs";
import { mkdir, open, readdir, readFile, rename, rm, stat } from "node:fs/promises";
import { hostname } from "node:os";
import { dirname, join, relative, resolve, sep } from "node:path";
import type { CatalogLockEntry } from "@mycuts/catalog";
import { sha256Hex } from "@mycuts/design-schema";
import type { Build, DesignRevision } from "@mycuts/design-schema/types";
import {
  type DesignRepository,
  DomainError,
  type OperationRecord,
  type ProjectRecord,
} from "@mycuts/domain";

const PROJECT_FILE = "mycuts-project.json";
const LOCK_FILE = ".mycuts/lock";
const STAGING = ".mycuts/staging";
const TMP = ".mycuts/tmp";

export interface LocalRepositoryOptions {
  /** How long to wait for another process's lock before failing with REPOSITORY_LOCKED. */
  lockTimeoutMs?: number;
}

function isMissing(error: unknown): boolean {
  return (error as NodeJS.ErrnoException)?.code === "ENOENT";
}

function processAlive(pid: number): boolean {
  try {
    process.kill(pid, 0);
    return true;
  } catch (error) {
    return (error as NodeJS.ErrnoException).code === "EPERM";
  }
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export class LocalRepository implements DesignRepository {
  readonly root: string;
  private readonly lockTimeoutMs: number;
  private readonly held = new AsyncLocalStorage<true>();
  private queue: Promise<unknown> = Promise.resolve();

  constructor(root: string, options: LocalRepositoryOptions = {}) {
    this.root = resolve(root);
    this.lockTimeoutMs = options.lockTimeoutMs ?? 120_000;
  }

  // ---- paths and primitive IO ----

  private path(...parts: string[]): string {
    const full = resolve(this.root, ...parts);
    if (full !== this.root && !full.startsWith(this.root + sep)) {
      throw new DomainError("NOT_FOUND", "Path escapes the project directory");
    }
    return full;
  }

  private async writeAtomic(
    rel: string,
    data: string | Uint8Array,
    immutable = false,
  ): Promise<void> {
    const target = this.path(rel);
    if (immutable && (await this.exists(rel))) {
      throw new DomainError("INVALID_INPUT", `${rel} already exists and is immutable`);
    }
    await mkdir(this.path(TMP), { recursive: true });
    await mkdir(dirname(target), { recursive: true });
    const temp = this.path(TMP, `${randomUUID()}.tmp`);
    const handle = await open(temp, "wx");
    try {
      await handle.writeFile(data);
      await handle.sync();
    } finally {
      await handle.close();
    }
    await rename(temp, target);
    await this.syncDir(dirname(target));
  }

  private async syncDir(dir: string): Promise<void> {
    try {
      const handle = await open(dir, constants.O_RDONLY);
      try {
        await handle.sync();
      } finally {
        await handle.close();
      }
    } catch {
      // Directory fsync is unsupported on some platforms; the rename is still atomic.
    }
  }

  private async exists(rel: string): Promise<boolean> {
    try {
      await stat(this.path(rel));
      return true;
    } catch (error) {
      if (isMissing(error)) return false;
      throw error;
    }
  }

  private async readJson<T>(rel: string, what: string): Promise<T> {
    try {
      return JSON.parse(await readFile(this.path(rel), "utf8")) as T;
    } catch (error) {
      if (isMissing(error)) throw new DomainError("NOT_FOUND", `${what} not found`);
      throw error;
    }
  }

  private json(value: unknown): string {
    return `${JSON.stringify(value, null, 2)}\n`;
  }

  // ---- locking and recovery ----

  async exclusive<T>(_projectId: string, fn: () => Promise<T>): Promise<T> {
    if (this.held.getStore()) return fn();
    const run = this.queue.then(() => this.withFileLock(() => this.held.run(true, fn)));
    this.queue = run.catch(() => undefined);
    return run;
  }

  private async withFileLock<T>(fn: () => Promise<T>): Promise<T> {
    await mkdir(this.path(".mycuts"), { recursive: true });
    const deadline = Date.now() + this.lockTimeoutMs;
    for (;;) {
      try {
        const handle = await open(this.path(LOCK_FILE), "wx");
        await handle.writeFile(
          JSON.stringify({
            pid: process.pid,
            hostname: hostname(),
            acquiredAt: new Date().toISOString(),
          }),
        );
        await handle.close();
        break;
      } catch (error) {
        if ((error as NodeJS.ErrnoException).code !== "EEXIST") throw error;
        if (await this.breakStaleLock()) continue;
        if (Date.now() > deadline) {
          throw new DomainError(
            "REPOSITORY_LOCKED",
            "Another process is writing to this project. Try again when it finishes.",
          );
        }
        await sleep(100);
      }
    }
    try {
      await this.recover();
      return await fn();
    } finally {
      await rm(this.path(LOCK_FILE), { force: true });
    }
  }

  private async breakStaleLock(): Promise<boolean> {
    try {
      const owner = JSON.parse(await readFile(this.path(LOCK_FILE), "utf8")) as {
        pid: number;
        hostname: string;
      };
      if (owner.hostname === hostname() && !processAlive(owner.pid)) {
        await rm(this.path(LOCK_FILE), { force: true });
        return true;
      }
      return false;
    } catch (error) {
      // A lock file mid-write has no JSON yet; treat it as held.
      return isMissing(error);
    }
  }

  /** Runs under the lock: whatever a crashed writer left behind is finished or discarded. */
  private async recover(): Promise<void> {
    await rm(this.path(STAGING), { recursive: true, force: true });
    await rm(this.path(TMP), { recursive: true, force: true });
    if (!(await this.exists(PROJECT_FILE))) return;
    for (const build of await this.listBuilds("")) {
      if (build.state === "queued" || build.state === "running") {
        await rm(this.path("builds", build.buildId, "package"), { recursive: true, force: true });
        await this.writeAtomic(
          join("builds", build.buildId, "build.json"),
          this.json({
            ...build,
            state: "interrupted",
            packagePath: null,
            manifestSha256: null,
            summary: null,
            diagnostics: [
              {
                code: "INTERRUPTED",
                message: "The writing process stopped before the build finished.",
                field: null,
              },
            ],
          }),
        );
      }
    }
    // A crash between moving the head and recording the operation leaves the record missing;
    // rebuild it from the head revision so a retry is recognised rather than conflicting.
    const project = await this.readJson<ProjectRecord>(PROJECT_FILE, "Project");
    const head = await this.readJson<DesignRevision>(
      join("revisions", `${project.headRevisionId}.json`),
      "Revision",
    );
    if (!(await this.exists(this.operationPath(head.operationId)))) {
      const record: OperationRecord = {
        operationId: head.operationId,
        command: head.revisionNumber === 1 ? "create_design" : "modify_design",
        payloadSha256: null,
        projectId: project.projectId,
        revisionId: head.revisionId,
        recordedAt: head.createdAt,
      };
      await this.writeAtomic(this.operationPath(head.operationId), this.json(record));
    }
  }

  // ---- projects and revisions ----

  /** The project stored in this directory, or null. */
  async currentProjectId(): Promise<string | null> {
    if (!(await this.exists(PROJECT_FILE))) return null;
    return (await this.readJson<ProjectRecord>(PROJECT_FILE, "Project")).projectId;
  }

  private operationPath(operationId: string): string {
    return join("operations", `${sha256Hex(operationId)}.json`);
  }

  async createProject(input: {
    project: ProjectRecord;
    revision: DesignRevision;
    catalogLock: CatalogLockEntry[];
    operation: OperationRecord;
  }): Promise<void> {
    await this.exclusive(input.project.projectId, async () => {
      if (await this.exists(PROJECT_FILE)) {
        throw new DomainError("PROJECT_EXISTS", `${this.root} already holds a project`);
      }
      // Anything here without a project file is debris from a create that never committed.
      for (const dir of ["revisions", "operations", "builds"])
        await rm(this.path(dir), { recursive: true, force: true });
      await rm(this.path("catalog.lock.json"), { force: true });
      await this.writeAtomic("catalog.lock.json", this.json(input.catalogLock));
      await this.writeAtomic(
        join("revisions", `${input.revision.revisionId}.json`),
        this.json(input.revision),
        true,
      );
      await this.writeAtomic(
        this.operationPath(input.operation.operationId),
        this.json(input.operation),
      );
      await this.writeAtomic(PROJECT_FILE, this.json(input.project), true);
    });
  }

  async getProject(projectId: string): Promise<ProjectRecord> {
    const project = await this.readJson<ProjectRecord>(PROJECT_FILE, "Project");
    if (projectId && project.projectId !== projectId)
      throw new DomainError("NOT_FOUND", "Project not found");
    return project;
  }

  async getRevision(projectId: string, revisionId: string): Promise<DesignRevision> {
    await this.getProject(projectId);
    if (!/^rev_[a-z0-9-]+$/.test(revisionId))
      throw new DomainError("NOT_FOUND", `Revision ${revisionId} not found`);
    return this.readJson<DesignRevision>(
      join("revisions", `${revisionId}.json`),
      `Revision ${revisionId}`,
    );
  }

  async listRevisions(projectId: string): Promise<DesignRevision[]> {
    await this.getProject(projectId);
    const files = (await readdir(this.path("revisions"))).filter((f) => f.endsWith(".json"));
    const revisions = await Promise.all(
      files.map((f) => this.readJson<DesignRevision>(join("revisions", f), f)),
    );
    return revisions.sort((a, b) => a.revisionNumber - b.revisionNumber);
  }

  async appendRevision(
    projectId: string,
    input: { revision: DesignRevision; expectedRevisionId: string; operation: OperationRecord },
  ): Promise<void> {
    await this.exclusive(projectId, async () => {
      const project = await this.getProject(projectId);
      if (project.headRevisionId !== input.expectedRevisionId) {
        throw new DomainError(
          "REVISION_CONFLICT",
          `The design is at revision ${project.headRevisionId}`,
          [{ field: "expectedRevisionId", message: `head is ${project.headRevisionId}` }],
        );
      }
      // Order matters for recovery: revision, then head, then the operation record.
      await this.writeAtomic(
        join("revisions", `${input.revision.revisionId}.json`),
        this.json(input.revision),
        true,
      );
      await this.writeAtomic(
        PROJECT_FILE,
        this.json({
          ...project,
          headRevisionId: input.revision.revisionId,
          revisionCount: project.revisionCount + 1,
        }),
      );
      await this.writeAtomic(
        this.operationPath(input.operation.operationId),
        this.json(input.operation),
      );
    });
  }

  async getOperation(projectId: string, operationId: string): Promise<OperationRecord | null> {
    await this.getProject(projectId);
    return this.findOperation(operationId);
  }

  async findOperation(operationId: string): Promise<OperationRecord | null> {
    try {
      return await this.readJson<OperationRecord>(this.operationPath(operationId), "Operation");
    } catch (error) {
      if (error instanceof DomainError && error.code === "NOT_FOUND") return null;
      throw error;
    }
  }

  async getCatalogLock(projectId: string): Promise<CatalogLockEntry[]> {
    await this.getProject(projectId);
    return this.readJson<CatalogLockEntry[]>("catalog.lock.json", "Catalog lock");
  }

  // ---- builds and packages ----

  async putBuild(build: Build): Promise<void> {
    await this.exclusive(build.projectId, async () => {
      const rel = join("builds", build.buildId, "build.json");
      if (await this.exists(rel)) {
        const current = await this.readJson<Build>(rel, "Build");
        if (current.state === "succeeded") {
          throw new DomainError(
            "INVALID_INPUT",
            `Build ${build.buildId} succeeded and is immutable`,
          );
        }
      }
      await this.writeAtomic(rel, this.json(build));
    });
  }

  async getBuild(projectId: string, buildId: string): Promise<Build> {
    await this.getProject(projectId);
    if (!/^bld_[a-z0-9-]+$/.test(buildId))
      throw new DomainError("NOT_FOUND", `Build ${buildId} not found`);
    return this.readJson<Build>(join("builds", buildId, "build.json"), `Build ${buildId}`);
  }

  async listBuilds(projectId: string): Promise<Build[]> {
    if (projectId) await this.getProject(projectId);
    let dirs: string[];
    try {
      dirs = await readdir(this.path("builds"));
    } catch (error) {
      if (isMissing(error)) return [];
      throw error;
    }
    const builds: Build[] = [];
    for (const dir of dirs) {
      try {
        builds.push(await this.readJson<Build>(join("builds", dir, "build.json"), "Build"));
      } catch (error) {
        if (!(error instanceof DomainError)) throw error;
      }
    }
    return builds.sort(
      (a, b) => a.createdAt.localeCompare(b.createdAt) || a.buildId.localeCompare(b.buildId),
    );
  }

  async stagePackage(_projectId: string, buildId: string, attempt: number): Promise<string> {
    const dir = this.path(STAGING, `${buildId}-${attempt}`);
    await rm(dir, { recursive: true, force: true });
    await mkdir(dir, { recursive: true });
    return dir;
  }

  private stagedDir(stagedDir: string): string {
    const full = resolve(stagedDir);
    if (!full.startsWith(this.path(STAGING) + sep))
      throw new DomainError("NOT_FOUND", "Not a staging directory");
    return full;
  }

  async commitPackage(projectId: string, buildId: string, stagedDir: string): Promise<string> {
    return this.exclusive(projectId, async () => {
      const rel = join("builds", buildId, "package");
      if (await this.exists(rel))
        throw new DomainError("INVALID_INPUT", `Build ${buildId} already has a package`);
      await mkdir(this.path("builds", buildId), { recursive: true });
      await rename(this.stagedDir(stagedDir), this.path(rel));
      await this.syncDir(this.path("builds", buildId));
      return rel.split(sep).join("/");
    });
  }

  async discardStaged(stagedDir: string): Promise<void> {
    await rm(this.stagedDir(stagedDir), { recursive: true, force: true });
  }

  async listStaged(stagedDir: string): Promise<string[]> {
    return listFiles(this.stagedDir(stagedDir));
  }

  async readStaged(stagedDir: string, file: string): Promise<Uint8Array> {
    return readFile(inside(this.stagedDir(stagedDir), file));
  }

  async readPackageFile(projectId: string, packagePath: string, file: string): Promise<Uint8Array> {
    await this.getProject(projectId);
    try {
      return await readFile(inside(this.path(packagePath), file));
    } catch (error) {
      if (isMissing(error)) throw new DomainError("NOT_FOUND", `${file} is not in the package`);
      throw error;
    }
  }

  async listPackageFiles(projectId: string, packagePath: string): Promise<string[]> {
    await this.getProject(projectId);
    return listFiles(this.path(packagePath));
  }

  locatePackageFile(_projectId: string, packagePath: string, file: string): string {
    return inside(this.path(packagePath), file);
  }
}

/** Resolves file under dir, refusing anything that escapes it. */
export function inside(dir: string, file: string): string {
  const full = resolve(dir, file);
  if (!full.startsWith(resolve(dir) + sep))
    throw new DomainError("NOT_FOUND", `${file} is outside the package`);
  return full;
}

/** Every file under dir as a sorted list of POSIX relative paths. */
export async function listFiles(dir: string): Promise<string[]> {
  const entries = await readdir(dir, { recursive: true, withFileTypes: true });
  return entries
    .filter((e) => e.isFile())
    .map((e) => relative(dir, join(e.parentPath, e.name)).split(sep).join("/"))
    .sort();
}
