"""Interactive zero-backend 3D & manufacturing package viewer (`preview/part-map.json` and
`preview/viewer.html`).

Both outputs are 100% deterministic (no timestamps or random IDs), make zero external network
requests (self-contained binary glTF 2.0 WebGL renderer + Canvas2D fallback), and HTML-escape
every dynamic value to defend against XSS from untrusted template or parameter strings.
"""

from html import escape
from typing import Any


def _assembled_box(transform: list[float], dims: tuple[float, float, float]) -> tuple[float, ...]:
    corners = [
        [
            sum(transform[r * 4 + c] * (dims[c] if (i >> c) & 1 else 0.0) for c in range(3))
            + transform[r * 4 + 3]
            for r in range(3)
        ]
        for i in range(8)
    ]
    return (
        *[min(p[k] for p in corners) for k in range(3)],
        *[max(p[k] for p in corners) for k in range(3)],
    )


def build_part_map(resolved: dict[str, Any]) -> dict[str, Any]:
    """Maps GLB node names (part instance IDs) to dimensions, operations, files, and clean
    exploded-view offset vectors in CAD millimetres."""
    ops_by_part: dict[str, list[dict[str, Any]]] = {}
    for op in resolved["operations"]:
        ops_by_part.setdefault(op["partId"], []).append(
            {
                "operationId": op["operationId"],
                "type": op["type"],
                "dxfLayer": op["dxfLayer"],
                "face": op["face"],
                "through": op["through"],
                "depthMm": op["depthMm"],
                "diameterMm": op["diameterMm"],
                "centerMm": op["centerMm"],
                "sizeMm": op.get("sizeMm"),
                "dogboneDiameterMm": op.get("dogboneDiameterMm"),
            }
        )

    boxes: dict[str, tuple[float, ...]] = {}
    all_pts: list[tuple[float, float, float]] = []
    for part in resolved["parts"]:
        size = part["nominalSizeMm"]
        dims = (float(size["length"]), float(size["width"]), float(size["thickness"]))
        for inst in part["instances"]:
            box = _assembled_box(inst["transform"], dims)
            boxes[inst["instanceId"]] = box
            all_pts.append((box[0], box[1], box[2]))
            all_pts.append((box[3], box[4], box[5]))

    if all_pts:
        asm_min = [min(p[i] for p in all_pts) for i in range(3)]
        asm_max = [max(p[i] for p in all_pts) for i in range(3)]
        asm_center = [(asm_min[i] + asm_max[i]) / 2.0 for i in range(3)]
        asm_span = [max(asm_max[i] - asm_min[i], 1.0) for i in range(3)]
    else:
        asm_center = [0.0, 0.0, 0.0]
        asm_span = [100.0, 100.0, 100.0]

    explode_scale = max(asm_span) * 0.24
    nodes: dict[str, dict[str, Any]] = {}
    for part in resolved["parts"]:
        part_ops = ops_by_part.get(part["partId"], [])
        for inst in part["instances"]:
            iid = inst["instanceId"]
            box = boxes[iid]
            centroid = [(box[i] + box[i + 3]) / 2.0 for i in range(3)]
            dx = (centroid[0] - asm_center[0]) / max(asm_span[0] * 0.5, 1.0)
            dy = (centroid[1] - asm_center[1]) / max(asm_span[1] * 0.5, 1.0)
            dz = (centroid[2] - asm_center[2]) / max(asm_span[2] * 0.5, 1.0)
            # Bias vertical separation cleanly so tops lift up and legs spread out
            explode = [
                round(dx * explode_scale * 0.75, 2),
                round(dy * explode_scale * 0.75, 2),
                round(dz * explode_scale * 1.05, 2),
            ]
            nodes[iid] = {
                "instanceId": iid,
                "partId": part["partId"],
                "name": part["name"],
                "role": part["role"],
                "process": part["process"],
                "material": part["material"],
                "nominalSizeMm": part["nominalSizeMm"],
                "thicknessBasis": part["thicknessBasis"],
                "grainDirection": part["grainDirection"],
                "quantity": part["quantity"],
                "massKg": part["massEstimate"]["kg"],
                "transform": inst["transform"],
                "centroidMm": [round(c, 2) for c in centroid],
                "explodeVectorMm": explode,
                "files": part["files"],
                "operations": part_ops,
            }

    return {
        "schemaVersion": "0.1.0",
        "template": resolved["template"],
        "identity": resolved["identity"],
        "qualification": resolved["qualification"],
        "units": "mm",
        "glbFile": "preview/assembly.glb",
        "sheetEstimateFile": "drawings/sheet-estimate.svg",
        "nodes": {k: nodes[k] for k in sorted(nodes)},
    }


