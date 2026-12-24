// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

/**
 * Schema, template, catalog, rule-set, compiler, and kernel versions behind one build (SPEC §9.4, §9.6).
 */
export interface Provenance {
  schemaVersion: "0.1.0";
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  projectId: string;
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  revisionId: string;
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  buildId: string;
  buildKey: string;
  inputSha256: string;
  specSha256: string;
  template: PinnedRef;
  catalog: {
    kind: "template" | "material" | "hardware";
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    id: string;
    version: string;
    sha256: string;
  }[];
  jointModules: VersionedRef[];
  ruleSetVersion: string;
  toolchain: Toolchain;
  exportSettings: ExportSettings;
}
export interface PinnedRef {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  id: string;
  version: string;
  sha256: string;
}
export interface VersionedRef {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  id: string;
  version: string;
}
export interface Toolchain {
  compiler: "mycuts-cad-engine";
  compilerVersion: string;
  python: string;
  /**
   * Exact installed versions of the geometry and export dependencies.
   */
  packages: {
    [k: string]: string;
  };
  platform: string;
  /**
   * Container image digest; null for a native local run.
   */
  imageDigest: string | null;
}
export interface ExportSettings {
  lengthUnit: "mm";
  /**
   * Fixed STEP header timestamp so identical inputs give identical bytes; build time lives in the build record.
   */
  stepTimestamp: string;
  dxfVersion: string;
  dxfConvention: VersionedRef;
  cutterCompensation: "none-applied";
  /**
   * How contours are drawn, from DXF convention 0.3.0 on. Absent in older packages.
   */
  dxfContours?: "closed-lwpolyline-with-bulge-arcs";
  /**
   * Room left on nested sheets beyond the bit itself. Absent before DXF convention 0.3.0.
   */
  nesting?: {
    toolClearanceMm: number;
    minimumEdgeMarginMm: number;
  };
  gltf: {
    unit: "m";
    upAxis: "+Y";
    transform: string;
    linearDeflectionMm: number;
    angularDeflectionRad: number;
  };
}
