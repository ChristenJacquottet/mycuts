// Create, read, and edit designs. Every save is a new immutable revision (ADR-006).
import { canonicalSha256 } from "@mycuts/design-schema";
import type { DesignRevision } from "@mycuts/design-schema/types";
import { DomainError } from "../errors.ts";
import type { OperationRecord, Ports } from "../ports.ts";
import { applyChanges, initialSpec, type SpecChanges, validateSpec } from "../spec.ts";

function requireOperationId(operationId: unknown): string {
  if (typeof operationId !== "string" || operationId.length === 0 || operationId.length > 200) {
    throw new DomainError("INVALID_INPUT", "operationId is required (1-200 characters)", [
      { field: "operationId", message: "is required" },
    ]);
  }
  return operationId;
}

function replayed(record: OperationRecord, payloadSha256: string): boolean {
  if (record.payloadSha256 !== null && record.payloadSha256 !== payloadSha256) {
    throw new DomainError(
      "IDEMPOTENCY_CONFLICT",
      `Operation ${record.operationId} was already used with a different payload`,
      [{ field: "operationId", message: "was already used with a different payload" }],
    );
  }
  return true;
}

export interface CreateDesignInput {
  templateId: string;
  templateVersion?: string;
  changes?: SpecChanges;
  operationId: string;
}

export async function createDesign(ports: Ports, input: CreateDesignInput) {
  const operationId = requireOperationId(input.operationId);
  const template = ports.catalog.template(input.templateId, input.templateVersion);
  const spec = initialSpec(template, input.changes ?? {});
  const payloadSha256 = canonicalSha256({
    command: "create_design",
    templateId: template.id,
    version: template.version,
    spec,
  });
  const prior = await ports.repository.findOperation(operationId);
  if (prior && replayed(prior, payloadSha256)) {
    return {
      projectId: prior.projectId,
      revision: await ports.repository.getRevision(prior.projectId, prior.revisionId),
      replayed: true,
    };
  }
  const projectId = ports.newId("prj");
  await validateSpec(ports, spec, projectId);

  const now = ports.clock().toISOString();
  const revision: DesignRevision = {
    schemaVersion: "0.1.0",
    projectId,
    revisionId: ports.newId("rev"),
    parentRevisionId: null,
    revisionNumber: 1,
    operationId,
    createdAt: now,
    specSha256: canonicalSha256(spec),
    spec,
  };
  const { catalogLock } = ports.catalog.bundle(template.id, template.version);
  await ports.repository.createProject({
    project: {
      schemaVersion: "0.1.0",
      projectId,
      createdAt: now,
      template: { id: template.id, version: template.version },
      headRevisionId: revision.revisionId,
      revisionCount: 1,
    },
    revision,
    catalogLock,
    operation: {
      operationId,
      command: "create_design",
      payloadSha256,
      projectId,
      revisionId: revision.revisionId,
      recordedAt: now,
    },
  });
  return { projectId, revision, replayed: false };
}

export async function getDesign(ports: Ports, input: { projectId: string; revisionId?: string }) {
  const project = await ports.repository.getProject(input.projectId);
  const revision = await ports.repository.getRevision(
    project.projectId,
    input.revisionId ?? project.headRevisionId,
  );
  const builds = (await ports.repository.listBuilds(project.projectId)).filter(
    (b) => b.revisionId === revision.revisionId,
  );
  const latest = builds.at(-1) ?? null;
  return {
    project,
    revision,
    isHead: revision.revisionId === project.headRevisionId,
    latestBuild: latest
      ? {
          buildId: latest.buildId,
          state: latest.state,
          summary: latest.summary,
          packagePath: latest.packagePath,
        }
      : null,
  };
}

export async function listRevisions(ports: Ports, input: { projectId: string }) {
  const revisions = await ports.repository.listRevisions(input.projectId);
  return revisions.map((r) => ({
    revisionId: r.revisionId,
    parentRevisionId: r.parentRevisionId,
    revisionNumber: r.revisionNumber,
    createdAt: r.createdAt,
    specSha256: r.specSha256,
  }));
}

export interface ModifyDesignInput {
  projectId: string;
  expectedRevisionId: string;
  operationId: string;
  changes: SpecChanges;
}

export async function modifyDesign(ports: Ports, input: ModifyDesignInput) {
  const operationId = requireOperationId(input.operationId);
  if (typeof input.expectedRevisionId !== "string") {
    throw new DomainError("INVALID_INPUT", "expectedRevisionId is required", [
      { field: "expectedRevisionId", message: "is required" },
    ]);
  }
  // The operation is bound to its changes. expectedRevisionId guards concurrency and is not part
  // of the edit, so a retry that re-reads the head still replays rather than conflicting.
  const payloadSha256 = canonicalSha256({ command: "modify_design", changes: input.changes });
  return ports.repository.exclusive(input.projectId, async () => {
    const prior = await ports.repository.getOperation(input.projectId, operationId);
    if (prior && replayed(prior, payloadSha256)) {
      return {
        revision: await ports.repository.getRevision(input.projectId, prior.revisionId),
        replayed: true,
      };
    }
    const project = await ports.repository.getProject(input.projectId);
    if (project.headRevisionId !== input.expectedRevisionId) {
      throw new DomainError(
        "REVISION_CONFLICT",
        `The design is at revision ${project.headRevisionId}, not ${input.expectedRevisionId}. Read it again and reapply the change.`,
        [{ field: "expectedRevisionId", message: `head is ${project.headRevisionId}` }],
      );
    }
    const parent = await ports.repository.getRevision(project.projectId, project.headRevisionId);
    const spec = applyChanges(parent.spec, input.changes);
    await validateSpec(ports, spec, project.projectId);
    const now = ports.clock().toISOString();
    const revision: DesignRevision = {
      schemaVersion: "0.1.0",
      projectId: project.projectId,
      revisionId: ports.newId("rev"),
      parentRevisionId: parent.revisionId,
      revisionNumber: project.revisionCount + 1,
      operationId,
      createdAt: now,
      specSha256: canonicalSha256(spec),
      spec,
    };
    await ports.repository.appendRevision(project.projectId, {
      revision,
      expectedRevisionId: input.expectedRevisionId,
      operation: {
        operationId,
        command: "modify_design",
        payloadSha256,
        projectId: project.projectId,
        revisionId: revision.revisionId,
        recordedAt: now,
      },
    });
    return { revision, replayed: false };
  });
}
