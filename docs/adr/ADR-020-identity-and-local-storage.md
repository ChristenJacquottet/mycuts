# ADR-020: Build identity, canonical serialization, and local project storage

- **Status:** Accepted
- **Date:** 2026-11-02
- **Relates to:** SPEC.md §9.5, §9.6, §11.4, §15.5, §17.5, ADR-006

## Context

§9.6 asks for a canonical serialization of resolved inputs, a build key over the design and
the pinned toolchain, and a clear line between input identity, semantic reproducibility, and
byte identity. §17.5 asks for a local project directory with atomic writes, a single-writer
lock, and clean recovery. Both languages must compute the same hashes.

## Decision

**Canonical JSON.** Object keys sorted by UTF-16 code unit, no whitespace, numbers in
ECMAScript `Number::toString` form, `-0` as `0`, and no non-finite numbers. TypeScript
(`canonicalJson`) and Python (`fabrication.protocol.canonical`) implement it independently and
are both held to the vectors in `packages/design-schema/fixtures/canonical`.

**Identity.**

- `specSha256` = hash of the canonical DesignSpec.
- `inputSha256` = hash of `{spec, catalogLock}`, where the lock pins every template, material,
  and hardware entry by content hash.
- `buildKey` = hash of `{inputSha256, toolchain, exportSettings, ruleSetVersion}`. The toolchain
  is the compiler version, Python version, exact geometry package versions, platform, and image
  digest (null natively). A build for the same revision and key is reused, not recompiled.
- Timestamps never enter these hashes.

**Reproducibility, as measured.** In separate worker processes with `PYTHONHASHSEED=0` (the
local adapter sets it), STEP, GLB, JSON, and CSV outputs are byte-identical. DXF output is
semantically identical but not byte-identical: ezdxf orders the OBJECTS section differently
between processes. Every issued file is hashed in the manifest regardless.

**Local project layout.** One project per directory: `mycuts-project.json` (the head pointer and
the commit point of a create), `catalog.lock.json`, immutable `revisions/<id>.json`,
`operations/<sha256(operationId)>.json`, `builds/<id>/build.json`, and immutable
`builds/<id>/package/`. Writes go to `.mycuts/tmp` with fsync, then rename. A lock file
`.mycuts/lock` holds `{pid, hostname}`; a lock whose process is dead on the same host is broken.
The whole build runs under the lock, so a `queued` or `running` build found by the next writer
is marked `interrupted` and its partial package removed. Packages are staged under
`.mycuts/staging` and renamed into place only after the TypeScript side has re-read every file
against the manifest.

**Operations.** A mutating command carries an `operationId` bound to the hash of its payload: a
retry with the same payload returns the original result; a different payload is
`IDEMPOTENCY_CONFLICT`. For edits the payload is the changes, not `expectedRevisionId`, which
guards concurrency rather than describing the edit. Revision writes go revision, then head, then
operation record; recovery rebuilds a missing record for the head revision.

## Consequences

- Two machines with different toolchains produce different build keys for the same design, as
  §9.6 intends.
- A published catalog version must never change: the project lock detects it and refuses to
  build with `CATALOG_HASH_MISMATCH`.
- The lock is advisory and host-local; a project directory on a shared network drive used from
  two hosts is not protected. That is outside the single-user local mode.

## Revisit when

The Postgres adapter needs a different idempotency scope, or a shop needs byte-identical DXF.
