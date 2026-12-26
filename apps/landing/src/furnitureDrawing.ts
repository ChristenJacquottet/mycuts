import { clamp, type Kit, specs } from "./furnitureKit";

/** Camera angle around the kit, then above it, in radians. */
export type View = [azimuth: number, elevation: number];
type Point2 = [number, number];
type Point3 = [number, number, number];
type Placement = (i: number, j: number, layer: number) => Point3;

// The riser.monitor.v1 joint centers and board sizes in mm. Rounded profiles
// illustrate the joinery. The manufacturing package includes cutter reliefs.
export function profiles(kit: Kit) {
  const { width: w, depth: d, height: h, divider, notch } = kit;
  const { railWidth, railHeight } = specs(kit);
  const a = w / 2,
    b = d / 2,
    x = railWidth / 2 - 9;
  const tab = clamp((d - 90) * 0.35, 24, 44),
    rTab = clamp(railHeight - 18, 20, 42);
  const y1 = 24 - b,
    y2 = b - 64 - tab,
    railY = b - 41,
    z = h - 18,
    z0 = z - railHeight,
    mid = z - railHeight / 2;
  const deck = new Path2D(),
    rail = new Path2D(),
    leg = new Path2D(),
    center = new Path2D();
  const notchWidth = Math.min(140, (railWidth - 36) * 0.35);
  deck.moveTo(-a + 15, b);
  if (notch) {
    deck.lineTo(-notchWidth / 2, b);
    deck.arcTo(-notchWidth / 2, b - 24, 0, b - 24, 10);
    deck.arcTo(notchWidth / 2, b - 24, notchWidth / 2, b, 10);
    deck.lineTo(notchWidth / 2, b);
  }
  deck.arcTo(a, b, a, -b, 15);
  deck.arcTo(a, -b, -a, -b, 15);
  deck.arcTo(-a, -b, -a, b, 15);
  deck.arcTo(-a, b, a, b, 15);
  deck.closePath();
  const supports = divider ? [-x, 0, x] : [-x, x];
  for (const pos of supports)
    for (const y of [y1, y2]) deck.roundRect(pos - 9.1, y - 0.1, 18.2, tab + 0.2, 2);
  rail.rect(9 - x, z0, 2 * x - 18, railHeight);
  for (const pos of [-x, x]) rail.rect(pos - 9, mid - rTab / 2, 18, rTab);
  if (divider) rail.roundRect(-9.1, mid - rTab / 2 - 0.1, 18.2, rTab + 0.2, 2);
  leg.rect(0, -b, z, d);
  leg.roundRect(mid - rTab / 2 - 0.1, railY - 9.1, rTab + 0.2, 18.2, 2);
  leg.roundRect(0, 45 - b, Math.min(10, z * 0.12), d - 90, [0, 5, 5, 0]);
  center.rect(0, -b, z, d - 50);
  center.rect(mid - rTab / 2, b - 50, rTab, 18);
  for (const p of [leg, center]) for (const y of [y1, y2]) p.rect(z, y, 18, tab);
  return { a, b, h, x, supports, railY, y1, y2, tab, rail, deck, leg, center };
}

export type Profiles = ReturnType<typeof profiles>;

/** Every browser that runs this page has a 2D canvas, so a missing one is a bug. */
export function context2d(canvas: HTMLCanvasElement): CanvasRenderingContext2D {
  const g = canvas.getContext("2d");
  if (!g) throw new Error("This canvas already has another kind of context.");
  return g;
}

export function pattern(g: CanvasRenderingContext2D, tile: HTMLCanvasElement): CanvasPattern {
  const made = g.createPattern(tile, "repeat");
  if (!made) throw new Error("The pattern tile is empty.");
  return made;
}

let grain: HTMLCanvasElement | undefined;
export function plywood(g: CanvasRenderingContext2D) {
  if (!grain) {
    grain = document.createElement("canvas");
    grain.width = 1240;
    grain.height = 540;
    const ctx = context2d(grain);
    let seed = 714;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return seed / 2147483647;
    };
    ctx.fillStyle = "#eebd84";
    ctx.fillRect(0, 0, 1240, 540);
    for (let i = 0; i < 2800; i++) {
      const y = rand() * 580 - 20;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.bezierCurveTo(
        420,
        y + 14 * Math.sin(y / 44),
        650,
        y - 18 * Math.cos(y / 30),
        1240,
        y + 10 * rand(),
      );
      ctx.lineWidth = 0.25 + rand() * 1.85;
      ctx.strokeStyle = rand() < 0.42 ? "#76350a1a" : "#fff5de36";
      ctx.stroke();
    }
    for (let i = 0; i < 35000; i++) {
      ctx.fillStyle = rand() < 0.5 ? "#71330c1c" : "#fff6de36";
      ctx.fillRect(rand() * 1240, rand() * 540, rand() * 4, 0.7);
    }
  }
  const pat = pattern(g, grain);
  pat.setTransform(new DOMMatrix().translate(-620, -270));
  return pat;
}

