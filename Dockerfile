# Reproducible local container image for mycuts CLI, stdio MCP server, and Python CAD engine (SPEC §24.5).
# Build: docker build -t mycuts:0.1.0 .
# Run:   docker run --rm -v "$PWD/out:/work/out" mycuts:0.1.0 init /work/out/riser --template riser.monitor.v1
FROM node:24-bookworm-slim AS base

ENV DEBIAN_FRONTEND=noninteractive \
    PNPM_HOME="/pnpm" \
    PATH="/pnpm:/root/.local/bin:$PATH" \
    PYTHONHASHSEED=0 \
    PYTHONDONTWRITEBYTECODE=1

# OpenCascade (OCP) shared library prerequisites + curl/ca-certificates for uv install
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    libgl1 \
    libglu1-mesa \
    libxrender1 \
    libxext6 \
    libsm6 \
    libfontconfig1 \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install pinned pnpm and uv
RUN corepack enable && corepack prepare pnpm@10.33.1 --activate \
    && curl -LsSf https://astral.sh/uv/0.7.8/install.sh | sh

WORKDIR /app

# Install locked JS and Python dependencies first for layer caching
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml tsconfig.json tsconfig.build.json ./
COPY apps/cli/package.json apps/cli/package.json
COPY apps/mcp/package.json apps/mcp/package.json
COPY packages/catalog/package.json packages/catalog/package.json
COPY packages/design-schema/package.json packages/design-schema/package.json
COPY packages/domain/package.json packages/domain/package.json
COPY packages/fabrication-sdk/package.json packages/fabrication-sdk/package.json
COPY packages/repositories/contract-tests/package.json packages/repositories/contract-tests/package.json
COPY packages/repositories/local/package.json packages/repositories/local/package.json
RUN pnpm install --frozen-lockfile

COPY services/cad-engine/pyproject.toml services/cad-engine/uv.lock services/cad-engine/README.md \
    services/cad-engine/LICENSE services/cad-engine/LICENSE-HARDWARE services/cad-engine/NOTICE services/cad-engine/
COPY services/cad-engine/src services/cad-engine/src
RUN uv sync --directory services/cad-engine --frozen --no-dev

# Copy remaining application, schemas, and catalog assets
COPY LICENSE LICENSE-HARDWARE NOTICE README.md ./
COPY packages packages
COPY apps apps
COPY scripts scripts

RUN pnpm run build

ENTRYPOINT ["node", "/app/apps/cli/src/main.ts"]
CMD ["--help"]
