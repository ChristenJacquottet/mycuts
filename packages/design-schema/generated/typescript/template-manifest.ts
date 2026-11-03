// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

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
export interface VersionedRef {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  id: string;
  version: string;
}
