// Verifies an exported package directory on its own, with no project: every file against the
// manifest's hashes, the manifest, resolved design, and provenance against the canonical
// schemas and each other, and (by default) independent Python geometry and table round-trips.
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import type { ArtifactManifest, CheckResult, Provenance } from "@mycuts/design-schema/types";
import { DomainError, verifyPackage } from "@mycuts/domain";
import { inside, listFiles } from "@mycuts/repository-local";
import { LocalCadCompiler, type LocalCadOptions } from "./cad-runner.ts";

export interface VerifyPackageOptions {
  /** Re-open STEP, DXF, GLB, BOM, hardware, and assembly files via the CAD engine (default: true). */
  geometry?: boolean;
  cad?: LocalCadOptions;
}

export interface PackageVerification {
  directory: string;
  manifestSha256: string;
  identity: ArtifactManifest["identity"];
  files: number;
  qualification: ArtifactManifest["qualification"]["status"];
  orderable: ArtifactManifest["qualification"]["orderable"];
  completeness: ArtifactManifest["completeness"];
  requiredNotPresent: ArtifactManifest["requiredNotPresent"];
  statusStatement: string;
  toolchain: Provenance["toolchain"];
  geometryVerified: boolean;
  checks: CheckResult[];
}

const decoder = new TextDecoder();

async function readPackageBytes(
  read: (file: string) => Promise<Uint8Array>,
  file: string,
): Promise<Uint8Array> {
  try {
    return await read(file);
  } catch (error) {
    if (error instanceof DomainError) throw error;
    if ((error as NodeJS.ErrnoException)?.code === "ENOENT") {
      throw new DomainError("ARTIFACT_INTEGRITY", `${file} is missing from the package`);
    }
    throw error;
  }
}

function parsePackageJson<T>(bytes: Uint8Array, file: string): T {
  try {
    return JSON.parse(decoder.decode(bytes)) as T;
  } catch {
    throw new DomainError("ARTIFACT_INTEGRITY", `${file} is not valid JSON`);
  }
}

export async function verifyPackageDir(
  dir: string,
  options: VerifyPackageOptions = {},
): Promise<PackageVerification> {
  const root = resolve(dir);
  const read = (file: string) => readFile(inside(root, file));
  const manifest = parsePackageJson<ArtifactManifest>(
    await readPackageBytes(read, "manifest.json"),
    "manifest.json",
  );
  const result = await verifyPackage({ list: () => listFiles(root), read }, manifest.identity);
  const provenance = parsePackageJson<Provenance>(
    await readPackageBytes(read, "provenance.json"),
    "provenance.json",
  );
  if (
    provenance.buildKey !== manifest.identity.buildKey ||
    provenance.template.sha256 !== manifest.identity.template.sha256
  ) {
    throw new DomainError("ARTIFACT_INTEGRITY", "provenance.json does not match the manifest");
  }

  let checks: CheckResult[] = [];
  const geometryVerified = options.geometry !== false;
  if (geometryVerified) {
    const geometry = await new LocalCadCompiler(options.cad).verify(root);
    checks = geometry.checks;
    if (!geometry.ok) {
      const failed = checks.filter((c) => c.status !== "pass");
      const issues = [
        ...failed.map((c) => ({ field: c.checkId, message: c.explanation })),
        ...geometry.diagnostics.map((d) => ({ field: d.field ?? d.code, message: d.message })),
      ];
      throw new DomainError(
        "ARTIFACT_INTEGRITY",
        failed.length
          ? `Geometry and table verification failed (${failed.map((c) => c.checkId).join(", ")})`
          : "Geometry and table verification failed",
        issues,
      );
    }
  }

  return {
    directory: root,
    manifestSha256: result.manifestSha256,
    identity: manifest.identity,
    files: manifest.artifacts.length + 1,
    qualification: manifest.qualification.status,
    orderable: manifest.qualification.orderable,
    completeness: manifest.completeness,
    requiredNotPresent: manifest.requiredNotPresent,
    statusStatement: manifest.statusStatement,
    toolchain: provenance.toolchain,
    geometryVerified,
    checks,
  };
}
