// Read-only views of a build, and delivery of its package. Nothing here edits geometry.
import { sha256Hex } from "@mycuts/design-schema";
import type { ArtifactManifest, CheckResult, ResolvedDesign } from "@mycuts/design-schema/types";
import { DomainError } from "../errors.ts";
import type { ExportTarget, Ports } from "../ports.ts";
import { validateSpec } from "../spec.ts";
import { latestSucceededBuild } from "./builds.ts";

const decoder = new TextDecoder();

async function readJson<T>(
  ports: Ports,
  projectId: string,
  packagePath: string,
  file: string,
): Promise<T> {
  return JSON.parse(
    decoder.decode(await ports.repository.readPackageFile(projectId, packagePath, file)),
  ) as T;
}

async function resolvedFor(ports: Ports, projectId: string, revisionId?: string) {
  const build = await latestSucceededBuild(ports, projectId, revisionId);
  const resolved = await readJson<ResolvedDesign>(
    ports,
    projectId,
    build.packagePath,
    "resolved-design.json",
  );
  return { build, resolved };
}

function gateSummary(checks: CheckResult[]) {
  const open = checks.filter((c) => c.status !== "pass" && c.status !== "not_applicable");
  const blocking = (gate: "manufacturing" | "order") =>
    open.filter((c) => c.blocksGates.includes(gate)).map((c) => c.checkId);
  return {
    counts: Object.fromEntries(
      (["pass", "fail", "unknown", "not_applicable", "review_required"] as const).map((s) => [
        s,
        checks.filter((c) => c.status === s).length,
      ]),
    ),
    blockingManufacturing: blocking("manufacturing"),
    blockingOrder: blocking("order"),
    reviewRequired: checks.filter((c) => c.status === "review_required").map((c) => c.checkId),
  };
}

const HONESTY =
  "Software checks are not structural certification, supplier acceptance, or physical qualification. The template is unqualified and nothing is orderable.";

export async function validateDesign(ports: Ports, input: { projectId: string }) {
  const project = await ports.repository.getProject(input.projectId);
  const revision = await ports.repository.getRevision(project.projectId, project.headRevisionId);
  let configuration: { ok: boolean; issues: { field: string | null; message: string }[] } = {
    ok: true,
    issues: [],
  };
  try {
    await validateSpec(ports, revision.spec, project.projectId);
  } catch (error) {
    if (!(error instanceof DomainError)) throw error;
    configuration = {
      ok: false,
      issues: error.issues.length ? error.issues : [{ field: null, message: error.message }],
    };
  }
  const builds = (await ports.repository.listBuilds(project.projectId)).filter(
    (b) => b.revisionId === revision.revisionId && b.state === "succeeded" && b.packagePath,
  );
  const latest = builds.at(-1);
  const checks = latest?.packagePath
    ? await readJson<CheckResult[]>(ports, project.projectId, latest.packagePath, "checks.json")
    : [];
  return {
    revisionId: revision.revisionId,
    configuration,
    buildId: latest?.buildId ?? null,
    checks,
    gates: latest ? gateSummary(checks) : null,
    note: latest
      ? HONESTY
      : `No successful build of revision ${revision.revisionId} yet; build it to run the geometry, export, and assembly checks. ${HONESTY}`,
  };
}

export async function inspectPart(
  ports: Ports,
  input: { projectId: string; partId: string; revisionId?: string },
) {
  const { build, resolved } = await resolvedFor(ports, input.projectId, input.revisionId);
  const part = resolved.parts.find(
    (p) => p.partId === input.partId || p.instances.some((i) => i.instanceId === input.partId),
  );
  if (!part) {
    const known = resolved.parts.flatMap((p) => [
      p.partId,
      ...p.instances.map((i) => i.instanceId),
    ]);
    throw new DomainError(
      "NOT_FOUND",
      `No part or instance ${input.partId}. Known: ${[...new Set(known)].join(", ")}`,
    );
  }
  const ids = new Set([part.partId, ...part.instances.map((i) => i.instanceId)]);
  const operations = resolved.operations.filter((o) => o.partId === part.partId);
  const opIds = new Set(operations.map((o) => o.operationId));
  const joints = resolved.joints.filter((j) => j.partInstanceIds.some((id) => ids.has(id)));
  return {
    buildId: build.buildId,
    part,
    operations,
    joints,
    checks: resolved.checks.filter((c) =>
      c.affectedIds.some(
        (id) => ids.has(id) || opIds.has(id) || [...ids].some((p) => id.startsWith(`${p}.`)),
      ),
    ),
    note: "Dimensions are millimetres in the part's own coordinate system: x length, y width, z thickness; face A is +z.",
  };
}

