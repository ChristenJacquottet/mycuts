# mycuts — Product, Engineering, and Business Specification

**Working repository name:** `mycuts`  
**Document version:** 0.1.0  
**Prepared:** November 2, 2026, America/Chicago  
**Status:** Proposed implementation baseline; no software, supplier relationship, physical test, price, or commercial result is implied to exist.  
**Initial product:** A configurable CNC-plywood desk kit with matching hardware and assembly instructions.  
**Long-term product:** Open-source infrastructure and a hosted service that turn constrained design intent into manufacturable, purchasable, and assembleable physical products.

## 0. How to use this specification

This document is intended for the founder, implementation agents, software contributors, furniture designers, manufacturing partners, and future operators. It describes the complete intended direction while keeping the first implementation small enough to prove with a real desk.

- **MUST / MUST NOT:** Required behavior for the phase in which the feature is introduced.
- **SHOULD:** Recommended default; a deviation requires a recorded reason.
- **MAY:** Optional capability.
- **Target:** A proposed acceptance threshold or business hypothesis, not an observed result.
- **Illustrative:** An example that must not be mistaken for a qualified design, actual quote, supplier promise, or implemented API.
- **Deferred:** Deliberately outside the initial implementation.

All application commands, schemas, endpoints, environment variables, package names, and directory names below are proposed project contracts unless identified as external dependencies. Verify upstream APIs during implementation and record the versions actually tested. Do not copy illustrative commands into documentation as working commands until their implementation passes.

This specification authorizes planning only. Creating repositories, deploying infrastructure, publishing a project, contacting suppliers, accepting contracts, and placing fabrication orders are separate execution tasks. The intended repository belongs to the founder or the venture, using its own accounts and infrastructure.

When the founder grants implementation authorization, §29.1 defines exactly what an implementation agent may do unsupervised, what still requires a per-action approval, and when it must stop and record a blocker. §29.2 freezes the scope of the first phase, §29.4 lists the decisions an agent must not invent, and §29.5 records the decisions the founder has made. Those four subsections govern autonomous work; the rest of this document explains why.

### 0.1 Decision labels

| Label | Meaning |
| --- | --- |
| Baseline decision | Recommended starting architecture adopted by this specification |
| Validation required | Needs a technical spike, manufacturer input, physical test, or customer evidence |
| Commercial decision | Needs an explicit business agreement before money or fulfillment is involved |
| Future option | Preserve a sensible extension point; do not implement now |

### 0.2 Navigation

