# ADR-024: A static landing page in front of the kit explorer

- **Status:** Accepted
- **Date:** 2026-12-24
- **Relates to:** SPEC.md §27, §29.2; ADR-001, ADR-009, ADR-012

## Context

The public site opened on the kit explorer, which suits people who already want CAD files. The
founder approved an interactive landing page, "Made to Measure", and asked for it to be built. SPEC
§29.2 defers `apps/web`, the hosted workspace, and nothing here should start that work early.

## Decision

- **`apps/landing` is a static React page.** It has no server, account, storage, or order. It uses
  the Vite version Vitest already locks. `apps/web` stays deferred.
- **One site, one builder.** `scripts/build_pages_site.py` compiles the page to the site root and
  puts the explorer at `kits/`. `samples/`, `downloads/`, and `schemas/` keep their addresses. The
  explorer's old links, such as `#riser-450/sheet`, are forwarded from the front page.
- **Relative paths.** The same build works at a domain root and under `/mycuts/`.
- **The page repeats a little template arithmetic** to draw a kit and list its parts at once. It is
  a preview: files come only from the compiler. Tests hold its limits and defaults to the template
  manifest, and its cut lists to parts compiled from the settings in its own kit brief.
- **Only prebuilt sizes offer files.** Other sizes give a text brief with the settings to build them
  locally. Cutting, delivery, and assembly are labelled as previews, and quotes are the visitor's own
  requests. The named shops and Thumbtack are examples, with no partnership.

## Consequences

- React, an icon set, and a PDF writer are now dependencies of the page, not of the CLI, the MCP
  server, or the container image. Their notices ship as `third-party-licenses.md`.
- A change to the riser's size rules must also change `apps/landing/src/furnitureKit.ts`. The
  tests fail until it does.

## Revisit when

`apps/web` is authorized, a second template needs a page, or a real supplier agreement exists.
