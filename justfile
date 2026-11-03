# Repeatable commands. `just check` stays fast; geometry and end-to-end suites have their own recipes.

engine := "services/cad-engine"
py := engine + "/.venv/bin/python"

default: check

# Install pinned dependencies (pnpm-lock.yaml, uv.lock). No cloud account or key is needed.
setup:
    pnpm install --frozen-lockfile
    cd {{engine}} && uv sync --frozen

# Formatting, linting, types, contract drift, and fast tests. Run on every slice.
check:
    pnpm exec biome check .
    pnpm exec tsc -p tsconfig.json
    node scripts/generate-contracts.ts --check
    cd {{engine}} && .venv/bin/ruff format --check src tests && .venv/bin/ruff check src tests && .venv/bin/mypy
    pnpm exec vitest run
    cd {{engine}} && .venv/bin/python -m pytest -q --ignore=tests/cad

# Everything in check, plus real geometry and the CLI and MCP end-to-end suites.
test: check cad-test
    pnpm exec vitest run --config vitest.e2e.config.ts

# Compiler tests that build real geometry and re-open every export.
cad-test:
    cd {{engine}} && .venv/bin/python -m pytest -q tests/cad

# Regenerate TypeScript types from the canonical schemas.
generate:
    node scripts/generate-contracts.ts

# Configure, build, and export the reference desk through the CLI into out/reference-desk.
build-reference:
    rm -rf out/reference-desk
    node apps/cli/src/main.ts init out/reference-desk --template desk.plywood.fixed.v1
    node apps/cli/src/main.ts build out/reference-desk
    node apps/cli/src/main.ts export out/reference-desk --output out/reference-desk/export

# Re-open the exported reference package in fresh processes: hashes, units, scale, identities.
verify-artifacts:
    node apps/cli/src/main.ts verify out/reference-desk/export
    {{py}} -m fabrication verify --package out/reference-desk/export

# Assemble the P0-03 shop review bundle: the package plus the review brief.
shop-bundle: build-reference
    rm -rf out/shop-review
    mkdir -p out/shop-review
    cp -R out/reference-desk/export out/shop-review/manufacturing-package
    cp docs/operations/p0-03-shop-review.md out/shop-review/REVIEW-REQUEST.md
    @echo "Bundle ready: out/shop-review. Sending it needs the founder's authorization (SPEC §29.1)."

# Dependency license inventory (Apache-2.0 compatibility review, SPEC §24.3).
licenses:
    pnpm licenses list --prod
    {{py}} scripts/license-inventory.py
