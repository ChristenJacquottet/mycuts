# Repeatable commands. `just check` stays fast; geometry and end-to-end suites have their own recipes.

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

engine := "services/cad-engine"
py := engine + if os_family() == "windows" { "/.venv/Scripts/python.exe" } else { "/.venv/bin/python" }

default: check

# Install pinned dependencies (pnpm-lock.yaml, uv.lock). No cloud account or key is needed.
[unix]
setup:
    pnpm install --frozen-lockfile
    cd {{engine}} && uv sync --frozen

# Install pinned dependencies (pnpm-lock.yaml, uv.lock). No cloud account or key is needed.
[windows]
setup:
    pnpm install --frozen-lockfile
    uv sync --directory {{engine}} --frozen

# Formatting, linting, types, contract drift, and fast tests. Run on every slice.
[unix]
check:
    pnpm exec biome check .
    pnpm exec tsc -p tsconfig.json
    pnpm exec tsc -p apps/landing
    node scripts/generate-contracts.ts --check
    cd {{engine}} && .venv/bin/ruff format --check src tests && .venv/bin/ruff check src tests && .venv/bin/mypy
    pnpm exec vitest run
    cd {{engine}} && .venv/bin/python -m pytest -q --ignore=tests/cad

# Formatting, linting, types, contract drift, and fast tests. Run on every slice.
[windows]
check:
    pnpm exec biome check .
    pnpm exec tsc -p tsconfig.json
    pnpm exec tsc -p apps/landing
    node scripts/generate-contracts.ts --check
    Set-Location -ErrorAction Stop {{engine}}; .\.venv\Scripts\ruff.exe format --check src tests
    Set-Location -ErrorAction Stop {{engine}}; .\.venv\Scripts\ruff.exe check src tests
    Set-Location -ErrorAction Stop {{engine}}; .\.venv\Scripts\mypy.exe
    pnpm exec vitest run
    Set-Location -ErrorAction Stop {{engine}}; .\.venv\Scripts\python.exe -m pytest -q --ignore=tests/cad

# Everything in check, plus real geometry and the CLI and MCP end-to-end suites.
test: check cad-test
    pnpm exec vitest run --config vitest.e2e.config.ts

# Compiler tests that build real geometry and re-open every export.
[unix]
cad-test:
    cd {{engine}} && .venv/bin/python -m pytest -q tests/cad

# Compiler tests that build real geometry and re-open every export.
[windows]
cad-test:
    Set-Location -ErrorAction Stop {{engine}}; .\.venv\Scripts\python.exe -m pytest -q tests/cad

# Regenerate TypeScript types from the canonical schemas.
generate:
    node scripts/generate-contracts.ts

# Configure, build, and export the reference desk through the CLI into out/reference-desk.
[unix]
build-reference:
    rm -rf out/reference-desk
    node apps/cli/src/main.ts init out/reference-desk --template desk.plywood.fixed.v1
    node apps/cli/src/main.ts build out/reference-desk
    node apps/cli/src/main.ts export out/reference-desk --output out/reference-desk/export

# Configure, build, and export the reference desk through the CLI into out/reference-desk.
[windows]
build-reference:
    if (Test-Path out/reference-desk) { Remove-Item -Recurse -Force -ErrorAction Stop out/reference-desk }
    node apps/cli/src/main.ts init out/reference-desk --template desk.plywood.fixed.v1
    node apps/cli/src/main.ts build out/reference-desk
    node apps/cli/src/main.ts export out/reference-desk --output out/reference-desk/export

# Re-open the exported reference package in fresh processes: hashes, units, scale, identities.
verify-artifacts:
    node apps/cli/src/main.ts verify out/reference-desk/export
    {{py}} -m fabrication verify --package out/reference-desk/export

# Assemble the P0-03 shop review bundle: the package plus the review brief.
[unix]
shop-bundle: build-reference
    rm -rf out/shop-review
    mkdir -p out/shop-review
    cp -R out/reference-desk/export out/shop-review/manufacturing-package
    cp docs/operations/p0-03-shop-review.md out/shop-review/REVIEW-REQUEST.md
    @echo "Bundle ready: out/shop-review. Sending it needs the founder's authorization (SPEC §29.1)."

# Assemble the P0-03 shop review bundle: the package plus the review brief.
[windows]
shop-bundle: build-reference
    if (Test-Path out/shop-review) { Remove-Item -Recurse -Force -ErrorAction Stop out/shop-review }
    New-Item -ItemType Directory -Force -Path out/shop-review | Out-Null
    Copy-Item -Recurse -ErrorAction Stop out/reference-desk/export out/shop-review/manufacturing-package
    Copy-Item -ErrorAction Stop docs/operations/p0-03-shop-review.md out/shop-review/REVIEW-REQUEST.md
    @Write-Output "Bundle ready: out/shop-review. Sending it needs the founder's authorization (SPEC §29.1)."

# Work on the landing page with live reload. The kit explorer and ZIPs need `just showcase`.
landing:
    pnpm --filter @mycuts/landing dev

# Build the static site into site/: the landing page, and the kit explorer from three real CLI
# builds. Deploy that folder anywhere.
showcase:
    {{py}} scripts/build_pages_site.py --out site

# Open the built site in Chrome at desktop and phone sizes: the landing page, then the kit explorer
# with and without WebGL.
showcase-check:
    node scripts/check-landing.ts site
    node scripts/check-showcase.ts site

# Recapture the README pictures, hero GIF, and link-preview card from the built showcase.
media:
    node scripts/render-media.ts site

# Dependency license inventory (Apache-2.0 compatibility review, SPEC §24.3).
licenses:
    pnpm licenses list --prod
    {{py}} scripts/license-inventory.py