export function draw(canvas: HTMLCanvasElement, shape: Profiles, [az, el]: View, amount: number) {
  const { a, b, h, x, supports, railY, y1, y2, tab, rail, deck, leg, center } = shape;
  const w = canvas.clientWidth,
    hh = canvas.clientHeight;
  if (!w || !hh) return;
  const ratio = Math.min(window.devicePixelRatio || 1, 2.5);
  canvas.width = w * ratio;
  canvas.height = hh * ratio;
  const g = context2d(canvas);
  g.scale(ratio, ratio);
  const pat = plywood(g);
  const sa = Math.sin(az),
    ca = Math.cos(az),
    se = Math.sin(el),
    ce = Math.cos(el);
  const k = amount / 100;
  const lift = k * Math.min(215, a * 0.54);
  const out = k * Math.min(89, a * 0.22),
    slide = k * 65;
  const top = h + lift;
  // Orthographic camera. Use the projected extents to fit every size and angle.
  const spanX = Math.max(a, x + out + 9);
  const spanY = b + slide;
  const halfX = spanX * Math.abs(ca) + spanY * Math.abs(sa);
  const halfY = (spanX * Math.abs(sa) + spanY * Math.abs(ca)) * se + (ce * top) / 2;
  const pad = w < 480 ? 23 : 37;
  const scale = Math.min((w - 1.75 * pad) / (2 * halfX), (hh - 1.55 * pad) / (2 * halfY));
  const project = (X: number, Y: number, Z: number): Point2 => [
    w / 2 + scale * (ca * X + sa * Y),
    hh / 2 + scale * ((sa * X - ca * Y) * se - ce * (Z - top / 2)),
  ];
  const depth = ([X, Y, Z]: Point3) => (sa * X - ca * Y) * ce + Z * se;
  function line(A: Point2, B: Point2) {
    g.beginPath();
    g.moveTo(...A);
    g.lineTo(...B);
    g.stroke();
  }
  function board(path: Path2D, pos: Placement, shade?: string, shadow = false) {
    const reverse = depth(pos(0, 0, 0)) > depth(pos(0, 0, 18));
    const pt = (i: number, j: number, l: number) => {
      const q = pos(i, j, l);
      if (shadow) q[2] = -6;
      return project(...q);
    };
    for (let i = 0; i <= 18; i++) {
      const layer = reverse ? 18 - i : i;
      const A = pt(0, 0, layer),
        B = pt(1, 0, layer),
        C = pt(0, 1, layer);
      g.save();
      g.transform(B[0] - A[0], B[1] - A[1], C[0] - A[0], C[1] - A[1], ...A);
      g.lineWidth = 1.6;
      g.strokeStyle = "#61340f";
      g.fillStyle = shadow
        ? "#14294a45"
        : i === 18
          ? pat
          : ["#693007", "#c18142", "#ffe1ab"][layer % 3];
      if (!shadow && (i === 0 || i === 18)) g.stroke(path);
      g.fill(path, "evenodd");
      if (i === 18 && shade) {
        g.fillStyle = shade;
        g.fill(path, "evenodd");
      }
      g.restore();
      if (shadow) return;
    }
  }
  const deckPos: Placement = (X, Y, l) => [X, Y, top - 18 + l];
  const railPos: Placement = (X, Z, l) => [X, railY + slide - 9 + l, Z];
  const supportPos =
    (s: number): Placement =>
    (Z, Y, l) => [s + Math.sign(s) * out + l - 9, Y - slide, Z];
  g.save();
  g.filter = `blur(${Math.max(3, Math.round(14 * scale * ratio))}px)`;
  board(deck, deckPos, undefined, true);
  for (const s of supports) board(s ? leg : center, supportPos(s), undefined, true);
  g.restore();
  g.save();
  g.setLineDash([4, 4]);
  g.strokeStyle = "#1753d5a8";
  if (k > 0)
    for (const s of supports) {
      for (const y of [y1, y2])
        line(project(s, y + tab / 2, top - 18), project(...supportPos(s)(h, y + tab / 2, 9)));
      line(project(...railPos(s, h / 2, 9)), project(...supportPos(s)(h / 2, railY, 9)));
    }
  g.restore();
  const back = () => board(rail, railPos, "#67300549");
  if (ca >= 0) back();
  for (const s of [...supports].sort((a, b) => (a - b) * sa))
    board(s ? leg : center, supportPos(s), "#813c1129");
  if (ca < 0) back();
  board(deck, deckPos);
  function dim(A: Point2, B: Point2, text: string, delta: number) {
    const dx = B[0] - A[0],
      dy = B[1] - A[1],
      len = Math.hypot(dx, dy);
    const offset = (pt: Point2): Point2 => [pt[0] + (delta * dy) / len, pt[1] - (delta * dx) / len];
    if (len < (w < 480 ? 36 : 62)) return;
    const P = offset(A),
      Q = offset(B);
    g.strokeStyle = "#174bd2";
    g.lineWidth = 0.8;
    line(A, P);
    line(B, Q);
    line(P, Q);
    for (const [X, Y] of [P, Q]) line([X - 3, Y + 3], [X + 3, Y - 3]);
    g.save();
    g.translate((P[0] + Q[0]) / 2, (P[1] + Q[1]) / 2);
    g.rotate(Math.atan(dy / dx));
    g.font = `500 ${clamp(w * 0.021, 10, 14)}px 'FK Plex', monospace`;
    g.textAlign = "center";
    g.textBaseline = "middle";
    const width = g.measureText(text).width + 11;
    g.fillStyle = "#eff6ff";
    g.fillRect(-width / 2, -9, width, 18);
    g.fillStyle = "#1344c5";
    g.fillText(text, 0, 0);
    g.restore();
  }
  const side = ca < 0 ? -1 : 1,
    end = sa < 0 ? -1 : 1;
  const rear = project(end * a, side * b, top);
  dim(project(-end * a, side * b, top), rear, `${2 * a} mm`, side * end * pad * 0.67);
  dim(rear, project(end * a, -side * b, top), `${2 * b} mm`, side * end * pad * 0.67);
}
