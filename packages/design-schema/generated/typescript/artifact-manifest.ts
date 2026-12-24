// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

/**
 * Declares every document a manufacturing package holds, with hashes, and every document still required for the intended workflow (SPEC §14.1, §29.2).
 */
export interface ArtifactManifest {
  schemaVersion: "0.1.0";
  identity: {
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
    template: PinnedRef;
  };
  qualification: Qualification;
  /**
   * A package is never labelled complete while a required document is missing (SPEC §11.1).
   */
  completeness: "incomplete-development-package";
  statusStatement: string;
  /**
   * @minItems 1
   */
  artifacts: [
    {
      path: string;
      role:
        | "readme"
        | "design-spec"
        | "resolved-design"
        | "checks"
        | "provenance"
        | "bom"
        | "hardware"
        | "part-step"
        | "part-dxf"
        | "sheet-dxf"
        | "part-svg"
        | "part-shaper-svg"
        | "sheet-estimate-svg"
        | "assembly-plan"
        | "preview-glb"
        | "preview-part-map"
        | "preview-viewer";
      mediaType: string;
      bytes: number;
      sha256: string;
      partId: string | null;
      units: "mm" | "m" | null;
    },
    ...{
      path: string;
      role:
        | "readme"
        | "design-spec"
        | "resolved-design"
        | "checks"
        | "provenance"
        | "bom"
        | "hardware"
        | "part-step"
        | "part-dxf"
        | "sheet-dxf"
        | "part-svg"
        | "part-shaper-svg"
        | "sheet-estimate-svg"
        | "assembly-plan"
        | "preview-glb"
        | "preview-part-map"
        | "preview-viewer";
      mediaType: string;
      bytes: number;
      sha256: string;
      partId: string | null;
      units: "mm" | "m" | null;
    }[]
  ];
  requiredNotPresent: {
    path: string;
    reason: string;
  }[];
}
export interface PinnedRef {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  id: string;
  version: string;
  sha256: string;
}
export interface Qualification {
  /**
   * Physical qualification. Software never sets anything but unqualified (ADR-012).
   */
  status: "unqualified";
  orderable: false;
  /**
   * Empty until physical evidence defines it (SPEC §4.3).
   */
  orderableParameterDomain: {};
  statement: string;
}
