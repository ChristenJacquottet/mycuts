// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

/**
 * Immutable snapshot of a DesignSpec (SPEC §9.5, ADR-006). Written once; edits create a new revision with a parent link.
 */
export interface DesignRevision {
  schemaVersion: "0.1.0";
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  projectId: string;
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  revisionId: string;
  parentRevisionId: string | null;
  revisionNumber: number;
  operationId: string;
  createdAt: string;
  /**
   * SHA-256 of the canonical serialization of spec (ADR-020).
   */
  specSha256: string;
  spec: DesignSpec;
}
/**
 * Explicit template selection and complete parameter configuration (SPEC §9.1, §9.3). Client-editable. Ownership, revision IDs, review status, and orderability are server-owned and cannot appear here. Template-specific parameters are validated a second time against the template manifest's parameterSchema.
 */
export interface DesignSpec {
  schemaVersion: "0.1.0";
  template: VersionedRef;
  units: "mm";
  coordinateSystem: "right-handed-z-up";
  /**
   * Template parameters; the template manifest's parameterSchema is authoritative.
   */
  parameters: {
    [k: string]: unknown;
  };
  materialSelection: {
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    profileId: string;
    profileVersion: string;
    /**
     * Measured thickness of the actual stock. Null until someone measures it.
     */
    stockThicknessMeasuredMm: number | null;
    stockBatchId: string | null;
  };
  finishSelection: {
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    profileId: string;
    version: string;
  };
  accessories: {
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    accessoryId: string;
    interface: VersionedRef;
  }[];
  equipment: {
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    equipmentId: string;
    kind: "monitor" | "keyboard" | "computer" | "other";
    /**
     * A required unknown: null until measured. Never zero or a guessed default.
     */
    widthMm: number | null;
    /**
     * A required unknown: null until measured. Never zero or a guessed default.
     */
    depthMm: number | null;
    /**
     * A required unknown: null until measured. Never zero or a guessed default.
     */
    heightMm: number | null;
    massKg: number | null;
  }[];
  requirements: {
    loadCaseSetId: string | null;
    assemblyToolPreference: "minimal" | "standard";
    /**
     * A required unknown: null until measured. Never zero or a guessed default.
     */
    maximumPackagedPartLengthMm: number | null;
  };
}
export interface VersionedRef {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  id: string;
  version: string;
}
