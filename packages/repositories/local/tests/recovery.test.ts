// Crash recovery and the single-writer lock, exercised against the real filesystem.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { hostname, tmpdir } from "node:os";
import { join } from "node:path";
import { canonicalSha256, sha256Hex } from "@mycuts/design-schema";
import type { Build, DesignRevision, DesignSpec } from "@mycuts/design-schema/types";
import { DomainError } from "@mycuts/domain";
import { describe, expect, it } from "vitest";
import { LocalRepository } from "../src/index.ts";

const at = "2026-11-02T00:00:00.000Z";
const projectId = "prj_recovery-fixture-01";
const spec = { schemaVersion: "0.1.0", parameters: {} } as unknown as DesignSpec;
const revision: DesignRevision = {
  schemaVersion: "0.1.0",
  projectId,
  revisionId: "rev_recovery-fixture-01",
  parentRevisionId: null,
  revisionNumber: 1,
  operationId: "op-recovery-create",
  createdAt: at,
  specSha256: canonicalSha256(spec),
  spec,
};

async function project() {
  const root = await mkdtemp(join(tmpdir(), "mycuts-recovery-"));
  const repo = new LocalRepository(root, { lockTimeoutMs: 300 });
  await repo.createProject({
    project: {
      schemaVersion: "0.1.0",
      projectId,
      createdAt: at,
      template: { id: "t", version: "0.1.0" },
      headRevisionId: revision.revisionId,
      revisionCount: 1,
    },
    revision,
    catalogLock: [],
    operation: {
      operationId: revision.operationId,
      command: "create_design",
      payloadSha256: "a".repeat(64),
      projectId,
      revisionId: revision.revisionId,
      recordedAt: at,
    },
  });
  return { root, repo };
}

function deadPid(): number {
  const child = spawnSync(process.execPath, ["-e", "process.stdout.write(String(process.pid))"], {
    encoding: "utf8",
  });
  return Number(child.stdout);
}

describe("local repository recovery", () => {
  it("finishes or discards what a writer left when it died mid-build", async () => {
    const { root, repo } = await project();
    const running: Build = {
      schemaVersion: "0.1.0",
      buildId: "bld_recovery-fixture-01",
      projectId,
      revisionId: revision.revisionId,
      buildKey: "b".repeat(64),
      inputSha256: "c".repeat(64),
      state: "running",
      attempt: 1,
      createdAt: at,
      startedAt: at,
      finishedAt: null,
      packagePath: null,
      manifestSha256: null,
      summary: null,
      diagnostics: [],
    };
    await repo.putBuild(running);
    await mkdir(join(root, "builds", running.buildId, "package"), { recursive: true });
    await mkdir(join(root, ".mycuts", "staging", "bld_x-1"), { recursive: true });
    await writeFile(
      join(root, ".mycuts", "lock"),
      JSON.stringify({ pid: deadPid(), hostname: hostname(), acquiredAt: at }),
    );

    await repo.exclusive(projectId, async () => undefined);

    const after = await repo.getBuild(projectId, running.buildId);
    expect(after.state).toBe("interrupted");
    expect(after.diagnostics[0]?.code).toBe("INTERRUPTED");
    expect(existsSync(join(root, "builds", running.buildId, "package"))).toBe(false);
    expect(existsSync(join(root, ".mycuts", "staging", "bld_x-1"))).toBe(false);
    expect(existsSync(join(root, ".mycuts", "lock"))).toBe(false);
  });

  it("rebuilds an operation record lost between moving the head and recording it", async () => {
    const { root, repo } = await project();
    const opFile = join(root, "operations", `${sha256Hex(revision.operationId)}.json`);
    await rm(opFile);
    await repo.exclusive(projectId, async () => undefined);
    expect(JSON.parse(await readFile(opFile, "utf8"))).toMatchObject({
      operationId: revision.operationId,
      payloadSha256: null,
    });
  });

  it("waits for a live writer, then reports the project as locked", async () => {
    const { root, repo } = await project();
    await writeFile(
      join(root, ".mycuts", "lock"),
      JSON.stringify({ pid: process.pid, hostname: hostname(), acquiredAt: at }),
    );
    const error = await repo.exclusive(projectId, async () => "ran").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(DomainError);
    expect((error as DomainError).code).toBe("REPOSITORY_LOCKED");
  });

  it("leaves no partial file behind a write that never completed", async () => {
    const { root, repo } = await project();
    await mkdir(join(root, ".mycuts", "tmp"), { recursive: true });
    await writeFile(join(root, ".mycuts", "tmp", "orphan.tmp"), "half a revision");
    await repo.exclusive(projectId, async () => undefined);
    expect(existsSync(join(root, ".mycuts", "tmp", "orphan.tmp"))).toBe(false);
    expect(await repo.listRevisions(projectId)).toEqual([revision]);
  });
});