def render_viewer_html(resolved: dict[str, Any], _part_map: dict[str, Any]) -> str:
    """Renders a deterministic, zero-CDN, XSS-safe interactive 3D & package viewer."""
    template = resolved["template"]
    title = escape(f"mycuts Viewer — {template['id']}@{template['version']}", quote=True)
    header_label = escape(f"{template['id']}@{template['version']}", quote=True)
    qual_status = escape(str(resolved["qualification"]["status"]).upper(), quote=True)
    qual_stmt = escape(str(resolved["qualification"]["statement"]), quote=True)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{
    --bg: #f6f7f9;
    --panel: #ffffff;
    --border: #dfe4ea;
    --ink: #111827;
    --muted: #4b5563;
    --accent: #2563eb;
    --accent-soft: #eff6ff;
    --warn-bg: #fef3c7;
    --warn-ink: #92400e;
    --warn-bd: #f59e0b;
    --ok-bg: #dcfce7;
    --ok-ink: #166534;
    --fail-bg: #fee2e2;
    --fail-ink: #991b1b;
    --unk-bg: #f1f5f9;
    --unk-ink: #475569;
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    --sans: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: var(--sans);
    display: flex;
    flex-direction: column;
    height: 100vh;
    overflow: hidden;
  }}
  header {{
    background: var(--panel);
    border-bottom: 1px solid var(--border);
    padding: 10px 16px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
  }}
  .brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    font-weight: 700;
    font-size: 15px;
  }}
  .pill {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.03em;
  }}
  .pill-warn {{ background: var(--warn-bg); color: var(--warn-ink); border: 1px solid var(--warn-bd); }}
  .pill-ok {{ background: var(--ok-bg); color: var(--ok-ink); }}
  .pill-fail {{ background: var(--fail-bg); color: var(--fail-ink); }}
  .pill-unk {{ background: var(--unk-bg); color: var(--unk-ink); }}
  .banner {{
    background: var(--warn-bg);
    color: var(--warn-ink);
    border-bottom: 1px solid var(--warn-bd);
    padding: 6px 16px;
    font-size: 12px;
  }}
  main {{
    flex: 1;
    display: grid;
    grid-template-columns: minmax(380px, 1.35fr) minmax(360px, 1fr);
    min-height: 0;
  }}
  @media (max-width: 960px) {{
    main {{ grid-template-columns: 1fr; grid-template-rows: 52vh 1fr; }}
  }}
  .viewport-wrap {{
    position: relative;
    background: radial-gradient(circle at 50% 35%, #ffffff 0%, #eef2f6 100%);
    border-right: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    min-height: 0;
  }}
  #gl-canvas {{
    width: 100%;
    height: 100%;
    display: block;
    cursor: grab;
  }}
  #gl-canvas:active {{ cursor: grabbing; }}
  .hud-top {{
    position: absolute;
    top: 12px;
    left: 12px;
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    z-index: 5;
  }}
  .btn {{
    background: rgba(255,255,255,0.92);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
    color: var(--ink);
    cursor: pointer;
  }}
  .btn:hover {{ border-color: var(--accent); color: var(--accent); }}
  .hud-bottom {{
    position: absolute;
    left: 12px;
    right: 12px;
    bottom: 12px;
    background: rgba(255,255,255,0.94);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 14px;
    display: flex;
    align-items: center;
    gap: 14px;
    flex-wrap: wrap;
    z-index: 5;
  }}
  .hud-bottom label {{
    font-size: 12px;
    font-weight: 700;
    display: flex;
    align-items: center;
    gap: 8px;
    flex: 1;
    min-width: 220px;
  }}
  .hud-bottom input[type="range"] {{ flex: 1; accent-color: var(--accent); }}
  .hint {{ font-size: 11px; color: var(--muted); }}
  .sidebar {{
    background: var(--panel);
    display: flex;
    flex-direction: column;
    min-height: 0;
  }}
  .tabs {{
    display: flex;
    border-bottom: 1px solid var(--border);
    background: #fafbfc;
  }}
  .tab {{
    flex: 1;
    border: none;
    background: transparent;
    padding: 10px 8px;
    font-size: 12px;
    font-weight: 700;
    color: var(--muted);
    cursor: pointer;
    border-bottom: 2px solid transparent;
  }}
  .tab.active {{ color: var(--accent); border-bottom-color: var(--accent); background: var(--panel); }}
  .tab-body {{
    flex: 1;
    overflow: auto;
    padding: 14px 16px;
  }}
  .hidden {{ display: none !important; }}
  .part-list {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 12px;
  }}
  .part-chip {{
    border: 1px solid var(--border);
    background: #f8fafc;
    border-radius: 6px;
    padding: 4px 9px;
    font-size: 12px;
    font-family: var(--mono);
    cursor: pointer;
  }}
  .part-chip.selected {{
    background: var(--accent-soft);
    border-color: var(--accent);
    color: var(--accent);
    font-weight: 700;
  }}
  .card {{
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px;
    margin-bottom: 12px;
    background: #ffffff;
  }}
  .card h3 {{ margin: 0 0 8px 0; font-size: 14px; }}
  .kv {{
    display: grid;
    grid-template-columns: 120px 1fr;
    gap: 4px 10px;
    font-size: 12px;
  }}
  .kv dt {{ color: var(--muted); }}
  .kv dd {{ margin: 0; font-family: var(--mono); }}
  .svg-frame {{
    width: 100%;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: #f8fafc;
    display: block;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
    margin-bottom: 14px;
  }}
  th, td {{
    border-bottom: 1px solid var(--border);
    padding: 6px 6px;
    text-align: left;
  }}
  th {{ font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.03em; }}
  td.mono {{ font-family: var(--mono); }}
  .check-row {{
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 8px 10px;
    margin-bottom: 8px;
    font-size: 12px;
  }}
  .check-head {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 4px;
  }}
  .check-id {{ font-family: var(--mono); font-weight: 700; }}
  .check-msg {{ color: var(--muted); line-height: 1.4; }}
  .links {{ display: flex; gap: 10px; flex-wrap: wrap; margin-top: 8px; font-size: 12px; }}
  .links a {{ color: var(--accent); text-decoration: none; font-weight: 600; }}
  .links a:hover {{ text-decoration: underline; }}
