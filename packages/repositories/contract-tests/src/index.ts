// Behaviour every DesignRepository adapter must share (SPEC §17.5): revisions, idempotency
// records, build immutability, package staging, and the single-writer guarantee. The local
// adapter runs it now; the Postgres adapter will run the same suite in Phase 3.
import { canonicalSha256 } from "@mycuts/design-schema";
import type { Build, DesignRevision, DesignSpec } from "@mycuts/design-schema/types";
import {
  type DesignRepository,
  DomainError,
  type OperationRecord,
  type ProjectRecord,
} from "@mycuts/domain";
import { describe, expect, it } from "vitest";

export interface RepositoryHarness {
  repository: DesignRepository;
  /** Writes a file into a staged package directory, as the compiler would. */
  writeStaged(stagedDir: string, file: string, bytes: Uint8Array): Promise<void>;
}

const spec = (width: number): DesignSpec => ({
  schemaVersion: "0.1.0",
  template: { id: "contract.fixture", version: "0.1.0" },
  units: "mm",
  coordinateSystem: "right-handed-z-up",
  parameters: { width },
  materialSelection: {
    profileId: "contract.material",
    profileVersion: "0.1.0",
    stockThicknessMeasuredMm: null,
    stockBatchId: null,
  },
  finishSelection: { profileId: "finish.unselected", version: "0.1.0" },
  accessories: [],
  equipment: [],
  requirements: {
    loadCaseSetId: null,
    assemblyToolPreference: "minimal",
    maximumPackagedPartLengthMm: null,
  },
});

const at = "2026-11-02T00:00:00.000Z";
const projectId = "prj_contract-fixture-0001";

function revision(n: number, parent: string | null, width: number): DesignRevision {
  const s = spec(width);
  return {
    schemaVersion: "0.1.0",
    projectId,
    revisionId: `rev_contract-fixture-000${n}`,
    parentRevisionId: parent,
    revisionNumber: n,
    operationId: `op-contract-${n}`,
    createdAt: at,
    specSha256: canonicalSha256(s),
    spec: s,
  };
}

const op = (r: DesignRevision): OperationRecord => ({
  operationId: r.operationId,
  command: r.revisionNumber === 1 ? "create_design" : "modify_design",
  payloadSha256: "a".repeat(64),
  projectId,
  revisionId: r.revisionId,
  recordedAt: at,
});

const project = (head: DesignRevision, count: number): ProjectRecord => ({
  schemaVersion: "0.1.0",
  projectId,
  createdAt: at,
  template: { id: "contract.fixture", version: "0.1.0" },
  headRevisionId: head.revisionId,
  revisionCount: count,
});

const build = (state: Build["state"], extra: Partial<Build> = {}): Build => ({
  schemaVersion: "0.1.0",
  buildId: "bld_contract-fixture-0001",
  projectId,
  revisionId: "rev_contract-fixture-0001",
  buildKey: "b".repeat(64),
  inputSha256: "c".repeat(64),
  state,
  attempt: 1,
  createdAt: at,
  startedAt: null,
  finishedAt: null,
  packagePath: null,
  manifestSha256: null,
  summary: null,
  diagnostics: [],
  ...extra,
});

async function codeOf(promise: Promise<unknown>): Promise<string> {
  try {
    await promise;
    return "resolved";
  } catch (error) {
    return error instanceof DomainError ? error.code : `unexpected: ${String(error)}`;
  }
}

