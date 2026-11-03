// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

/**
 * One structured check result (SPEC §12.2). Statuses are never flattened into one badge, and a software pass is never evidence of structural safety (ADR-012).
 */
export interface CheckResult {
  /**
   * Stable semantic identifier. Array position is never identity.
   */
  checkId: string;
  ruleVersion: string;
  /**
   * Validation layer from SPEC §12.1.
   */
  layer:
    | "schema"
    | "parametric"
    | "geometry"
    | "machining"
    | "fit"
    | "assembly"
    | "structural"
    | "physical"
    | "supplier"
    | "export";
  status: "pass" | "fail" | "unknown" | "not_applicable" | "review_required";
  severity: "info" | "warning" | "error" | "blocker";
  scope: "configuration" | "part" | "operation" | "joint" | "hardware" | "assembly" | "artifact";
  affectedIds: string[];
  /**
   * Observed value where one exists; null when unknown or not applicable.
   */
  observed: number | string | boolean | null;
  expected: string;
  evidenceRef: string | null;
  explanation: string;
  /**
   * Gates this result blocks while it is not pass: manufacturing, order, or none.
   */
  blocksGates: ("manufacturing" | "order")[];
}
