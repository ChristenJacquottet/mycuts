// Human-readable output. Every view repeats the qualification status rather than implying it.
import type { LocalProject, PackageVerification } from "@mycuts/fabrication-sdk";

export interface Printer {
  text(s: string): void;
  progress(s: string): void;
  result(value: unknown, human: () => string): void;
}

type Awaited<T> = T extends Promise<infer U> ? U : T;
type Design = Awaited<ReturnType<LocalProject["get"]>>;
type Bom = Awaited<ReturnType<LocalProject["bom"]>>;
type Part = Awaited<ReturnType<LocalProject["inspectPart"]>>;
type Validation = Awaited<ReturnType<LocalProject["validate"]>>;
type Exported = Awaited<ReturnType<LocalProject["export"]>>;
type BuildRecord = Awaited<ReturnType<LocalProject["job"]>>;

const STATUS =
  "Status: unqualified template, nothing orderable. Software checks are not physical qualification.";

const mm = (v: number) => `${Number(v.toFixed(3))}`;

export function formatBuild(build: BuildRecord, reused: boolean): string {
  const lines = [
    `Build ${build.buildId}: ${build.state}${reused ? " (same inputs as an earlier build; reused)" : ""}`,
  ];
  lines.push(`  revision ${build.revisionId}`, `  build key ${build.buildKey}`);
  if (build.summary) {
    const c = build.summary.checks;
    lines.push(
      `  ${build.summary.parts} parts (${build.summary.partInstances} pieces), ${build.summary.hardwareLines} hardware lines, ${build.summary.artifacts} files`,
      `  checks: ${c.pass} pass, ${c.fail} fail, ${c.unknown} unknown, ${c.review_required} need review`,
    );
  }
  for (const d of build.diagnostics)
    lines.push(`  ${d.code}: ${d.message}${d.field ? ` (${d.field})` : ""}`);
  if (build.state === "succeeded") lines.push(`  ${STATUS}`);
  return lines.join("\n");
}

export function formatDesign(design: Design | null, bom: Bom | null): string {
  const lines: string[] = [];
  if (design) {
    const { project, revision } = design;
    lines.push(
      `Project ${project.projectId}  template ${project.template.id}@${project.template.version}`,
      `Revision ${revision.revisionNumber} of ${project.revisionCount}: ${revision.revisionId}`,
      "Parameters:",
      ...Object.entries(revision.spec.parameters).map(([k, v]) => `  ${k}: ${JSON.stringify(v)}`),
      `  measured stock thickness: ${revision.spec.materialSelection.stockThicknessMeasuredMm ?? "unknown"}`,
      design.latestBuild
        ? `Latest build: ${design.latestBuild.buildId} (${design.latestBuild.state})`
        : "Not built yet.",
    );
  }
  if (bom) {
    lines.push("Parts (mm, length x width x thickness):");
    for (const p of bom.parts) {
      lines.push(
        `  ${p.quantity} x ${p.partId.padEnd(12)} ${mm(p.sizeMm.length)} x ${mm(p.sizeMm.width)} x ${mm(p.sizeMm.thickness)} (${p.thicknessBasis})  ${p.material.id}`,
      );
    }
    lines.push("Hardware:");
    for (const h of bom.hardware) {
      lines.push(
        `  ${String(h.requiredQuantity ?? "unknown").padStart(7)}  ${h.hardwareId}  [${h.selectionStatus}]`,
      );
    }
  }
  if (bom?.sheetLayout) {
    const s = bom.sheetLayout;
    lines.push(
      `Sheets: ${s.sheets} x ${s.sheet}, laid out for a ${s.cutterDiameterMm} mm bit (${s.files.join(", ")})`,
    );
    if (s.unplaced.length) lines.push(`  Does not fit any sheet: ${s.unplaced.join(", ")}`);
  }
  lines.push(STATUS);
  return lines.join("\n");
}

export function formatPart(view: Part): string {
  const p = view.part;
  const lines = [
    `${p.partId}: ${p.name} (${p.role})`,
    `  ${p.quantity} piece(s): ${p.instances.map((i) => i.instanceId).join(", ")}`,
    `  ${mm(p.nominalSizeMm.length)} x ${mm(p.nominalSizeMm.width)} x ${mm(p.nominalSizeMm.thickness)} mm, thickness ${p.thicknessBasis}; ${p.material.id}@${p.material.version}; ${p.process}`,
    `  grain: ${p.grainDirection ?? "not stated"}; mass estimate: ${p.massEstimate.kg ?? "unknown"} kg (${p.massEstimate.basis})`,
    `  files: ${p.files.step}${p.files.dxf ? `, ${p.files.dxf}` : ""}`,
    "  operations:",
    ...view.operations.map(
      (o) =>
        `    ${o.operationId}: ${o.type}${o.diameterMm ? ` d${o.diameterMm}` : ""} ${o.through ? "through" : `depth ${o.depthMm}`} face ${o.face} [${o.dxfLayer}]`,
    ),
    "  joints:",
    ...view.joints.map(
      (j) =>
        `    ${j.jointId}: ${j.partInstanceIds.join(" + ")} — ${j.fittings.map((f) => `${f.quantity ?? "?"} x ${f.hardwareId}`).join(", ") || "no fittings"}`,
    ),
    "  related checks:",
    ...view.checks.map((c) => `    ${c.status.padEnd(15)} ${c.checkId}`),
    view.note,
  ];
  return lines.join("\n");
}

export function formatValidation(v: Validation): string {
  const lines = [`Revision ${v.revisionId}`];
  lines.push(
    v.configuration.ok
      ? "Configuration: valid within the generation domain"
      : "Configuration: invalid",
  );
  for (const i of v.configuration.issues) lines.push(`  - ${i.field ?? "(design)"}: ${i.message}`);
  if (v.gates) {
    lines.push(`Checks from build ${v.buildId}:`);
    for (const c of v.checks)
      lines.push(
        `  ${c.status.padEnd(15)} ${c.checkId}${c.blocksGates.length && c.status !== "pass" ? `  blocks ${c.blocksGates.join(", ")}` : ""}`,
      );
    lines.push(`Blocking manufacturing: ${v.gates.blockingManufacturing.join(", ") || "none"}`);
    lines.push(`Blocking order: ${v.gates.blockingOrder.join(", ") || "none"}`);
  }
  lines.push(v.note);
  return lines.join("\n");
}

export function formatExport(e: Exported): string {
  return [
    `Exported ${e.files} files to ${e.destination}`,
    `  build ${e.buildId}, manifest ${e.manifestSha256}`,
    `  every file re-read and matched to the manifest`,
    `  ${e.completeness}; still required:`,
    ...e.requiredNotPresent.map((r) => `    ${r.path}`),
    `  ${e.statusStatement}`,
  ].join("\n");
}

export function formatVerify(v: PackageVerification): string {
  const passed = v.checks.filter((c) => c.status === "pass").length;
  return [
    `Verified ${v.files} files in ${v.directory}`,
    `  build ${v.identity.buildId}, manifest ${v.manifestSha256}`,
    `  manifest hashes, canonical schemas, and provenance matched`,
    v.geometryVerified
      ? `  geometry and tables re-opened: ${passed}/${v.checks.length} pass (${v.checks.map((c) => c.checkId).join(", ")})`
      : `  geometry and table round-trips skipped (--hashes-only)`,
    `  qualification: ${v.qualification} (orderable: ${v.orderable ? "yes" : "no"}); ${v.completeness}`,
    `  still required (not present):`,
    ...v.requiredNotPresent.map((r) => `    ${r.path}`),
    `  ${v.statusStatement}`,
  ].join("\n");
}
