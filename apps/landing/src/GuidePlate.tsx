import { type ReactNode, useId } from "react";
import type { Kit } from "./furnitureKit";

type Point = [number, number];
type Slot = [x: number, from: number, to: number];
type Project = (x: number, y: number, z: number) => Point;

const I = "#14264b",
  B = "#1649f4",
  T = "#f9efdc",
  F = "#f0dfc0",
  S = "#e4cda6",
  E = "#d2b484";

// 2.5D projection: x = width, y = depth, z = height
const mk =
  (ox: number, oy: number, s: number): Project =>
  (x, y, z) => [
    +(ox + s * (0.95 * x + 0.55 * y)).toFixed(1),
    +(oy + s * (0.2 * x - 0.36 * y - z)).toFixed(1),
  ];
const poly = (a: Point[]) => `M${a.join("L")}Z`;
const supports = (k: Kit): Slot[] => [
  [26, 22, 42],
  [26, 70, 90],
  [296, 22, 42],
  [296, 70, 90],
  ...(k.divider
    ? ([
        [161, 22, 38],
        [161, 66, 82],
      ] satisfies Slot[])
    : []),
];

// Extrudes a counter-clockwise profile along x or y, drawing visible faces only
type SolidProps = {
  p: Project;
  ax: "x" | "y";
  at: number;
  th: number;
  pts: Point[];
  holes?: [number, number, number, number, string][];
};

