import { context2d, type Profiles, pattern, plywood, type View } from "./furnitureDrawing";
import type { Kit } from "./furnitureKit";

type Point2 = [number, number];
type Point3 = [number, number, number];

const blue = "#1649ef",
  navy = "#122951",
  cream = "#fffaf0",
  edge = "#844a21";
const mark = new Path2D(
  "M0 3 19 12.5V21Q19 22 20 22.5L27 26V34L16 39.5V32.5Q16 31.5 15 31L11.5 29.25Q10 28.5 10 30.25V45H0Z M24 15 48 3V45H38V30.25Q38 28.5 36.5 29.25L32 31.5V24Q32 23 31 22.5L24 19Z",
);
let fibre: HTMLCanvasElement | undefined;
function paper(g: CanvasRenderingContext2D) {
  if (!fibre) {
    fibre = document.createElement("canvas");
    fibre.width = fibre.height = 256;
    const ctx = context2d(fibre);
    let state = 15;
    const random = () => {
      state = (state * 16807) % 2147483647;
      return state / 2147483647;
    };
    for (let i = 0; i < 14500; i++) {
      ctx.fillStyle = random() > 0.5 ? "#542b0c1c" : "#fff7e33d";
      ctx.fillRect(256 * random(), 256 * random(), 0.4 + random() * 3, 0.25 + random());
    }
  }
  return pattern(g, fibre);
}