export async function renderDesign(
  ports: Ports,
  input: { projectId: string; revisionId?: string },
) {
  const build = await latestSucceededBuild(ports, input.projectId, input.revisionId);
  const manifest = await readJson<ArtifactManifest>(
    ports,
    input.projectId,
    build.packagePath,
    "manifest.json",
  );
  const glb = manifest.artifacts.find((a) => a.role === "preview-glb");
  if (!glb) throw new DomainError("ARTIFACT_INTEGRITY", "The package has no preview GLB");
  return {
    buildId: build.buildId,
    artifact: {
      path: glb.path,
      location: ports.repository.locatePackageFile(input.projectId, build.packagePath, glb.path),
      mediaType: glb.mediaType,
      bytes: glb.bytes,
      sha256: glb.sha256,
      units: "m",
      upAxis: "+Y",
      nodeNames: "part instance IDs",
    },
    note: "A preview, not a manufacturing file.",
  };
}

export async function generateBom(ports: Ports, input: { projectId: string; revisionId?: string }) {
  const { build, resolved } = await resolvedFor(ports, input.projectId, input.revisionId);
  return {
    buildId: build.buildId,
    parts: resolved.parts.map((p) => ({
      partId: p.partId,
      name: p.name,
      quantity: p.quantity,
      process: p.process,
      material: p.material,
      sizeMm: p.nominalSizeMm,
      thicknessBasis: p.thicknessBasis,
      instances: p.instances.map((i) => i.instanceId),
    })),
    hardware: resolved.hardware,
    sheetLayout: resolved.nesting
      ? {
          sheets: resolved.nesting.sheetCount,
          sheet: resolved.nesting.sheetLabel,
          sheetSizeMm: resolved.nesting.sheetSizeMm,
          cutterDiameterMm: resolved.nesting.cutterDiameterMm,
          files: resolved.nesting.files.map((f) => f.path),
          unplaced: resolved.nesting.unplacedInstanceIds,
        }
      : null,
    note: "Engineering quantities only. Null quantities are required unknowns, not zero. Prices and availability are sourcing records and are not part of this list.",
  };
}

export async function generateAssemblyGuide(
  ports: Ports,
  input: { projectId: string; revisionId?: string },
) {
  const { build, resolved } = await resolvedFor(ports, input.projectId, input.revisionId);
  return {
    buildId: build.buildId,
    assemblyPlan: resolved.assemblyPlan,
    hardware: resolved.hardware,
    note: "The authored plan with compiler-filled parts and hardware. A rendered, illustrated guide is deferred to the phase with a physical kit; this plan has not been tested with an unfamiliar assembler.",
  };
}

export async function exportManufacturingPackage(
  ports: Ports,
  target: ExportTarget,
  input: { projectId: string; destination: string; revisionId?: string },
) {
  if (typeof input.destination !== "string" || !input.destination) {
    throw new DomainError("INVALID_INPUT", "destination is required", [
      { field: "destination", message: "is required" },
    ]);
  }
  const build = await latestSucceededBuild(ports, input.projectId, input.revisionId);
  const files = await ports.repository.listPackageFiles(input.projectId, build.packagePath);
  const payload = await Promise.all(
    files.map(async (path) => ({
      path,
      bytes: await ports.repository.readPackageFile(input.projectId, build.packagePath, path),
    })),
  );
  const delivered = await target.deliver(input.destination, payload);

  // Re-read what was delivered and hold it to the manifest the build committed.
  const manifestBytes = await target.readBack(delivered, "manifest.json");
  if (sha256Hex(manifestBytes) !== build.manifestSha256) {
    throw new DomainError(
      "ARTIFACT_INTEGRITY",
      "The exported manifest does not match the build record",
    );
  }
  const manifest = JSON.parse(decoder.decode(manifestBytes)) as ArtifactManifest;
  const present = (await target.list(delivered)).filter((f) => f !== "manifest.json").sort();
  const listed = manifest.artifacts.map((a) => a.path).sort();
  if (present.join("\n") !== listed.join("\n")) {
    throw new DomainError("ARTIFACT_INTEGRITY", "The exported files differ from the manifest");
  }
  for (const artifact of manifest.artifacts) {
    const bytes = await target.readBack(delivered, artifact.path);
    if (sha256Hex(bytes) !== artifact.sha256) {
      throw new DomainError("ARTIFACT_INTEGRITY", `${artifact.path} changed in transit`);
    }
  }
  return {
    buildId: build.buildId,
    destination: delivered,
    manifestSha256: build.manifestSha256,
    files: manifest.artifacts.length + 1,
    completeness: manifest.completeness,
    qualification: manifest.qualification.status,
    requiredNotPresent: manifest.requiredNotPresent,
    statusStatement: manifest.statusStatement,
  };
}
