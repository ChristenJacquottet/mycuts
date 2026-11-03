// TEST SUBSTITUTE: an in-memory DesignRepository for fast domain tests. Package storage is not
// implemented; the local filesystem adapter is the working implementation.
import type { CatalogLockEntry } from "@mycuts/catalog";
import type { Build, DesignRevision } from "@mycuts/design-schema/types";
import { DomainError } from "../src/errors.ts";
import type { DesignRepository, OperationRecord, ProjectRecord } from "../src/ports.ts";

export class MemoryRepositoryForTests implements DesignRepository {
  private project: ProjectRecord | null = null;
  private readonly revisions = new Map<string, DesignRevision>();
  private readonly operations = new Map<string, OperationRecord>();
  private readonly builds = new Map<string, Build>();
  private lock: CatalogLockEntry[] = [];

  async exclusive<T>(_projectId: string, fn: () => Promise<T>) {
    return fn();
  }
  async createProject(input: {
    project: ProjectRecord;
    revision: DesignRevision;
    catalogLock: CatalogLockEntry[];
    operation: OperationRecord;
  }) {
    if (this.project) throw new DomainError("PROJECT_EXISTS", "exists");
    this.project = structuredClone(input.project);
    this.revisions.set(input.revision.revisionId, structuredClone(input.revision));
    this.operations.set(input.operation.operationId, input.operation);
    this.lock = input.catalogLock;
  }
  async getProject(projectId: string) {
    if (!this.project || this.project.projectId !== projectId)
      throw new DomainError("NOT_FOUND", "no project");
    return structuredClone(this.project);
  }
  async getRevision(_projectId: string, revisionId: string) {
    const r = this.revisions.get(revisionId);
    if (!r) throw new DomainError("NOT_FOUND", "no revision");
    return structuredClone(r);
  }
  async listRevisions() {
    return [...this.revisions.values()].sort((a, b) => a.revisionNumber - b.revisionNumber);
  }
  async appendRevision(
    projectId: string,
    input: { revision: DesignRevision; expectedRevisionId: string; operation: OperationRecord },
  ) {
    const project = await this.getProject(projectId);
    if (project.headRevisionId !== input.expectedRevisionId)
      throw new DomainError("REVISION_CONFLICT", "stale");
    this.revisions.set(input.revision.revisionId, input.revision);
    this.project = {
      ...project,
      headRevisionId: input.revision.revisionId,
      revisionCount: project.revisionCount + 1,
    };
    this.operations.set(input.operation.operationId, input.operation);
  }
  async getOperation(_projectId: string, operationId: string) {
    return this.operations.get(operationId) ?? null;
  }
  async findOperation(operationId: string) {
    return this.operations.get(operationId) ?? null;
  }
  async getCatalogLock() {
    return this.lock;
  }
  async putBuild(build: Build) {
    this.builds.set(build.buildId, structuredClone(build));
  }
  async getBuild(_projectId: string, buildId: string) {
    const b = this.builds.get(buildId);
    if (!b) throw new DomainError("NOT_FOUND", "no build");
    return b;
  }
  async listBuilds() {
    return [...this.builds.values()];
  }
  async stagePackage() {
    return "memory://staging";
  }
  async commitPackage(): Promise<string> {
    throw new Error("not implemented in the in-memory substitute");
  }
  async discardStaged() {}
  async listStaged() {
    return [];
  }
  async readStaged(): Promise<Uint8Array> {
    throw new Error("not implemented in the in-memory substitute");
  }
  async readPackageFile(): Promise<Uint8Array> {
    throw new Error("not implemented in the in-memory substitute");
  }
  async listPackageFiles() {
    return [];
  }
  locatePackageFile() {
    return "memory://";
  }
}
