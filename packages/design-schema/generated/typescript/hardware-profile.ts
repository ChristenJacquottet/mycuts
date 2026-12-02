// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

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
/**
 * Where a value came from, in words a reviewer can check.
 */
export interface Provenance {
  source: string;
  note: string;
}
