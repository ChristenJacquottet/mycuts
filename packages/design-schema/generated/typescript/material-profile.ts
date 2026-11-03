// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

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
 * Where a value came from, in words a reviewer can check.
 */
export interface Provenance {
  source: string;
  note: string;
}
