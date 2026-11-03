// Versioned catalog data on disk: templates, materials, and hardware profiles (SPEC §10).
// Every entry is validated against its canonical schema on load and pinned by content hash.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { ContractValidator, canonicalSha256, type SchemaName } from "@mycuts/design-schema";
import type {
  HardwareProfile,
  MaterialProfile,
  TemplateManifest,
} from "@mycuts/design-schema/types";

export const catalogRoot = fileURLToPath(new URL("../", import.meta.url));

export interface CatalogLockEntry {
  kind: "template" | "material" | "hardware";
  id: string;
  version: string;
  sha256: string;
}

/** Everything a compile request needs from the catalog, by value and hash-pinned. */
export interface CatalogBundle {
  template: TemplateManifest;
  materials: MaterialProfile[];
  hardware: HardwareProfile[];
  catalogLock: CatalogLockEntry[];
}

export class CatalogError extends Error {
  readonly code: "CATALOG_VERSION_MISSING" | "CATALOG_INVALID";

  constructor(code: CatalogError["code"], message: string) {
    super(message);
    this.code = code;
  }
}

function compareVersions(a: string, b: string): number {
  const pa = a.split(".").map(Number);
  const pb = b.split(".").map(Number);
  for (let i = 0; i < 3; i++) if ((pa[i] ?? 0) !== (pb[i] ?? 0)) return (pa[i] ?? 0) - (pb[i] ?? 0);
  return 0;
}

export class FileCatalog {
  private readonly validator = new ContractValidator();

  readonly root: string;

  constructor(root: string = catalogRoot) {
    this.root = root;
  }

  private read<T>(schema: SchemaName, path: string): T {
    if (!existsSync(path))
      throw new CatalogError("CATALOG_VERSION_MISSING", `Catalog entry ${path} does not exist`);
    const value = JSON.parse(readFileSync(path, "utf8"));
    const result = this.validator.validate(schema, value);
    if (!result.ok) {
      const detail = result.issues.map((i) => `${i.path} ${i.message}`).join("; ");
      throw new CatalogError("CATALOG_INVALID", `${path} is not a valid ${schema}: ${detail}`);
    }
    return value as T;
  }

  private versions(dir: string): string[] {
    if (!existsSync(dir)) return [];
    return readdirSync(dir)
      .map((f) => f.replace(/\.json$/, ""))
      .filter((v) => /^\d+\.\d+\.\d+$/.test(v))
      .sort(compareVersions);
  }

  templateIds(): string[] {
    return readdirSync(join(this.root, "templates")).sort();
  }

  templateVersions(id: string): string[] {
    const dir = join(this.root, "templates", id);
    if (!existsSync(dir)) return [];
    return readdirSync(dir)
      .filter((v) => existsSync(join(dir, v, "manifest.json")))
      .sort(compareVersions);
  }

  /** The named version, or the latest when version is omitted. */
  template(id: string, version?: string): TemplateManifest {
    const chosen = version ?? this.templateVersions(id).at(-1);
    if (!chosen) throw new CatalogError("CATALOG_VERSION_MISSING", `No template named ${id}`);
    return this.read(
      "template-manifest",
      join(this.root, "templates", id, chosen, "manifest.json"),
    );
  }

  material(id: string, version: string): MaterialProfile {
    return this.read("material-profile", join(this.root, "materials", id, `${version}.json`));
  }

  hardware(id: string, version: string): HardwareProfile {
    return this.read("hardware-profile", join(this.root, "hardware", id, `${version}.json`));
  }

  materialVersions(id: string): string[] {
    return this.versions(join(this.root, "materials", id));
  }

  /** The template plus every material and hardware profile it pins, with content hashes. */
  bundle(templateId: string, templateVersion: string): CatalogBundle {
    const template = this.template(templateId, templateVersion);
    const materials = template.compatibleMaterials.map((r) => this.material(r.id, r.version));
    const hardware = template.hardware.map((r) => this.hardware(r.id, r.version));
    const catalogLock: CatalogLockEntry[] = [
      {
        kind: "template",
        id: template.id,
        version: template.version,
        sha256: canonicalSha256(template),
      },
      ...materials.map((m) => ({
        kind: "material" as const,
        id: m.id,
        version: m.version,
        sha256: canonicalSha256(m),
      })),
      ...hardware.map((h) => ({
        kind: "hardware" as const,
        id: h.id,
        version: h.version,
        sha256: canonicalSha256(h),
      })),
    ];
    return { template, materials, hardware, catalogLock };
  }
}
