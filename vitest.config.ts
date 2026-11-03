import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    include: ["packages/**/tests/**/*.test.ts", "apps/**/tests/**/*.test.ts"],
    // End-to-end suites spawn the CAD engine; they run under `just test`, not `just check`.
    exclude: ["**/node_modules/**", "**/*.e2e.test.ts"],
    testTimeout: 20_000,
  },
});