// Local box coordinates point right, toward the viewer, and up, in mm.
// Affine planes keep the book, shipping label and print registered as the
// camera rotates and the lid folds about the far long edge of the carton.
export function drawPackage(
  canvas: HTMLCanvasElement,
  kit: Kit,
  shape: Profiles,
  [az, el]: View,
  amount: number,
) {
  const cw = canvas.clientWidth,
    ch = canvas.clientHeight;
  if (!cw || !ch) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2.5);
  canvas.width = cw * dpr;
  canvas.height = ch * dpr;
  const g = context2d(canvas);
  const grain = plywood(g),
    kraft = paper(g);
  const { width, depth, height, divider } = kit;
  const w = width + 60,
    d = depth + 52,
    h = divider ? 98 : 83,
    t = 8;
  const ca = Math.cos(az),
    sa = Math.sin(az),
    ce = Math.cos(el),
    se = Math.sin(el);
  const angle = (amount * 1.93) / 100,
    sin = Math.sin(angle),
    cos = Math.cos(angle);
  const lid = (x: number, y: number): Point3 => [x, y * cos, h + y * sin];
  const project = ([x, y, z]: Point3): Point2 => [x * ca - y * sa, (x * sa + y * ca) * se - z * ce];
  const ends = [0, w]
    .flatMap((x): Point3[] => [[x, d, 0], [x, 0, 0], [x, d, h], lid(x, 0), lid(x, d)])
    .map(project);
  const xs = ends.map((p) => p[0]),
    ys = ends.map((p) => p[1]);
  const left = Math.min(...xs),
    right = Math.max(...xs),
    top = Math.min(...ys),
    bottom = Math.max(...ys);
  const scale = Math.min((cw * 0.94) / (right - left), (ch * 0.9) / (bottom - top));
  g.scale(dpr, dpr);
  g.translate(cw / 2, ch / 2);
  g.scale(scale, scale);
  g.translate(-(left + right) / 2, -(top + bottom) / 2);
  g.lineJoin = "round";
  const rect = (x: number, y: number, a: number, b: number, c: string | CanvasPattern) => {
    g.fillStyle = c;
    g.fillRect(x, y, a, b);
  };
  function plane(pos: (x: number, y: number) => Point3, draw: () => void) {
    const a = project(pos(0, 0)),
      b = project(pos(1, 0)),
      c = project(pos(0, 1));
    g.save();
    g.transform(b[0] - a[0], b[1] - a[1], c[0] - a[0], c[1] - a[1], ...a);
    draw();
    g.restore();
  }
  function stamp(
    text: string,
    x: number,
    y: number,
    size: number,
    color = navy,
    weight = 600,
    mono = false,
  ) {
    g.font = `${weight} ${size}px ${mono ? "'FK Plex',monospace" : "'FK Inter',sans-serif"}`;
    g.fillStyle = color;
    g.fillText(text, x, y);
  }
  function logo(x: number, y: number, s: number, color: string) {
    g.save();
    g.translate(x, y);
    g.scale(s / 48, s / 48);
    g.fillStyle = color;
    g.fill(mark);
    g.letterSpacing = "-3px";
    stamp("mycuts", 56, 40, 48, color, 810);
    g.restore();
  }
  function card(a: number, b: number, color: string) {
    rect(0, 0, a, b, color);
    rect(0, 0, a, b, kraft);
    g.strokeStyle = edge;
    g.lineWidth = 1.45;
    g.strokeRect(0, 0, a, b);
    rect(1, 1, a - 2, 2, "#fff5d685");
  }
  function line(points: Point2[], color = navy, size = 2, fill?: string) {
    g.beginPath();
    for (const [i, [x, y]] of points.entries()) {
      if (i) g.lineTo(x, y);
      else g.moveTo(x, y);
    }
    if (fill) {
      g.fillStyle = fill;
      g.fill();
      g.closePath();
    }
    g.lineWidth = size;
    g.strokeStyle = color;
    g.stroke();
  }
  function stripes(x: number, y: number, len: number, color: string) {
    for (let u = 0; u < len - 10; u += 9)
      line(
        [
          [x + u, y + 12],
          [x + u + 7, y],
        ],
        color,
        3.5,
      );
  }
  // Small line illustration printed on the lid and on the cover.
  function riser(x: number, y: number, s: number, ink: string, bg: string) {
    g.save();
    g.translate(x, y);
    g.scale(s, s);
    for (const dx of divider ? [12, 105, 198] : [12, 198]) {
      const dy = 0.2 * dx;
      line(
        [
          [dx, 58 + dy],
          [dx + 55, 35 + dy],
          [dx + 55, 77 + dy],
          [dx, 100 + dy],
        ],
        ink,
        2,
        bg,
      );
      line(
        [
          [dx, 58 + dy],
          [dx + 5, 59 + dy],
          [dx + 5, 101 + dy],
          [dx, 100 + dy],
        ],
        ink,
        2,
        bg,
      );
      g.setLineDash([4, 4]);
      line(
        [
          [dx + 22, 51 + dy],
          [dx + 22, 2 + dy],
        ],
        ink,
        1.5,
      );
      g.setLineDash([]);
    }
    line(
      [
        [0, 0],
        [220, 44],
        [280, 19],
        [280, 26],
        [220, 51],
        [0, 7],
      ],
      ink,
      2,
      bg,
    );
    line(
      [
        [0, 0],
        [60, -25],
        [280, 19],
        [220, 44],
      ],
      ink,
      2,
      bg,
    );
    for (const dx of divider ? [12, 105, 198] : [12, 198]) {
      for (const a of [11, 37])
        line(
          [
            [dx + a, dx * 0.2 - a * 0.416],
            [dx + a + 10, dx * 0.2 - a * 0.416 - 4],
          ],
          ink,
          3,
        );
    }
    g.restore();
  }
  function label(x: number, y: number, s: number) {
    g.save();
    g.translate(x, y);
    g.scale(s, s);
    rect(0, 0, 214, 61, cream);
    stamp(`MC   /   RISER   ${width}`, 9, 17, 12, navy, 500, true);
    for (let i = 0; i < 65; i++) rect(9 + 3 * i, 25, 1 + ((i * 5) % 7) * 0.31, 26, navy);
    g.restore();
  }
  function printLid(inside: boolean) {
    card(w, d, inside ? "#d9a46d" : "#ce925c");
    const tone = inside ? navy : cream;
    if (!inside) rect(0, 0, w * 0.54, d, blue);
    const s = Math.min(w / 850, d / 260);
    g.save();
    g.translate(w * 0.075, d * 0.5);
    g.scale(s, s);
    logo(0, -62, 80, tone);
    stamp("MONITOR RISER", 3, 63, 21, tone, 600, true);
    stamp(`${width} × ${depth} × ${height} MM`, 3, 91, 16, tone, 500, true);
    g.restore();
    if (inside) {
      riser(w * 0.59, d * 0.5 - 55 * s, s, navy, "#deb07e");
      stripes(w * 0.075, d * 0.11, 61 * s, navy);
    } else {
      label(w * 0.65, d * 0.33, 1.13 * s);
      stripes(w * 0.65, d * 0.33 + 94 * s, 110 * s, navy);
    }
    rect(0, d - 5, w, 4, "#71350548");
    rect(0, 0, w, 4, "#fff5d666");
    for (let i = 0; i < w; i += 5) rect(i, d - 4, 1, 3, "#73360966");
  }
  const topView = cos * ca * se - sin * ce >= 0;
  // Soft contact shadow, followed by the interior and the hinged lid.
  g.save();
  g.shadowColor = "#13284b59";
  g.shadowBlur = 22 * dpr;
  g.shadowOffsetY = 11 * dpr;
  plane(
    (x, y) => [x, y, 0],
    () => rect(0, 0, w, d, "#49321c"),
  );
  g.restore();
  if (!topView)
    plane(
      (x, y) => lid(x, d - y),
      () => printLid(true),
    );
  plane(
    (x, y) => [x, 0, h - y],
    () => card(w, h, "#a36839"),
  );
  plane(
    (x, y) => [x, y, 0],
    () => card(w, d, "#885322"),
  );
  const far = sa >= 0 ? 0 : w,
    near = w - far;
  plane(
    (u, v) => [far, u, h - v],
    () => card(d, h, "#9a6334"),
  );
  // The routed deck matches the plan, including the optional notch and all slots.
  const board = h - 32;
  for (let z = board - 22; z <= board; z++) {
    plane(
      (x, y) => [w / 2 + x, d / 2 - y, z],
      () => {
        g.fillStyle = z === board ? grain : ["#a56831", "#81451d", "#f9d59c"][z % 3];
        g.fill(shape.deck, "evenodd");
        if (z === board) {
          g.strokeStyle = "#824518";
          g.lineWidth = 1.3;
          g.stroke(shape.deck);
        }
      },
    );
  }
  plane(
    (x, y) => [x, y, board + 1],
    () => {
      for (const u of [12, w - 30]) {
        rect(u, 9, 18, d - 18, "#ffe9c5");
        rect(u, 9, 18, d - 18, kraft);
        rect(u, 9, 2, d - 18, "#69361366");
      }
      for (const u of [w * 0.16, w * 0.84]) {
        const strip = w * 0.045;
        rect(u - strip / 2, 24, strip + 4, d - 43, "#59382242");
        rect(u - strip / 2, 20, strip, d - 40, blue);
        rect(u - strip / 2 + 3, 20, 1, d - 40, "#fff6");
        rect(u - strip / 2, 22, strip, 6, "#0b1f8640");
        rect(u - strip / 2, d - 30, strip, 6, "#0b1f8640");
        g.save();
        g.translate(u, d * 0.55);
        g.rotate(-Math.PI / 2);
        logo(-strip * 1.5, -strip * 0.34, strip * 0.7, cream);
        g.restore();
      }
      const scale = Math.min(width / 830, depth / 230);
      g.save();
      g.translate(w * 0.5, d * 0.5);
      g.scale(scale, scale);
      // Two slotted test pieces on the left.
      g.save();
      g.translate(-244, -62);
      g.rotate(-0.06);
      for (const [x, y, a, b] of [
        [0, 0, 136, 55],
        [47, 77, 51, 44],
        [65, 65, 15, 18],
      ]) {
        rect(x + 3, y + 8, a, b, "#53240953");
        rect(x, y + 5, a, b, edge);
        rect(x, y, a, b, "#ffdb9e");
        rect(x, y, a, b, kraft);
      }
      for (let i = 0; i < 4; i++) {
        rect(13 + i * 30, 13, 15, 29, "#804217");
        rect(13 + i * 30, 13, 15, 5, "#381807");
      }
      g.restore();
      // Folded field manual.
      g.save();
      g.rotate(0.095);
      rect(-77, -84, 171, 192, "#5c320c45");
      rect(-84, -94, 168, 191, navy);
      rect(-83, -95, 168, 189, cream);
      rect(-84, -97, 168, 187, blue);
      rect(-79, -97, 1.5, 187, "#fff6");
      logo(-66, -82, 14, cream);
      stamp("Assembly", -65, -35, 25, cream, 660);
      stamp("guide", -65, -10, 25, cream, 660);
      riser(-64, 17, 0.44, cream, blue);
      g.restore();
      // A sealed bottle of wood glue, resting lengthwise beside the guide.
      g.save();
      g.translate(171, 0);
      g.rotate(-0.115);
      const bottle = new Path2D(
        "M-29 76V-24Q-29-38 -13-44V-54H13V-44Q29-38 29-24V76Q29 84 20 84H-20Q-29 84-29 76Z",
      );
      const shade = g.createLinearGradient(-29, 0, 29, 0);
      shade.addColorStop(0, "#d5cdb6");
      shade.addColorStop(0.38, "#fffdf8");
      shade.addColorStop(1, "#d9d0c7");
      g.save();
      g.translate(6, 8);
      g.fillStyle = "#64380c4d";
      g.fill(bottle);
      g.restore();
      g.fillStyle = shade;
      g.fill(bottle);
      rect(-16, -66, 32, 16, navy);
      line(
        [
          [-11, -66],
          [-4, -94],
          [4, -94],
          [11, -66],
        ],
        blue,
        1,
        blue,
      );
      rect(-29, -11, 58, 73, blue);
      rect(-29, -11, 7, 73, "#07298188");
      stamp("Wood", -22, 18, 15, cream, 740);
      stamp("glue", -22, 35, 15, cream, 740);
      g.restore();
      g.restore();
    },
  );
  for (const x of [0, w - t])
    plane(
      (u, v) => [x + u, v, h],
      () => card(t, d, "#efc697"),
    );
  plane(
    (u, v) => [near, sa >= 0 ? d - u : u, h - v],
    () => {
      card(d, h, "#af6c37");
      label(d * 0.13, h * 0.18, Math.min((d * 0.74) / 214, 0.91));
    },
  );
  plane(
    (u, v) => [u, d, h - v],
    () => {
      card(w, h, "#d29a62");
      logo(26, h * 0.27, h * 0.42, navy);
      const f = Math.min(w / 900, 1);
      rect(w * 0.42, 0, w * 0.16, h, blue);
      g.save();
      g.translate(w / 2, h / 2);
      g.scale(f, f);
      stamp("KIT  01 / 01", -54, 7, 15, cream, 500, true);
      g.restore();
      stripes(w * 0.87, h * 0.41, w * 0.095, navy);
    },
  );
  plane(
    (x, y) => [x, d - t + y, h],
    () => card(w, t, "#f5cf98"),
  );
  if (topView) plane(lid, () => printLid(false));
}
