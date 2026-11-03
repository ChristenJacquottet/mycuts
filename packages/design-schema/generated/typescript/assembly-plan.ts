// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

/**
 * Authored assembly dependency graph with compiler-filled part IDs and hardware counts (SPEC §13.1, §13.2). Torque values and assembly times are never invented.
 */
export interface AssemblyPlan {
  schemaVersion: "0.1.0";
  status: "authored-untested";
  statusNote: string;
  peopleRequired: number | null;
  /**
   * @minItems 1
   */
  steps: [
    {
      /**
       * Stable semantic identifier. Array position is never identity.
       */
      stepId: string;
      action: string;
      partInstanceIds: string[];
      jointIds: string[];
      hardware: {
        /**
         * Stable semantic identifier. Array position is never identity.
         */
        hardwareId: string;
        /**
         * Null when the count depends on a required unknown.
         */
        quantity: number | null;
        bagId: string | null;
      }[];
      tools: string[];
      orientation: string;
      prerequisites: string[];
      verificationCue: string;
      /**
       * Deferred to the phase with a physical kit (SPEC §29.2).
       */
      illustration: null;
      notes: string[];
    },
    ...{
      /**
       * Stable semantic identifier. Array position is never identity.
       */
      stepId: string;
      action: string;
      partInstanceIds: string[];
      jointIds: string[];
      hardware: {
        /**
         * Stable semantic identifier. Array position is never identity.
         */
        hardwareId: string;
        /**
         * Null when the count depends on a required unknown.
         */
        quantity: number | null;
        bagId: string | null;
      }[];
      tools: string[];
      orientation: string;
      prerequisites: string[];
      verificationCue: string;
      /**
       * Deferred to the phase with a physical kit (SPEC §29.2).
       */
      illustration: null;
      notes: string[];
    }[]
  ];
}
