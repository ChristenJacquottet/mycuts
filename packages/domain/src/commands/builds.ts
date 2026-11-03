// Builds: deterministic compiles of one revision, recorded as immutable outputs (SPEC §11).
// Locally a build is also its job; the project's single-writer lease is held throughout.
import { canonicalSha256 } from "@mycuts/design-schema";
import type { Build } from "@mycuts/design-schema/types";
import { DomainError } from "../errors.ts";
import { verifyPackage } from "../package-integrity.ts";
import type { Ports } from "../ports.ts";
import { compileRequest } from "../spec.ts";

async function catalogMatchesLock(
  ports: Ports,
  projectId: string,
  templateId: string,
  version: string,
) {
  const lock = await ports.repository.getCatalogLock(projectId);
  const { catalogLock } = ports.catalog.bundle(templateId, version);
  const pinned = new Map(lock.map((e) => [`${e.kind}:${e.id}@${e.version}`, e.sha256]));
  const changed = catalogLock.filter((e) => {
    const sha = pinned.get(`${e.kind}:${e.id}@${e.version}`);
    return sha !== undefined && sha !== e.sha256;
  });
  if (changed.length) {
    throw new DomainError(
      "CATALOG_HASH_MISMATCH",
      `Catalog entries changed under a pinned version: ${changed.map((e) => `${e.id}@${e.version}`).join(", ")}. A published catalog version must not change; publish a new version instead.`,
    );
  }
  return catalogLock;
}

export async function buildDesign(ports: Ports, input: { projectId: string; revisionId?: string }) {
  return ports.repository.exclusive(input.projectId, async () => {
    const project = await ports.repository.getProject(input.projectId);
    const revision = await ports.repository.getRevision(
      project.projectId,
      input.revisionId ?? project.headRevisionId,
    );
    const spec = revision.spec;
    const catalogLock = await catalogMatchesLock(
      ports,
      project.projectId,
      spec.template.id,
      spec.template.version,
    );
    const description = await ports.compiler.describe();
    const inputSha256 = canonicalSha256({ spec, catalogLock });
    const buildKey = canonicalSha256({
      inputSha256,
      toolchain: description.toolchain,
      exportSettings: description.exportSettings,
      ruleSetVersion: description.ruleSetVersion,
    });

    const builds = await ports.repository.listBuilds(project.projectId);
    const reusable = builds.find(
      (b) =>
        b.state === "succeeded" && b.buildKey === buildKey && b.revisionId === revision.revisionId,
    );
    if (reusable) return { build: reusable, reused: true };

    const now = () => ports.clock().toISOString();
    let build: Build = {
      schemaVersion: "0.1.0",
      buildId: ports.newId("bld"),
      projectId: project.projectId,
      revisionId: revision.revisionId,
      buildKey,
      inputSha256,
      state: "queued",
      attempt: 1,
      createdAt: now(),
      startedAt: null,
      finishedAt: null,
      packagePath: null,
      manifestSha256: null,
      summary: null,
      diagnostics: [],
    };
    await ports.repository.putBuild(build);
    build = { ...build, state: "running", startedAt: now() };
    await ports.repository.putBuild(build);

    const staged = await ports.repository.stagePackage(
      project.projectId,
      build.buildId,
      build.attempt,
    );
    const request = compileRequest(ports, spec, "build", {
      projectId: project.projectId,
      revisionId: revision.revisionId,
      buildId: build.buildId,
      buildKey,
      inputSha256,
    });
    try {
      const result = await ports.compiler.compile(request, staged);
      if (!result.ok) {
        build = { ...build, state: "failed", finishedAt: now(), diagnostics: result.diagnostics };
        await ports.repository.discardStaged(staged);
        await ports.repository.putBuild(build);
        return { build, reused: false };
      }
      const { manifestSha256 } = await verifyPackage(
        {
          list: () => ports.repository.listStaged(staged),
          read: (file) => ports.repository.readStaged(staged, file),
        },
        {
          projectId: project.projectId,
          revisionId: revision.revisionId,
          buildId: build.buildId,
          buildKey,
        },
      );
      const packagePath = await ports.repository.commitPackage(
        project.projectId,
        build.buildId,
        staged,
      );
      build = {
        ...build,
        state: "succeeded",
        finishedAt: now(),
        packagePath,
        manifestSha256,
        summary: result.summary,
      };
      await ports.repository.putBuild(build);
      return { build, reused: false };
    } catch (error) {
      await ports.repository.discardStaged(staged);
      const message = error instanceof Error ? error.message : String(error);
      const code = error instanceof DomainError ? error.code : "COMPILER_UNAVAILABLE";
      build = {
        ...build,
        state: "failed",
        finishedAt: now(),
        diagnostics: [{ code, message, field: null }],
      };
      await ports.repository.putBuild(build);
      return { build, reused: false };
    }
  });
}

export async function getJob(ports: Ports, input: { projectId: string; buildId: string }) {
  return ports.repository.getBuild(input.projectId, input.buildId);
}

/** The newest succeeded build of a revision (the head by default). */
export async function latestSucceededBuild(ports: Ports, projectId: string, revisionId?: string) {
  const project = await ports.repository.getProject(projectId);
  const target = revisionId ?? project.headRevisionId;
  const build = (await ports.repository.listBuilds(projectId))
    .filter((b) => b.revisionId === target && b.state === "succeeded")
    .at(-1);
  if (!build?.packagePath) {
    throw new DomainError(
      "NO_SUCCESSFUL_BUILD",
      `Revision ${target} has no successful build yet. Build it first.`,
    );
  }
  return build as Build & { packagePath: string };
}