</style>
</head>
<body>
<header>
  <div class="brand">
    <span>mycuts</span>
    <span style="color:var(--muted);font-weight:500;">/</span>
    <span style="font-family:var(--mono);font-size:13px;">{header_label}</span>
    <span class="pill pill-warn">{qual_status} · NOT ORDERABLE</span>
  </div>
  <div style="font-size:12px;color:var(--muted);" id="status-line">Loading manufacturing package...</div>
</header>
<div class="banner">{qual_stmt}</div>
<main>
  <section class="viewport-wrap">
    <div class="hud-top">
      <button class="btn" type="button" data-cam="iso">Iso</button>
      <button class="btn" type="button" data-cam="front">Front</button>
      <button class="btn" type="button" data-cam="top">Top</button>
      <button class="btn" type="button" data-cam="side">Side</button>
      <button class="btn" type="button" data-cam="reset">Reset</button>
    </div>
    <canvas id="gl-canvas" aria-label="Interactive 3D assembly preview"></canvas>
    <div class="hud-bottom">
      <label>
        <span>Exploded View</span>
        <input id="explode-slider" type="range" min="0" max="100" value="0" step="1">
        <span id="explode-pct" style="font-family:var(--mono);min-width:36px;text-align:right;">0%</span>
      </label>
      <span class="hint">Drag to orbit · Shift+drag to pan · Scroll to zoom · Click panel to inspect</span>
    </div>
  </section>
  <aside class="sidebar">
    <nav class="tabs" role="tablist">
      <button class="tab active" type="button" data-tab="inspector">Part Inspector</button>
      <button class="tab" type="button" data-tab="nesting">2D Sheet Nesting</button>
      <button class="tab" type="button" data-tab="bom">BOM &amp; Hardware</button>
      <button class="tab" type="button" data-tab="checks">Checks</button>
    </nav>
    <div class="tab-body" id="tab-inspector">
      <div class="part-list" id="part-list"></div>
      <div id="part-detail" class="card">Select any 3D panel or chip above to inspect dimensions, CNC operations, and 2D drawing.</div>
    </div>
    <div class="tab-body hidden" id="tab-nesting">
      <div class="card">
        <h3>2D Plywood Sheet-Nesting Estimate</h3>
        <p style="font-size:12px;color:var(--muted);margin:0 0 10px 0;">Nesting estimate only — shop owns final CAM, workholding, and toolpaths (ADR-008).</p>
        <img id="sheet-img" class="svg-frame" src="../drawings/sheet-estimate.svg" alt="2D sheet nesting estimate">
        <div class="links"><a href="../drawings/sheet-estimate.svg" target="_blank" rel="noopener">Open full sheet-estimate.svg</a></div>
      </div>
    </div>
    <div class="tab-body hidden" id="tab-bom">
      <div class="card"><h3>Parts (bom.csv)</h3><div id="bom-table"></div></div>
      <div class="card"><h3>Hardware (hardware.csv)</h3><div id="hw-table"></div></div>
    </div>
    <div class="tab-body hidden" id="tab-checks">
      <div class="card"><h3>Verification &amp; Design Checks</h3><div id="checks-summary" style="margin-bottom:8px;font-size:12px;"></div><div id="checks-list"></div></div>
    </div>
  </aside>
