// Generated from packages/design-schema/schemas by scripts/generate-contracts.ts. Do not edit.

/**
 * Execution record for one compile of one revision (SPEC §9.1, §17.2). State changes while running; a succeeded build's outputs are immutable. In local mode the build is also the job.
 */
export interface Build {
  schemaVersion: "0.1.0";
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  buildId: string;
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  projectId: string;
  /**
   * Generated record identifier with a type prefix, for example rev_… or bld_….
   */
  revisionId: string;
  buildKey: string;
  inputSha256: string;
  state: "queued" | "running" | "succeeded" | "failed" | "interrupted";
  attempt: number;
  createdAt: string;
  startedAt: string | null;
  finishedAt: string | null;
  /**
   * Package directory relative to the project root; null until a package is committed.
   */
  packagePath: string | null;
  manifestSha256: string | null;
  summary: null | {
    checks: {
      pass: number;
      fail: number;
      unknown: number;
      not_applicable: number;
      review_required: number;
    };
    parts: number;
    partInstances: number;
    hardwareLines: number;
    artifacts: number;
  };
  diagnostics: {
    code: string;
    message: string;
    field: string | null;
  }[];
}
