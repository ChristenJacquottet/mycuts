// Ports the domain commands depend on. Local and hosted modes differ only in which adapters
// are bound (ADR-001, ADR-010).
import type { CatalogBundle, CatalogLockEntry } from "@mycuts/catalog";
import type {
  Build,
  CompileRequest,
  DesignRevision,
  TemplateManifest,
} from "@mycuts/design-schema/types";

export interface ProjectRecord {
  schemaVersion: "0.1.0";
  projectId: string;
  createdAt: string;
  template: { id: string; version: string };
  headRevisionId: string;
  revisionCount: number;
}

/** Binds an operation ID to the caller's payload so a retry is recognised (SPEC §15.5). */
export interface OperationRecord {
  operationId: string;
  command: string;
  /** Null only for a record rebuilt during crash recovery, whose payload was not persisted. */
  payloadSha256: string | null;
  projectId: string;
  revisionId: string;
  recordedAt: string;
}

export interface DesignRepository {
  /** Runs fn as the project's single writer. Re-entrant within one call chain. */
  exclusive<T>(projectId: string, fn: () => Promise<T>): Promise<T>;
  createProject(input: {
    project: ProjectRecord;
    revision: DesignRevision;
    catalogLock: CatalogLockEntry[];
    operation: OperationRecord;
  }): Promise<void>;
  getProject(projectId: string): Promise<ProjectRecord>;
  getRevision(projectId: string, revisionId: string): Promise<DesignRevision>;
  listRevisions(projectId: string): Promise<DesignRevision[]>;
  /** Atomically appends a revision if the head is still expectedRevisionId, else REVISION_CONFLICT. */
  appendRevision(
    projectId: string,
    input: { revision: DesignRevision; expectedRevisionId: string; operation: OperationRecord },
  ): Promise<void>;
  getOperation(projectId: string, operationId: string): Promise<OperationRecord | null>;
  /** An operation by ID across every project this repository can see (for create retries). */
  findOperation(operationId: string): Promise<OperationRecord | null>;
  getCatalogLock(projectId: string): Promise<CatalogLockEntry[]>;
  putBuild(build: Build): Promise<void>;
  getBuild(projectId: string, buildId: string): Promise<Build>;
  listBuilds(projectId: string): Promise<Build[]>;
  /** An empty directory the compiler writes a package into. Stage and commit within one exclusive section. */
  stagePackage(projectId: string, buildId: string, attempt: number): Promise<string>;
  /** Moves a staged package into place; returns its path relative to the project. */
  commitPackage(projectId: string, buildId: string, stagedDir: string): Promise<string>;
  discardStaged(stagedDir: string): Promise<void>;
  listStaged(stagedDir: string): Promise<string[]>;
  readStaged(stagedDir: string, file: string): Promise<Uint8Array>;
  readPackageFile(projectId: string, packagePath: string, file: string): Promise<Uint8Array>;
  listPackageFiles(projectId: string, packagePath: string): Promise<string[]>;
  /** Where an adapter can find a committed file (a local path, or a storage key when hosted). */
  locatePackageFile(projectId: string, packagePath: string, file: string): string;
}

/** Where an exported package is delivered. Destination rules belong to the adapter. */
export interface ExportTarget {
  deliver(destination: string, files: Array<{ path: string; bytes: Uint8Array }>): Promise<string>;
  readBack(destination: string, path: string): Promise<Uint8Array>;
  list(destination: string): Promise<string[]>;
}

export interface CompilerDescription {
  toolchain: Record<string, unknown>;
  exportSettings: Record<string, unknown>;
  ruleSetVersion: string;
}

export interface CompilerDiagnostic {
  code: string;
  message: string;
  field: string | null;
}

export type ResolveResult =
  | {
      ok: true;
      parameters: Record<
        string,
        { value: unknown; unit: string | null; basis: string; note: string }
      >;
    }
  | { ok: false; diagnostics: CompilerDiagnostic[] };

export type CompileResult =
  | { ok: true; summary: NonNullable<Build["summary"]> }
  | { ok: false; diagnostics: CompilerDiagnostic[] };

/** The CAD worker (SPEC §11). Python owns geometry; this port is the only way in. */
export interface CadCompiler {
  describe(): Promise<CompilerDescription>;
  resolve(request: CompileRequest): Promise<ResolveResult>;
  compile(request: CompileRequest, outDir: string): Promise<CompileResult>;
}

export interface CatalogPort {
  templateIds(): string[];
  templateVersions(id: string): string[];
  template(id: string, version?: string): TemplateManifest;
  bundle(templateId: string, templateVersion: string): CatalogBundle;
}

export interface Ports {
  repository: DesignRepository;
  compiler: CadCompiler;
  catalog: CatalogPort;
  clock: () => Date;
  newId: (prefix: "prj" | "rev" | "bld" | "op") => string;
}