export function repositoryContract(name: string, makeHarness: () => Promise<RepositoryHarness>) {
  describe(`${name} repository contract`, () => {
    async function created() {
      const harness = await makeHarness();
      const first = revision(1, null, 1400);
      await harness.repository.createProject({
        project: project(first, 1),
        revision: first,
        catalogLock: [],
        operation: op(first),
      });
      return { ...harness, first };
    }

    it("reads back exactly what a create wrote", async () => {
      const { repository, first } = await created();
      expect(await repository.getProject(projectId)).toEqual(project(first, 1));
      expect(await repository.getRevision(projectId, first.revisionId)).toEqual(first);
      expect(await repository.getOperation(projectId, first.operationId)).toEqual(op(first));
      expect(await repository.findOperation(first.operationId)).toEqual(op(first));
      expect(await repository.getCatalogLock(projectId)).toEqual([]);
    });

    it("refuses a second project in the same place", async () => {
      const { repository, first } = await created();
      expect(
        await codeOf(
          repository.createProject({
            project: project(first, 1),
            revision: first,
            catalogLock: [],
            operation: op(first),
          }),
        ),
      ).toBe("PROJECT_EXISTS");
    });

    it("appends revisions against the expected head and rejects a stale one", async () => {
      const { repository, first } = await created();
      const second = revision(2, first.revisionId, 1500);
      await repository.appendRevision(projectId, {
        revision: second,
        expectedRevisionId: first.revisionId,
        operation: op(second),
      });
      const stale = revision(3, first.revisionId, 1600);
      expect(
        await codeOf(
          repository.appendRevision(projectId, {
            revision: stale,
            expectedRevisionId: first.revisionId,
            operation: op(stale),
          }),
        ),
      ).toBe("REVISION_CONFLICT");
      const head = await repository.getProject(projectId);
      expect(head.headRevisionId).toBe(second.revisionId);
      expect((await repository.listRevisions(projectId)).map((r) => r.revisionNumber)).toEqual([
        1, 2,
      ]);
      expect(await repository.getRevision(projectId, first.revisionId)).toEqual(first);
    });

    it("never overwrites a revision", async () => {
      const { repository, first } = await created();
      const clash = { ...revision(2, first.revisionId, 1500), revisionId: first.revisionId };
      expect(
        await codeOf(
          repository.appendRevision(projectId, {
            revision: clash,
            expectedRevisionId: first.revisionId,
            operation: op(clash),
          }),
        ),
      ).not.toBe("resolved");
      expect(await repository.getRevision(projectId, first.revisionId)).toEqual(first);
    });

    it("keeps a succeeded build immutable", async () => {
      const { repository } = await created();
      await repository.putBuild(build("queued"));
      await repository.putBuild(
        build("succeeded", { packagePath: "x", manifestSha256: "d".repeat(64) }),
      );
      expect(await codeOf(repository.putBuild(build("failed")))).toBe("INVALID_INPUT");
      expect((await repository.getBuild(projectId, "bld_contract-fixture-0001")).state).toBe(
        "succeeded",
      );
    });

    it("stages, commits, and serves package files within one exclusive section", async () => {
      const { repository, writeStaged } = await created();
      const packagePath = await repository.exclusive(projectId, async () => {
        const staged = await repository.stagePackage(projectId, "bld_contract-fixture-0001", 1);
        await writeStaged(staged, "manifest.json", new TextEncoder().encode("{}"));
        await writeStaged(staged, "parts/a.step", new TextEncoder().encode("STEP"));
        expect(await repository.listStaged(staged)).toEqual(["manifest.json", "parts/a.step"]);
        return repository.commitPackage(projectId, "bld_contract-fixture-0001", staged);
      });
      expect(await repository.listPackageFiles(projectId, packagePath)).toEqual([
        "manifest.json",
        "parts/a.step",
      ]);
      expect(
        new TextDecoder().decode(
          await repository.readPackageFile(projectId, packagePath, "parts/a.step"),
        ),
      ).toBe("STEP");
      expect(
        await codeOf(
          repository.readPackageFile(projectId, packagePath, "../../mycuts-project.json"),
        ),
      ).toBe("NOT_FOUND");
    });

    it("runs exclusive sections one at a time", async () => {
      const { repository } = await created();
      const events: string[] = [];
      const section = (label: string) =>
        repository.exclusive(projectId, async () => {
          events.push(`${label}:start`);
          await new Promise((r) => setTimeout(r, 20));
          events.push(`${label}:end`);
        });
      await Promise.all([section("a"), section("b")]);
      expect(events).toEqual(["a:start", "a:end", "b:start", "b:end"]);
    });
  });
}
