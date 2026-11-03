// Independent check of a package the compiler wrote: the TypeScript side re-reads every file
// and holds it to the manifest and the canonical schemas before anything is committed or
// delivered (SPEC §11.4 step 5, §29.3 condition 3).
import { ContractValidator, sha256Hex } from "@mycuts/design-schema";
import type { ArtifactManifest, ResolvedDesign } from "@mycuts/design-schema/types";
import { DomainError } from "./errors.ts";

const validator = new ContractValidator();
const decoder = new TextDecoder();

export interface PackageReader {
  list(): Promise<string[]>;
  read(file: string): Promise<Uint8Array>;
}

export interface ExpectedIdentity {
  projectId: string;
  revisionId: string;
  buildId: string;
  buildKey: string;
}

function fail(message: string): never {
  throw new DomainError("ARTIFACT_INTEGRITY", message);
}

function parseJson(bytes: Uint8Array, file: string): unknown {
  try {
    return JSON.parse(decoder.decode(bytes));
  } catch {
    return fail(`${file} is not valid JSON`);
  }
}

export async function verifyPackage(reader: PackageReader, expected: ExpectedIdentity) {
  const manifestBytes = await reader.read("manifest.json");
  const manifest = parseJson(manifestBytes, "manifest.json") as ArtifactManifest;
  const shape = validator.validate("artifact-manifest", manifest);
  if (!shape.ok)
    fail(
      `manifest.json is invalid: ${shape.issues.map((i) => `${i.path} ${i.message}`).join("; ")}`,
    );
  for (const key of ["projectId", "revisionId", "buildId", "buildKey"] as const) {
    if (manifest.identity[key] !== expected[key]) {
      fail(`manifest ${key} is ${manifest.identity[key]}, expected ${expected[key]}`);
    }
  }
  if (
    manifest.qualification.status !== "unqualified" ||
    manifest.qualification.orderable !== false
  ) {
    fail("A package from an unqualified template must say so");
  }

  const listed = new Set(manifest.artifacts.map((a) => a.path));
  const present = (await reader.list()).filter((f) => f !== "manifest.json");
  const unlisted = present.filter((f) => !listed.has(f));
  const missing = [...listed].filter((f) => !present.includes(f));
  if (unlisted.length || missing.length) {
    fail(
      `Package files differ from the manifest (unlisted: ${unlisted.join(", ") || "none"}; missing: ${missing.join(", ") || "none"})`,
    );
  }
  for (const artifact of manifest.artifacts) {
    const bytes = await reader.read(artifact.path);
    if (bytes.byteLength !== artifact.bytes || sha256Hex(bytes) !== artifact.sha256) {
      fail(`${artifact.path} does not match its manifest hash`);
    }
  }

  const resolved = parseJson(
    await reader.read("resolved-design.json"),
    "resolved-design.json",
  ) as ResolvedDesign;
  const resolvedShape = validator.validate("resolved-design", resolved);
  if (!resolvedShape.ok) {
    fail(
      `resolved-design.json is invalid: ${resolvedShape.issues
        .slice(0, 5)
        .map((i) => `${i.path} ${i.message}`)
        .join("; ")}`,
    );
  }
  if (resolved.identity.buildId !== expected.buildId)
    fail("resolved-design.json belongs to another build");
  return { manifest, manifestSha256: sha256Hex(manifestBytes), resolved };
}
