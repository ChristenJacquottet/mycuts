// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

/**
 * The worker protocol: everything the CAD engine needs, by value and hash-pinned, so the compiler reads no catalog or project state of its own (SPEC §11.3, §11.4).
 */
export interface CompileRequest {
  requestVersion: "0.1.0";
  /**
   * resolve: parameter rules only, no geometry. build: the full pipeline.
   */
  mode: "resolve" | "build";
  identity: {
    /**
     * Generated record identifier with a type prefix, for example rev_… or bld_….
     */
    projectId: string;
    revisionId: string | null;
    buildId: string | null;
    buildKey: string | null;
    inputSha256: string | null;
    specSha256: string;
  };
  designSpec: DesignSpec;
  template: TemplateManifest;
  /**
   * @minItems 1
   */
  materials: [MaterialProfile, ...MaterialProfile[]];
  hardware: HardwareProfile[];
  catalogLock: {
    kind: "template" | "material" | "hardware";
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    id: string;
    version: string;
    sha256: string;
  }[];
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
/**
 * Versioned template metadata (SPEC §10.3). The Python implementation is trusted code tied to this version.
 */
export interface TemplateManifest {
  schemaVersion: "0.1.0";
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  id: string;
  version: string;
  name: string;
  summary: string;
  /**
   * License of the template's design assets; null while unresolved (SPEC §24.3).
   */
  license: string | null;
  author: string;
  implementation: {
    engine: "mycuts-cad-engine";
    module: string;
    version: string;
  };
  qualification: {
    /**
     * Physical qualification. Software never sets anything but unqualified (ADR-012).
     */
    status: "unqualified";
    orderableParameterDomain: {};
    /**
     * @maxItems 0
     */
    evidence: [];
    testedEnvelope: null;
  };
  /**
   * JSON Schema for DesignSpec.parameters. Its bounds are the generation domain, not an orderable or qualified one.
   */
  parameterSchema: {
    [k: string]: unknown;
  };
  parameterDefaults: {
    [k: string]: unknown;
  };
  parameterProvenance: {
    [k: string]: Provenance;
  };
  /**
   * @minItems 1
   */
  compatibleMaterials: [VersionedRef, ...VersionedRef[]];
  finishes: VersionedRef[];
  hardware: VersionedRef[];
  /**
   * @minItems 1
   */
  jointModules: [VersionedRef, ...VersionedRef[]];
  requiredOperations: string[];
  specialTooling: string[];
  fixtures: {
    accepted: string[];
    rejected: string[];
  };
  requiredUnknowns: {
    /**
     * Stable semantic identifier. Array position is never identity.
     */
    unknownId: string;
    description: string;
    resolvedBy: string;
  }[];
  reviewConditions: string[];
  knownLimitations: string[];
  source: Provenance;
}
/**
 * Where a value came from, in words a reviewer can check.
 */
export interface Provenance {
  source: string;
  note: string;
}
/**
 * Versioned material facts (SPEC §10.1). Mechanical properties are never inferred from a marketing label; unknowns stay null.
 */
export interface MaterialProfile {
  schemaVersion: "0.1.0";
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  id: string;
  version: string;
  name: string;
  category: "plywood" | "solid-wood";
  grade: string | null;
  supplierReference: string | null;
  form: "sheet" | "linear-stock";
  nominalThicknessMm: number;
  measuredThickness: {
    status: "unmeasured";
    acceptedRangeMm: null;
    note: string;
  };
  stockSizeMm: {
    /**
     * A required unknown: null until measured. Never zero or a guessed default.
     */
    length: number | null;
    /**
     * A required unknown: null until measured. Never zero or a guessed default.
     */
    width: number | null;
    basis: string;
  };
  density: {
    kgPerM3: number | null;
    basis: string;
  };
  grainRestrictions: string;
  supportedOperations: string[];
  provenance: Provenance;
}
/**
 * Engineering specification for one hardware item (SPEC §10.2). Retailer SKUs, prices, and availability are separate sourcing records and never appear here.
 */
export interface HardwareProfile {
  schemaVersion: "0.1.0";
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  id: string;
  version: string;
  name: string;
  kind: "bracket" | "screw" | "adhesive" | "grommet" | "frame-fastener" | "threaded-insert" | "bolt";
  /**
   * specified: an exact part is chosen. candidate-unverified: a named candidate whose fit is unchecked. unselected: no product chosen.
   */
  selectionStatus: "specified" | "candidate-unverified" | "unselected";
  /**
   * Known engineering facts; unknown facts are null, never guessed.
   */
  specification: {
    [k: string]: string | number | null;
  };
  unit: "each" | "set" | "consumable";
  suppliedState: "loose" | "installed";
  requiredTools: string[];
  engagement: {
    status: "unverified" | "verified";
    note: string;
  };
  /**
   * @maxItems 0
   */
  approvedAlternatives: [];
  provenance: Provenance;
}
