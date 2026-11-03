// Domain errors carry a stable code, a plain explanation, and the fields at fault (SPEC §15.5).
// Interfaces map codes to their own conventions (exit codes, HTTP statuses, MCP errors).

export type DomainErrorCode =
  | "INVALID_INPUT"
  | "UNSUPPORTED_CONFIGURATION"
  | "CATALOG_VERSION_MISSING"
  | "CATALOG_HASH_MISMATCH"
  | "REVISION_CONFLICT"
  | "IDEMPOTENCY_CONFLICT"
  | "PROJECT_EXISTS"
  | "NOT_FOUND"
  | "REPOSITORY_LOCKED"
  | "NO_SUCCESSFUL_BUILD"
  | "ARTIFACT_INTEGRITY"
  | "EXPORT_DESTINATION_INVALID"
  | "COMPILER_UNAVAILABLE";

export interface FieldIssue {
  field: string | null;
  message: string;
}

export class DomainError extends Error {
  readonly code: DomainErrorCode;
  readonly issues: FieldIssue[];

  constructor(code: DomainErrorCode, message: string, issues: FieldIssue[] = []) {
    super(message);
    this.name = "DomainError";
    this.code = code;
    this.issues = issues;
  }

  toJSON() {
    return { code: this.code, message: this.message, issues: this.issues };
  }
}

/** True for errors a caller may retry unchanged. */
export function isRetryable(error: unknown): boolean {
  return error instanceof DomainError && error.code === "REPOSITORY_LOCKED";
}
