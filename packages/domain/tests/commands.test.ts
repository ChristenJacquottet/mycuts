// Domain commands against the real catalog and an in-memory repository, with a stand-in
// compiler. TEST SUBSTITUTE: FakeCompilerForTests never builds geometry; the CAD engine's own
// suites and the CLI/MCP end-to-end suites cover the real compiler.
import { FileCatalog } from "@mycuts/catalog";
import { describe, expect, it } from "vitest";
import { buildDesign, createDesign, DomainError, modifyDesign } from "../src/index.ts";
import type { CadCompiler, CompilerDiagnostic, Ports } from "../src/ports.ts";
import { MemoryRepositoryForTests } from "./memory-repository.ts";

class FakeCompilerForTests implements CadCompiler {
  diagnostics: CompilerDiagnostic[] = [];
  compiles = 0;
  async describe() {
    return { toolchain: { compiler: "fake" }, exportSettings: {}, ruleSetVersion: "0.0.0" };
  }
  async resolve() {
    return this.diagnostics.length
      ? { ok: false as const, diagnostics: this.diagnostics }
      : { ok: true as const, parameters: {} };
  }
  async compile() {
    this.compiles += 1;
    return {
      ok: false as const,
      diagnostics: [{ code: "UNSUPPORTED_CONFIGURATION", message: "fake refusal", field: null }],
    };
  }
}

function ports(catalog = new FileCatalog()) {
  let n = 0;
  const compiler = new FakeCompilerForTests();
  const bound: Ports = {
    repository: new MemoryRepositoryForTests(),
    compiler,
    catalog,
    clock: () => new Date("2026-11-02T00:00:00Z"),
    newId: (prefix) => `${prefix}_test-${String(++n).padStart(8, "0")}`,
  };
  return { ports: bound, compiler };
}

async function codeOf(p: Promise<unknown>) {
  return p.then(
    () => "resolved",
    (e: unknown) => (e instanceof DomainError ? e.code : `unexpected ${String(e)}`),
  );
}

describe("domain commands", () => {
  it("creates a design with the template's explicit defaults and unknowns left null", async () => {
    const { ports: p } = ports();
    const { revision } = await createDesign(p, {
      templateId: "desk.plywood.fixed.v1",
      operationId: "op-1",
    });
    expect(revision.spec.parameters).toMatchObject({
      width: 1650,
      depth: 650,
      frame: { topHeightMm: null },
    });
    expect(revision.spec.materialSelection.stockThicknessMeasuredMm).toBeNull();
  });

  it("explains a parameter outside the generation domain with the template's own words", async () => {
    const { ports: p } = ports();
    const error = await createDesign(p, {
      templateId: "desk.plywood.fixed.v1",
      changes: { parameters: { width: 1700 } },
      operationId: "op-1",
    }).catch((e) => e);
    expect(error.code).toBe("UNSUPPORTED_CONFIGURATION");
    expect(error.issues[0].field).toBe("parameters.width");
    expect(error.issues[0].message).toMatch(/hard maximum/);
  });

  it("will not let a client set server-owned or immutable fields", async () => {
    const { ports: p } = ports();
    const { projectId, revision } = await createDesign(p, {
      templateId: "desk.plywood.fixed.v1",
      operationId: "op-1",
    });
    const bad = (changes: object) =>
      codeOf(
        modifyDesign(p, {
          projectId,
          expectedRevisionId: revision.revisionId,
          operationId: "op-2",
          changes: changes as never,
        }),
      );
    expect(await bad({ orderable: true })).toBe("INVALID_INPUT");
    expect(await bad({ template: { id: "other", version: "0.1.0" } })).toBe("INVALID_INPUT");
    expect(await bad({ materialSelection: { stockThicknessMeasuredMm: 0 } })).toBe("INVALID_INPUT");
  });

  it("saves nothing when the compiler's relationship rules reject a change", async () => {
    const { ports: p, compiler } = ports();
    const { projectId, revision } = await createDesign(p, {
      templateId: "desk.plywood.fixed.v1",
      operationId: "op-1",
    });
    compiler.diagnostics = [
      {
        code: "UNSUPPORTED_CONFIGURATION",
        message: "ledge too shallow",
        field: "parameters.ledgeFrontFromBack",
      },
    ];
    const error = await modifyDesign(p, {
      projectId,
      expectedRevisionId: revision.revisionId,
      operationId: "op-2",
      changes: { parameters: { ledgeFrontFromBack: 40 } },
    }).catch((e) => e);
    expect(error.issues).toEqual([
      { field: "parameters.ledgeFrontFromBack", message: "ledge too shallow" },
    ]);
    expect((await p.repository.getProject(projectId)).revisionCount).toBe(1);
  });

  it("records a failed build with its diagnostics and commits no package", async () => {
    const { ports: p } = ports();
    const { projectId } = await createDesign(p, {
      templateId: "desk.plywood.fixed.v1",
      operationId: "op-1",
    });
    const { build } = await buildDesign(p, { projectId });
    expect(build.state).toBe("failed");
    expect(build.packagePath).toBeNull();
    expect(build.diagnostics[0]?.message).toBe("fake refusal");
  });

  it("refuses to build when a pinned catalog version changed underneath the project", async () => {
    const real = new FileCatalog();
    const { ports: p, compiler } = ports(real);
    const { projectId } = await createDesign(p, {
      templateId: "desk.plywood.fixed.v1",
      operationId: "op-1",
    });
    const tampered = Object.create(real) as FileCatalog;
    tampered.bundle = (id, version) => {
      const bundle = real.bundle(id, version);
      return {
        ...bundle,
        catalogLock: bundle.catalogLock.map((e, i) =>
          i === 1 ? { ...e, sha256: "0".repeat(64) } : e,
        ),
      };
    };
    p.catalog = tampered;
    expect(await codeOf(buildDesign(p, { projectId }))).toBe("CATALOG_HASH_MISMATCH");
    expect(compiler.compiles).toBe(0);
  });
});