function Solid({ p, ax, at, th, pts, holes = [] }: SolidProps) {
  const X = ax === "x";
  const q = (a: number, b: number, k?: number) =>
    X ? p(at + (k ? 0 : th), a, b) : p(a, at + (k ? th : 0), b);
  const sides = pts
    .map((v, i): [Point, Point] => [v, pts[(i + 1) % pts.length]])
    .filter(([v, w]) => {
      const a = q(...v),
        b = q(...w),
        c = q(...w, 1);
      return (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0.5;
    })
    .sort((m, n) => (X ? -1 : 1) * (m[0][0] + m[1][0] - n[0][0] - n[1][0]));
  return (
    <g>
      {sides.map(([v, w], i) => (
        <path
          key={i}
          fill={v[1] === w[1] ? T : E}
          d={poly([q(...v), q(...w), q(...w, 1), q(...v, 1)])}
        />
      ))}
      <path d={poly(pts.map((v) => q(...v)))} fill={X ? S : F} />
      {holes.map(([a, b, c, d, f], i) => (
        <path key={i} fill={f} d={poly([q(a, c), q(b, c), q(b, d), q(a, d)])} />
      ))}
    </g>
  );
}

const Leg = ({ p, x, seat }: { p: Project; x: number; seat?: boolean }) => (
  <Solid
    p={p}
    ax="x"
    at={x}
    th={8}
    holes={[[92, 100, 24, 38, seat ? E : I]]}
    pts={[
      [6, 0],
      [114, 0],
      [114, 62],
      [90, 62],
      [90, 70],
      [70, 70],
      [70, 62],
      [42, 62],
      [42, 70],
      [22, 70],
      [22, 62],
      [6, 62],
    ]}
  />
);

const Rail = ({ p, k, seat }: { p: Project; k: Kit; seat?: boolean }) => {
  const l = seat ? 34 : 26;
  return (
    <Solid
      p={p}
      ax="y"
      at={92}
      th={8}
      holes={k.divider ? [[161, 169, 26, 36, I]] : []}
      pts={[
        [34, 16],
        [296, 16],
        [296, 24],
        [304, 24],
        [304, 38],
        [296, 38],
        [296, 46],
        [34, 46],
        [34, 38],
        [l, 38],
        [l, 24],
        [34, 24],
      ]}
    />
  );
};

const Divider = ({ p, dy = 0, seat }: { p: Project; dy?: number; seat?: boolean }) => {
  const r = seat ? 92 : 100;
  const outline: Point[] = [
    [10, 0],
    [92, 0],
    [92, 26],
    [r, 26],
    [r, 36],
    [92, 36],
    [92, 62],
    [82, 62],
    [82, 70],
    [66, 70],
    [66, 62],
    [38, 62],
    [38, 70],
    [22, 70],
    [22, 62],
    [10, 62],
  ];
  return <Solid p={p} ax="x" at={161} th={8} pts={outline.map(([a, b]): Point => [a + dy, b])} />;
};

function Deck({ p, z, k, seat }: { p: Project; z: number; k: Kit; seat?: boolean }) {
  const d = (h: number) => {
    const q = (x: number, y: number) => p(x, y, h);
    const notch = k.notch
      ? `L${q(190, 120)}L${q(190, 105)}Q${q(190, 100)} ${q(185, 100)}L${q(145, 100)}Q${q(140, 100)} ${q(140, 105)}L${q(140, 120)}`
      : "";
    return `M${q(14, 0)}L${q(316, 0)}Q${q(330, 0)} ${q(330, 14)}L${q(330, 106)}Q${q(330, 120)} ${q(316, 120)}${notch}L${q(14, 120)}Q${q(0, 120)} ${q(0, 106)}L${q(0, 14)}Q${q(0, 0)} ${q(14, 0)}Z`;
  };
  const hs = [0, 1, 2, 3, 4, 5, 6, 7, 8];
  return (
    <g>
      {hs.map((h) => (
        <path key={h} d={d(z + h)} fill={E} strokeWidth="2" />
      ))}
      {hs.map((h) => (
        <path key={h} d={d(z + h)} fill={E} stroke="none" />
      ))}
      <path d={d(z + 8)} fill={T} />
      {supports(k).map(([x, a, b]) => (
        <path
          key={`${x}-${a}`}
          fill={seat ? E : I}
          d={poly([p(x, a, z + 8), p(x + 8, a, z + 8), p(x + 8, b, z + 8), p(x, b, z + 8)])}
        />
      ))}
    </g>
  );
}

const Base = ({ p, k }: { p: Project; k: Kit }) => (
  <>
    <Leg p={p} x={26} seat />
    <Rail p={p} k={k} seat />
    {k.divider && <Divider p={p} seat />}
    <Leg p={p} x={296} seat />
  </>
);

const Dash = ({ a, b }: { a: Point; b: Point }) => (
  <path d={`M${a}L${b}`} stroke={B} strokeWidth="1.5" strokeDasharray="4 3" fill="none" />
);

const Arrow = ({ a, b }: { a: Point; b: Point }) => {
  const x = b[0] - a[0],
    y = b[1] - a[1],
    l = Math.hypot(x, y);
  return (
    <path
      transform={`translate(${a}) rotate(${(Math.atan2(y, x) * 180) / Math.PI})`}
      d={`M0 -2.5H${l - 12}V-8L${l} 0L${l - 12} 8V2.5H0Z`}
      fill={B}
      stroke="none"
    />
  );
};

type TxtProps = {
  x?: number;
  y?: number;
  c?: string;
  a?: "start" | "middle";
  children: ReactNode;
};

const Txt = ({ x = 0, y = 0, c = I, a = "middle", children }: TxtProps) => (
  <text x={x} y={y} fill={c} textAnchor={a} fontSize="12" fontWeight="600" stroke="none">
    {children}
  </text>
);

const Tag = ({ at, t }: { at: Point; t: string }) => (
  <g transform={`translate(${at})`}>
    <circle r="9" fill="#fff" />
    <Txt y={4}>{t}</Txt>
  </g>
);

type LensProps = { id: string; x: number; y: number; r: number; children: ReactNode };

const Lens = ({ id, x, y, r, children }: LensProps) => (
  <g>
    <clipPath id={id}>
      <circle cx={x} cy={y} r={r} />
    </clipPath>
    <circle cx={x} cy={y} r={r} fill="#fff" stroke="none" />
    <g clipPath={`url(#${id})`}>{children}</g>
    <circle cx={x} cy={y} r={r} fill="none" stroke={B} strokeWidth="2" />
  </g>
);

// Clearance per side in mm, and how much wider the drawing shows it.
const couponSlots: [string, number][] = [
  ["0", 0],
  ["0.05", 3],
  ["0.1", 6],
  ["0.2", 11],
];

function Coupon({ id }: { id: string }) {
  const p = mk(30, 148, 1.15);
  return (
    <>
      <Solid
        p={p}
        ax="y"
        at={0}
        th={70}
        pts={[
          [0, 0],
          [400, 0],
          [400, 14],
          [0, 14],
        ]}
      />
      {couponSlots.map(([t, c], i) => {
        const x = 50 + i * 100,
          on = i === 2,
          [lx, ly] = p(x, 0, 0);
        const l = x - 20 - c,
          r = x + 20 + c,
          f = 25 - c,
          b = 45 + c;
        return (
          <g key={t}>
            <path
              d={poly([p(l, f, 14), p(r, f, 14), p(r, b, 14), p(l, b, 14)])}
              fill={on ? B : I}
            />
            {on && (
              <rect x={lx - 20} y={ly + 11} width="40" height="18" rx="9" fill={B} stroke="none" />
            )}
            <Txt x={lx} y={ly + 24} c={on ? "#fff" : I}>
              {t}
            </Txt>
          </g>
        );
      })}
      <Dash a={p(230, 25, 44)} b={p(230, 25, 14)} />
      <Dash a={p(270, 25, 44)} b={p(270, 25, 14)} />
      <Solid
        p={p}
        ax="y"
        at={25}
        th={20}
        pts={[
          [230, 44],
          [270, 44],
          [270, 58],
          [288, 58],
          [288, 108],
          [212, 108],
          [212, 58],
          [230, 58],
        ]}
      />
      <Arrow a={p(196, 25, 100)} b={p(196, 25, 56)} />
      <path d="M357 181L411 123" stroke={B} />
      <Lens id={id} x={452} y={84} r={56}>
        <path d="M380 80H428V120H380ZM476 80H530V120H476Z" fill={S} />
        <path d="M406 20H498V80H470V114H434V80H406Z" fill={T} />
        <path d="M428 80H434V114H428ZM470 80H476V114H470Z" fill={B} stroke="none" />
        <Arrow a={[452, 38]} b={[452, 70]} />
        <Txt x={412} y={104} c={B}>
          0.1
        </Txt>
        <Txt x={492} y={104} c={B}>
          0.1
        </Txt>
      </Lens>
      <Txt x={30} y={244} a="start">
        mm per side
      </Txt>
    </>
  );
}

function DryFit({ k, id }: { k: Kit; id: string }) {
  const p = mk(56, 158, 1.1),
    m = mk(312, 188, 2),
    [sx, sy] = p(-18, 96, 31);
  return (
    <>
      <Leg p={p} x={-26} />
      <Dash a={p(-18, 96, 31)} b={p(26, 96, 31)} />
      <Rail p={p} k={k} />
      {k.divider && (
        <>
          <Dash a={p(165, 38, 31)} b={p(165, 92, 31)} />
          <Divider p={p} dy={-62} />
          <Arrow a={p(192, -60, 0)} b={p(192, 4, 0)} />
          <Tag at={p(169, -12, 28)} t="D" />
        </>
      )}
      <Dash a={p(304, 96, 31)} b={p(360, 96, 31)} />
      <Leg p={p} x={360} />
      <Arrow a={p(-14, -14, 0)} b={p(32, -14, 0)} />
      <Arrow a={p(356, -14, 0)} b={p(310, -14, 0)} />
      <Tag at={p(-18, 45, 30)} t="B" />
      <Tag at={p(368, 55, 30)} t="B" />
      <Tag at={p(235, 92, 31)} t="C" />
      <circle cx={sx} cy={sy} r="15" fill="none" stroke={B} />
      <path d="M108 75L411 47" stroke={B} />
      <Lens id={id} x={452} y={64} r={44}>
        <Leg p={m} x={2} />
        <Dash a={m(10, 96, 31)} b={m(26, 96, 31)} />
        <Rail p={m} k={k} />
      </Lens>
    </>
  );
}

export function Blueprint({ kit }: { kit: Kit }) {
  return (
    <svg viewBox="24 0 487 280" stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
      <Lower k={kit} schematic />
    </svg>
  );
}
function Lower({ k, schematic = false }: { k: Kit; schematic?: boolean }) {
  const p = mk(71, 202, 1.05),
    s = supports(k);
  return (
    <>
      <Base p={p} k={k} />
      {s.map(([x, a, b]) => (
        <Dash key={`${x}-${a}`} a={p(x + 4, (a + b) / 2, 70)} b={p(x + 4, (a + b) / 2, 126)} />
      ))}
      <Deck p={p} z={126} k={k} />
      {!schematic && (
        <>
          <Arrow a={[48, 92]} b={[48, 150]} />
          <Arrow a={[492, 118]} b={[492, 176]} />
          <Tag at={p(235, 60, 134)} t="A" />
          <Tag at={p(34, 45, 30)} t="B" />
          <Tag at={p(304, 60, 30)} t="B" />
          <Tag at={p(205, 92, 31)} t="C" />
          {k.divider && <Tag at={p(169, 50, 28)} t="D" />}
          <Txt x={28} y={254} a="start">
            {s.length} tabs, {s.length} slots
          </Txt>
        </>
      )}
    </>
  );
}

function Glue({ k, id }: { k: Kit; id: string }) {
  const p = mk(172, 160, 0.92),
    a = mk(-70, 282, 2.8),
    b = mk(-102, 365, 2.5);
  const bead = { stroke: B, strokeWidth: 5, strokeLinecap: "round" } as const;
  return (
    <>
      <Base p={p} k={k} />
      <Deck p={p} z={62} k={k} seat />
      <Lens id={`${id}a`} x={70} y={70} r={52}>
        <Leg p={a} x={26} />
        <path d={`M${a(34, 25, 65)}L${a(34, 39, 65)}`} {...bead} />
        <path
          transform="translate(74 72) rotate(24)"
          d="M-2.5 0H2.5L8 -24H14V-80H-14V-24H-8Z"
          fill="#fff"
        />
      </Lens>
      <Lens id={`${id}b`} x={70} y={210} r={52}>
        <Leg p={b} x={2} />
        <Dash a={b(10, 96, 31)} b={b(26, 96, 31)} />
        <Rail p={b} k={k} />
        <path d={`M${b(30, 92, 27)}L${b(30, 92, 35)}`} {...bead} />
        <path
          transform={`translate(${b(28, 92, 44)})`}
          d="M0 -8C4 -2 5 0 5 3A5 5 0 0 1 -5 3C-5 0 -4 -2 0 -8Z"
          fill={B}
          stroke="none"
        />
      </Lens>
      <Txt x={70} y={144}>
        wood glue
      </Txt>
      <Arrow a={[132, 140]} b={[176, 140]} />
      <circle cx="486" cy="58" r="14" fill={B} stroke="none" />
      <path
        d="M479 58L484 63L493 53"
        fill="none"
        stroke="#fff"
        strokeWidth="2.5"
        strokeLinecap="round"
      />
    </>
  );
}

const LABELS = [
  "Test coupon with four slot clearances, 0.1 mm per side highlighted",
  "Dry fit the side legs and supports to the rear rail",
  "Lower the top deck straight down onto the tabs",
  "Glue the joints, then reassemble until fully seated",
];
const GRID = Array.from(
  { length: 28 },
  (_, i) => `M${i * 20} 0V280${i < 15 ? `M0 ${i * 20}H540` : ""}`,
).join("");

export default function GuidePlate({ kit, index }: { kit: Kit; index: number }) {
  const id = `gp${useId().replace(/\W/g, "")}`;
  const Step = [Coupon, DryFit, Lower, Glue][index];
  return (
    <svg
      viewBox="0 0 540 280"
      width="100%"
      role="img"
      aria-label={LABELS[index]}
      style={{ display: "block", height: "auto" }}
      stroke={I}
      strokeWidth="1.3"
      strokeLinejoin="round"
    >
      <rect width="540" height="280" fill="#eef5fd" stroke="none" />
      <path d={GRID} stroke="#d5e4f6" strokeWidth=".6" fill="none" />
      <Step k={kit} id={id} />
    </svg>
  );
}
