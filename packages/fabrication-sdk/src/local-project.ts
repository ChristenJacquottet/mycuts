// The typed local client: domain commands bound to a project directory, the file catalog, and
// the local CAD runner. The CLI and the stdio MCP server both use this and nothing else, so the
// two interfaces cannot drift apart (ADR-001). It adds no validation of its own (SPEC §8.2).
import { randomUUID } from "node:crypto";
import { resolve } from "node:path";
import { FileCatalog } from "@mycuts/catalog";
import {
  buildDesign,
  createDesign,
  DomainError,
  exportManufacturingPackage,
  generateAssemblyGuide,
  generateBom,
  getDesign,
  getJob,
  getTemplateSchema,
  inspectPart,
  listRevisions,
  listTemplates,
  modifyDesign,
  type Ports,
  renderDesign,
  type SpecChanges,
  validateDesign,
} from "@mycuts/domain";
import { LocalExportTarget, LocalRepository } from "@mycuts/repository-local";
import { LocalCadCompiler, type LocalCadOptions } from "./cad-runner.ts";

export interface LocalOptions {
  cad?: LocalCadOptions;
  catalogRoot?: string;
  lockTimeoutMs?: number;
  /** Restricts export destinations to this directory (the MCP server passes the project root). */
  exportRoot?: string;
  /** Relative export destinations resolve against this directory. */
  exportBaseDir?: string;
}

export const newOperationId = () => `op_${randomUUID()}`;

function ports(dir: string, options: LocalOptions): Ports {
  return {
    repository: new LocalRepository(
      dir,
      options.lockTimeoutMs ? { lockTimeoutMs: options.lockTimeoutMs } : {},
    ),
    compiler: new LocalCadCompiler(options.cad),
    catalog: new FileCatalog(options.catalogRoot),
    clock: () => new Date(),
    newId: (prefix) => `${prefix}_${randomUUID()}`,
  };
}

/** Catalog queries that need no project. */
export function templates(options: LocalOptions = {}) {
  const p = { catalog: new FileCatalog(options.catalogRoot) };
  return {
    list: () => listTemplates(p),
    schema: (templateId: string, version?: string) =>
      getTemplateSchema(p, version ? { templateId, version } : { templateId }),
  };
}

export class LocalProject {
  readonly dir: string;
  readonly projectId: string;
  private readonly ports: Ports;
  private readonly exportTarget: LocalExportTarget;

  private constructor(dir: string, projectId: string, bound: Ports, options: LocalOptions) {
    this.dir = dir;
    this.projectId = projectId;
    this.ports = bound;
    this.exportTarget = new LocalExportTarget({
      ...(options.exportRoot ? { allowedRoot: options.exportRoot } : {}),
      baseDir: options.exportBaseDir ?? process.cwd(),
    });
  }

  /** Creates a project in dir from a template's defaults plus the given changes. */
  static async init(
    dir: string,
    input: {
      templateId: string;
      templateVersion?: string;
      changes?: SpecChanges;
      operationId?: string;
    },
    options: LocalOptions = {},
  ) {
    const root = resolve(dir);
    const bound = ports(root, options);
    const created = await createDesign(bound, {
      ...input,
      operationId: input.operationId ?? newOperationId(),
    });
    return { project: new LocalProject(root, created.projectId, bound, options), ...created };
  }

  static async open(dir: string, options: LocalOptions = {}): Promise<LocalProject> {
    const root = resolve(dir);
    const bound = ports(root, options);
    const projectId = await (bound.repository as LocalRepository).currentProjectId();
    if (!projectId) {
      throw new DomainError(
        "NOT_FOUND",
        `${root} holds no mycuts project. Create one with \`init\`.`,
      );
    }
    return new LocalProject(root, projectId, bound, options);
  }

  /** Whether dir already holds a project. */
  static async exists(dir: string): Promise<boolean> {
    return (await new LocalRepository(resolve(dir)).currentProjectId()) !== null;
  }

  get(revisionId?: string) {
    return getDesign(this.ports, {
      projectId: this.projectId,
      ...(revisionId ? { revisionId } : {}),
    });
  }

  history() {
    return listRevisions(this.ports, { projectId: this.projectId });
  }

  modify(input: { expectedRevisionId: string; changes: SpecChanges; operationId?: string }) {
    return modifyDesign(this.ports, {
      projectId: this.projectId,
      expectedRevisionId: input.expectedRevisionId,
      changes: input.changes,
      operationId: input.operationId ?? newOperationId(),
    });
  }

  build(revisionId?: string) {
    return buildDesign(this.ports, {
      projectId: this.projectId,
      ...(revisionId ? { revisionId } : {}),
    });
  }

  job(buildId: string) {
    return getJob(this.ports, { projectId: this.projectId, buildId });
  }

  validate() {
    return validateDesign(this.ports, { projectId: this.projectId });
  }

  inspectPart(partId: string, revisionId?: string) {
    return inspectPart(this.ports, {
      projectId: this.projectId,
      partId,
      ...(revisionId ? { revisionId } : {}),
    });
  }

  render(revisionId?: string) {
    return renderDesign(this.ports, {
      projectId: this.projectId,
      ...(revisionId ? { revisionId } : {}),
    });
  }

  bom(revisionId?: string) {
    return generateBom(this.ports, {
      projectId: this.projectId,
      ...(revisionId ? { revisionId } : {}),
    });
  }

  assemblyGuide(revisionId?: string) {
    return generateAssemblyGuide(this.ports, {
      projectId: this.projectId,
      ...(revisionId ? { revisionId } : {}),
    });
  }

  export(destination: string, revisionId?: string) {
    return exportManufacturingPackage(this.ports, this.exportTarget, {
      projectId: this.projectId,
      destination,
      ...(revisionId ? { revisionId } : {}),
    });
  }
}
