// The local worker adapter: runs the Python CAD engine as a subprocess per request
// (SPEC §11.4, local mode). Requests travel as files, results as one JSON line on stdout; the
// engine's stderr is captured so a caller's own stdout (an MCP stream) stays clean.
import { spawn } from "node:child_process";
import { accessSync, constants, existsSync } from "node:fs";
import { mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import type { CheckResult, CompileRequest } from "@mycuts/design-schema/types";
import {
  type CadCompiler,
  type CompileResult,
  type CompilerDescription,
  type CompilerDiagnostic,
  DomainError,
  type ResolveResult,
} from "@mycuts/domain";

export interface PackageGeometryVerification {
  ok: boolean;
  checks: CheckResult[];
  diagnostics: CompilerDiagnostic[];
}

export interface LocalCadOptions {
  /** services/cad-engine; defaults to the copy in this repository. */
  engineDir?: string;
  /** Python interpreter; defaults to MYCUTS_PYTHON, then the engine's uv environment. */
  python?: string;
  /** Hard limit per invocation (SPEC §11.6 starting value: five minutes). */
  timeoutMs?: number;
}

const defaultEngineDir = (() => {
  for (const rel of ["../../../services/cad-engine/", "../../../../services/cad-engine/"]) {
    const dir = fileURLToPath(new URL(rel, import.meta.url));
    if (existsSync(dir)) return dir;
  }
  return fileURLToPath(new URL("../../../services/cad-engine/", import.meta.url));
})();

function defaultPython(engineDir: string): string {
  return process.platform === "win32"
    ? join(engineDir, ".venv", "Scripts", "python.exe")
    : join(engineDir, ".venv", "bin", "python");
}

function findCadBinaryOnPath(names: readonly string[]): string | null {
  const rawPath = process.env.PATH ?? "";
  const dirs = rawPath.split(process.platform === "win32" ? ";" : ":").filter(Boolean);
  const exts = process.platform === "win32" ? [".exe", ""] : [""];
  const mode = process.platform === "win32" ? constants.F_OK : constants.X_OK;
  for (const name of names) {
    for (const dir of dirs) {
      for (const ext of exts) {
        const candidate = join(dir, `${name}${ext}`);
        try {
          accessSync(candidate, mode);
          return candidate;
        } catch {
          // continue searching PATH
        }
      }
    }
  }
  return null;
}

interface RawResult {
  ok: boolean;
  diagnostics: CompilerDiagnostic[];
  [key: string]: unknown;
}

export class LocalCadCompiler implements CadCompiler {
  readonly engineDir: string;
  private readonly python: string | null;
  private readonly command: string;
  private readonly baseArgs: string[];
  private readonly timeoutMs: number;
  private description: Promise<CompilerDescription> | null = null;

  constructor(options: LocalCadOptions = {}) {
    this.engineDir = resolve(
      options.engineDir ?? process.env.MYCUTS_CAD_ENGINE ?? defaultEngineDir,
    );
    const explicitPython = options.python ?? process.env.MYCUTS_PYTHON;
    const venvPython = defaultPython(this.engineDir);
    if (explicitPython) {
      this.python = explicitPython;
      this.command = explicitPython;
      this.baseArgs = ["-m", "fabrication"];
    } else if (existsSync(venvPython)) {
      this.python = venvPython;
      this.command = venvPython;
      this.baseArgs = ["-m", "fabrication"];
    } else {
      // Fallback to a pre-installed `mycuts-cad` or `mycuts-cad-engine` wheel entrypoint on PATH.
      // Never auto-download wheels implicitly during MCP tool calls; run `mycuts setup` explicitly.
      this.python = null;
      this.command = findCadBinaryOnPath(["mycuts-cad", "mycuts-cad-engine"]) ?? "mycuts-cad";
      this.baseArgs = [];
    }
    this.timeoutMs = options.timeoutMs ?? 300_000;
  }

  private run(args: string[]): Promise<{ code: number; result: RawResult }> {
    return new Promise((done, fail) => {
      const child = spawn(this.command, [...this.baseArgs, ...args], {
        cwd: existsSync(this.engineDir) ? this.engineDir : process.cwd(),
        // A fixed hash seed keeps set iteration, and so output bytes, stable between runs.
        env: { ...process.env, PYTHONHASHSEED: "0", PYTHONDONTWRITEBYTECODE: "1" },
        stdio: ["ignore", "pipe", "pipe"],
      });
      let stdout = "";
      let stderr = "";
      child.stdout.on("data", (chunk) => {
        stdout += chunk;
      });
      child.stderr.on("data", (chunk) => {
        stderr += chunk;
      });
      const timer = setTimeout(() => child.kill("SIGKILL"), this.timeoutMs);
      child.on("error", (error: NodeJS.ErrnoException) => {
        clearTimeout(timer);
        const hint = this.python
          ? `The CAD engine's Python was not found at ${this.python}. Run \`mycuts setup\` (or \`just setup\`, or set MYCUTS_PYTHON).`
          : existsSync(this.engineDir)
            ? "The CAD engine is not set up yet. Run `mycuts setup` (or `just setup`)."
            : "The Python CAD engine is not part of this install and `mycuts-cad` is not on PATH. Install it with `uv tool install --python 3.12 mycuts`, or clone the mycuts repository and run `just setup` there.";
        fail(
          new DomainError(
            "COMPILER_UNAVAILABLE",
            error.code === "ENOENT" ? hint : `The CAD engine could not start: ${error.message}`,
          ),
        );
      });
      child.on("close", (code, signal) => {
        clearTimeout(timer);
        const line = stdout.trim().split("\n").at(-1) ?? "";
        try {
          done({ code: code ?? -1, result: JSON.parse(line) as RawResult });
        } catch {
          const reason =
            signal === "SIGKILL" ? `timed out after ${this.timeoutMs} ms` : `exited ${code}`;
          fail(
            new DomainError(
              "COMPILER_UNAVAILABLE",
              `The CAD engine ${reason} without a result. ${stderr.trim().split("\n").slice(-5).join(" | ")}`,
            ),
          );
        }
      });
    });
  }

  private async withRequest<T>(
    request: CompileRequest,
    fn: (path: string) => Promise<T>,
  ): Promise<T> {
    const dir = await mkdtemp(join(tmpdir(), "mycuts-request-"));
    try {
      const path = join(dir, "request.json");
      await writeFile(path, JSON.stringify(request));
      return await fn(path);
    } finally {
      await rm(dir, { recursive: true, force: true });
    }
  }

  describe(): Promise<CompilerDescription> {
    this.description ??= this.run(["identity"]).then(({ result }) => {
      if (!result.ok)
        throw new DomainError("COMPILER_UNAVAILABLE", "The CAD engine could not describe itself");
      return {
        toolchain: result.toolchain as Record<string, unknown>,
        exportSettings: result.exportSettings as Record<string, unknown>,
        ruleSetVersion: result.ruleSetVersion as string,
      };
    });
    this.description.catch(() => {
      this.description = null;
    });
    return this.description;
  }

  resolve(request: CompileRequest): Promise<ResolveResult> {
    return this.withRequest(request, async (path) => {
      const { result } = await this.run(["resolve", "--request", path]);
      return result.ok
        ? {
            ok: true,
            parameters: result.parameters as Extract<ResolveResult, { ok: true }>["parameters"],
          }
        : { ok: false, diagnostics: result.diagnostics };
    });
  }

  compile(request: CompileRequest, outDir: string): Promise<CompileResult> {
    return this.withRequest(request, async (path) => {
      const { result } = await this.run(["compile", "--request", path, "--out", outDir]);
      return result.ok
        ? { ok: true, summary: result.summary as Extract<CompileResult, { ok: true }>["summary"] }
        : { ok: false, diagnostics: result.diagnostics };
    });
  }

  async verify(packageDir: string): Promise<PackageGeometryVerification> {
    const { result } = await this.run(["verify", "--package", resolve(packageDir)]);
    return {
      ok: result.ok === true,
      checks: Array.isArray(result.checks) ? (result.checks as CheckResult[]) : [],
      diagnostics: Array.isArray(result.diagnostics) ? result.diagnostics : [],
    };
  }
}
