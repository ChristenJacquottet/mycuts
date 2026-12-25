# mycuts

**Ask your AI agent for plywood furniture. Get CNC files you can check.**

> **Developer Preview: physical test cut pending.** Nobody has cut, assembled, or load-tested these
> designs yet. Treat every file as a prototype.

![The mycuts viewer: a monitor riser turns, comes apart, and shows its parts on a plywood sheet](docs/assets/hero-mycuts-viewer.gif)

You give sizes in millimetres. mycuts builds the 3D model, checks that your router bit can cut
every corner, lays the parts out on a sheet, and writes DXF, STEP, drawings, and a cut list. It runs
on your computer. There is no account, cloud service, or API key.

## Try it in your browser

**[Open the playground](https://christenjacquottet.github.io/mycuts/kits/)**, on a phone or a computer.
Turn the riser, pull it apart, look at the cut sheet, and download real DXF, SVG, and STEP files.
There is nothing to install. The sizes there are pre-built. To make your own, install mycuts.

The [front page](https://christenjacquottet.github.io/mycuts/) draws a riser from a sentence and saves
its cut list and assembly guide. Its delivery and assembly options are previews: nothing is ordered.

## Install and build your own

You need [Node.js 24](https://nodejs.org), [pnpm 10](https://pnpm.io),
[uv](https://docs.astral.sh/uv/), and [just](https://just.systems). The first setup also downloads
the CAD engine, about 700 MB on disk.

```bash
git clone https://github.com/ChristenJacquottet/mycuts.git
cd mycuts
just setup
```

These commands are the same in Bash and PowerShell:

```bash
node apps/cli/src/main.ts init out/my-riser --template riser.monitor.v1
node apps/cli/src/main.ts configure out/my-riser --measured-thickness-mm 17.6 --cutter-diameter-mm 6.35
node apps/cli/src/main.ts build out/my-riser
node apps/cli/src/main.ts export out/my-riser --output out/my-riser-files
node apps/cli/src/main.ts verify out/my-riser-files
node apps/cli/src/main.ts view out/my-riser
```

Replace `17.6` with the thickness you measure on your own sheet, and `6.35` with your bit. The last
command opens the viewer and runs until you press Ctrl+C. `mycuts` is not on npm or PyPI yet, so run
it from this folder.

## Use it from Claude Code or Codex

Run one of these in the mycuts folder:

```bash
claude mcp add mycuts -- node "$PWD/apps/mcp/src/main.ts" --project "$PWD/out/agent-riser"
codex mcp add mycuts -- node "$PWD/apps/mcp/src/main.ts" --project "$PWD/out/agent-riser"
```

Then start your agent and ask:

> Use mycuts to make a monitor riser 700 mm wide for 17.6 mm plywood and a 6 mm bit. Build it, tell
> me which sheet to buy, and list what I must check before cutting.

Now ask for a 12.7 mm bit. mycuts refuses it and names the largest bit that fits the slots.

For Cursor or Claude Desktop, run `node apps/cli/src/main.ts mcp-config out/agent-riser --client cursor`
(or `--client claude-desktop`) and add the entry it prints to the client's settings file.

One registration works on one design folder. For another design, register another name and folder.

### The 14 tools

| Tools | What they do |
| --- | --- |
| `list_templates`, `get_template_schema` | Show the designs and what you can change |
| `create_design`, `get_design`, `modify_design` | Start a design, read it, change it. Every change is a new revision |
| `build_design`, `get_job` | Compile the files, and read a build's result |
| `validate_design`, `inspect_part`, `render_design` | Read the checks, one part, or the path of the 3D model |
| `generate_bom`, `generate_assembly_guide` | List parts and supplies, and the assembly steps |
| `export_manufacturing_package`, `verify_manufacturing_package` | Write the files, and re-open them to check them |

The server reads and writes only inside its design folder.

## What it checks before you cut

| Check | What happens |
| --- | --- |
| **Can the bit reach?** | mycuts rolls your bit along every edge of every part. If it would cut into the part, the build stops and names the part and the largest bit that works. |
| **Are the outlines closed?** | Every contour is one closed DXF polyline with true arcs. Each part's file is re-opened and compared with its 3D solid to within 0.02 mm. |
| **Is there room between parts?** | Nested sheet DXFs keep one bit diameter plus 3 mm between parts, and at least 15 mm at the sheet edge. A part that does not fit is reported, never squeezed in. |
| **Which way does the grain run?** | Legs and divider run vertically, along the tenons that carry the shelf. The sheet layout keeps that direction. |
| **How tight are the joints?** | Slots are 0.1 mm wider than the wood on each side. This is a starting point. Two small test pieces try 0, 0.05, 0.1, and 0.2 mm on your own sheet. |

These checks read files. They do not test strength, a real fit, or your machine. The reasons and
assumptions are in [ADR-022](docs/adr/ADR-022-cuttable-tab-and-slot-geometry.md) and
[ADR-023](docs/adr/ADR-023-joined-dxf-and-nested-sheets.md).

## Before you cut

**You are responsible for the cut.** The DXF files are shapes, not toolpaths.

1. Measure your plywood with calipers in several places, and rebuild with that number.
2. Import the DXF as millimetres and measure one part on screen.
3. Set tool, depth, feeds, tabs, and hold-down in your CAM program. Check that the bit's cutting
   length is longer than the sheet is thick.
4. Cut the two test pieces first, from the same sheet, and try the fit.
5. Preview the toolpath and run it in the air before you cut wood.
6. Do not put a monitor on the finished piece until you have tested it with a safe weight.

The files have not been opened in Fusion, VCarve, Carbide Create, or Estlcam yet. If you try one,
please [report what happened](https://github.com/ChristenJacquottet/mycuts/issues).

## The designs

| | Monitor riser `riser.monitor.v1` | Desk carcass `desk.plywood.fixed.v1` |
| --- | --- | --- |
| | ![Monitor riser](docs/gallery/riser-monitor-3d.png) | ![Desk carcass](docs/gallery/desk-fixed-3d.png) |
| Width | 450 to 1200 mm | 1650 mm, a reference design |
| Joints | Slots and tenons, glued | Metal corner brackets |
| Drilling by hand | None | Needed |
| Status | Unqualified, never cut | Unqualified, never cut |

At its default size the riser fits on one 2 × 4 ft sheet, test pieces included:

![Seven parts laid out on a 2 by 4 foot plywood sheet](docs/gallery/riser-sheet-nesting.svg)

## What you get

| File | Use |
| --- | --- |
| `sheets/sheet-1.dxf` | All furniture parts, laid out on the sheet |
| `sheets/sheet-1-fit-coupon.dxf` | The test pieces, on the same origin, to cut first |
| `parts/*.dxf`, `parts/*.step` | Each part by itself, in 2D and 3D |
| `drawings/*.svg` | Drawings with sizes, and the sheet layout |
| `drawings/shaper/*.svg` | Experimental files for Shaper Origin, not tried on one yet |
| `bom.csv`, `hardware.csv` | Parts and supplies. Unknown amounts say `unknown` |
| `assembly/assembly-plan.json` | Assembly steps |
| `preview/viewer.html` | The viewer. Open it with `mycuts view <folder>` |
| `checks.json`, `manifest.json` | Every check result, and a hash of every file |

DXF layers name the cut: `CUT-PROFILE-OUTSIDE`, `CUT-PROFILE-INSIDE`, `CUT-POCKET-INSIDE-*`,
`DRILL-THROUGH-*`, and `DRILL-BLIND-*`. Do not cut `REFERENCE-STOCK-DO-NOT-CUT`; it marks the sheet
edge. Sizes are finished sizes, so your CAM program must offset for the bit.

## Still to show

These do not exist yet:

1. **Prompt to files:** a screen recording of an agent making a riser, up to the cut sheet.
2. **The refusal:** the agent asks for a 12.7 mm bit, mycuts says no, and a 6.35 mm bit works.
3. **Browser to CAM:** a sheet DXF from the playground, opened in a real CAM program.
4. **The real thing:** the test pieces and the riser, cut, assembled, and under a monitor.

[The shot list](docs/operations/launch-captures.md) says what each one must show.

## Develop

```bash
just check           # formatting, types, and fast tests
just test            # all of that, plus real geometry and full CLI and MCP runs
just landing         # work on the landing page with live reload
just showcase        # build the landing page and playground into site/
just showcase-check  # open both in Chrome at desktop and phone sizes
```

CI is set up for Linux, macOS, and Windows. TypeScript holds the commands, the CLI (`apps/cli`),
the MCP server (`apps/mcp`), and the landing page (`apps/landing`). Python builds the geometry
(`services/cad-engine`). Designs live in `packages/catalog`. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and the
[decision records](docs/adr/README.md). Report security problems as [SECURITY.md](SECURITY.md) says.

## License

Code is [Apache-2.0](LICENSE). Furniture designs and the drawings made from them are
[CERN-OHL-P-2.0](LICENSE-HARDWARE). See [NOTICE](NOTICE). Changes are in the
[changelog](CHANGELOG.md).