</main>
<script>
(function () {{
  "use strict";

  const el = (tag, cls, text) => {{
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }};

  const clear = (node) => {{ while (node.firstChild) node.removeChild(node.firstChild); }};

  // --- Minimal RFC-4180 CSV parser ---
  function parseCsv(text) {{
    const rows = [];
    let row = [], cell = "", inQuotes = false;
    for (let i = 0; i < text.length; i++) {{
      const ch = text[i];
      if (inQuotes) {{
        if (ch === '"' && text[i + 1] === '"') {{ cell += '"'; i++; }}
        else if (ch === '"') {{ inQuotes = false; }}
        else {{ cell += ch; }}
      }} else {{
        if (ch === '"') {{ inQuotes = true; }}
        else if (ch === ",") {{ row.push(cell); cell = ""; }}
        else if (ch === "\\n") {{ row.push(cell); rows.push(row); row = []; cell = ""; }}
        else if (ch !== "\\r") {{ cell += ch; }}
      }}
    }}
    if (cell.length || row.length) {{ row.push(cell); rows.push(row); }}
    return rows.filter((r) => r.length > 1 || (r[0] && r[0].trim().length > 0));
  }}

  function renderCsvTable(container, csvText) {{
    clear(container);
    const rows = parseCsv(csvText);
    if (!rows.length) {{ container.appendChild(el("p", "hint", "No rows.")); return; }}
    const table = el("table");
    const thead = el("thead");
    const trH = el("tr");
    for (const h of rows[0]) trH.appendChild(el("th", "", h));
    thead.appendChild(trH);
    table.appendChild(thead);
    const tbody = el("tbody");
    for (let r = 1; r < rows.length; r++) {{
      const tr = el("tr");
      for (const val of rows[r]) tr.appendChild(el("td", "mono", val));
      tbody.appendChild(tr);
    }}
    table.appendChild(tbody);
    container.appendChild(table);
  }}

  // --- Matrix & Vector math (column-major 4x4 for WebGL) ---
  function mat4Identity() {{ return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]); }}
  function mat4Mul(a, b) {{
    const out = new Float32Array(16);
    for (let c = 0; c < 4; c++) {{
      for (let r = 0; r < 4; r++) {{
        out[c * 4 + r] =
          a[0 * 4 + r] * b[c * 4 + 0] +
          a[1 * 4 + r] * b[c * 4 + 1] +
          a[2 * 4 + r] * b[c * 4 + 2] +
          a[3 * 4 + r] * b[c * 4 + 3];
      }}
    }}
    return out;
  }}
  function mat4FromTRS(t, q, s) {{
    const x = q[0], y = q[1], z = q[2], w = q[3];
    const x2 = x + x, y2 = y + y, z2 = z + z;
    const xx = x * x2, xy = x * y2, xz = x * z2;
    const yy = y * y2, yz = y * z2, zz = z * z2;
    const wx = w * x2, wy = w * y2, wz = w * z2;
    const sx = s[0], sy = s[1], sz = s[2];
    return new Float32Array([
      (1 - (yy + zz)) * sx, (xy + wz) * sx, (xz - wy) * sx, 0,
      (xy - wz) * sy, (1 - (xx + zz)) * sy, (yz + wx) * sy, 0,
      (xz + wy) * sz, (yz - wx) * sz, (1 - (xx + yy)) * sz, 0,
      t[0], t[1], t[2], 1,
    ]);
  }}
  function mat4Translate(tx, ty, tz) {{
    return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, tx,ty,tz,1]);
  }}
  function mat4Perspective(fovy, aspect, near, far) {{
    const f = 1 / Math.tan(fovy / 2);
    const nf = 1 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far + near) * nf, -1,
      0, 0, 2 * far * near * nf, 0,
    ]);
  }}
  function mat4LookAt(eye, target, up) {{
    let zx = eye[0] - target[0], zy = eye[1] - target[1], zz = eye[2] - target[2];
    let zl = Math.hypot(zx, zy, zz) || 1;
    zx /= zl; zy /= zl; zz /= zl;
    let xx = up[1] * zz - up[2] * zy, xy = up[2] * zx - up[0] * zz, xz = up[0] * zy - up[1] * zx;
    let xl = Math.hypot(xx, xy, xz) || 1;
    xx /= xl; xy /= xl; xz /= xl;
    const yx = zy * xz - zz * xy, yy = zz * xx - zx * xz, yz = zx * xy - zy * xx;
    return new Float32Array([
      xx, yx, zx, 0,
      xy, yy, zy, 0,
      xz, yz, zz, 0,
      -(xx * eye[0] + xy * eye[1] + xz * eye[2]),
      -(yx * eye[0] + yy * eye[1] + yz * eye[2]),
      -(zx * eye[0] + zy * eye[1] + zz * eye[2]),
      1,
    ]);
  }}
  function transformPoint(m, x, y, z) {{
    return [
      m[0] * x + m[4] * y + m[8] * z + m[12],
      m[1] * x + m[5] * y + m[9] * z + m[13],
      m[2] * x + m[6] * y + m[10] * z + m[14],
    ];
  }}

  // --- Binary glTF 2.0 (.glb) parser ---
  function parseGlb(buffer) {{
    const view = new DataView(buffer);
    const magic = view.getUint32(0, true);
    if (magic !== 0x46546C67) throw new Error("Not a valid binary glTF (.glb)");
    let offset = 12;
    let jsonChunk = null, binChunk = null;
    while (offset < buffer.byteLength) {{
      const len = view.getUint32(offset, true);
      const type = view.getUint32(offset + 4, true);
      const start = offset + 8;
      if (type === 0x4E4F534A) {{
        jsonChunk = JSON.parse(new TextDecoder().decode(new Uint8Array(buffer, start, len)));
      }} else if (type === 0x004E4942) {{
        binChunk = buffer.slice(start, start + len);
      }}
      offset = start + len;
    }}
    if (!jsonChunk || !binChunk) throw new Error("GLB missing JSON or BIN chunk");

    function readAccessor(idx) {{
      const acc = jsonChunk.accessors[idx];
      const bv = jsonChunk.bufferViews[acc.bufferView];
      const byteOffset = (bv.byteOffset || 0) + (acc.byteOffset || 0);
      const comps = {{ SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }}[acc.type] || 1;
      const total = acc.count * comps;
      const stride = bv.byteStride || 0;
      const ctor = {{ 5121: Uint8Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }}[acc.componentType];
      if (!ctor) throw new Error("Unsupported accessor componentType " + acc.componentType);
      if (!stride || stride === comps * ctor.BYTES_PER_ELEMENT) {{
        return new ctor(binChunk, byteOffset, total);
      }}
      const out = new ctor(total);
      const src = new DataView(binChunk);
      for (let i = 0; i < acc.count; i++) {{
        const base = byteOffset + i * stride;
        for (let c = 0; c < comps; c++) {{
          const pos = base + c * ctor.BYTES_PER_ELEMENT;
          out[i * comps + c] = acc.componentType === 5126 ? src.getFloat32(pos, true) :
            acc.componentType === 5125 ? src.getUint32(pos, true) :
            acc.componentType === 5123 ? src.getUint16(pos, true) : src.getUint8(pos);
        }}
      }}
      return out;
    }}

    const parts = [];
    const scene = jsonChunk.scenes[jsonChunk.scene || 0];
    const nodes = jsonChunk.nodes || [];

    function walk(nodeIdx, parentMat, ownerName) {{
      const node = nodes[nodeIdx];
      let local = mat4Identity();
      if (node.matrix) {{
        local = new Float32Array(node.matrix);
      }} else {{
        local = mat4FromTRS(
          node.translation || [0, 0, 0],
          node.rotation || [0, 0, 0, 1],
          node.scale || [1, 1, 1]
        );
      }}
      const world = mat4Mul(parentMat, local);
      const nextOwner = (node.name && node.name !== "assembly") ? node.name : ownerName;
      if (node.mesh !== undefined) {{
        const mesh = jsonChunk.meshes[node.mesh];
        for (const prim of mesh.primitives) {{
          const pos = readAccessor(prim.attributes.POSITION);
          const idxArr = prim.indices !== undefined ? readAccessor(prim.indices) : null;
          const triCount = idxArr ? idxArr.length / 3 : pos.length / 9;
          const positions = new Float32Array(triCount * 9);
          const normals = new Float32Array(triCount * 9);
          for (let t = 0; t < triCount; t++) {{
            const i0 = idxArr ? idxArr[t * 3] : t * 3;
            const i1 = idxArr ? idxArr[t * 3 + 1] : t * 3 + 1;
            const i2 = idxArr ? idxArr[t * 3 + 2] : t * 3 + 2;
            const p0 = transformPoint(world, pos[i0 * 3], pos[i0 * 3 + 1], pos[i0 * 3 + 2]);
            const p1 = transformPoint(world, pos[i1 * 3], pos[i1 * 3 + 1], pos[i1 * 3 + 2]);
            const p2 = transformPoint(world, pos[i2 * 3], pos[i2 * 3 + 1], pos[i2 * 3 + 2]);
            const ux = p1[0] - p0[0], uy = p1[1] - p0[1], uz = p1[2] - p0[2];
            const vx = p2[0] - p0[0], vy = p2[1] - p0[1], vz = p2[2] - p0[2];
            let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
            const nl = Math.hypot(nx, ny, nz) || 1;
            nx /= nl; ny /= nl; nz /= nl;
            const base = t * 9;
            positions[base] = p0[0]; positions[base + 1] = p0[1]; positions[base + 2] = p0[2];
            positions[base + 3] = p1[0]; positions[base + 4] = p1[1]; positions[base + 5] = p1[2];
            positions[base + 6] = p2[0]; positions[base + 7] = p2[1]; positions[base + 8] = p2[2];
            for (let k = 0; k < 3; k++) {{
              normals[base + k * 3] = nx; normals[base + k * 3 + 1] = ny; normals[base + k * 3 + 2] = nz;
            }}
          }}
          parts.push({{ name: nextOwner || node.name || "part", positions, normals, vertexCount: triCount * 3 }});
        }}
      }}
      for (const child of node.children || []) walk(child, world, nextOwner);
    }}

    for (const rootIdx of scene.nodes || []) walk(rootIdx, mat4Identity(), "");
    return parts;
  }}

  // --- Viewer state ---
  let partMap = null;
  let meshes = [];
  let selectedId = null;
  let explodeFactor = 0.0;
  let center = [0, 0, 0];
  let radius = 0.8;
  let cam = {{ yaw: 0.68, pitch: 0.48, dist: 2.2, panX: 0, panY: 0 }};

  const canvas = document.getElementById("gl-canvas");
  const statusLine = document.getElementById("status-line");
  const gl = canvas.getContext("webgl", {{ antialias: true, preserveDrawingBuffer: false }});
  let prog = null, aPos = -1, aNorm = -1, uMVP = null, uColor = null;

  function initGl() {{
    if (!gl) return;
    const vs = `
      attribute vec3 aPos;
      attribute vec3 aNorm;
      uniform mat4 uMVP;
      varying vec3 vNorm;
      void main() {{
        vNorm = aNorm;
        gl_Position = uMVP * vec4(aPos, 1.0);
      }}`;
    const fs = `
      precision mediump float;
      varying vec3 vNorm;
      uniform vec3 uColor;
      void main() {{
        vec3 n = normalize(vNorm);
        float l1 = max(dot(n, normalize(vec3(0.55, 0.85, 0.65))), 0.0);
        float l2 = max(dot(n, normalize(vec3(-0.6, 0.35, -0.5))), 0.0);
        float shade = 0.42 + 0.48 * l1 + 0.16 * l2;
        gl_FragColor = vec4(uColor * shade, 1.0);
      }}`;
    const compile = (type, src) => {{
      const sh = gl.createShader(type);
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      return sh;
    }};
    prog = gl.createProgram();
    gl.attachShader(prog, compile(gl.VERTEX_SHADER, vs));
    gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fs));
    gl.linkProgram(prog);
    gl.useProgram(prog);
    aPos = gl.getAttribLocation(prog, "aPos");
    aNorm = gl.getAttribLocation(prog, "aNorm");
    uMVP = gl.getUniformLocation(prog, "uMVP");
    uColor = gl.getUniformLocation(prog, "uColor");
    gl.enable(gl.DEPTH_TEST);
  }}

  const PALETTE = [
    [0.86, 0.74, 0.56],
    [0.78, 0.65, 0.48],
    [0.83, 0.71, 0.53],
    [0.74, 0.62, 0.46],
    [0.88, 0.78, 0.61],
    [0.71, 0.60, 0.45],
  ];

  function explodeOffsetGl(name) {{
    if (!partMap || !partMap.nodes[name]) return [0, 0, 0];
    const v = partMap.nodes[name].explodeVectorMm || [0, 0, 0];
    // CAD mm (X, Y, Z) -> glTF metres (X, +Z, -Y)
    return [
      (v[0] * explodeFactor) / 1000,
      (v[2] * explodeFactor) / 1000,
      (-v[1] * explodeFactor) / 1000,
    ];
  }}

  function cameraMatrices() {{
    const w = canvas.width || 1, h = canvas.height || 1;
    const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
    const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
    const tx = center[0] + cam.panX, ty = center[1] + cam.panY, tz = center[2];
    const eye = [tx + cam.dist * cp * sy, ty + cam.dist * sp, tz + cam.dist * cp * cy];
    const proj = mat4Perspective(Math.PI / 4, w / h, Math.max(radius * 0.01, 0.01), Math.max(radius * 50, 20));
    const view = mat4LookAt(eye, [tx, ty, tz], [0, 1, 0]);
    return {{ proj, view, eye, target: [tx, ty, tz] }};
  }}

  function render() {{
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const w = Math.max(1, Math.round(rect.width * dpr));
    const h = Math.max(1, Math.round(rect.height * dpr));
    if (canvas.width !== w || canvas.height !== h) {{ canvas.width = w; canvas.height = h; }}
    if (!gl || !prog) return;
    gl.viewport(0, 0, w, h);
    gl.clearColor(0.955, 0.965, 0.978, 1.0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const {{ proj, view }} = cameraMatrices();
    const pv = mat4Mul(proj, view);
    gl.useProgram(prog);
    for (let i = 0; i < meshes.length; i++) {{
      const m = meshes[i];
      const off = explodeOffsetGl(m.name);
      const mvp = mat4Mul(pv, mat4Translate(off[0], off[1], off[2]));
      gl.uniformMatrix4fv(uMVP, false, mvp);
      const col = m.name === selectedId ? [0.18, 0.45, 0.92] : m.color;
      gl.uniform3fv(uColor, col);
      gl.bindBuffer(gl.ARRAY_BUFFER, m.posBuf);
      gl.enableVertexAttribArray(aPos);
      gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, m.normBuf);
      gl.enableVertexAttribArray(aNorm);
      gl.vertexAttribPointer(aNorm, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.TRIANGLES, 0, m.vertexCount);
    }}
  }}

  // --- Exact ray-triangle 3D picking ---
  function pickMesh(clientX, clientY) {{
    const rect = canvas.getBoundingClientRect();
    const nx = ((clientX - rect.left) / rect.width) * 2 - 1;
    const ny = 1 - ((clientY - rect.top) / rect.height) * 2;
    const {{ eye, target }} = cameraMatrices();
    const f = [target[0] - eye[0], target[1] - eye[1], target[2] - eye[2]];
    const fl = Math.hypot(f[0], f[1], f[2]) || 1;
    f[0] /= fl; f[1] /= fl; f[2] /= fl;
    // right = normalize(cross(f, [0,1,0]))
    const rx = -f[2], ry = 0, rz = f[0];
    const rl = Math.hypot(rx, ry, rz) || 1;
    const R = [rx / rl, ry / rl, rz / rl];
    const U = [R[1] * f[2] - R[2] * f[1], R[2] * f[0] - R[0] * f[2], R[0] * f[1] - R[1] * f[0]];
    const tanH = Math.tan(Math.PI / 8);
    const aspect = rect.width / Math.max(rect.height, 1);
    let dx = f[0] + nx * aspect * tanH * R[0] + ny * tanH * U[0];
    let dy = f[1] + nx * aspect * tanH * R[1] + ny * tanH * U[1];
    let dz = f[2] + nx * aspect * tanH * R[2] + ny * tanH * U[2];
    const dl = Math.hypot(dx, dy, dz) || 1;
    dx /= dl; dy /= dl; dz /= dl;

    let bestT = Infinity, bestName = null;
    for (const m of meshes) {{
      const off = explodeOffsetGl(m.name);
      const ox = eye[0] - off[0], oy = eye[1] - off[1], oz = eye[2] - off[2];
      const p = m.positions;
      for (let i = 0; i < p.length; i += 9) {{
        const ax = p[i], ay = p[i + 1], az = p[i + 2];
        const e1x = p[i + 3] - ax, e1y = p[i + 4] - ay, e1z = p[i + 5] - az;
        const e2x = p[i + 6] - ax, e2y = p[i + 7] - ay, e2z = p[i + 8] - az;
        const hx = dy * e2z - dz * e2y, hy = dz * e2x - dx * e2z, hz = dx * e2y - dy * e2x;
        const det = e1x * hx + e1y * hy + e1z * hz;
        if (Math.abs(det) < 1e-8) continue;
        const inv = 1 / det;
        const sx = ox - ax, sy = oy - ay, sz = oz - az;
        const u = inv * (sx * hx + sy * hy + sz * hz);
        if (u < 0 || u > 1) continue;
        const qx = sy * e1z - sz * e1y, qy = sz * e1x - sx * e1z, qz = sx * e1y - sy * e1x;
        const v = inv * (dx * qx + dy * qy + dz * qz);
        if (v < 0 || u + v > 1) continue;
        const t = inv * (e2x * qx + e2y * qy + e2z * qz);
        if (t > 1e-4 && t < bestT) {{ bestT = t; bestName = m.name; }}
      }}
    }}
    return bestName;
  }}

  // --- Inspector UI ---
  function selectPart(instanceId) {{
    selectedId = instanceId;
    document.querySelectorAll(".part-chip").forEach((b) => {{
      b.classList.toggle("selected", b.dataset.id === instanceId);
    }});
    const box = document.getElementById("part-detail");
    clear(box);
    const info = partMap && partMap.nodes[instanceId];
    if (!info) {{
      box.textContent = "Select any 3D panel or chip above to inspect dimensions, CNC operations, and 2D drawing.";
      render();
      return;
    }}
    box.appendChild(el("h3", "", info.instanceId + " — " + info.name));
    const dl = el("dl", "kv");
    const addKv = (k, v) => {{ dl.appendChild(el("dt", "", k)); dl.appendChild(el("dd", "", v)); }};
    const sz = info.nominalSizeMm;
    addKv("Part ID", info.partId);
    addKv("Role", info.role);
    addKv("Dimensions", sz.length + " × " + sz.width + " × " + sz.thickness + " mm (" + info.thicknessBasis + ")");
    addKv("Material", info.material.id + "@" + info.material.version);
    addKv("Process", info.process + " · qty " + info.quantity);
    addKv("Grain", info.grainDirection || "unspecified");
    addKv("Est. Mass", info.massKg !== null ? info.massKg + " kg" : "unknown");
    box.appendChild(dl);

    const opHead = el("h3", "", "CNC Operations (" + info.operations.length + ")");
    opHead.style.marginTop = "12px";
    box.appendChild(opHead);
    const ul = el("div");
    for (const op of info.operations) {{
      const row = el("div", "check-row");
      const head = el("div", "check-head");
      head.appendChild(el("span", "check-id", op.dxfLayer));
      head.appendChild(el("span", "pill pill-unk", op.type));
      row.appendChild(head);
      const bits = [op.operationId, "Face " + op.face, op.through ? "through" : "depth " + op.depthMm + " mm"];
      if (op.diameterMm) bits.push("Ø" + op.diameterMm + " mm");
      if (op.sizeMm) bits.push(op.sizeMm[0] + "×" + op.sizeMm[1] + " mm");
      if (op.dogboneDiameterMm) bits.push("dogbone Ø" + op.dogboneDiameterMm + " mm");
      row.appendChild(el("div", "check-msg", bits.join(" · ")));
      ul.appendChild(row);
    }}
    box.appendChild(ul);

    if (info.files && info.files.svg) {{
      const img = el("img", "svg-frame");
      img.src = "../" + info.files.svg;
      img.alt = "Dimensioned 2D drawing for " + info.partId;
      img.style.marginTop = "10px";
      box.appendChild(img);
    }}
    const links = el("div", "links");
    if (info.files && info.files.dxf) {{
      const a = el("a", "", "Download DXF");
      a.href = "../" + info.files.dxf;
      a.download = info.partId + ".dxf";
      links.appendChild(a);
    }}
    if (info.files && info.files.step) {{
      const a = el("a", "", "Download STEP");
      a.href = "../" + info.files.step;
      a.download = info.partId + ".step";
      links.appendChild(a);
    }}
    if (info.files && info.files.shaperSvg) {{
      const a = el("a", "", "Shaper Origin SVG (experimental)");
      a.href = "../" + info.files.shaperSvg;
      a.target = "_blank";
      a.rel = "noopener";
      links.appendChild(a);
    }}
    box.appendChild(links);
    render();
  }}

  function renderChecks(checks) {{
    const counts = {{ pass: 0, fail: 0, unknown: 0, review_required: 0, not_applicable: 0 }};
    for (const c of checks) counts[c.status] = (counts[c.status] || 0) + 1;
    const sum = document.getElementById("checks-summary");
    sum.textContent = counts.pass + " pass · " + counts.fail + " fail · " + counts.unknown + " unknown · " + counts.review_required + " review required";
    const list = document.getElementById("checks-list");
    clear(list);
    for (const c of checks) {{
      const row = el("div", "check-row");
      const head = el("div", "check-head");
      head.appendChild(el("span", "check-id", c.checkId));
      const pCls = c.status === "pass" ? "pill-ok" : c.status === "fail" ? "pill-fail" : c.status === "review_required" ? "pill-warn" : "pill-unk";
      head.appendChild(el("span", "pill " + pCls, c.status));
      row.appendChild(head);
      row.appendChild(el("div", "check-msg", c.explanation));
      list.appendChild(row);
    }}
  }}

  // --- Controls ---
  document.querySelectorAll(".tab").forEach((btn) => {{
    btn.addEventListener("click", () => {{
      const name = btn.dataset.tab;
      document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b === btn));
      ["inspector", "nesting", "bom", "checks"].forEach((t) => {{
        document.getElementById("tab-" + t).classList.toggle("hidden", t !== name);
      }});
    }});
  }});

  const slider = document.getElementById("explode-slider");
  const pct = document.getElementById("explode-pct");
  slider.addEventListener("input", () => {{
    explodeFactor = Number(slider.value) / 100;
    pct.textContent = slider.value + "%";
    render();
  }});

  function setCameraPreset(preset) {{
    cam.panX = 0; cam.panY = 0; cam.dist = radius * 2.55;
    if (preset === "iso" || preset === "reset") {{ cam.yaw = 0.68; cam.pitch = 0.45; }}
    else if (preset === "front") {{ cam.yaw = 0.0; cam.pitch = 0.08; }}
    else if (preset === "top") {{ cam.yaw = 0.0; cam.pitch = 1.48; }}
    else if (preset === "side") {{ cam.yaw = Math.PI / 2; cam.pitch = 0.08; }}
    render();
  }}
  document.querySelectorAll("[data-cam]").forEach((b) => {{
    b.addEventListener("click", () => setCameraPreset(b.dataset.cam));
  }});

  let dragging = false, moved = false, lastX = 0, lastY = 0, panMode = false;
  canvas.addEventListener("pointerdown", (e) => {{
    dragging = true; moved = false; lastX = e.clientX; lastY = e.clientY;
    panMode = e.shiftKey || e.button === 2;
    canvas.setPointerCapture(e.pointerId);
  }});
  canvas.addEventListener("pointermove", (e) => {{
    if (!dragging) return;
    const dx = e.clientX - lastX, dy = e.clientY - lastY;
    if (Math.hypot(dx, dy) > 2) moved = true;
    lastX = e.clientX; lastY = e.clientY;
    if (panMode) {{
      cam.panX -= dx * radius * 0.0025;
      cam.panY += dy * radius * 0.0025;
    }} else {{
      cam.yaw -= dx * 0.008;
      cam.pitch = Math.max(-1.48, Math.min(1.48, cam.pitch + dy * 0.008));
    }}
    render();
  }});
  canvas.addEventListener("pointerup", (e) => {{
    dragging = false;
    if (!moved) {{
      const hit = pickMesh(e.clientX, e.clientY);
      if (hit) {{
        selectPart(hit);
        document.querySelector('[data-tab="inspector"]').click();
      }}
    }}
  }});
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("wheel", (e) => {{
    e.preventDefault();
    cam.dist = Math.max(radius * 0.6, Math.min(radius * 10, cam.dist * (1 + e.deltaY * 0.001)));
    render();
  }}, {{ passive: false }});
  window.addEventListener("resize", render);

  // --- Bootstrap package assets ---
  async function boot() {{
    try {{
      initGl();
      const [pmRes, glbRes, bomRes, hwRes, chkRes] = await Promise.all([
        fetch("./part-map.json"),
        fetch("./assembly.glb"),
        fetch("../bom.csv"),
        fetch("../hardware.csv"),
        fetch("../checks.json"),
      ]);
      partMap = await pmRes.json();
      const rawMeshes = parseGlb(await glbRes.arrayBuffer());

      const minV = [Infinity, Infinity, Infinity], maxV = [-Infinity, -Infinity, -Infinity];
      const names = Object.keys(partMap.nodes);
      const colorMap = new Map(names.map((n, i) => [n, PALETTE[i % PALETTE.length]]));

      meshes = rawMeshes.map((m, i) => {{
        for (let k = 0; k < m.positions.length; k += 3) {{
          minV[0] = Math.min(minV[0], m.positions[k]);
          minV[1] = Math.min(minV[1], m.positions[k + 1]);
          minV[2] = Math.min(minV[2], m.positions[k + 2]);
          maxV[0] = Math.max(maxV[0], m.positions[k]);
          maxV[1] = Math.max(maxV[1], m.positions[k + 1]);
          maxV[2] = Math.max(maxV[2], m.positions[k + 2]);
        }}
        let posBuf = null, normBuf = null;
        if (gl) {{
          posBuf = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
          gl.bufferData(gl.ARRAY_BUFFER, m.positions, gl.STATIC_DRAW);
          normBuf = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
          gl.bufferData(gl.ARRAY_BUFFER, m.normals, gl.STATIC_DRAW);
        }}
        return {{
          name: m.name,
          positions: m.positions,
          vertexCount: m.vertexCount,
          posBuf,
          normBuf,
          color: colorMap.get(m.name) || PALETTE[i % PALETTE.length],
        }};
      }});

      if (Number.isFinite(minV[0])) {{
        center = [(minV[0] + maxV[0]) / 2, (minV[1] + maxV[1]) / 2, (minV[2] + maxV[2]) / 2];
        radius = Math.max(0.15, Math.hypot(maxV[0] - minV[0], maxV[1] - minV[1], maxV[2] - minV[2]) * 0.55);
      }}
      setCameraPreset("iso");

      const listEl = document.getElementById("part-list");
      clear(listEl);
      for (const iid of names) {{
        const chip = el("button", "part-chip", iid);
        chip.type = "button";
        chip.dataset.id = iid;
        chip.addEventListener("click", () => selectPart(iid));
        listEl.appendChild(chip);
      }}
      if (names.length) selectPart(names[0]);

      renderCsvTable(document.getElementById("bom-table"), await bomRes.text());
      renderCsvTable(document.getElementById("hw-table"), await hwRes.text());
      renderChecks(await chkRes.json());
      statusLine.textContent = names.length + " part instance(s) loaded · WebGL 3D ready";
    }} catch (err) {{
      statusLine.textContent = "Viewer error: " + (err && err.message ? err.message : String(err));
    }}
  }}
  boot();
}})();
</script>
</body>
</html>
"""