1. [Vision and positioning](#1-vision-and-positioning)
2. [Customers and outcomes](#2-customers-and-outcomes)
3. [Principles and scope](#3-principles-and-scope)
4. [Reference desk and materials](#4-reference-desk-and-materials)
5. [Product experience](#5-product-experience)
6. [System architecture](#6-system-architecture)
7. [Technology stack](#7-technology-stack)
8. [Repository organization](#8-repository-organization)
9. [Design model and schemas](#9-design-model-and-schemas)
10. [Catalogs and capabilities](#10-catalogs-and-capabilities)
11. [CAD compilation and jobs](#11-cad-compilation-and-jobs)
12. [Validation and physical qualification](#12-validation-and-physical-qualification)
13. [Assembly and packaging](#13-assembly-and-packaging)
14. [Manufacturing packages and releases](#14-manufacturing-packages-and-releases)
15. [MCP, SDK, CLI, and API contracts](#15-mcp-sdk-cli-and-api-contracts)
16. [Agent behavior and UI synchronization](#16-agent-behavior-and-ui-synchronization)
17. [Persistence and state machines](#17-persistence-and-state-machines)
18. [Quotes, sourcing, and fulfillment](#18-quotes-sourcing-and-fulfillment)
19. [Security and privacy](#19-security-and-privacy)
20. [Deployment and environments](#20-deployment-and-environments)
21. [CI/CD, operations, and recovery](#21-cicd-operations-and-recovery)
22. [Testing and acceptance](#22-testing-and-acceptance)
23. [Observability and analytics](#23-observability-and-analytics)
24. [Open source and community](#24-open-source-and-community)
25. [Business model and economics](#25-business-model-and-economics)
26. [Roadmap and phase gates](#26-roadmap-and-phase-gates)
27. [Launch and growth](#27-launch-and-growth)
28. [Risks and decisions](#28-risks-and-decisions)
29. [Initial implementation backlog](#29-initial-implementation-backlog)
30. [Definition of done and sources](#30-definition-of-done-and-sources)

## 1. Vision and positioning

### 1.1 Product promise

> Describe the desk you wish existed, customize it to your space and equipment, and receive a complete kit that is straightforward to assemble.

The long-term vision extends to other furniture and fabrication processes. The first proof is a real, useful desk produced from the same design specification that drives its preview, machining package, hardware list, and assembly guide.

The primary value is reliable translation from personal requirements to a delivered physical outcome. Conversational design is an interface to that process. The system must remain useful through direct controls, the CLI, and the SDK when no language model is available.

### 1.2 Two experiences sharing one core

**Open developer experience:** A local engine, CLI, SDK, and MCP server let makers and coding agents configure supported designs, inspect them, generate manufacturing files, and use any fabricator.

**Hosted customer experience:** A visual application helps nontechnical users design within supported constraints, request quotes, select supported fulfillment, track orders, and assemble their kits.

The hosted application must invoke the same design commands and CAD compiler as the open tools. It adds accounts, collaboration, partner coordination, commercial workflows, and support.

### 1.3 Strategic sequence

Build one desk and its reusable engine together. Derive abstractions from real geometry, manufacturing feedback, packaging, assembly, and customer behavior. Avoid implementing a universal fabrication marketplace before a reference kit works.

An open repository may exist from the beginning. A major public launch should be supported by a completed physical build, transparent documentation, and a reproducible demo.

### 1.4 Positioning and precedent

OpenDesk is a relevant historical precedent for downloadable designs and local CNC production [S06]. Tylko is a useful reference for the combined experience of customization, made-to-order production, simple assembly, and replacement parts [S07]. These examples establish relevant approaches, not demand forecasts or proof that this venture will be profitable.

The intended differentiation is the combination of:

- Conversational and direct visual customization for a specific workspace.
- Reproducible, inspectable manufacturing outputs.
- Open local tools and an accessible contribution model.
- Verified relationships among geometry, hardware, assembly, and supplier capabilities.
- A managed path to receiving a complete kit.
- Versioned designs that make repair, upgrades, and replacement parts possible.

### 1.5 Success definition

The central product acceptance test is:

> Someone unfamiliar with CAD can configure a supported desk, receive all required parts, and assemble it successfully without contacting the designer.

Business success additionally requires positive contribution per order, manageable support, repeatable supplier quality, and a repeatable source of customers. GitHub stars are a distribution signal, not revenue or product-market fit.

## 2. Customers and outcomes

### 2.1 Initial customer

Begin with people who invest in their workspace: developers, creative technologists, content creators, musicians, gamers, and homelab enthusiasts. Prioritize a narrower subset based on early interviews and actual purchases rather than trying to serve every group simultaneously.

The founder's desk is the first reference build. Its special features must be separated from the general product so an elaborate personal setup does not become the minimum viable product.

### 2.2 Jobs to be done

| Need | Expected product outcome |
| --- | --- |
| Fit a particular room or alcove | Dimensions and access requirements are explicit and checked |
| Accommodate equipment | Supported placement, mounting clearances, and weight assumptions are recorded |
| Hide cables and power equipment | Accessible routing, trays, and openings are designed into the kit |
| Avoid learning CAD | Prompting and simple controls produce understandable choices |
| Avoid coordinating individual suppliers | Managed fulfillment delivers a complete, labeled kit |
| Avoid difficult DIY finishing | Paid kits arrive with the agreed surfaces and edges finished |
| Retain ownership and repairability | The buyer can retain the design and identify replacement parts |
| Build with an existing shop | Export remains usable independently of the hosted marketplace |

### 2.3 Roles

- **Visitor:** Try the sample design, view public builds, and understand the process.
- **Designer/customer:** Own projects, edit designs, export files, and approve commercial steps.
- **Local maker:** Use local tools and manufacture independently.
- **Contributor:** Add templates, accessories, tests, documentation, or integrations.
- **Fabricator:** Review a specific package, quote defined work, and report production status.
- **Operator:** Resolve issues, review releases, coordinate suppliers, and support customers.
- **Professional account, later:** Manage repeated client projects or a configurable product catalog.

### 2.4 Initial exclusions

Do not target structural building components, child-specific furniture, climbing equipment, medical equipment, safety-critical assemblies, or an unrestricted engineering service in the initial release. Do not promise universal material substitution or arbitrary furniture generation.

## 3. Principles and scope

### 3.1 Non-negotiable principles

1. Physical design state is structured and versioned outside the chat transcript.
2. Every manufacturing artifact identifies its exact source revision and build.
3. Model output is a proposal; deterministic commands enforce supported constraints.
4. Passing CAD checks does not imply structural qualification or supplier acceptance.
5. The paid path uses reviewed templates and supported parameter combinations.
6. Core export works without a hosted account, partner contract, or platform subscription.
7. Essential kit hardware is specified exactly and supplied with managed kits.
8. Assembly, finishing, packaging, and replacement parts are first-class requirements.
9. Paid external actions require explicit, authenticated authorization tied to a specific payload.
10. Unknown supplier capabilities, prices, availability, and lead times remain unknown until confirmed.
11. All retryable operations are designed for duplicate delivery and uncertain completion.
12. Customer designs are private by default; publishing is a separate action.

### 3.2 Scope by product maturity

| Capability | Local core MVP | Hosted design MVP | Paid pilot | Scale |
| --- | --- | --- | --- | --- |
| One desk family and a small matching accessory | Required | Required | Qualified subset | More families by evidence |
| Parameter controls and reproducible exports | Required | Required | Required | Required |
| Local CLI and stdio MCP | Required | Maintained | Maintained | Maintained |
| Pi conversational workflow | Local compatibility | Durable hosted integration | Maintained | Improved through evaluations |
| 3D web editor and version history | Basic local viewer/sample | Required | Required | Collaboration later |
| Manufacturing documentation | Required | Required | Shop accepted | Provider adapters |
| Actual delivered desk | Phase gate | Reference evidence | Multiple paid builds | Repeatable fulfillment |
| Real quotes | Manual reference quote | Request workflow | Required | Assisted estimates later |
| Checkout and supplier settlement | None | None | Partner invoice initially | Chosen payment architecture |
| Shipping and support | Prototype learning | Expectations displayed | Operational process | Instrumented and scalable |
| Multiple CAD engines/material processes | No | No | Only justified additions | Extension architecture |

### 3.3 Deferred features

Defer universal CAD generation, browser CAD kernels, generic G-code generation, global automated nesting, real-time multiuser CAD editing, a large supplier marketplace, universal retailer carts, arbitrary public Python execution, custom lifting mechanisms, and automated structural certification.

Preserve clear interfaces for future additions without building empty services or speculative abstractions.

## 4. Reference desk and materials

### 4.1 Reference family

Working template identifier: `desk.plywood.fixed.v1`.

The first family should use a small number of flat panels, one selected joint/hardware strategy, and a visibly intentional design. Its geometry, parameters, and hardware vocabulary come from the existing founder design described in §4.5, not from an invented starting point.

Support is a declared interface rather than a fixed assumption, carried by the `supportVariant` parameter in §9.3. The source design has no legs: it is a carcass bolted to a separately purchased used electric standing-desk frame, which its own bill of materials excludes. §4.6 records how the two support variants divide, which one Phase 2 builds, and which one a managed kit still needs.

A monitor riser or small shelf may serve as a lower-cost companion example, reusing the same material and fabrication conventions. It comes after the desk. Fit coupons under P2-01 are the cheap rehearsal for stock variation, tooling, and joint fit, and they are what Phase 2 starts with.

### 4.2 Initial configuration fields

- Overall width, depth, and height.
- Selected structural variant and support configuration.
- Material profile, finish, and exposed-edge treatment.
- Cable-opening locations and supported sizes.
- Selected accessories and approved attachment positions.
- Equipment envelopes, monitor-clamp zones, and load assumptions.
- Delivery location category and assembly-space constraints.
- Budget range and preferred fulfillment route.

### 4.3 Illustrative seed, not a qualified design

A development fixture may use a 1,400 mm width, 700 mm depth, 740 mm height, and a nominal 18 mm plywood category. These values are for exercising software only. Actual stock thickness, construction, support spans, fasteners, loads, and manufacturable dimension ranges must be established with the selected material, designer, and shop.

The repository must not advertise any dimensions as safe or orderable merely because they appear in a fixture. Initially, the template's qualification status is `unqualified` and its orderable parameter domain is empty.

### 4.4 Material/process roadmap

| Material/process | Intended uses | Introduction condition |
| --- | --- | --- |
| CNC plywood | Tops, shelves, storage, selected structural parts | First material with measured stock and a qualified joint system |
| Purchased steel frames/legs | Support and optional height adjustment | Manufacturer documentation and mounting interface reviewed |
| Laser-cut/bent metal | Brackets, trays, reinforcement, accessories | Process-specific adapter, drawings, finish, and supplier confirmed |
| Small 3D prints | Cable guides, covers, organizers, cosmetic accessories | Explicit material/process profile and appropriate performance testing |
| Recycled-plastic sheets | Distinctive surfaces and selected panels | Separate material qualification, fastening, expansion, and long-term performance review |
| Aluminum extrusion | Modular workbenches and equipment-heavy workstations | A separate product family demonstrates demand |
| Large-format 3D printing | Experimental sculptural products | Supplier economics and physical performance justify it |

Precious Plastic documents recycled sheet production and CNC/woodworking processing [S08]. This supports investigating that route; it does not make recycled plastic interchangeable with plywood.

### 4.5 Reference geometry source

The reference family is derived from an existing founder design rather than invented: the
`transformer-desk-windows` FreeCAD project, a spreadsheet-driven parametric model with geometry
checks, a store cut list, TechDraw sheets, and a costed bill of materials. It is the input to
P0-01, P0-02, and P0-03, and it replaces the placeholder joint strategy that §29.5 previously
authorized an agent to propose.

**What carries into the template**

- A flat-panel construction in 18 mm sheet, nine unique part definitions across two sheets, with
  no joinery machined into the panels.
- A hardware vocabulary of corner braces, through bolts with washers and locknuts, short wood
  screws with glue, and a solid wood ledge cleat.
- A parameter vocabulary with units and provenance already attached: overall width with a stated
  hard maximum, depth, measured sheet thickness, running gaps, equipment envelopes, VESA pattern
  and spacer, load-spreading rail geometry, and frame reference dimensions.
- The convention that a nominal thickness is not a measured one, and that a placeholder envelope
  is labeled as such rather than presented as a selected product.

**What does not carry into the first template**

The transforming mechanism: the hinged lid and apron, the continuous hinge, the gas springs, the
strut studs, and the lock-open supports. §3.3 defers custom lifting mechanisms and §2.4 excludes
safety-critical assemblies, and this mechanism is both. Its own verification record leaves the
hinge capacity, the gas spring force curve, and the physical lock-open supports unresolved, and
reports a hand force at full open that makes positive lock-open hardware a safety requirement
rather than a convenience.

The mechanism remains the founder's personal build and the most credible candidate for a later
template variant. It is not what the first qualification effort should attempt.

### 4.6 Reference family composition

| Part | Quantity | Role |
| --- | --- | --- |
| Working floor | 1 | Main horizontal surface |
| Fixed back | 1 | Rear closure and stiffener |
| Fixed sides | 2 | End closure and load path |
| Fixed rear ledge | 1 | Rear support, cleat-backed |
| Ledge cleat | 1 | Supplier-cut solid wood, 25 × 25 mm, carries the rear ledge |

The load-spreading rails and stud doublers in the source belong to the mechanism variant, not to
this subset: the rails and the upper doublers mount on the lid, and the lower doublers exist only
to reinforce the gas-spring bracket zones. ADR-019 records the trace.

Removing the rails leaves the static carcass with no monitor support. A static desk would carry
monitors on a clamp-mounted arm, which puts a concentrated clamping load on an 18 mm plywood
edge. Whether the carcass needs local reinforcement at a clamp zone is a load-path question for
the furniture professional under P0-02. The monitor-clamp zones in §4.2 and the accessory
interface in §4.7 are where the answer belongs; until then no clamp zone, reinforcement, or
position is defined.

`depth` is the overall front-to-back footprint of the assembled carcass, from the back's outer
face to the front edges of the floor and sides. The source's 650 mm Depth also spanned the lid's
3 mm running gap and 18 mm apron, so the same 611 mm floor gives a 629 mm static footprint.

**Support variants**

| Variant | Status | Note |
| --- | --- | --- |
| Frame-mounted | What the source provides; Phase 2 builds this | Requires a separately purchased frame. The attachment pattern, minimum height, and permitted desktop mass are required unknowns until a specific frame is measured. |
| Self-supporting | Required before a managed kit; not yet designed | §18.1 requires a managed kit to be complete, and a kit cannot assume the customer supplies a used frame. This is new design work for P0-02, not something to lift from the source. |

Work-surface height follows from the frame rather than from a leg length: the source records
work surface at frame height plus one sheet thickness, and notes that many used frames cannot
descend far enough for a low dining-height top. A height target is therefore a constraint on
frame selection, not a free parameter, until the self-supporting variant exists.

The static subset above is the Phase 1 and Phase 2 reference. Panels are butt-jointed and
mechanically fastened, so the joint module in §29.5 has a real candidate to implement rather than
an invented one. Measured stock thickness remains a required unknown per §9.2 until stock is in
hand.

### 4.7 Modular accessory interface

Define one versioned attachment interface after the initial desk's engineering review. It may specify mounting locations, keep-out zones, hardware, allowable accessory envelopes, and the tested use conditions.

Contributors should be able to add useful accessories without redesigning the primary load-bearing structure. Compatibility is declared against an interface version. A decorative or organizational accessory must not inherit a load rating from the desk.

## 5. Product experience

### 5.1 Main customer journey

1. Try a sample desk or describe the desired workspace.
2. Enter the dimensions and constraints needed to make useful choices.
3. Select a supported template and configure its layout.
4. Inspect the desk, parts, dimensions, and assembly preview in 3D.
5. Review current check results and any unresolved requirements.
6. Save a revision or compare it with an earlier revision.
7. Export for an independent shop or request a managed quote.
8. Review the exact material, finish, hardware, price, delivery, and responsibilities.
9. Approve the specific order through the chosen commercial workflow.
10. Track production and delivery, assemble the kit, and report issues or order replacements.

The product must not imply that an illustrative cost, draft package, or automated geometry check is a confirmed offer.

### 5.2 Design workspace

Desktop baseline:

- Main area: 3D model with dimensions, part selection, and view controls.
- Side panel: conversation, configuration controls, and actionable check results.
- Persistent project state: current revision, build status, and saved/unsaved state.
- Explicit actions: save revision, compare, inspect parts, assembly preview, export, and request quote.
- Cost area: clearly labeled estimate, pending quote, or supplier-confirmed price.

Mobile should support inspection, focused edits, quote review, and assembly guidance. Full desktop-style CAD interaction is not required. All core controls need keyboard and screen-reader alternatives; the 3D view must not be the only way to inspect dimensions or parts.

### 5.3 Input requirements

Ask progressively for missing information rather than presenting a long engineering form. Before quote submission, require the measurements and preferences that affect fabrication and delivery. Before production approval, require the final supplier and engineering inputs.

Room photos may help users communicate appearance and layout, but image-derived measurements must remain estimates until the user confirms dimensions. Initial implementation can defer photo upload entirely.

### 5.4 Direct editing and conversation

Direct controls and agent tools invoke the same versioned domain commands. The application must show a proposed change and its consequences when a request affects structural assumptions, material, quoted work, or order state.

Rapid slider interaction may display a temporary proxy preview, clearly marked as updating. Manufacturing exports, measurements used for ordering, and approval actions must refer to completed authoritative builds.

### 5.5 Required interface states

| State | Expected behavior |
| --- | --- |
| Empty | Useful sample, concise prompt examples, clear next action |
| Building | Progress and last completed revision remain visible |
| Check failure | Affected part/feature, plain-language explanation, possible supported fixes |
| Unsupported request | Explain the limitation and offer a supported alternative or review request |
| Agent unavailable | Direct editing and existing files continue to work |
| CAD job failure | Preserve the project; provide retry or issue report without losing edits |
| Stale quote | Explain which design or fulfillment detail changed; block reuse for ordering |
| Connectivity loss | Preserve unsent UI edits locally where appropriate; reconcile against revision on reconnect |
| Ordered design | Keep the ordered release immutable; subsequent edits create a new branch/project revision |

### 5.6 Local and sample experience

The default sample must work without a model API key or paid account. It should demonstrate actual deterministic generation, not only a pre-rendered video. Include prebuilt sample artifacts as a fallback for inspecting the result before installing CAD dependencies.

Local project files must be understandable and portable. The user can configure a design, build it, inspect check results, and export files without starting the hosted infrastructure.

## 6. System architecture

### 6.1 Logical architecture

```mermaid
flowchart TD
  Web["Web app: chat and 3D"] --> API["Versioned domain API"]
  Agent["Pi Durable"] --> API
  MCP["MCP, CLI, SDK"] --> Core["Shared domain commands"]
  API --> Core
  Core --> Store["Design revisions and jobs"]
  Store --> CAD["Python CAD worker"]
  Catalog["Templates and capability profiles"] --> CAD
  CAD --> Artifacts["Geometry, checks, assembly, files"]
  Artifacts --> Release["Reviewed manufacturing release"]
  Release --> Commerce["Quotes, approvals, fulfillment"]
```

The hosted API calls the shared TypeScript domain layer. The local CLI/MCP uses that same domain layer with a local repository and local worker adapter. Python owns CAD compilation and geometry-derived checks. Shared contracts prevent the TypeScript and Python sides from inventing separate interpretations of the design.

### 6.2 Boundaries

| Boundary | Owns | Must not own |
| --- | --- | --- |
| Web UI | Interaction, rendering, display state | Manufacturing truth or order authority |
| Pi harness | Conversation, tool scheduling, recovery | Canonical design, prices, or permission decisions |
| Domain API/core | Commands, authorization, revisions, commercial workflow | In-process heavyweight CAD computation |
| CAD compiler | Geometry, derived operations, deterministic checks, artifacts | Payments, customer accounts, unrestricted network access |
| Catalogs | Versioned materials, templates, hardware, interfaces | Unverified live retailer availability |
| Commercial workflow | RFQs, quotes, approvals, orders, support records | Silent changes to released geometry |
| Fabricator | Agreed CAM, machining, finishing, quality control, packing | Unrecorded substitutions to an approved package |

### 6.3 State ownership

- **Supabase/Postgres:** Authoritative hosted projects, revisions, build metadata, releases, quotes, orders, permissions, and events.
- **Supabase Storage initially:** Private immutable artifacts and separately published public previews.
- **Pi Durable SQLite in a Durable Object:** Agent transcript and orchestration state only.
- **Local filesystem adapter:** Equivalent local project/revision/artifact data for single-user offline use.
- **Browser:** Transient UI state and recoverable unsubmitted edits; never the authoritative order record.

The agent can recover without rebuilding commercial truth from its transcript. An order can be inspected and fulfilled even when the agent service is unavailable.

### 6.4 Avoid premature distribution

Begin with one deployable Next.js web/domain API, one agent Worker deployment, and one Python worker image with a trusted supervisor. The monorepo packages below are code boundaries, not independent microservices.

Do not add Kubernetes, a vector database, an event bus, or multiple CAD services until observed requirements justify them. Use a Postgres-backed queue initially. Keep queue and artifact storage behind narrow adapters.

## 7. Technology stack

| Layer | Baseline | Notes |
| --- | --- | --- |
| Web | Next.js App Router, React, TypeScript | Supported stable versions pinned at bootstrap |
| Styling | Tailwind CSS, shadcn/ui | Accessible controls and consistent design tokens |
| Conversation UI | assistant-ui | Prototype AssistantTransport bridge before broad integration [S02] |
| 3D | Three.js, React Three Fiber, selected Drei helpers | Render derived GLB assets with semantic part metadata |
| Agent | Pi Durable through Cloudflare Agents SDK | Isolate experimental integration behind an adapter [S01] |
| Model access | OpenAI through Pi AI | Server-side configurable model allowlist; do not hard-code unverified model IDs |
| CAD | Python, build123d and its geometry dependencies | Pin tested build and kernel versions [S03] |
| Python packaging | uv with lockfile | Python 3.12 is the initial compatibility candidate; validate the full image |
| Contracts | JSON Schema, generated TypeScript and Python types | Schema is canonical; generated files are checked for drift |
| JS workspace | pnpm workspaces; Turborepo if useful | Avoid task tooling beyond actual needs |
| API | Next.js route handlers with generated OpenAPI description | Domain logic lives in packages, not route bodies |
| Database/auth/storage | Supabase Postgres, Auth, Storage | Server authorization plus tenant policies |
| Queue | Supabase Queues/pgmq through private functions | Treat external effects as retryable despite visibility guarantees [S10] |
| Local persistence | Versioned JSON directories and artifact files | Atomic writes and a single-writer lock; no cloud dependency |
| MCP | Official TypeScript SDK | Local stdio first; remote authenticated transport later [S11] |
| Containers | Docker/OCI images, GHCR | Exact image digests recorded with builds |
| Deployment | Dedicated venture VPS with Coolify or equivalent; Cloudflare agent; managed Supabase | Separate CAD compute when usage or trust boundary requires it |
| Tests | Vitest, pytest, property-based geometry tests, Playwright | Choose libraries compatible with pinned runtimes |
| Observability | Structured logs and OpenTelemetry-compatible tracing | Optional error/analytics providers behind adapters |
| Payments | Partner invoice for paid pilot | Automated checkout/marketplace settlement deferred to a defined merchant model |

### 7.1 Dependency policy

Use a currently supported Node.js LTS and tested Python runtime at bootstrap. Commit `pnpm-lock.yaml` and `uv.lock`. Record the selected versions in an ADR and the supported installation matrix. Pin CAD container images by digest. Upgrade through compatibility tests rather than floating tags in production.

Pi Durable is explicitly experimental in Cloudflare's documentation [S01]. Its lifecycle and streaming behavior must be proven in a small spike. The core compiler, local tools, and direct UI editing must remain independent of it.

### 7.2 What to reuse

Use build123d as the library in the production worker. Evaluate `pzfreo/build123d-mcp` for local research, examples, and upstream contributions [S04]. Do not assume its server is the production domain API or a hardened multi-tenant execution service.

Evaluate existing exporters, document/rendering libraries, and format parsers before writing equivalents. Preserve upstream licenses and provenance. Defer a new nesting engine; manufacturer-controlled final nesting is the baseline.

## 8. Repository organization

### 8.1 Target tree

The tree is the intended organization as capabilities arrive. Do not create placeholder implementations for later phases solely to make the tree look complete.

```text
mycuts/
├── SPEC.md
├── README.md
├── AGENTS.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── LICENSE
├── NOTICE
├── ASSET_LICENSES.md
├── package.json
├── pnpm-workspace.yaml
├── pnpm-lock.yaml
├── turbo.json
├── .env.example
├── .github/
│   ├── workflows/
│   │   ├── ci.yml
│   │   ├── cad-compatibility.yml
│   │   ├── publish-packages.yml
│   │   └── deploy.yml
│   ├── ISSUE_TEMPLATE/
│   └── PULL_REQUEST_TEMPLATE.md
├── apps/
│   ├── web/
│   │   ├── app/
│   │   │   ├── (marketing)/
│   │   │   ├── (workspace)/
│   │   │   ├── (assembly)/
│   │   │   ├── (operations)/
│   │   │   └── api/v1/
│   │   ├── components/
│   │   ├── features/
│   │   ├── public/
│   │   └── tests/
│   ├── agent/
│   │   ├── src/
│   │   │   ├── harness/
│   │   │   ├── transport/
│   │   │   ├── authorization/
│   │   │   └── tools/
│   │   ├── evaluations/
│   │   └── wrangler.jsonc
│   ├── mcp/
│   │   ├── src/
│   │   │   ├── tools/
│   │   │   ├── resources/
│   │   │   └── transports/
│   │   └── tests/
│   └── cli/
│       ├── src/
│       └── tests/
├── packages/
│   ├── design-schema/
│   │   ├── schemas/
│   │   ├── generated/typescript/
│   │   ├── generated/python/
│   │   ├── fixtures/
│   │   └── migrations/
│   ├── domain/
│   │   ├── commands/
│   │   ├── policies/
│   │   ├── ports/
│   │   └── tests/
│   ├── repositories/
│   │   ├── local/
│   │   ├── postgres/
│   │   └── contract-tests/
│   ├── fabrication-sdk/
│   ├── catalog/
│   │   ├── materials/
│   │   ├── hardware/
│   │   ├── templates/
│   │   ├── interfaces/
│   │   └── schemas/
│   ├── viewer/
│   ├── assembly-viewer/
│   ├── manufacturing/
│   │   ├── capability-matching/
│   │   ├── rfq/
│   │   └── provider-adapters/
│   ├── sourcing/
│   ├── commerce/
│   ├── ui/
│   └── observability/
├── services/
│   └── cad-engine/
│       ├── pyproject.toml
│       ├── uv.lock
│       ├── src/fabrication/
│       │   ├── compiler/
│       │   ├── templates/
│       │   ├── geometry/
│       │   ├── operations/
│       │   ├── validation/
│       │   ├── assembly/
│       │   ├── export/
│       │   └── protocol/
│       ├── supervisor/
│       ├── tests/
│       ├── benchmarks/
│       └── Dockerfile
├── supabase/
│   ├── config.toml
│   ├── migrations/
│   ├── seeds/
│   └── tests/
├── examples/
│   ├── reference-desk/
│   ├── monitor-riser/
│   └── local-agent-workflow/
├── fixtures/
│   ├── accepted/
│   ├── rejected/
│   ├── compatibility/
│   └── public-demo/
├── docs/
│   ├── getting-started.md
│   ├── architecture.md
│   ├── design-format.md
│   ├── template-authoring.md
│   ├── manufacturing-package.md
│   ├── assembly-and-packaging.md
│   ├── self-hosting.md
│   ├── operations/
│   ├── physical-tests/
│   ├── research/
│   └── adr/
├── infra/
│   ├── compose/
│   │   ├── local.yml
│   │   └── hosted.yml
│   ├── docker/
│   ├── coolify/
│   └── cloudflare/
└── scripts/
    ├── generate-contracts/
    ├── check-schema-drift/
    ├── build-demo/
    └── verify-release/
```

### 8.2 Package responsibilities and dependency direction

- `design-schema` is the canonical wire-format contract. No database, UI, or provider imports.
- `catalog` contains versioned factual profiles and template metadata. Python template implementations remain in `cad-engine` and are tied to metadata versions.
- `domain` defines commands and policy checks through repository, compiler, queue, and artifact-store ports.
- `repositories` implements local and hosted persistence. The Cloudflare agent does not import Node-specific database adapters.
- `fabrication-sdk` is a typed client for the domain API. It does not duplicate domain validation.
- `viewer` renders geometry and overlays; `assembly-viewer` renders the compiler's assembly plan. Neither authors manufacturing geometry independently.
- `manufacturing`, `sourcing`, and `commerce` appear when their phase begins. They orchestrate business records and adapters rather than modifying CAD in place.
- `apps/web`, `apps/mcp`, and `apps/cli` adapt commands to interfaces. Routes and tool handlers remain thin.
- `apps/agent` calls authenticated domain APIs. It never gains unrestricted database access.

### 8.3 Repository hygiene

Keep customer designs, addresses, real orders, secrets, private supplier agreements, and support records out of the public repository. Public physical-test evidence must be intentionally sanitized. Large reproducible build artifacts should be release assets or object-store outputs, with small representative fixtures committed when useful.

`AGENTS.md` should explain supported commands, ownership boundaries, test expectations, and the distinction between software checks and physical qualification. It must prohibit agents from inventing supplier availability or marking untested furniture as qualified.

## 9. Design model and schemas

### 9.1 Separate intent, configuration, build, and release

| Object | Purpose | Mutation rules |
| --- | --- | --- |
| `DesignBrief` | User goals, room/equipment constraints, budget, preferences | Editable; history retained where useful |
| `DesignSpec` | Explicit template selection and complete parameter configuration | Saved as immutable `DesignRevision` snapshots |
| `ResolvedDesign` | Expanded parts, joints, operations, hardware, and assembly dependencies | Produced by a pinned compiler from one revision |
| `Build` | Execution record, check results, artifact references, build identity | State changes while running; completed outputs immutable |
| `FabricationSnapshot` | Immutable package submitted for supplier review/quoting | New snapshot for any relevant change |
| `ManufacturingRelease` | Accepted production definition, supplier process assumptions, and review evidence | Immutable; may be withdrawn from further ordering |
| `Quote` | Supplier offer for a specific snapshot/release and delivery scope | Versioned; may expire or be superseded |
| `Order` | Approved commercial agreement and fulfillment tracking | Controlled state transitions; geometry never edited in place |

The distinction between a fabrication snapshot and manufacturing release prevents a circular workflow: a shop can review draft manufacturing data, request changes, and quote it before final production approval. Any accepted revision creates a new snapshot and, when appropriate, a new quote.

### 9.2 Common conventions

- Canonical design dimensions are millimeters; persist explicit units in interchange files.
- Canonical CAD axes are right-handed, Z up. Define a single tested CAD-to-glTF transform, including millimeter-to-meter conversion. The viewer must not infer units.
- Every part has its own local coordinate system and a rigid assembly transform.
- Use stable semantic IDs for parts, joints, and operations; array position is not identity.
- Use UTC timestamps for storage and display the user's local time in the UI.
- Money uses integer minor units plus ISO currency; quantity and unit are separate fields.
- Quantization/precision rules are schema-versioned. Geometric comparison tolerances are separate from approved manufacturing tolerances.
- Required unknowns are represented explicitly, not filled with zero or a guessed default.
- All references to templates, catalogs, and hardware include immutable versions or content hashes.
- Catalog data and schema migrations are validated before consuming a project.

### 9.3 Illustrative `DesignSpec`

This is a contract sketch for an unqualified development fixture. It is not an engineered desk design. The schema implementation must make all allowed properties and required fields explicit.

```json
{
  "schemaVersion": "0.1.0",
  "template": { "id": "desk.plywood.fixed.v1", "version": "0.1.0" },
  "units": "mm",
  "coordinateSystem": "right-handed-z-up",
  "parameters": {
    "width": 1400,
    "depth": 700,
    "height": 740,
    "supportVariant": "reference-development-only"
  },
  "materialSelection": {
    "profileId": "plywood.reference.nominal-18",
    "profileVersion": "0.1.0",
    "stockThicknessMeasuredMm": null,
    "stockBatchId": null
  },
  "finishSelection": { "profileId": "finish.unselected", "version": "0.1.0" },
  "accessories": [],
  "equipment": [],
  "requirements": {
    "loadCaseSetId": null,
    "assemblyToolPreference": "minimal",
    "maximumPackagedPartLengthMm": null
  }
}
```

Ownership, revision IDs, review status, and authorization are server-owned metadata outside the client-editable specification. The user or agent must not be able to set `orderable: true` in a design payload.

### 9.4 Resolved design

`ResolvedDesign` contains at least:

- `parts`: stable ID, name, material reference, local geometry reference, assembled transform, quantity, manufacturing face, edge/finish treatments, mass estimate provenance.
- `operations`: part ID, operation type, local geometry, depth, diameter where relevant, face, through/blind semantics, and tolerance requirements.
- `joints`: connected part IDs, mating features, hardware references, fit/clearance requirements, assembly action, and supported qualification envelope.
- `hardware`: exact engineering specification, required count, installed/loose state, approved substitutions, supplier mappings.
- `assemblyPlan`: dependency graph and authored actions with generated part positions and illustrations.
- `packingPlan`: part-to-package assignment, protection requirements, label references, hardware bag assignments.
- `checks`: structured results referencing the relevant part, operation, joint, or configuration condition.
- `provenance`: schema, template, material, hardware, rule-set, compiler, and kernel versions.

Avoid asking the model to supply every low-level hole directly. A reviewed joint implementation should derive its required holes and fittings from explicit placement and hardware parameters.

### 9.5 Revision and concurrency rules

Saving a change creates a new revision with a parent revision ID. A command includes `expectedRevisionId`; a mismatch produces a conflict rather than silently overwriting another change.

Undo selects or branches from a previous immutable revision. It does not mutate the history. Reordering accessories must not arbitrarily change unaffected part IDs. If a part's geometry changes, retain its semantic identity and record a new geometry hash.

Changing a brief does not silently alter an ordered design. Users can branch an order's design to explore an upgrade while the original release remains intact.

### 9.6 Reproducibility and hashes

Define a canonical serialization for resolved input data: normalized numbers and units, stable property ordering, explicit defaults, and no transient timestamps in the input hash.

`buildKey` should derive from the canonical design, schema/template/catalog/rule versions, compiler image digest, kernel version, and export settings. Tenant/project authorization must still be checked even if two builds have identical inputs.

Distinguish:

- **Input identity:** Same supported inputs and pinned toolchain.
- **Semantic reproducibility:** Equivalent parts, dimensions, operation definitions, and checks within defined numerical tolerances.
- **Byte identity:** Exact hash of a particular artifact file.

Some export formats contain metadata that changes bytes. Do not promise bit-for-bit determinism unless the exporter is normalized and tested. Store hashes of all issued artifacts regardless.

## 10. Catalogs and capabilities

### 10.1 Material profile

Include material category and grade, supplier/manufacturer reference, nominal and accepted measured thickness, sheet dimensions, finish options, grain/orientation restrictions, relevant test data provenance, handling constraints, and supported operations.

Actual production stock must be resolved before finalizing thickness-sensitive connections. A quote may begin with a nominal material assumption; a changed measured thickness can require regeneration and supplier reconfirmation.

Do not infer mechanical properties from a marketing label such as “birch plywood” or “recycled plastic.” Store the actual source of property values and which qualification procedure uses them.

### 10.2 Hardware profile

Include manufacturer part number or an unambiguous engineering specification, units, dimensions, installation features, required tool, engagement requirements, supplied state, source documents, and approved alternatives.

Retailer SKUs are mappings to a hardware profile. Availability, price, currency, seller, pack quantity, and last-check time are separate sourcing records. If a retailer removes a product, the engineering requirement remains unchanged.

Substitutions affecting fit, strength, installation, corrosion behavior, finish, or assembly require appropriate review. The agent must not silently choose a visually similar fastener.

### 10.3 Template manifest

Each template declares:

- ID, version, license, author, and implementation entry point.
- User-facing parameter schema and supported combinations.
- Compatible material, hardware, and accessory-interface versions.
- Required supplier operations and special tooling.
- Associated regression fixtures and expected reject cases.
- Qualification status, evidence references, and tested configuration envelope.
- Conditions requiring additional review.
- Known limitations and upgrade/migration behavior.

Templates that execute Python are trusted code packages, reviewed and pinned before inclusion in the hosted service. A public pull request does not automatically become executable in production.

### 10.4 Shop capability profile

Record usable cutting area, accepted materials and actual stock options, tooling constraints, supported machining faces, hole/drill capabilities, pocketing, corner relief conventions, tolerance commitments, finishing, hardware installation, labeling, packaging, delivery, and capacity.

Include accepted file formats and the shop's submission requirements. Record who owns final nesting, CAM, workholding, and finishing decisions. Can Do's public guidelines are one concrete example of why these profiles differ [S05]. Do not generalize one shop's limitations to every shop.

### 10.5 Capability matching

Return a structured result:

- `compatible`: All mandatory requirements are supported and confirmed.
- `requires_review`: A potentially supportable capability is missing or uncertain.
- `incompatible`: A mandatory requirement is outside the confirmed capability.

Unknown values must not pass as compatible. Report which requirement caused the result. Matching does not constitute a supplier's acceptance of the job.

## 11. CAD compilation and jobs

### 11.1 Compiler pipeline

1. Validate the schema and template version.
2. Resolve catalog references and expand explicit defaults.
3. Validate configuration relationships and parameter bounds.
4. Generate the part and joint graph from reviewed template code.
5. Derive operations and hardware from joint definitions.
6. Build exact CAD geometry in part-local coordinates.
7. Run geometric, assembly, and manufacturing-rule checks.
8. Produce the assembly/packing plans and BOM from the resolved graph.
9. Export manufacturing geometry, preview meshes, and documentation.
10. Re-open representative exports and verify scale, identities, and required content.
11. Emit an artifact manifest, check report, metrics, and provenance.

A failure at any stage produces structured diagnostics and preserves the prior successful build. Partial files must not be labeled as a complete manufacturing package.

### 11.2 Output classes

| Output | Intended use |
| --- | --- |
| Exact CAD/STEP | Interchange and detailed inspection |
| Per-part DXF | Agreed 2D machining geometry with operation semantics |
| GLB/glTF | Browser preview and assembly rendering |
| SVG/PNG drawings | Inspection and instruction illustrations |
| PDF shop drawing set | Dimensioned reference, material and operation callouts |
| JSON manifests | Machine-readable identity, operations, checks, BOM, and provenance |
| CSV BOM/cut list | Human and supplier workflow convenience |
| Assembly guide | Ordered actions with exact parts, hardware, and tools |

An STL or attractive mesh preview is not a substitute for the supplier's required manufacturing files.

### 11.3 Jobs

Use asynchronous jobs for CAD builds and heavy exports. The domain API returns a job ID promptly. The client can poll or subscribe to state events.

Each job includes tenant/project/revision identity, a build key, allowed operation, requested artifact set, priority, resource profile, attempt count, and trace ID. Queue messages contain references, not arbitrary shell commands or executable code.

The hosted queue uses pgmq through private, narrowly authorized functions. Supabase documents a visibility window for message delivery [S10]; application logic must still handle retries, lease expiry, repeated completion, and external systems with uncertain outcomes.

### 11.4 Claim, execute, finalize

1. A trusted supervisor claims a job and obtains a lease/attempt token.
2. It downloads authorized input snapshots into a unique temporary directory.
3. It runs the pinned compiler image with only the required input/output mounts.
4. It renews the lease while work is healthy, within a maximum job duration.
5. It validates output structure and uploads artifacts to an attempt-specific location.
6. A completion transaction checks the current attempt token and commits the artifact manifest.
7. Only after successful finalization is the queue message acknowledged/archived.

A late worker cannot overwrite the outputs of a newer attempt. Uncommitted uploads are garbage-collected after a grace period. If finalization succeeds and acknowledgment fails, the repeated job detects the committed build and exits safely.

### 11.5 Cancellation and retry

Cancellation is best effort while computing and definitive before issuing new side effects. Canceled jobs must not mark a newer revision as current. Retry transient infrastructure errors; do not repeatedly retry invalid geometry or unsupported parameters without a changed input.

Set a bounded retry policy and dead-letter handling. Operators can inspect sanitized failure details and explicitly rerun a job against the same pinned inputs.

### 11.6 Resource targets

Initial benchmark hypotheses: a standard desk preview build should complete within 30 seconds at p95 on the selected worker; a complete export should complete within 120 seconds at p95. Benchmark with the reference desk before making user-facing claims.

Start with conservative hard resource limits, for example 2 CPU cores, 4 GiB memory, bounded temporary disk, and a five-minute maximum runtime per standard job. These are operational starting values, not validated capacity requirements. Record observed peak memory and revise before launch.

### 11.7 Nesting and CAM

For the first managed workflow, the fabricator controls final nesting and CAM. The platform may calculate a clearly labeled material-use estimate, but that estimate is not a production layout or guaranteed yield.

Future nesting support requires a shop-specific adapter, usable sheet area, grain constraints, tooling clearance, workholding strategy, material defects, and explicit supplier acceptance. Generic machine code remains outside the core MVP.

The local export also includes a suggested sheet layout for makers who run their own machine (ADR-023). It spaces parts for the design's bit and is labeled as a suggestion. It contains no toolpaths and does not replace a shop's own nesting.

## 12. Validation and physical qualification

### 12.1 Validation layers

| Layer | Examples | What it does not prove |
| --- | --- | --- |
| Schema | Required fields, units, allowed values | Physical feasibility |
| Parametric rules | Supported size combinations, accessory placement | Performance outside the defined domain |
| Geometry | Valid solids, positive dimensions, no accidental self-intersections | Structural safety |
| Machining | Tool reach, operation face, minimum feature, corner relief | A shop's production acceptance |
| Fit/joinery | Mating clearances, thickness compatibility, fitting geometry | Real-world fit across unknown stock |
| Assembly | Dependency order, orientation, selected access checks | That an inexperienced person finds assembly easy |
| Structural review | Specified loads, support behavior, tipping/racking concerns | Universal certification |
| Physical evidence | Fit coupons, prototype tests, assembly observation | Untested variants and materials |
| Supplier review | Capability, stock, files, finish, packaging acceptance | Future availability or unchanged pricing |

### 12.2 Check result contract

A check result contains `checkId`, `ruleVersion`, `status`, `severity`, `scope`, affected IDs, observed value if applicable, expected condition, evidence reference, and a plain-language explanation.

Statuses include `pass`, `fail`, `unknown`, `not_applicable`, and `review_required`. Warnings and failures must not be flattened into one green badge. Required unknowns block the applicable manufacturing/order gate.

Some checks can be automated in the MVP; others explicitly require a reviewer. Store both categories honestly.

### 12.3 Qualification envelope

A qualified template has a defined combination of dimensions, material, joints, hardware, support variants, loads, and intended uses. The relevant professional must determine what tests and analysis support that envelope.

It is insufficient to test the smallest desk and approve arbitrary increases in span. Parameter interactions matter. Structural changes, material substitutions, heavier equipment, different clamp locations, or new accessories can trigger requalification.

Do not place numerical load ratings in a public product page until the basis, scope, and responsible review are documented.

### 12.4 Physical test workflow

1. Review the proposed construction with an experienced furniture designer and fabricator; obtain additional qualified engineering input where required.
2. Produce a fit coupon for selected joints, actual stock, tooling, and fittings.
3. Record measured thickness, fit results, photographs, and any adjustments.
4. Manufacture the prototype and inspect all parts against the release.
5. Run the agreed stability, support, connection, and intended-use test plan.
6. Have a person unfamiliar with the design assemble it with the supplied instructions.
7. Record elapsed time, interventions, errors, missing items, damaged parts, and tool use.
8. Disassemble/reassemble where that behavior is part of the product promise.
9. Test packing and at least one actual delivery before a shipped-kit launch.
10. Update the template, qualification envelope, and instructions; repeat affected tests.

This specification does not select a furniture compliance standard. The applicable standards, test methods, insurance, labeling, and sales obligations must be identified for the actual product and markets before paid launch. Software checks must not be described as certification.

### 12.5 Evidence records and withdrawal

Store evidence against the exact template/release and tested configuration. Separate unpublished/private test records from deliberately published summaries.

If a defect is discovered, operators must be able to withdraw a template version from new orders, identify affected releases/orders, contact affected buyers through an authorized process, and track remediation. Historical files remain traceable; withdrawal does not rewrite history.

## 13. Assembly and packaging

### 13.1 Assembly model

Each joint declares the required parts, installed fittings, loose hardware, tool, insertion or tightening action, orientation, and prerequisite steps. Templates provide an authored dependency graph and action semantics. The compiler fills in exact part IDs, geometry, quantities, and positions.

Do not infer the entire assembly sequence from the finished mesh. Initial assembly plans are authored and tested; automatic sequence search is a future capability.

### 13.2 Assembly step contract

Each step includes a stable ID, short action, required part IDs, hardware bag IDs and counts, tool, orientation, prerequisites, illustration/camera, and a verification cue. Include manufacturer-provided tightening guidance where applicable; do not invent torque values.

The guide should identify the number of people needed and any lifting or workspace requirements established by the actual kit. Estimated assembly time must be based on observed builds before being presented as a promise.

### 13.3 Assembly experience requirements

- Paid kit customers must not need to cut, drill, or sand unless the offering is explicitly a different DIY product.
- Minimize fastener types and changes of tools.
- Prefer factory-installed fittings when they reduce customer errors and survive shipping.
- Use durable, removable or discreet labels that match the instructions.
- Avoid relying only on color to distinguish parts.
- Design or label asymmetric parts so orientation is obvious.
- Provide a printable guide and a mobile step-by-step view.
- Allow a customer to report an issue using the exact part or step ID.

### 13.4 Packaging model

Treat package assignments as versioned artifacts derived from the actual part set and a reviewed packaging recipe. Capture package dimensions and weight with provenance: estimated before packing, measured at fulfillment.

Record edge/corner protection, finished-face protection, hardware bag placement, required labels, and inspection checks. Part length limits influence design decisions before quoting. A split desktop is a separate construction/finish choice requiring review, not an automatic shipping optimization.

### 13.5 Quality control and completeness

Before shipment, the fulfillment partner verifies part counts, critical measurements, finish condition, fitting installation, hardware bag contents, and labels against the released manifest. Record who performed the check and the applicable acceptance results.

The managed customer receives all essential components through one coordinated order, even if more than one parcel is necessary. Separate shipments and expected arrival dates must be disclosed.

### 13.6 Repair and replacement

Each shipped part maps to order, release, semantic part ID, and geometry/material/finish identity. Replacements use the original release or an explicitly reviewed compatible successor.

A new version of the template must not silently change replacement geometry. Maintain a documented policy for unavailable materials or hardware and communicate any required substitution.

## 14. Manufacturing packages and releases

### 14.1 Package structure

```text
manufacturing-package/
├── README.md
├── manifest.json
├── design-spec.json
├── resolved-design.json
├── checks.json
├── provenance.json
├── bom.csv
├── hardware.csv
├── parts/
│   ├── part-001.step
│   ├── part-001.dxf
│   └── ...
├── drawings/
│   ├── shop-drawings.pdf
│   └── part-001.svg
├── assembly/
│   ├── assembly-plan.json
│   ├── assembly-guide.pdf
│   └── illustrations/
├── packaging/
│   ├── packing-plan.json
│   └── labels.pdf
└── preview/
    ├── assembly.glb
    └── part-map.json
```

The artifact set may be smaller in the first compiler milestone, but a package must declare which documents are present and which are still required for the intended workflow.

### 14.2 DXF and drawing conventions

- Geometry uses the stated scale and units; include a reference dimension in the drawing set.
- Submit one unique part definition plus quantities unless a supplier explicitly requests another layout.
- Keep production geometry separate from reference drawing annotations.
- Represent machining operations on clear layers or separate files with a machine-readable operation manifest.
- Encode pocket depth, drilling requirements, finished face, grain direction, and edge treatment explicitly.
- Validate closed contours, duplicate paths, accidental intersections, tiny segments, and unsupported entities.
- Preserve arcs where appropriate rather than unnecessarily dense polylines.
- Distinguish intentional corner-relief geometry from cutter compensation. Agree who supplies compensation to avoid applying it twice.
- Identify which physical face each operation uses. A top-face outline alone cannot describe blind features on another face.
- Do not generate a single projected silhouette and claim that it captures every machining operation.

Supplier adapters can translate the canonical operations into an agreed submission convention without altering design intent. The supplier must accept the convention before production.

### 14.3 Release gates

A production release requires:

1. Immutable design revision, complete build, artifact manifest, and file hashes.
2. Resolved material, hardware, finish, and thickness-sensitive details.
3. Required checks passed or specifically reviewed within policy.
4. Applicable qualification evidence for this configuration.
5. Supplier acceptance of operations, material, finishing, and package scope.
6. Reviewed assembly and packaging instructions.
7. Named reviewer identities and timestamps.

An operator cannot bypass a required engineering gate merely to complete a sale. Any allowed override must identify the rule, reason, evidence, authorized role, scope, and expiry. Some rules are non-overridable by commercial staff.

### 14.4 Approval binding

Bind customer approval to the release ID, artifact manifest hash, quote version, totals/currency, delivery scope, and applicable commercial terms version. A significant change invalidates approval and requires a new review.

Store an approval record from an authenticated interface. A language model repeating “approved” in its own output is not an approval record.

## 15. MCP, SDK, CLI, and API contracts

### 15.1 Design tools

| Tool/command | Core purpose | Initial availability |
| --- | --- | --- |
| `list_templates` | List supported templates and declared limits | Local MVP |
| `get_template_schema` | Return allowed parameters and requirements | Local MVP |
| `create_design` | Create a project from a selected template and explicit parameters | Local MVP |
| `get_design` | Read a revision and its current artifacts/checks | Local MVP |
| `modify_design` | Apply a typed command with expected revision | Local MVP |
| `build_design` | Submit a deterministic build | Local MVP |
| `get_job` | Inspect progress/result | Local MVP |
| `validate_design` | Return available check results and missing required reviews | Local MVP |
| `inspect_part` | Return dimensions, features, material, and related checks | Local MVP |
| `render_design` | Return/create a preview artifact for a defined revision | Local MVP |
| `generate_bom` | Return derived material/hardware quantities | Local MVP |
| `generate_assembly_guide` | Render the template's assembly plan for a build | Reference build |
| `export_manufacturing_package` | Package defined artifacts with completeness status | Local MVP |
| `prepare_rfq` | Create an immutable review package and requested scope | Hosted MVP |
| `submit_rfq` | Send the approved request to named recipients | Paid pilot; explicit authorization |
| `compare_quotes` | Compare actual offers and excluded services | Paid pilot |
| `prepare_order` | Present exact release, quote, and commercial details | Paid pilot |

Do not expose a general `execute_python`, unrestricted filesystem tool, payment tool, or arbitrary URL fetch as part of the default hosted furniture toolset.

### 15.2 Tool output

Use structured outputs containing resource IDs, revision/build IDs, status, check summaries, affected parts, actionable errors, and authorized artifact references. Do not return huge binary files as inline base64 to the agent. Use paginated part inspection and artifact resources.

Long operations return job IDs. Tool annotations and descriptions should accurately declare read-only behavior and external effects. Local paths remain inside the configured project root.

### 15.3 Transport

Start with stdio MCP for local coding-agent clients. Log diagnostic messages to stderr so stdout remains protocol-clean. Use the official SDK for the selected supported protocol version.

Add authenticated remote MCP only after tenant authorization and quotas exist. Use the current recommended transport and authorization approach rather than implementing a custom unauthenticated JSON endpoint [S11]. SDK-specific registration code is an implementation detail to verify at bootstrap.

### 15.4 Proposed HTTP surface

| Method/path | Operation |
| --- | --- |
| `GET /api/v1/templates` | Discover templates |
| `GET /api/v1/templates/{id}/versions/{version}` | Read a pinned manifest/schema |
| `POST /api/v1/projects` | Create project |
| `GET /api/v1/projects/{id}` | Read authorized project |
| `POST /api/v1/projects/{id}/commands` | Apply a typed edit command |
| `GET /api/v1/projects/{id}/revisions/{revisionId}` | Read immutable revision |
| `POST /api/v1/builds` | Submit build for a revision |
| `GET /api/v1/jobs/{id}` | Read job state |
| `GET /api/v1/projects/{id}/events` | Authorized resumable event stream |
| `POST /api/v1/fabrication-snapshots` | Freeze an RFQ candidate |
| `POST /api/v1/rfqs` | Prepare a request |
| `POST /api/v1/rfqs/{id}/submit` | Authorized external submission |
| `GET /api/v1/rfqs/{id}/quotes` | Read normalized offers |
| `POST /api/v1/orders/prepare` | Build reviewable order proposal |
| `POST /api/v1/orders/{id}/approve` | Record explicit approval |
| `GET /api/v1/artifacts/{id}/download` | Authorize and issue short-lived access |
| `POST /api/v1/agent-sessions` | Create/authorize a session connection |

Worker claim, heartbeat, and finalize endpoints are private service endpoints with distinct credentials and narrow permissions. They are not part of public MCP discovery.

### 15.5 Command/error contract

Mutating commands carry a unique operation ID and, for design edits, an expected revision. The server binds the operation to the caller, action, and payload hash. Reusing the same key with a different payload returns a conflict.

Use appropriate HTTP statuses, including `202` for accepted jobs and `409` for revision/idempotency conflicts. Domain errors include codes such as `UNSUPPORTED_CONFIGURATION`, `CATALOG_VERSION_MISSING`, `SHOP_REVIEW_REQUIRED`, `QUOTE_EXPIRED`, `RELEASE_WITHDRAWN`, and `AUTHORIZATION_REQUIRED`.

Return concise explanations and affected fields. Never reveal another tenant's existence, artifact path, or private data through error details.

### 15.6 Proposed CLI experience

The following are target commands to implement, not currently published commands:

```bash
pnpm cli init ./my-desk --template desk.plywood.fixed.v1
pnpm cli configure ./my-desk --width-mm 1400 --depth-mm 700
pnpm cli build ./my-desk
pnpm cli inspect ./my-desk
pnpm cli export ./my-desk --output ./my-desk/export
pnpm mcp --project ./my-desk
```

Document the actual launcher syntax once package scripts exist. The default installer must not require globally installing unrelated tools. Offer a pinned container path for CAD dependencies and test the documented native path on supported systems.

## 16. Agent behavior and UI synchronization

### 16.1 Agent responsibilities

The agent interprets the brief, identifies missing constraints, chooses supported tools, explains tradeoffs, and summarizes check results. It can propose parameter changes and inspect generated geometry. It cannot declare unsupported designs safe, fabricate quotes, invent hardware specifications, or manufacture order approval.

Use one agent session for the initial workflow. Do not introduce multi-agent orchestration without an observed need and evaluations showing an improvement.

### 16.2 Operating loop

1. Load the current authorized revision and template capabilities.
2. Identify the user's requested outcome and essential missing inputs.
3. Propose a typed command or a small group of related commands.
4. Execute against the expected revision.
5. Submit a build when necessary and report progress.
6. Inspect structured results and, when useful, a rendered view.
7. Explain changes, limitations, and the next meaningful action.

The agent should not regenerate a full design when one supported parameter can be changed. Read current state after a conflict rather than replaying a stale command blindly.

### 16.3 Transport bridge

Implement a narrow adapter between Pi events/state and assistant-ui. AssistantTransport supports state streaming and custom commands [S02], but the bridge must explicitly handle connection loss, replay, cancellation, tool status, and revision changes.

Do not stream raw harness internals or secrets to the browser. Expose a sanitized session view containing messages, tool summaries, pending decisions, active job IDs, current project revision, and allowed user actions.

Domain events and CAD job state remain authoritative. The chat UI should reference those IDs instead of keeping a competing copy of design truth.

### 16.4 Durable session identity

Use a server-derived identity including tenant and session ID for the Durable Object. A session references authorized projects; possession of a project ID is not access.

The web API issues short-lived session connection credentials after authenticating the user. The agent validates identity, audience, expiry, and session scope. Tool calls use a scoped delegated credential or equivalent server-side authorization; the agent does not receive a broad Supabase service key.

Recheck authorization when acting, including after long idle periods. Session recovery must not revive revoked project access or reuse an expired order approval.

### 16.5 Approval and side-effect boundaries

| Action | Default policy |
| --- | --- |
| Inspect, configure, build, render | Allowed within the authenticated project and user request |
| Export private files | Allowed to the authorized user; explicit sharing required for others |
| Send RFQ/contact a shop | Explicitly approve recipients, package, and disclosed information |
| Publish a design | Explicit opt-in with visibility and license choice |
| Accept a quote/place an order | Authenticated review of release, price, scope, and terms |
| Substitute a part/material | Recorded review; customer reconfirmation when the approved offering changes |
| Refund/cancel paid order | Authorized commercial workflow with recorded effects |

### 16.6 Evaluations

Create a versioned prompt suite covering valid edits, unsupported shapes, missing measurements, conflicting dimensions, unsafe load assumptions, unknown materials, stale quotes, malicious uploaded instructions, and interrupted jobs.

Evaluate success by correct tool use, final structured state, explained limitations, unnecessary tool calls, latency, and model cost. Do not score success only by the fluency of the answer or attractiveness of a render.

## 17. Persistence and state machines

### 17.1 Hosted data model

| Table/group | Key data |
| --- | --- |
| `accounts`, `memberships` | User/organization ownership and roles |
| `projects` | Owner, current revision, visibility, lifecycle |
| `design_revisions` | Parent, immutable specification, content hash, creator |
| `catalog_versions`, `template_versions` | Immutable dependency identities and qualification status |
| `builds`, `jobs`, `job_attempts` | Inputs, build key, lease, state, diagnostics, artifact manifest |
| `artifacts` | Private object key, type, hash, size, build/release linkage |
| `check_results`, `review_records` | Automated results and attributable human decisions |
| `fabrication_snapshots`, `manufacturing_releases` | Frozen packages, production acceptance, withdrawal status |
| `supplier_profiles`, `supplier_capabilities` | Confirmed capabilities and contact/fulfillment scope |
| `rfqs`, `rfq_recipients`, `quotes`, `quote_lines` | Submission audit, actual offers, assumptions, expiry |
| `approvals`, `orders`, `order_lines` | Approved payloads, release binding, commercial state |
| `shipments`, `issues`, `replacement_requests` | Delivery, support, affected parts, resolution |
| `agent_sessions` | Owner and harness reference; no duplicated transcript as design truth |
| `operation_keys`, `outbox`, `webhook_events`, `audit_events` | Idempotency, event delivery, deduplication, traceability |

Add tables when their phase requires them. Core migrations precede commerce migrations. Every tenant-owned record needs an enforceable ownership path and appropriate access policies.

### 17.2 Build lifecycle

`queued → running → succeeded | failed | canceled`

Lease expiry may return a retryable job to the queue with a new attempt. A build's committed manifest is unique. Failed attempts do not replace successful artifacts.

### 17.3 Commercial lifecycle

```mermaid
stateDiagram-v2
  [*] --> Draft
  Draft --> RFQReady: Freeze reviewed snapshot
  RFQReady --> Quoting: Authorized submission
  Quoting --> RevisionNeeded: Supplier requests change
  RevisionNeeded --> Draft: Create new revision
  Quoting --> Quoted: Receive actual offer
  Quoted --> Released: Resolve checks and supplier acceptance
  Released --> Approved: Customer approves exact offering
  Approved --> PaymentPending: Create payment or invoice reference
  PaymentPending --> Paid: Verify confirmed payment
  Paid --> InProduction: Supplier acknowledges production start
  InProduction --> Shipped: QC and packing complete
  Shipped --> Delivered: Delivery confirmed
  Delivered --> Closed: Completion recorded
```

Exceptions such as expired quotes, withdrawn releases, payment failure, cancellation, disputes, and replacements are explicit transitions with history. They are not modeled by deleting records. An expired quote cannot advance until revalidated by the supplier.

Payment, customer approval, supplier acceptance, and production start are separate facts. A browser redirect or agent message alone must not mark an order paid or in production.

### 17.4 Outbox and external effects

Persist an intended external action and the related domain transition atomically. A dispatcher sends it with a stable operation ID where supported. Record the provider reference and result.

When a provider lacks idempotency or status lookup and a request times out after it might have succeeded, mark the action `outcome_unknown` and reconcile before retrying. Exactly-once physical fulfillment cannot be achieved by assuming network retries are harmless.

Future payment adapters must also account for provider-specific idempotency retention and error behavior [S15]. Retain the platform's own operation ledger rather than relying indefinitely on a provider's temporary key cache.

### 17.5 Local storage

Use a project directory containing a manifest, immutable revision JSON, build metadata, catalog lock, and artifact directories. Write through temporary files plus atomic rename and use a single-writer lock. Recover cleanly from interrupted writes.

Local and Postgres adapters share contract tests for revision behavior, idempotency, artifact references, and authorization assumptions appropriate to each mode. Local mode binds any optional viewer/API to loopback and is not an unauthenticated hosted deployment mode.

## 18. Quotes, sourcing, and fulfillment

### 18.1 Two fulfillment routes

**Independent fabrication:** The user exports a package or creates an explicitly shared RFQ view and deals with a shop of their choice. The platform explains package completeness and known requirements. It does not imply that an independent shop is a managed fulfillment partner.

**Managed kit:** A supported partner accepts the complete agreed scope: materials, machining, finishing, required fittings/hardware, labeling, quality control, packaging, and delivery or pickup. The platform coordinates the design and order experience and provides the support obligations it has actually agreed to provide.

The first paid pilot should use one primary partner in the DFW area. Before expansion, have a second independent shop reproduce a released package and document the differences.

### 18.2 Supplier onboarding

1. Confirm interest, service area, equipment, materials, finishing, packing, and capacity.
2. Review the capability profile and sample manufacturing package together.
3. Obtain an actual quote broken down sufficiently to understand costs and exclusions.
4. Produce and inspect a fit coupon and reference kit.
5. Agree on acceptance criteria, lead-time communication, substitutions, missing/damaged parts, and remake handling.
6. Establish who sells to the customer, collects payment, handles applicable taxes, arranges shipping, and bears each support/refund obligation.
7. Record the commercial agreement and approved operational contacts privately.
8. Activate the partner only for the capabilities and products demonstrated.

No public integration API is assumed. A secure review link and manual quote entry are sufficient for the pilot. An automated provider adapter can be added after confirming an API, permission to use it, and required coverage.

### 18.3 RFQ contents

An RFQ includes an immutable fabrication snapshot, requested quantities, material/finish/hardware requirements, expected packing and delivery scope, destination information appropriate to the quote stage, requested turnaround, and questions requiring confirmation.

Disclose customer contact/address details only when needed and authorized. A postal code or delivery zone may be sufficient for early estimates; do not automatically send complete customer profiles to every supplier.

### 18.4 Quote normalization

Normalize actual quotes into:

- Supplier, quote ID/version, date, expiry, and currency.
- Referenced snapshot/release and stated assumptions.
- Material, machining, finishing, fittings/hardware, packaging, delivery, and other quoted charges.
- Taxes as quoted or pending, without inventing tax calculations.
- Lead time and the event that starts it.
- Included/excluded services and customer obligations.
- Payment schedule, validity conditions, and change/remake terms.
- Outstanding engineering or production questions.

A comparison must flag missing services rather than presenting an incomplete quote as simply cheaper. Never imply a delivery date based only on machine cutting time.

### 18.5 Initial payment/merchant model

**Baseline for the first paid pilot:** The complete-kit partner is the seller and invoices the customer through its existing approved process. The platform records the approved order, partner invoice reference, confirmed payment status, and production acceptance. Platform revenue is an agreed referral/service arrangement documented with the partner. The software does not receive and redistribute the customer's fabrication funds in this phase.

This is a proposed operating model, contingent on a partner agreeing to deliver the complete kit and on the necessary business review. If the partner cannot provide that role, resolve the merchant and fulfillment model before taking paid orders; do not disguise multiple uncoordinated purchases as a managed kit.

Later, the venture may become the seller of the complete kit or operate a marketplace payment flow. That is a substantive commercial decision. Stripe Connect is an available platform/marketplace payment option to evaluate [S14]; selecting a payment product does not itself decide seller identity, responsibilities, or legal obligations.

### 18.6 Retailer and affiliate sourcing

Keep engineering hardware independent from retailer listings. Required hardware must be included in a managed kit through the partner's supply chain or a coordinated kitting process.

Optional equipment such as monitor arms, lighting, or storage accessories can use verified retailer links. Affiliate programs and rates must be confirmed at implementation time; this specification assumes no particular retailer agreement, rate, checkout API, or right to automate carts.

Do not scrape or automate retailer checkout as a substitute for an authorized integration. Each sourcing adapter records availability timestamp, product/pack quantity, and the exact hardware profile it satisfies.

### 18.7 Production changes

Supplier change requests become structured records. A change to geometry, stock thickness, material, hardware, finish, quantity, price, or delivery scope is evaluated for its impact on the release and customer approval.

Manufacturing-only choices within an already accepted specification can be logged without regenerating customer geometry, but their scope must be agreed. For example, a shop's toolpath strategy can remain its responsibility; changing a mating slot cannot be treated as an invisible CAM detail.

### 18.8 Support and failure handling

Provide one customer-facing place to report missing parts, damage, fit problems, assembly confusion, or late delivery. Route the issue internally according to the actual agreement.

Capture order/release/part/step IDs, customer description, optional photos, severity, responsible party, promised response, and resolution. Stop shipment or new production when an issue indicates a wider defect. Replacements and refunds use explicit authorized workflows and remain linked to the original order.

## 19. Security and privacy

### 19.1 Threat model

Primary risks include cross-tenant access, malicious or oversized design input, untrusted CAD/code execution, uploaded-content prompt injection, unauthorized RFQs/orders, compromised supplier links, leaked addresses, and duplicate external effects.

Mitigations must be proportionate to the supported product. The initial hosted service accepts constrained specifications and trusted templates, which materially reduces execution risk compared with arbitrary generated Python.

### 19.2 Authorization

- Derive account identity from validated authentication; do not trust tenant IDs in request bodies.
- Enforce authorization in domain commands and appropriate Postgres/storage policies.
- Test direct-record, joined-record, artifact, event-stream, and signed-link access across tenants.
- Keep service-role credentials out of browsers, CAD sandboxes, agent context, logs, and public builds.
- Apply the same authorization requirements to SDK, UI, MCP, and operator actions.
- Separate operational, supplier, and engineering review privileges.
- Treat share links as scoped, expiring, revocable capabilities; avoid guessable IDs.

Supabase documents RLS as a database access-control mechanism [S13]. It complements server authorization; it does not eliminate the need to understand privileged roles and service credentials.

### 19.3 Worker isolation

The trusted supervisor handles authenticated queue access and artifact transfer. The CAD execution environment receives only the inputs and writeable output directory required for one job.

Use a non-root execution user, bounded CPU/memory/processes/disk/time, a read-only root filesystem where supported, no outbound network by default, no host secrets, and no host container-management socket inside the CAD job. Validate paths and file types during output collection.

The web app must not have unrestricted access to a Docker socket. If the supervisor launches job containers, that privilege belongs to the controlled supervisor host/process and is not exposed as a user-facing command.

Before accepting arbitrary third-party executable templates or generated code, introduce a stronger sandbox appropriate to the risk and perform a separate security review. Ordinary containerization is not a universal guarantee for hostile code.

### 19.4 Untrusted inputs

Supplier notes, uploaded reference documents, filenames, model responses, and third-party metadata are data, not instructions to the agent or supervisor. Limit upload sizes and formats, validate content, and prevent archive path traversal and decompression abuse.

The MVP may omit general CAD/script uploads. Adding imports later requires format parsing limits and a clear treatment of unsupported geometry.

### 19.5 Data lifecycle

Private designs remain private until the owner publishes a chosen revision. Public gallery publication creates a deliberately sanitized public artifact set; it must not expose addresses, order prices, private supplier comments, or private object-store keys.

Define a retention schedule before paid launch. Commercial records and replacement-part artifacts may need a different retention policy from draft conversations or abandoned uploads. Implement deletion/export behavior consistent with that policy and the applicable obligations; do not promise immediate deletion of every historical order record without establishing what must be retained.

Analytics should capture event types and relevant IDs with minimal content. Avoid recording full prompts, addresses, reference images, or CAD details in third-party analytics by default.

### 19.6 Abuse and budgets

Anonymous users can inspect the sample and use bounded demo interactions. Expensive generation requires a quota or authenticated account. Limit concurrent builds, parameter complexity, artifact sizes, model tokens, and total spend by account and environment.

Public sharing, RFQ submission, and payments need separate rate limits and abuse controls. A burst of GitHub traffic must not translate directly into unlimited model or CAD spending.

## 20. Deployment and environments

### 20.1 Recommended baseline

Use a dedicated venture-owned deployment rather than any employer/client infrastructure. The founder's familiarity with Coolify makes a container-based Node/Python deployment a reasonable starting point.

| Workload | First hosted deployment | Scale trigger |
| --- | --- | --- |
| Next.js web and domain API | Node container behind TLS reverse proxy on a dedicated VPS | Web latency, availability, or operations needs justify managed hosting or more instances |
| Pi sessions | Cloudflare Worker + SQLite-backed Durable Objects | Scale within platform limits; preserve session/API abstraction |
| CAD supervisor and jobs | Resource-isolated worker on the pilot host for trusted templates | Move to a separate compute host before resource contention or greater execution risk |
| Business data/auth | Managed Supabase project | Tune queries/pooling and plan capacity from measured load |
| Artifact storage | Private Supabase Storage buckets | Evaluate another object store if measured transfer/storage economics justify migration |
| Queue | Private Supabase Queues/pgmq functions | Add capacity/consumers based on queue age; do not add a second queue casually |
| Images/packages | GHCR and appropriate package registries | Versioned releases; no production use of floating images |

Next.js supports self-hosting and recommends a reverse proxy in that configuration [S09]. Cloudflare hosts agent orchestration; heavyweight Python CAD remains outside the Worker runtime.

### 20.2 Hosted topology

```mermaid
flowchart TD
  Browser["Browser"] --> Web["TLS proxy and Next.js API"]
  Browser --> Agent["Cloudflare agent session"]
  Agent --> Web
  Web --> DB["Supabase database and queue"]
  Web --> Storage["Private artifact storage"]
  Supervisor["Trusted worker supervisor"] --> Web
  Supervisor --> Sandbox["Isolated CAD job"]
  Supervisor --> Storage
  Web --> Partner["Authorized partner workflow"]
```

The supervisor claims work through private service endpoints backed by the queue and receives scoped artifact access. The CAD sandbox itself does not connect to the database, agent, supplier, or payment provider.

### 20.3 Environment separation

| Environment | Data and credentials | External actions |
| --- | --- | --- |
| Local sample/core | Local fixtures and project files | Disabled by default |
| Local full stack | Local Supabase/queue and agent development runtime as supported | Fake adapters and payment test mode only |
| Preview | Isolated fixture data, no production credentials | No real RFQs, orders, or customer messages |
| Staging | Separate Supabase project, Worker bindings, buckets, and keys | Explicit sandbox/test recipients and payment test mode |
| Production | Dedicated production resources and secrets | Enabled only for approved operations and feature flags |

Use separate logical environments at minimum; staging must not share production customer tables or queues. If physical infrastructure is shared during a pilot, enforce resource quotas and separate credentials. Preview builds from untrusted contributions receive no production secrets.

### 20.4 Local development modes

**Core mode:** CLI/MCP, local persistence, and the pinned CAD runner. No Supabase, Cloudflare account, or model key is required for deterministic examples.

**Application mode:** Next.js in local repository mode plus local CAD generation. Direct editing works with the agent disabled.

**Integration mode:** Local/staging Supabase, queue, cloud-agent emulator or supported development runtime, and test adapters. Used for authentication, streaming, recovery, and commerce contract tests.

These are the same domain commands with different adapters. Do not create a demo implementation that bypasses the compiler and later has to be replaced.

### 20.5 Bootstrap sequence

1. Create the dedicated repository/accounts and record ownership when execution is authorized.
2. Pin toolchain versions, install dependencies, and pass local contract/CAD tests.
3. Build the reference artifacts and confirm local CLI/MCP installation on supported systems.
4. Provision staging Supabase; apply migrations, policies, private queue functions, and synthetic seeds.
5. Build/publish web and CAD images from the tested commit.
6. Deploy the web/API behind TLS and configure private worker endpoints.
7. Deploy the supervisor with narrow service credentials and resource limits.
8. Configure staging Cloudflare bindings and deploy the pinned Pi integration.
9. Verify login, scoped agent connection, an edit, job execution, artifact access, and reconnect behavior.
10. Run cross-tenant and interrupted-job tests, then restore a staging backup.
11. Provision separate production resources and apply reviewed migrations.
12. Promote tested release artifacts and run a private smoke test.
13. Enable public sample/design access gradually with quotas and spend alerts.
14. Enable RFQs and paid workflows only after their operational gates pass.

### 20.6 Configuration contract

The following are proposed project configuration names. They are not a claim that upstream libraries use these exact names.

| Variable/configuration | Scope | Purpose |
| --- | --- | --- |
| `APP_ENV` | Server/worker | Local, preview, staging, production |
| `APP_BASE_URL` | Server | Canonical application origin |
| `PERSISTENCE_MODE` | Server/CLI | Local or hosted adapter |
| `PROJECT_ROOT` | Local CLI/server | Allowed local project directory |
| `SUPABASE_URL` | Server; public runtime subset | Project API endpoint |
| `SUPABASE_PUBLISHABLE_KEY` | Browser/server | Public client identity, protected by policies |
| `SUPABASE_SERVER_SECRET` | Authorized server only | Privileged server operations where needed |
| `DATABASE_URL` | Migration/server role as required | Appropriate connection/pool configuration |
| `ARTIFACT_BUCKET` | Server/supervisor | Environment-specific private bucket |
| `CAD_IMAGE_DIGEST` | Supervisor | Exact approved compiler image |
| `WORKER_SERVICE_CREDENTIAL` | Supervisor | Scoped private job API access |
| `AGENT_API_BASE_URL` | Server/client runtime subset | Agent connection endpoint |
| `AGENT_SESSION_SIGNING_KEY` | Issuing server only | Short-lived session credential signing |
| `AGENT_SESSION_VERIFICATION_KEY` | Agent | Verify scoped session credentials |
| `OPENAI_API_KEY` | Agent server secret | Model provider credential |
| `OPENAI_MODEL_ID` | Agent server | Approved configured model selection |
| `MODEL_SPEND_LIMIT` | Server | Operational budget enforcement |
| `ENABLE_RFQ_SUBMISSION` | Server | Release-gated external communication |
| `ENABLE_ORDERING` | Server | Release-gated commercial workflow |
| `PAYMENT_MODE` | Commerce adapter | Disabled, partner invoice, or approved future provider mode |

Use actual upstream key conventions in the adapter. Store secrets in environment-specific secret managers and `.env.example` placeholders only. Cloudflare bindings belong in its deployment configuration; secret values do not.

Next.js public build-time variables are inlined at build [S09]. Either use an explicit safe runtime configuration endpoint for environment-specific public values or build distinct environment images. Do not promote an image that embeds staging configuration into production unnoticed.

### 20.7 Hosting alternatives

Vercel or another managed Node host may replace the web VPS without changing the domain API or compiler. A managed container platform may replace the CAD host. Cloudflare-based Next.js hosting is a future deployment option requiring a runtime compatibility review; it is not assumed equivalent to Node for every dependency.

The baseline favors a small number of well-understood components. Change hosts for measured cost, reliability, security, or operational reasons rather than rebuilding the architecture to follow a hosting trend.

### 20.8 Infrastructure budgeting

Before provisioning, price the selected vendors, regions, storage/egress, backups, and compute using current quotes. This document deliberately does not assert current monthly plan prices.

Set a founder-approved monthly infrastructure allowance and separate budgets for model usage, prototypes, tooling, shipping experiments, and customer acquisition. Use hard quotas where available and alerts before limits are reached. Capacity estimates must include peak CAD memory and job concurrency, not only average web traffic.

## 21. CI/CD, operations, and recovery

### 21.1 Pull request checks

- Formatting, linting, type checking, and schema drift checks.
- Domain and local/hosted repository contract tests.
- Python compiler tests and relevant geometry fixtures.
- Cross-language schema validation using identical accepted/rejected examples.
- API/MCP contract tests and affected UI tests.
- Dependency/license inventory and secret scanning.
- Migration and access-policy tests for database changes.
- Render/export regression checks for affected templates.

Do not run contributed executable templates with production credentials. Use isolated CI runners with minimal privileges, especially for external pull requests.

### 21.2 Release pipeline

1. Build immutable web/CAD artifacts from one reviewed commit.
2. Record package lockfiles, schema versions, image digests, and migration version.
3. Deploy staging using expand-compatible migrations first.
4. Run the complete reference workflow and relevant failure tests.
5. Promote the tested artifacts to production through an accountable release action.
6. Observe error rate, queue age, build failures, and authorization errors.
7. Record the release and retain the previous working deployment.

New software releases do not automatically qualify new physical designs. Template qualification is a separate gate attached to its exact implementation/catalog versions.

### 21.3 Migrations and rollback

Use expand/migrate/contract changes for stored schemas and databases. Keep old workers/agents compatible during deployment or explicitly drain their queues first.

For a compiler upgrade, preserve the old image needed to reproduce existing releases. A new default compiler must not alter an already ordered package.

Cloudflare session storage migrations require compatibility tests and a recovery strategy. Rolling back application code is insufficient if persisted session data has already changed incompatibly.

### 21.4 Backups and restore

Back up database records and artifact objects; do not assume a database backup contains object-store bytes. Include catalog locks and the release-to-image mapping needed for reproduction.

Proposed service objectives:

- Design-only beta: recovery point within 24 hours and recovery within one business day.
- Paid ordering: select and test a backup configuration targeting a 15-minute database recovery point and four-hour operational recovery, or disclose and agree a different target before launch.

These are targets requiring vendor configuration and rehearsal, not guarantees of the default plans. Preserve commercial evidence and ordered artifacts according to the adopted retention policy.

After restoring production, suspend outgoing RFQs, payments, and production instructions until provider records and operation IDs are reconciled. A restored outbox must not replay already completed external actions blindly.

### 21.5 Required runbooks

| Scenario | Required response |
| --- | --- |
| CAD jobs stuck | Inspect queue age/leases, verify supervisor health, retry bounded transient failures |
| Compiler regression | Stop affected new builds/releases, restore prior default image, identify impacted artifacts |
| Agent outage | Keep direct editing, order views, and support available; resume sessions safely |
| Supplier stops responding | Pause new managed quotes, inform affected customers, use agreed escalation |
| Material/hardware unavailable | Block the affected offering, review alternatives, obtain required reapproval |
| Damaged/missing kit part | Identify exact released part, assign responsibility, track replacement |
| Duplicate/uncertain payment or instruction | Freeze repeated action and reconcile external references |
| Discovered physical defect | Withdraw affected template/release, identify orders, follow remediation process |
| Credential exposure | Revoke/rotate, investigate access, invalidate affected sessions/links |
| Database restore | Verify referential/artifact integrity and reconcile all external side effects |

### 21.6 Operator tools

The paid pilot needs a basic operator view for jobs, releases, reviews, RFQs, quotes, orders, issues, and audit history. Manual work is acceptable when visible and traceable. Operators should not need to edit raw database rows to advance routine order state.

## 22. Testing and acceptance

### 22.1 Automated test strategy

| Test category | Meaningful examples |
| --- | --- |
| Domain commands | Revision conflicts, idempotent retries, unsupported configurations |
| Cross-language contracts | TS/Python agree on units, required fields, enums, and invalid examples |
| Geometry properties | Valid solids, expected dimensions, stable part identities, no unintended overlap |
| Parameter exploration | Supported boundary cases and combinations; explicit rejected configurations |
| Joint operations | Hardware features derive consistently, clearances honor selected material profile |
| Exports | Re-open DXF/STEP; verify scale, contours, quantities, operation layers, and part mappings |
| Viewer | CAD-to-GLB transform, measurement overlays, selection mapping, assembly orientation |
| Assembly data | No dependency cycles, no missing hardware, quantities reconcile with BOM |
| Storage/auth | Cross-tenant access denied, scoped artifacts expire/revoke, private content not published |
| Jobs | Crash after upload, lease expiry, duplicate completion, cancellation, retry exhaustion |
| Commerce | Stale quote blocked, approval hash mismatch, duplicate webhook, uncertain external outcome |
| Agent | Correct command selection, no invented safety/price claims, recovery and malicious reference content |
| End-to-end | Configure → build → inspect → export; later quote → approve → fulfillment with test adapters |

Avoid tests that only restate implementation details. Prioritize behavior that could cause an incorrect part, misleading approval, data leak, or duplicate order.

### 22.2 Physical tests are separate

Software CI cannot replace physical qualification. Keep the physical test protocol, observed evidence, responsible reviewer, and tested envelope under version control or linked private evidence records as appropriate.

A repository test passing does not update a template's physical qualification status automatically. A failed physical test must produce a tracked product/design issue and affect order eligibility where relevant.

### 22.3 Local MVP acceptance

- A fresh supported machine can follow the documented setup and generate the reference design without cloud credentials.
- CLI and MCP can create, modify, build, inspect, and export the same project.
- The fixture includes an intentionally invalid configuration that fails with a useful reason.
- Artifact units, part identities, BOM counts, and assembly references agree.
- The same pinned inputs reproduce semantically equivalent outputs.
- The package clearly states its development/qualification status.
- A second developer or maker completes the instructions without undocumented assistance.

### 22.4 Hosted MVP acceptance

- A nontechnical tester can configure a supported desk using direct controls and conversation.
- The user can see, save, compare, and recover design revisions.
- The preview and exports reference the same completed build.
- Closing/reopening the browser does not lose the saved project or duplicate work.
- Agent failure leaves direct editing and existing artifacts usable.
- One user's artifacts, events, and sessions are inaccessible to another user.
- Real ordering remains disabled until the paid-pilot gate is satisfied.

### 22.5 Paid pilot acceptance

- The offered configuration is within the documented qualification envelope.
- The partner accepts the exact release and complete fulfillment scope.
- The customer approves a real quote with clear responsibilities and delivery expectations.
- Essential hardware, finishing, labels, and instructions are included.
- Payment and production acceptance are independently recorded.
- An unfamiliar assembler can complete the build with the supplied kit and guide.
- Actual costs, support minutes, assembly outcomes, defects, and replacements are captured.

### 22.6 Initial performance/accessibility objectives

Treat these as hypotheses to benchmark on the supported device/network profile:

- Ordinary API reads/command acceptance: p95 below 500 ms excluding external provider latency.
- Standard preview build: p95 below 30 seconds; full manufacturing package: p95 below 120 seconds.
- Interactive model navigation: target at least 30 fps on the documented baseline laptop; offer lower-detail mode.
- Hosted core availability target: 99.5% during the initial paid pilot, with documented maintenance and support coverage.
- All essential configuration, quote, and assembly actions have non-3D, keyboard-operable interfaces.

Do not present draft targets as a customer SLA. Set actual limits and promises from measured results and available operating capacity.

## 23. Observability and analytics

### 23.1 Technical correlation

Correlate account, project, revision, build, job attempt, artifact manifest, session, RFQ, release, order, and external operation IDs. Logs should explain which version produced a failed part or mismatched preview without exposing secrets or unnecessary customer content.

Track queue age, retries, failure category, CAD wall time/CPU/peak memory, export size, API latency, agent/tool latency, token/model cost, and storage/egress. Alert on cross-tenant authorization anomalies and blocked external-action retries.

### 23.2 Product events

Proposed events include `sample_opened`, `project_created`, `configuration_saved`, `build_succeeded`, `build_failed`, `check_blocked`, `package_exported`, `rfq_prepared`, `rfq_submitted`, `quote_received`, `quote_accepted`, `order_paid`, `kit_delivered`, `assembly_completed`, `issue_reported`, and `replacement_completed`.

Record event schema versions and distinguish demo fixtures, internal tests, free independent exports, and paid orders. Do not inflate adoption metrics with automated builds or repeated downloads from the same test.

### 23.3 Core measures

| Measure | Definition/use |
| --- | --- |
| Successful physical builds | Reported/verified assembled projects, separated from paid kits and downloads |
| Qualified design-to-RFQ conversion | Submitted real RFQs divided by eligible saved designs in the same cohort |
| Quote-to-paid conversion | Paid orders divided by actual quotes offered to eligible customers |
| Assembly without intervention | Completed assemblies requiring no designer/support intervention divided by observed assemblies |
| Support minutes per order | Logged human time through a defined post-delivery window |
| First-pass fulfillment | Orders delivered complete and acceptable without remakes/replacements |
| Contribution per order | Defined commercial receipts less applicable variable costs |
| Manufacturing lead time | Production acceptance to shipment, separately from quote and delivery time |
| Active external contributors | People outside the founding team making accepted useful contributions |
| Repeated professional usage | Professional accounts completing multiple real projects, if introduced |

Measure small cohorts honestly. Show numerator, denominator, timeframe, and unresolved cases; do not claim strong statistical confidence from a handful of pilots.

## 24. Open source and community

### 24.1 Public core

The public project should include the design schema, domain commands, local persistence, CAD compiler, CLI, MCP, reference templates, meaningful tests, documentation, and a useful sample viewer. Self-hosting instructions should explain what runs locally and which hosted conveniences are optional.

The free path must produce usable exports. Avoid making the repository a thin client that becomes useless without a paid account.

### 24.2 Commercial boundary

Commercial value may come from managed manufacturing, hosting, order coordination, collaborative professional workspaces, support, and integrations. Private customer data, supplier agreements, operational credentials, and business-specific commercial services are not public repository content.

A permissive license allows others to host or commercialize the public software. Plan the business around product quality, execution, distribution, and relationships rather than assuming the license prevents competition.

### 24.3 Licensing baseline

- Software license: Apache-2.0, decided 2026-11-02 and recorded in §29.5. Dependency compatibility review still applies. It permits commercial use [S12].
- Select and document a clear license for founder-authored CAD plans, drawings, photos, and instruction assets before public distribution; do not assume the software license automatically covers every asset.
- Preserve third-party license notices and separately document any restricted vendor CAD assets.
- Keep brand/trademark policy separate from code licensing.
- Customer-created private designs are not automatically published or relicensed.
- Public user designs require an explicit publication/license choice.
- Prefer a straightforward contribution sign-off process, with any contributor agreement requirements resolved before accepting substantial external work.

If a particular code or design license is unresolved, that is a release checklist item, not a reason to label the entire project open source while withholding usable rights.

### 24.4 Contribution model

Support increasingly advanced contributions:

1. Documentation corrections and tested installation reports.
2. Assembly clarity improvements and translations.
3. Nonstructural accessories for a documented interface.
4. Catalog corrections with source evidence.
5. Provider-format adapters and capability profiles.
6. New templates with tests, manufacturing documentation, and declared qualification status.
7. New process/CAD backends only when there is a concrete supported workflow.

All contribution types should declare provenance and licenses. Separate software merge acceptance from physical product qualification. Community templates can remain experimental and exportable without becoming managed order offerings.

### 24.5 Distribution

Publish versioned packages/images and a compatibility matrix for tested operating systems and CPU architectures. A one-command container-backed demo is a release target, not a slogan to publish before it works.

Support a basic no-key example and an optional bring-your-own-model-key workflow. In hosted mode, handle keys server-side and define whether user-provided keys are supported before collecting them.

### 24.6 Governance

Use semantic versioning for software and explicit schema/template/catalog versions. Record breaking decisions in ADRs. Provide a security reporting channel and distinguish software vulnerabilities from physical-product defect reports.

Publish a roadmap with “now / next / later” boundaries. Prioritize contributions that increase reproducibility and successful builds over an expanding list of partially implemented fabrication formats.

## 25. Business model and economics

### 25.1 Commercial thesis

The initial customer pays for a desk that fits their needs and arrives as a usable kit. The open-source project attracts makers, developers, contributors, and potential partners. These audiences overlap but are not identical.

The first commercial experiment is a complete managed kit for a narrow customer group. Professional configurator/software revenue is a later experiment based on repeated needs observed among shops or furniture brands.

### 25.2 Revenue sequence

| Stage | Revenue approach | Evidence needed |
| --- | --- | --- |
| Reference build | None required | The product can be made and assembled |
| Paid pilot | Agreed partner referral/service economics | Customers pay real quotes and the partner can fulfill |
| Repeatable managed kits | Negotiated transaction economics or explicit kit margin under a chosen merchant model | Positive contribution and consistent quality |
| Professional product | Paid workspace, configurator, API, or production-document workflow | Repeated usage and clear willingness to pay |
| Broader ecosystem | Additional makers, designer compensation, licensed services or integrations | Economics and operational capacity justify complexity |

Do not introduce a consumer subscription merely because the software can support one. Most desk buyers may be infrequent customers; test demand for recurring value rather than assuming it.

### 25.3 Price positioning

Do not assume one-off customized furniture will match mass-produced furniture pricing. Test the value proposition around fit, usefulness, appearance, repairability, and convenience.

Set an initial target delivered price range only after supplier quotes and customer interviews. Record what is included, the comparison customers use, and what tradeoffs they accept. Treat local pickup and shipped kits as different cost cases.

### 25.4 Cost model

For every build/order, capture material, waste/yield as quoted, programming/setup, machining, finishing, fittings/hardware, installed hardware labor, quality control, packaging, shipping, payment charges, customer support, remakes/replacements, model/CAD costs, and acquisition cost where attributable.

Keep founder labor visible even when it is not yet a cash expense. A business that appears profitable only because every order requires hours of unpriced founder coordination has not proven repeatable economics.

### 25.5 Revenue versus GMV

For a referral/marketplace model:

```text
platform revenue = contractually earned fees
contribution = platform revenue
             - platform payment/processing costs
             - variable software/model/CAD costs
             - support/coordination costs
             - refunds/remakes borne by the platform
             - attributable acquisition costs
```

For a merchant selling the kit:

```text
contribution = net sales receipts excluding collected taxes
             - product/manufacturing procurement
             - finishing/hardware/kitting
             - packaging and delivery paid by the seller
             - payment costs
             - support and expected remediation costs
             - variable software costs
             - attributable acquisition costs
```

Use the accounting treatment appropriate to the adopted business model. Gross merchandise value is not automatically platform revenue. A transaction fee is not profit.

### 25.6 Illustrative sensitivity only

The following is arithmetic, not a recommended price, actual partner agreement, market rate, or forecast. For a hypothetical $1,200 order:

| Hypothetical fee | Platform revenue | Contribution if applicable platform variable costs total $100 |
| --- | ---: | ---: |
| 10% | $120 | $20 |
| 15% | $180 | $80 |
| 20% | $240 | $140 |

Any missing cost changes the result. The cost column must include the variable costs the business actually bears, including acquisition if evaluating contribution after acquisition. Fixed salaries, product development, insurance, and general overhead are additional considerations.

The purpose of the example is to show why an appealing order value can still produce limited earnings. Replace every assumption with observed pilot data.

### 25.7 Commercial operating requirements

Before paid launch, resolve entity/account ownership, relevant insurance, product and sales obligations, seller identity, customer terms, supplier contracts, payment/tax handling, refund/change policies, shipping damage, warranty/support scope, and privacy policy for the actual markets. Obtain appropriate professional advice; this specification does not resolve jurisdiction-specific legal or tax requirements.

The operational agreement must identify responsibility for design errors, manufacturing errors, packing errors, and delivery damage. The customer-facing experience should stay coherent even when responsibility is divided internally.

### 25.8 Professional software hypothesis

After the consumer workflow works, interview shops and furniture brands about repeated friction: converting requests into complete specifications, revisions, generating production documents, quoting, and customer approvals.

Test a paid professional workflow with a small number of design partners before building subscription billing, large-team permissions, or a white-label platform. Select one recurring problem with demonstrated value. Do not launch consumer fulfillment and a broad B2B platform simultaneously with a single-founder team.

### 25.9 Expansion conditions

Add a new product family, material, or process only when:

- There is credible customer demand or repeated paid requests.
- The supplier/process can be qualified and supported.
- The new offering has a complete cost and fulfillment model.
- The existing product's defects/support burden are under control.
- The shared architecture actually reduces the implementation work.

The eventual connection to a collaborative building/game experience can reuse the schema, parts catalog, and fulfillment interfaces. That interface is a future distribution channel, not a dependency of the first desk business.

## 26. Roadmap and phase gates

### 26.1 Timing policy

Progress is gated by evidence rather than calendar dates. Prototype fabrication, supplier availability, finishes, revisions, and shipping tests can dominate elapsed time. The rough effort ranges below are planning allowances for a focused technical founder with specialist help; part-time work and physical iteration can take materially longer. They are not delivery commitments.

| Phase | Rough planning allowance | Main outcome |
| --- | --- | --- |
| 0. Discovery and technical spikes | 1–2 focused weeks | Feasible product and integration choices |
| 1. Local core | 3–6 focused weeks | Reproducible reference package through CLI/MCP |
| 2. Physical proof | 2–6+ elapsed weeks, partly overlapping Phase 1 | Real desk, tested kit, observed assembly |
| 3. Hosted design MVP | 3–6 focused weeks after core contracts stabilize | Nontechnical users can configure and export |
| 4. Paid concierge pilot | 4–8+ elapsed weeks | 5–10 paid completed kits and actual economics |
| 5. Repeatability and public launch | 4–8+ weeks | A second shop and reliable onboarding/fulfillment |
| 6. Profitable growth | Evidence-driven | Sustainable acquisition and contribution |
| 7. Professional platform expansion | Evidence-driven | Recurring professional revenue, if validated |

These ranges can overlap selectively; they should not be summed into a guaranteed launch date. Avoid scaling software effort ahead of a failed physical or commercial assumption.

### 26.2 Phase 0 — Discovery and technical spikes

**Goal:** Prove that the first product and the chosen technical seams are feasible.

Deliverables:

- Founder desk brief with must-have versus optional features.
- Interviews with approximately 8–12 relevant users, capturing existing alternatives, budget, unmet needs, and buying objections.
- Conversations with 2–3 candidate fabricators, when authorized, and at least one actual scoped reference quote.
- A selected initial construction/hardware strategy reviewed with a furniture professional/fabricator.
- A small build123d prototype that exports one representative panel/joint correctly.
- A Pi/assistant-ui spike showing one typed edit, streamed progress, disconnect/reconnect, and result recovery.
- Recorded deployment choices and a current vendor cost worksheet.

Exit criteria:

- A plausible supplier can deliver the required finish/hardware/packing scope or a defined kitting arrangement exists.
- The representative CAD export is accepted for review by the intended shop.
- The selected agent/UI integration works or has a documented contained fallback.
- The founder chooses a constrained reference desk family and postpones unrelated features.

Stop/revise if the delivered cost is incompatible with the target customer's willingness to pay, essential kit services are unavailable, or the desk requires a much broader process than the intended MVP.

### 26.3 Phase 1 — Local open-source core

**Goal:** A coding agent or maker can generate and inspect the reference desk using reproducible local tools.

Deliverables:

- Repository foundations, schema, catalogs, and versioned template.
- Python compiler, CAD runner, check report, BOM, preview, and initial export package.
- TypeScript domain commands, local repository adapter, CLI, SDK, and stdio MCP.
- At least one accepted development fixture and meaningful rejected fixtures.
- Setup documentation and a no-key sample workflow.
- Semantically reproducible builds with pinned toolchain provenance.

Exit criteria:

- The full local workflow passes on the declared supported environment.
- Another person can reproduce the sample without undocumented steps.
- Changing a supported dimension consistently updates geometry, part quantities, hardware, and assembly data.
- Invalid changes are rejected with useful diagnostics.
- The fabricator can review the exported package without reconstructing missing intent.

Non-goals: hosted accounts, automated payments, a supplier marketplace, broad material support, and an arbitrary code sandbox.

### 26.4 Phase 2 — Physical reference kit

**Goal:** Manufacture, pack, deliver, and assemble the first complete desk.

Deliverables:

- Actual material and joint fit coupon results.
- Reviewed reference design and defined qualification scope.
- Finished prototype, complete hardware, labels, and assembly instructions.
- Packaging recipe and a real shipment or documented delivery trial appropriate to the intended offering.
- Video/photos, actual cost breakdown, assembly observations, and tracked failures.
- Updated template and tests reflecting what manufacturing revealed.

Exit criteria:

- The desk passes the agreed professional/physical review for the intended use.
- An unfamiliar assembler completes the build with no cutting, drilling, or sanding.
- Initial product target: assembly within 45–60 minutes using the declared tools and number of people. Revise the target transparently based on evidence.
- The kit has no missing essential parts and the guide matches the delivered revision.
- Packaging protects the actual parts in the delivery trial.

Repeat this phase as necessary. A successful render or CNC cut alone does not satisfy it.

### 26.5 Phase 3 — Hosted design MVP

**Goal:** Make the proven design workflow accessible to nontechnical users.

Deliverables:

- Responsive web workspace with R3F preview, direct controls, part inspection, and version history.
- Pi Durable session service and assistant-ui bridge.
- Supabase persistence/auth/storage, durable jobs, scoped artifacts, and staging/production deployment.
- Clear check status and export eligibility.
- Quote preparation flow and basic operator tools; no unqualified ordering.
- Telemetry, quotas, spend alerts, and tested recovery.

Exit criteria:

- Five external usability testers can complete the core configure/build/export journey; record where assistance was needed.
- Agent failure or browser reconnect does not lose saved design state.
- Tenant isolation and duplicate-job tests pass.
- UI preview, export package, and check results agree on revision/build identity.
- Staging restore and production rollback procedures are rehearsed.

Avoid spending this phase on a large template gallery, complex social features, or checkout automation.

### 26.6 Phase 4 — Paid concierge pilot

**Goal:** Complete 5–10 real paid kits for customers outside the founder's immediate build process.

Deliverables:

- Signed supplier/commercial arrangements and resolved prelaunch operating requirements.
- Real quotes, explicit customer approvals, partner invoice/payment tracking, and production acceptance.
- Hands-on coordination with visible time/cost logging.
- Shipped or explicitly agreed pickup kits with complete hardware and instructions.
- Post-delivery assembly feedback and issue/replacement records.

Exit criteria:

- Customers pay actual delivered prices, rather than only expressing interest.
- Every completed order has a complete cost and support record.
- Any critical physical or fulfillment defect is resolved before offering the affected configuration again.
- The standard offering shows a credible path to positive contribution after variable support/remediation costs.
- Repeated customer requests inform the next product change.

If every order needs custom engineering or extensive founder intervention, narrow the template/options or reposition as a premium design service before automating a marketplace.

### 26.7 Phase 5 — Repeatable fulfillment and public launch

**Goal:** Demonstrate that the process can be repeated outside one founder-shop relationship.

Deliverables:

- A second shop reproduces a release using the documented package and capability adapter.
- Improved supplier onboarding, QC, packing, and replacement workflows.
- Public demo, clear README, installation matrix, real build film, and contribution examples.
- A curated gallery distinguishing experimental designs from qualified managed offerings.
- A reviewed decision on automated payments, if manual invoicing is becoming a bottleneck.

Proposed continuation targets, evaluated with actual cohort sizes:

- At least 20 completed managed kits across the evolving pilot/repeatability cohort.
- At least 90% delivered without a remake/replacement requirement, with causes analyzed; small samples are reported plainly.
- Most observed customers assemble without designer intervention.
- Standard-order coordination/support trends toward 30 minutes or less per order, excluding exceptional issues.
- Positive contribution on the standard configuration under the actual adopted business model.

These are internal learning thresholds, not public guarantees or proof of broad product-market fit.

### 26.8 Phase 6 — Sustainable consumer business

**Goal:** Grow completed orders while preserving contribution, quality, and operating capacity.

Priorities:

- Select one acquisition channel with repeatable paid-order conversion.
- Expand supplier coverage only where demand and quality justify it.
- Automate the highest-volume manual bottleneck using observed data.
- Improve purchasing, packing, yield, and support without compromising the approved product.
- Add one high-demand accessory or product family at a time.
- Establish reliable support coverage and a financial operating rhythm.

Continuation evidence should include several consecutive cohorts/months with positive contribution after acquisition, manageable remediation, and sufficient fixed-cost coverage or a credible volume/capacity plan. Define the founder's actual income/profit goals separately; “lucrative” is not an executable metric until quantified.

### 26.9 Phase 7 — Professional platform and broader fabrication

**Goal:** Test recurring software value after the core workflow is reliable.

Start with approximately three professional design partners and one narrow repeated workflow. Charge for a pilot to test willingness to pay. Add team permissions, client approvals, catalog management, API usage, or white-label configurators only as needed.

Future process adapters may support metal fabrication, recycled-plastic sheets, and additive accessories. Every new process needs its own capabilities, tolerances, qualification, supplier acceptance, and cost model. The shared platform provides identity, revisions, artifacts, approvals, and orchestration; it does not eliminate process-specific engineering.

### 26.10 Required capabilities and ownership

| Responsibility | Initial owner/capability |
| --- | --- |
| Product, software, demo, documentation | Founder with implementation tools/contributors |
| Furniture/joint design and appropriate structural review | Experienced furniture designer and relevant qualified reviewer |
| Machining, material verification, finishing, QC | Selected fabricator/fulfillment partner |
| Assembly and usability testing | People unfamiliar with the design |
| Contracts, taxes, insurance, commercial compliance | Appropriate professional advisers and accountable business owner |
| Customer support and supplier coordination | Founder initially; measured and delegated as volume warrants |

Do not treat software agents as substitutes for physical tests or accountable professional review.

## 27. Launch and growth

### 27.1 Launch narrative

Show the entire outcome in a short, truthful build story: prompt and constraints, visible customization, actual generated parts, fabrication, the delivered kit, assembly, and the desk in use.

Publish actual observed costs, lead times, and assembly results with their scope. A creator's exceptional prototype should not imply every visitor can purchase the same experience at the same price worldwide.

### 27.2 README requirements

- One-sentence product purpose and a photo/video of a real build.
- An immediately usable sample and honest prerequisites.
- A short local quickstart and MCP connection instructions.
- Screenshots of configuration, parts, and assembly views.
- Supported versus experimental capabilities.
- Export examples and a clear manufacturing/qualification status explanation.
- Architecture overview, license map, contribution paths, and roadmap.
- Hosted service link when the service is actually available.

### 27.3 Distribution experiments

Test maker/CNC communities, developer communities, desk/workspace creators, local fabrication partners, and the founder's existing professional audience. Tailor the story to actual interests rather than posting the same generic AI pitch everywhere.

Use product demos, build logs, supplier collaboration stories, and accessory remixes. Public communications and outreach are deliberate actions; this document does not itself send or schedule them.

### 27.4 Growth loops to test

- A customer shares a build; another user remixes a supported configuration.
- A maker contributes an accessory; the gallery makes its compatibility and build instructions discoverable.
- A fabricator receives complete, useful packages and refers customers who need configuration help.
- A professional repeatedly uses the engine and becomes a paid workspace/API customer.

Measure each loop by successful builds or revenue-related outcomes. Do not assume a public repository will automatically go viral.

### 27.5 Public gallery and trust

Label public examples as concept, software-checked, physically built, or available through managed fulfillment using clearly defined evidence. Separate user-reported builds from verified reference tests. Credit contributors and show derivative relationships/license terms.

Published galleries must not accidentally publish private design history or customer information. Sharing one revision does not imply sharing all future revisions.

## 28. Risks and decisions

### 28.1 Risk register

| Risk | Early signal | Response |
| --- | --- | --- |
| Customized desk costs exceed willingness to pay | Real quotes receive little purchase intent | Reduce complexity, target a higher-value niche, or change offer |
| Easy assembly fails in practice | Repeated confusion, drilling, missing parts | Redesign connection system, instructions, or kitting before scaling |
| Stock/material variation breaks fit | Coupon or production inconsistencies | Measured stock profiles, fit testing, controlled substitutions |
| Unsupported geometry appears orderable | Green UI despite missing review | Separate check types and enforce release gates server-side |
| One supplier becomes a bottleneck | Slow quotes, missed schedules | Narrow capacity, communicate lead time, qualify a second shop |
| Shipping destroys margin or parts | Damage, expensive oversized parcels | Revise packaging and product/delivery scope; test real shipments |
| Founder coordination scales linearly | High support minutes per standard order | Improve standardization and automate the demonstrated bottleneck |
| Agent/runtime integration changes | Dependency upgrade breaks recovery/transport | Pin versions, adapter boundary, direct UI fallback |
| CAD kernel/export instability | Regressions for previously valid cases | Pinned images, fixture suite, export verification, rollback |
| Open-source usage does not become business | Downloads without completed builds/orders | Interview users, distinguish maker value from consumer willingness to pay |
| Commercial copycats | Competing hosted forks | Compete through fulfillment, product, support, community, and distribution |
| Tenant or code-execution compromise | Unexpected access or resource behavior | Constrained inputs, isolation, scoped credentials, security review |
| Duplicate or uncertain external effects | Timeout after possible order/payment success | Idempotency, outbox, provider references, reconciliation |
| Product defect discovered after delivery | Related failures across orders | Withdraw affected offering and execute traceable remediation |
| Expansion overwhelms resources | Many incomplete materials/templates | Enforce evidence gates and keep one primary product line |

### 28.2 Baseline architecture decisions

| ADR | Decision | Reason |
| --- | --- | --- |
| ADR-001 | One shared domain engine across UI/MCP/CLI | Prevent interface-specific design behavior |
| ADR-002 | JSON Schema as canonical interchange contract | Keep TypeScript/Python agreement inspectable |
| ADR-003 | build123d as initial CAD library | Parametric Python implementation and relevant interchange formats |
| ADR-004 | Reviewed 2.5D templates for managed products | Bounded manufacturing and qualification scope |
| ADR-005 | Pi orchestration separate from business truth | Recovery/runtime changes must not corrupt designs or orders |
| ADR-006 | Immutable revisions, artifacts, and production releases | Reproducibility, approvals, and replacements |
| ADR-007 | Postgres-backed jobs and outbox initially | Durability without unnecessary infrastructure |
| ADR-008 | Supplier owns final CAM/nesting in pilot | Preserve real process responsibility and avoid premature tooling |
| ADR-009 | Partner-invoiced complete-kit pilot | Learn fulfillment/economics before automated marketplace settlement |
| ADR-010 | Open local export remains complete | Independent utility and credible open-source adoption |
| ADR-011 | Dedicated Node/Python hosting plus Cloudflare agent | Match workloads to runtimes while retaining portability |
| ADR-012 | Qualification evidence is separate from CI | Software correctness cannot establish furniture performance |

### 28.3 Decisions requiring evidence

| Decision | Default/next action | Resolve by |
| --- | --- | --- |
| Brand and final repository name | Use working name until chosen and checked | Public launch |
| Exact desk construction and joint | Review alternatives with fabricator/designer; a software placeholder is in force per §29.5 | Phase 0/2 |
| Self-supporting variant design | Required before a managed kit can be complete; the source design has no legs | P0-02 |
| Founder's own desk versus a neutral reference build | Resolved 2026-11-02: static carcass is the reference, the transforming mechanism is a personal build, per §4.5 | Done |
| Actual material/finish/hardware | Quote and test specific profiles | Phase 2 |
| Qualified parameter/load envelope | Establish through appropriate review and evidence | Before any paid configuration |
| Customer price range | Compare actual complete quotes with buying behavior | Phase 4 |
| Merchant and revenue agreement | Partner seller/invoice is proposed baseline | Before paid pilot |
| CAD/design asset license | Document rights and explicit license | Public distribution |
| Production hosting plans/regions | Price and benchmark chosen providers | Hosted deployment |
| Automated payment integration | Choose from real commercial responsibilities | Before implementing automated settlement |
| Professional subscription/API | Validate a repeated paid workflow | Phase 7 |

### 28.4 Scope-change rule

A proposed new feature must identify the customer outcome, phase, dependencies, added physical/commercial risk, and measurable evidence needed. Update the relevant ADR and this specification when scope changes. Do not silently expand “dream desk” into an unrestricted engineering service.

## 29. Initial implementation backlog

The following tickets are ordered work packages, not tasks already completed. Create issues in the actual repository only when repository execution is requested.

### 29.1 Autonomous implementation scope

A single implementation agent may be authorized to carry the software work forward without step-by-step supervision. This subsection defines how far that authorization reaches. It takes effect only when the founder grants implementation authorization; §0 otherwise still applies.

**In scope without further approval**

- Repository foundations, tooling, CI configuration, and the `justfile`.
- Canonical schemas, fixtures, and the TypeScript and Python bindings for them.
- The local repository adapter, domain commands, CAD compiler, checks, exports, BOM, and assembly plan.
- CLI, SDK, and stdio MCP.
- Tests, documentation, ADRs, and the persistent implementation plan.
- Installing pinned dependencies and running local builds, tests, and containers.

**Out of scope without explicit per-action authorization**

- Spending money or provisioning any paid account, service, or infrastructure.
- Contacting a supplier, designer, reviewer, or customer through any channel.
- Creating public repositories, publishing packages or images, or deploying any environment.
- Pushing to a remote the founder has not designated, or changing repository ownership or visibility.
- Recording physical qualification, test evidence, supplier acceptance, prices, lead times, or availability.
- Marking a template orderable, a configuration qualified, or a check reviewed by a person.

**Required working artifacts**

| Artifact | Purpose |
| --- | --- |
| `docs/implementation-plan.md` | The persistent plan: completed slices with verification evidence, open blockers, and the single next step |
| `docs/adr/` | One file per consequential decision, including decisions the agent made itself |
| `CHANGELOG.md` | User-visible behavior changes under `Unreleased` |
| `justfile` | `just check` (format, lint, types, fast tests), `just test`, `just cad-test`, `just build-reference`, `just verify-artifacts` |

`just check` must stay fast enough to run on every slice. Expensive geometry suites, container builds, and export round-trips belong in the other recipes.

**Hard stop conditions**

Work stops on a package and a blocker is recorded when progress requires credentials, a paid account, physical evidence, a commercial decision, or a decision listed in §29.4. The agent then continues on independent work. It does not fabricate a substitute for the missing input, and it does not quietly narrow a work package so the blocker disappears.

Work is independent when it can be completed and verified with local tools, committed fixtures, and decisions already recorded in this specification or in an ADR. Everything else is blocked work and is named as such in the plan.

**Ceiling of the current authorization**

The authorized unattended run ends at the Phase 1 gate in §26.3: the local configure, build,
inspect, and export workflow passing through both the CLI and stdio MCP, verified per §29.3.
The agent then stops and reports, rather than beginning Phase 3 work.

Phase 0 spikes that feed Phase 1 are in scope. P0-03, the CAD export feasibility spike, is in
scope and should run early, because what a DXF can faithfully carry constrains the compiler.
P0-04, the agent transport spike, is in scope only as far as it runs locally against a stub
model; anything needing a Cloudflare account or a model credential is a blocker to record.

### 29.2 Phase 1 scope freeze

Phase 1 ends at the gate in §26.3. Until that gate is met, implementation is restricted to the following. Anything outside it is deferred, even where §8.1 shows a directory for it.

**Packages and applications**

| Create during Phase 1 | Defer |
| --- | --- |
| `packages/design-schema` | `packages/repositories/postgres` |
| `packages/domain` | `packages/manufacturing`, `packages/sourcing`, `packages/commerce` |
| `packages/repositories/local` and `packages/repositories/contract-tests` | `packages/viewer`, `packages/assembly-viewer`, `packages/ui` |
| `packages/catalog` | `packages/observability` |
| `packages/fabrication-sdk` | `apps/web`, `apps/agent` |
| `services/cad-engine` | `supabase/`, `infra/cloudflare/` |
| `apps/cli`, `apps/mcp` | |

**Design objects**

Implement `DesignSpec`, `DesignRevision`, `ResolvedDesign`, and `Build` only. `DesignBrief`, `FabricationSnapshot`, `ManufacturingRelease`, `Quote`, and `Order` are described in §9.1 for continuity and are not implemented in Phase 1. Do not create their types, tables, stub handlers, or placeholder state machines.

**Artifacts**

Phase 1 produces per-part STEP, per-part DXF, a preview GLB, `manifest.json`, `design-spec.json`, `resolved-design.json`, `checks.json`, `provenance.json`, `bom.csv`, `hardware.csv`, and `assembly-plan.json`. The manifest declares every other document listed in §14.1 as required for the intended workflow and not yet present. Shop drawing PDFs, rendered assembly guides, illustrations, packing plans, and label sheets are deferred to the phase that has a physical kit to describe.

**Deliberately not built in Phase 1**

Accounts, hosted persistence, queues, job supervisors, the web workspace, the agent harness, RFQs, quotes, orders, operator tooling, payment adapters, supplier-specific nesting, and remote MCP transport. ADR-023 later added suggested nested sheet files for makers, and ADR-024 a static landing page in `apps/landing`.

### 29.3 Slice and verification convention

Work proceeds as vertical slices. A slice is complete only when all of the following hold:

1. The behavior works through at least one real interface, not only an internal function call.
2. Persisted state is re-read from disk in a separate process and matches what was written.
3. Generated artifacts are re-opened and checked for units, scale, identities, and required content.
4. A test covering the changed behavior passes, and the relevant `just` recipe passes.
5. `CHANGELOG.md` records the user-visible impact.
6. The implementation plan records what was verified and, explicitly, what was not.

A slice whose artifact nobody re-opened is not verified. A slice whose only evidence is a test asserting on in-memory values is not verified. Report the distinction between a working implementation, a test substitute, and an unverified assumption in the plan and in the commit message.

### 29.4 Decisions an implementation agent must not invent

Where an interim default is given, the agent proceeds on that default, records it as an assumption in an ADR, and keeps the affected code isolated behind the named identifier so the real decision replaces it without a rewrite. Where the status is blocked, the dependent work packages stop and the blocker is recorded.

| Decision | Blocks | Status for software work |
| --- | --- | --- |
| Reference template identity and joint system | P1-04 to P1-08 | Decided: ported from the founder's existing design, per §4.5 and §29.5 |
| Support variant and height strategy | Template parameter schema | Decided: support is a declared interface; frame-mounted first, self-supporting is new design work, per §4.6 |
| Measured stock thickness and material properties | Qualification envelope, thickness-sensitive fits | Blocked; software represents them as required unknowns per §9.2 |
| Whether the hosted MVP includes the conversational agent | P3-04, `apps/agent` | Included, on Pi Durable; see §29.5 and ADR-013 |
| Hosted persistence, auth, storage, and queue stack | P3-01, P3-02 | Pending founder decision; not a Phase 1 concern |
| Node and Python runtime versions | P1-01 | Agent selects a currently supported release, pins it, and records an ADR |
| Schema binding strategy | P1-02 | Agent decides between generated and hand-authored bindings, provided both languages validate the identical accepted and rejected fixtures, and records the reason |
| Software license | P1-01 | Apache-2.0, decided; see §29.5 |
| CAD asset and documentation licenses | Public distribution | Unresolved; not required for Phase 1 |
| Brand and final repository name | Public launch | Working name `mycuts` |

### 29.5 Founder decision record

Decisions resolved outside this specification are recorded here with their date and consequence, then propagated into the affected sections and ADRs. An agent reads this table as authoritative over any earlier default.

| Date | Decision | Consequence |
| --- | --- | --- |
| 2026-11-02 | The implementation agent proposes a candidate joint and hardware strategy rather than waiting for P0-02 | P1-04 to P1-08 are unblocked under the conditions below |
| 2026-11-02 | The authorized unattended run ends at the Phase 1 gate in §26.3 | Phase 3 work, hosted adapters, and the web workspace are not started by that run |
| 2026-11-02 | The hosted MVP includes the conversational agent, built on Pi Durable | P3-04 stays on the Phase 3 critical path; ADR-013 records the decision and its mitigations |
| 2026-11-02 | The software license is Apache-2.0 | `LICENSE` and `NOTICE` are written in P1-01 and a dependency license inventory runs in CI |
| 2026-11-02 | The reference family derives from the founder's existing `transformer-desk-windows` FreeCAD project | §4.5 and §4.6 record what carries over; the agent no longer proposes a joint strategy |
| 2026-11-02 | The first physical build is the static carcass subset, not the transforming mechanism | The mechanism stays the founder's personal build and a candidate later variant, per §4.5 |
| 2026-11-02 | Support is a declared interface, not a fixed assumption | The source has no legs. Phase 2 builds the frame-mounted variant; a self-supporting variant is new design work for P0-02, per §4.6 |
| 2026-11-02 | Phase 2 starts with fit coupons, then the desk; the monitor riser comes later | Confirms §4.1; the riser is not a prerequisite |
| 2026-11-02 | The load-spreading rails and stud doublers belong to the mechanism variant; `depth` is the overall footprint of the static carcass | §4.6 corrected and ADR-019 accepted. Monitor support on the static carcass becomes an open item for P0-02 |

**Conditions on the joint strategy**

Superseded on 2026-11-02. The agent no longer proposes a joint: it ports the candidate strategy
recorded in §4.5 from the founder's existing design. Porting is not approval, so the following
still bind.

1. Record the ported strategy in an ADR stating what it assumes about measured stock thickness,
   fastener engagement, and tooling, and what observation would invalidate it. Name anything the
   source project itself left unresolved rather than silently resolving it.
2. Implement it behind one named joint module with a declared interface, so a change after P0-02
   touches that module and the template manifest, not the compiler.
3. Set the template's qualification status to `unqualified` with an empty orderable parameter
   domain, per §4.3. Every artifact the build emits says so. The source project's own geometry
   check is explicitly not a structural certification, and that status does not improve by being
   re-encoded in a different tool.
4. Derive required holes and fittings from the joint definition, per §9.4. Do not hand-place
   low-level features, or the swap in condition 2 becomes a rewrite.
5. Stop before physical commitment. No coupon is cut and no stock is bought until the founder
   and an experienced furniture professional have reviewed the ADR. The agent cannot do this
   step and must record it as a blocker when P2-01 becomes the next action.
6. Carry over the source project's unresolved items as required unknowns, not as defaults.
   Measured sheet thickness, equipment envelopes and weights, VESA engagement, and frame
   attachment are unknown until measured, per §9.2.

**Conditions on the Pi Durable integration**

The founder has chosen Pi Durable deliberately, and the spec's existing safeguards stay in
force because they are what makes building on an experimental harness survivable:

1. The integration lives behind the adapter boundary in §16.3. Harness types do not leak into
   domain commands, and the domain layer does not import the agent runtime.
2. Direct editing, exports, and order views keep working with the agent unavailable, per §5.5
   and §22.4. That requirement is not relaxed by the agent being present.
3. The agent holds transcript and orchestration state only, per ADR-005. Designs, builds, and
   releases stay in the domain store.
4. Pin the harness version and record the compatibility tested, per §7.1. Upgrades go through
   the reconnect, replay, and duplicate-action tests from P0-04.

### 29.6 Work packages

| ID | Work package | Dependencies | Acceptance evidence |
| --- | --- | --- | --- |
| P0-01 | Write founder/reference customer brief | None | Must-have features, measurements, intended equipment, budget hypothesis |
| P0-02 | Review construction and supplier scope | P0-01 | Selected candidate joint/material, actual quote, documented gaps |
| P0-03 | CAD export feasibility spike | P0-02 | Representative panel/joint file reviewed by shop |
| P0-04 | Pi/assistant-ui integration spike | None | Edit, progress, disconnect, reconnect, and duplicate-action test |
| P1-01 | Initialize monorepo and CI | P0 decisions | Clean install, lint/type/test pipeline, license plan |
| P1-02 | Implement canonical schemas and fixtures | P1-01 | TS/Python accept/reject the same samples |
| P1-03 | Implement immutable local repository | P1-02 | Atomic writes, revision conflict, recovery tests |
| P1-04 | Author reference material/hardware/template manifests | P0-02, P1-02 | Versioned provenance and unqualified status |
| P1-05 | Implement reference compiler | P0-03, P1-04 | Exact parts, joints, operations, and consistent identities |
| P1-06 | Add geometric/manufacturing checks | P1-05 | Meaningful boundary and reject fixtures |
| P1-07 | Add DXF/STEP/GLB exports and manifests | P1-05/06 | Round-trip scale and identity checks |
| P1-08 | Generate BOM and assembly plan | P1-05 | Hardware counts/dependencies reconcile |
| P1-09 | Implement domain commands and worker adapter | P1-03, P1-05 | Same commands build local projects reliably |
| P1-10 | Implement CLI, SDK, stdio MCP | P1-09 | External agent and CLI complete equivalent workflow |
| P1-11 | Package no-key demo and quickstart | P1-07/08/10 | Independent installation/build success |
| P2-01 | Manufacture/test joint coupons | P0-02 | Actual stock/tooling/fit evidence |
| P2-02 | Manufacture and inspect full kit | P2-01 | Reviewed physical result, cost and issue records |
| P2-03 | Test assembly and packing/delivery | P2-02 | Observed unfamiliar assembly and delivery outcome |
| P2-04 | Revise and qualify supported offering | P2-03 | Documented envelope, instructions, and release evidence |
| P3-01 | Implement Postgres/auth/storage adapter | P1-02/09 | Tenant/repository contract tests |
| P3-02 | Implement queue supervisor and isolated jobs | P3-01 | Lease/crash/retry/resource-limit tests |
| P3-03 | Build web configuration and viewer | P1-07, P3-01 | Direct edits, dimensions, part map, version history |
| P3-04 | Integrate hosted Pi sessions | P0-04, P3-03 | Auth, recovery, and state synchronization |
| P3-05 | Deploy staging and production design MVP | P3-01–04 | Smoke, isolation, restore, rollback, budget controls |
| P4-01 | Build release/RFQ/quote/operator workflow | P2-04, P3 | Exact snapshot and supplier review linkage |
| P4-02 | Resolve commercial agreements and launch checklist | P4-01 | Named seller, payment, support, shipping, and defect responsibilities |
| P4-03 | Run paid pilot and measure outcomes | P4-02 | 5–10 completed kits with cost/support evidence |
| P5-01 | Qualify second-shop reproduction | P4 evidence | Repeatable package and documented adapter differences |
| P5-02 | Publish launch package and contributor paths | P5-01 | Working public demo, real build story, explicit licenses |
| P6-01 | Automate highest-cost recurring bottleneck | Measured paid operations | Lower time/cost without lower quality |
| P7-01 | Test one paid professional workflow | Repeated shop/customer demand | Paid repeated use by design partners |

P2-01 depends on the selected construction strategy, not on the completed toolchain. Joint coupons can and should be cut from hand-authored geometry as soon as P0-02 selects a candidate, because stock variation, tooling, and fit results change what the compiler must encode. Do not treat physical learning as something that waits for software.

### 29.7 Implementation-agent working rules

1. Read `SPEC.md`, `AGENTS.md`, `docs/adr/`, `docs/implementation-plan.md`, and the current implementation before editing.
2. Implement a complete vertical slice before expanding the number of templates or services. Respect the Phase 1 scope freeze in §29.2.
3. Use pinned dependency versions and verify upstream APIs against their documentation rather than inventing methods or configuration keys.
4. Keep production code distinct from illustrative fixtures and fake provider adapters. A fixture's identifier must make its status obvious.
5. Never mark an unbuilt or unreviewed object as physically qualified, and never populate a price, lead time, supplier capability, or availability field with an invented value.
6. Run the tests relevant to changed contracts and physical outputs, and report what was and was not verified.
7. Do not place fabrication orders, send supplier messages, charge customers, publish, or deploy without the applicable execution authorization in §29.1.
8. Record unresolved assumptions in the plan, consequential ones in an ADR, and update this specification when a decision changes.
9. Preserve existing user work and repository ownership; do not create duplicate repositories or overwrite unrelated files.
10. Do not report a feature complete because a UI control or a passing unit test exists. Verify the persisted state and the resulting artifacts per §29.3.
11. Update `docs/implementation-plan.md` at the end of every slice, before starting the next one, so an interrupted run can be resumed by a different agent from the repository alone.
12. Commit in small, coherent Conventional Commits. State in the commit body what was verified and how, and name anything that remains an assumption.

## 30. Definition of done and sources

### 30.1 Requirement traceability

| Requirement | Primary implementation/evidence |
| --- | --- |
| R-01: Describe and configure a useful desk | Brief, template schema, UI controls, agent evaluation, usability test |
| R-02: One source for preview and manufacturing | Revision/build identity, compiler, part map, export verification |
| R-03: Independent local use | CLI/MCP, local repository, no-key build, documented installer |
| R-04: Manufacturing clarity | Per-part files, operations, drawings, actual shop review |
| R-05: Easy assembly | Authored plan, kit labels/hardware, unfamiliar-assembler test |
| R-06: Complete delivered kit | Fulfillment scope, QC, packing, shipment, receipt and issue records |
| R-07: Order integrity | Frozen release, quote/approval binding, idempotency/outbox tests |
| R-08: Physical qualification honesty | Separate check types, evidence and supported envelope |
| R-09: Private and isolated projects | Authorization, RLS/storage tests, scoped agent and artifact access |
| R-10: Reproducible replacement parts | Immutable ordered artifacts, catalog locks, retained compiler identity |
| R-11: Credible open-source release | Usable exports, tested quickstart, explicit licenses, contribution path |
| R-12: Viable business | Paid orders, complete cost records, support metrics, contribution and acquisition evidence |

### 30.2 MVP completion checklist

- [ ] One desk family is fully represented in versioned schemas and trusted template code.
- [ ] Local CLI and MCP generate and export it without hosted dependencies.
- [ ] Material, hardware, operations, BOM, assembly, and preview agree.
- [ ] Unsupported configurations fail clearly.
- [ ] A real shop accepts the manufacturing package.
- [ ] A physical reference kit is built, finished, labeled, and assembled.
- [ ] Observed tests support the offered configuration and its claims.
- [ ] A second person can reproduce the software workflow.
- [ ] The web experience operates against the same engine and immutable revisions.
- [ ] Jobs recover without corrupting state or duplicating effects.
- [ ] Quotes/orders remain gated until commercial and physical requirements are resolved.
- [ ] The public demo distinguishes draft examples from physically proven offerings.

### 30.3 Successful-business checklist

- [ ] Customers outside the founding team pay real delivered prices.
- [ ] Completed orders show acceptable assembly, fit, finish, and delivery outcomes.
- [ ] A repeatable supplier process exists beyond one undocumented personal relationship.
- [ ] Contribution is positive under the actual business model, with support/remakes/acquisition included appropriately.
- [ ] Founder labor and fixed overhead are visible in the operating model.
- [ ] Acquisition produces repeatable paid demand at sustainable cost.
- [ ] Quality issues are traceable and replacements/remediation work.
- [ ] Expansion follows demonstrated demand and operating capacity.
- [ ] If professional software is offered, customers repeatedly use and pay for it.
- [ ] Revenue, profit, customer outcomes, and community adoption are reported as separate measures.

### 30.4 Source notes

The following primary sources informed dependency and process choices. Reviewed for this planning work on November 2, 2026. Documentation can change; implementation must verify the current API and pin the version actually tested. Proposed architecture, performance targets, phase timing, and commercial hypotheses in this document are original planning decisions, not claims made by these sources.

- **[S01] Cloudflare — Pi harness:** <https://developers.cloudflare.com/agents/harnesses/pi/>. Documents the Pi Durable integration, Durable Object storage/recovery, and experimental compatibility considerations.
- **[S02] assistant-ui — Assistant Transport:** <https://www.assistant-ui.com/docs/runtimes/custom/assistant-transport>. Documents state streaming and custom command integration; no off-the-shelf Pi bridge is assumed.
- **[S03] build123d — Import/Export:** <https://build123d.readthedocs.io/en/latest/import_export.html>. Documents relevant CAD, 2D, and preview export formats. Use documentation matching the pinned package release during implementation.
- **[S04] build123d MCP repository:** <https://github.com/pzfreo/build123d-mcp>. Existing CAD-tool integration for local AI workflows; evaluate rather than assuming it implements this product's business and qualification model.
- **[S05] Can Do — CNC submission guidelines:** <https://www.cncbrooklyn.com/guidelines>. Concrete example of shop-specific operations, file requirements, manufacturer-owned nesting, and finishing exclusions.
- **[S06] Architecture 00 — OpenDesk:** <https://www.architecture00.net/00projects/opendesk>. Historical primary account of downloadable furniture and distributed local manufacturing; not a claim about current availability or profitability.
- **[S07] Tylko — Current product experience:** <https://tylko.com/de-de>. Reference for custom sizing, made-to-order production, assembly, and replacement-part positioning. The historical journal URL reviewed redirected to the current site.
- **[S08] Precious Plastic — Sheetpress and design guidance:** <https://onearmy.github.io/academy/build/sheetpress> and <https://onearmy.github.io/academy/create/design>. Evidence that recycled-sheet production and CNC/woodworking processing are real exploration paths; not engineering approval for this desk.
- **[S09] Next.js — Self-hosting:** <https://nextjs.org/docs/app/guides/self-hosting>. Supports the Node deployment approach and explains reverse proxies and build-time/public configuration behavior.
- **[S10] Supabase — Queues:** <https://supabase.com/docs/guides/queues>. Documents its Postgres/pgmq queue and visibility semantics; application-level side effects still require idempotency and reconciliation.
- **[S11] Model Context Protocol — Architecture:** <https://modelcontextprotocol.io/docs/learn/architecture>. Reference for official SDKs, local stdio, remote transport, and authorization considerations.
- **[S12] Apache Software Foundation — Licensing FAQ:** <https://www.apache.org/foundation/license-faq.html>. Reference for Apache licensing and commercial use; dependency and asset rights still need their own inventory.
- **[S13] Supabase — Row Level Security:** <https://supabase.com/docs/guides/database/postgres/row-level-security>. Reference for database policies and privileged access considerations.
- **[S14] Stripe — Connect:** <https://docs.stripe.com/connect>. Future payment-platform option; a particular charge/settlement model must be selected from actual commercial requirements.
- **[S15] Stripe — Idempotent requests:** <https://docs.stripe.com/api/idempotent_requests>. Example of provider-specific retry behavior. Future payment adapters must account for the selected API's retention and error semantics rather than assuming indefinite duplicate protection.

### 30.5 What this document does not claim

No manufacturer partnership, retailer integration, software implementation, physical qualification, actual selling price, profitability, or guaranteed GitHub growth has been established by writing this plan. Those become evidence-backed project facts only when the corresponding phase gates are completed and recorded.

The immediate implementation objective is a small, reproducible core that produces the founder's real desk package. The decisive next evidence is that the resulting kit can be manufactured, delivered, and assembled as intended.
