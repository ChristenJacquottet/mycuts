// Verifies an exported package directory on its own, with no project: every file against the
// manifest's hashes, and the manifest, resolved design, and provenance against the canonical
// schemas and each other.
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import type { ArtifactManifest, Provenance } from "@mycuts/design-schema/types";
import { DomainError, verifyPackage } from "@mycuts/domain";
import { inside, listFiles } from "@mycuts/repository-local";

export async function verifyPackageDir(dir: string) {
  const root = resolve(dir);
  const read = (file: string) => readFile(inside(root, file));
  const manifest = JSON.parse(
    new TextDecoder().decode(await read("manifest.json")),
  ) as ArtifactManifest;
  const result = await verifyPackage({ list: () => listFiles(root), read }, manifest.identity);
  const provenance = JSON.parse(
    new TextDecoder().decode(await read("provenance.json")),
  ) as Provenance;
  if (
    provenance.buildKey !== manifest.identity.buildKey ||
    provenance.template.sha256 !== manifest.identity.template.sha256
  ) {
    throw new DomainError("ARTIFACT_INTEGRITY", "provenance.json does not match the manifest");
  }
  return {
    directory: root,
    manifestSha256: result.manifestSha256,
    identity: manifest.identity,
    files: manifest.artifacts.length + 1,
    qualification: manifest.qualification.status,
    completeness: manifest.completeness,
    toolchain: provenance.toolchain,
  };
}
