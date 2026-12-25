import { ArrowDown, Check } from "@phosphor-icons/react";
import { routeTitles } from "./furnitureKit";

// Keep the same viewing angle and plywood tones as the main riser drawing.
function Blueprints() {
  return (
    <g stroke="#1245cd">
      <path d="M7 67 58 23l102 31-51 44Z" fill="#9fbfff" />
      <path d="M7 63 58 19l102 31-51 44Z" fill="white" />
      <path d="M7 59 58 15l102 31-51 44Z" fill="#2258e9" />
      <g transform="matrix(1 .304 -.91 .786 58 15)" stroke="white" fill="none">
        <path d="M5 5H97V51H5Z" strokeWidth=".8" />
        <path d="M17 12H84M17 9v6m67-6v6M12 18v19M9 18h6m-6 19h6" />
        <rect x="17" y="18" width="67" height="19" rx="2" />
        {[23, 50, 76].map((x) => (
          <path key={x} d={`M${x} 21v4m0 4v4`} strokeWidth="2.8" />
        ))}
        <path d="M18 42h65v4H18zM89 19v17" />
      </g>
      <path d="M15 51 54 16q2-2 5-.5l8 2.5-43 39Z" fill="#e6f1ff" />
      <ellipse cx="19.5" cy="55" rx="6.5" ry="7.3" fill="white" />
      <path d="M16 58q-3-6 2-6t3 6" fill="#aac7ff" />
      <g transform="rotate(-36 131 78)" stroke="#884619">
        <path d="M99 75h57v6H99z" fill="#fca74a" />
        <path d="M101 78h55" stroke="#fff0b2" />
        <path d="m90 78 9-3v6z" fill="#ffeac3" />
        <path d="M90 78h3" stroke="#342614" strokeWidth="2" />
        <path d="M153 75h7v6h-7z" fill="#ff8c75" />
        <path d="M149 75h5v6h-5z" fill="#e5eaf3" />
      </g>
    </g>
  );
}

function Parcel() {
  return (
    <g stroke="#874e20">
      <path d="m49 40 94 29 13-35-94-29Z" fill="#d39257" />
      <path d="m53 39 88 27 11-30L64 9Z" fill="#f3c891" />
      <path d="m49 40 94 29-34 24-94-29Z" fill="#b47845" />
      <path d="m49 40-34 24L4 53l34-24Zm94 29-34 24 12 9 34-24Z" fill="#efd0a4" />
      <g className="fk-lift">
        <path d="M19 53v7l89 28 31-22v-6Z" fill="#cd8442" />
        <path d="m19 53 30-21 90 28-31 22Z" fill="#ffe0ad" />
        <path d="m22 58 86 27 30-22" stroke="#ffe5ba" />
        <path d="M20 43v6l88 28 30-21v-6Z" fill="#c9843f" />
        <path d="m20 43 29-21 89 28-30 21Z" fill="#f7d09e" />
        <path d="m22 47 86 27 28-20" stroke="#ffe5ba" />
        <path d="m43 33 80 25M39 40q36 9 62 19" stroke="#d99459" strokeWidth=".9" />
        {[0, 35, 71].map((x) => (
          <path
            key={x}
            transform={`translate(${x} ${x * 0.31})`}
            d="m35 42 4-3m4-3 4-3"
            strokeWidth="3"
          />
        ))}
        <g transform="matrix(1 .3 -.85 .62 63 34)" stroke="none">
          <rect width="20" height="15" rx="1.5" fill="white" />
          <path d="M5 4h6m-6 3h10m-10 3h10" stroke="#1649f4" />
        </g>
      </g>
      <path d="M15 64l94 29 34-24v14l-34 24-94-29Z" fill="#d89554" />
      <path d="M15 64l94 29v14L15 78Z" fill="#f5c58d" />
      <path d="m49 75 20 6v14l-20-6Z" fill="#1649f4" stroke="#123bc0" />
      <path d="m53 82 4-1v6m2-3 4-1v6" stroke="white" fill="none" />
      <path d="m19 70 15 5m-15-2 10 3" />
    </g>
  );
}

function Installed({ divider }: { divider: boolean }) {
  return (
    <g stroke="#824c20">
      <path d="m34 52 93 29v17L34 69Z" fill="#c07d3f" />
      {(divider ? [0, 44, 88] : [0, 88]).map((x) => (
        <g key={x} transform={`translate(${x} ${x * 0.31})`}>
          <path d="m20 58 27-19v20L20 78h-4V58Z" fill="#f2b977" />
          <path d="M20 58v20" />
        </g>
      ))}
      <path d="M9 52v6l111 34 35-25v-6Z" fill="#ce8842" />
      <path d="m9 52 35-25 111 34-35 25Z" fill="#ffdcaa" />
      <path d="M11 56l109 33 34-24" stroke="#ffe9ca" />
      <path d="m17 50 102 31m-90-37q29 12 93 27" stroke="#d79557" strokeWidth=".9" />
      <g stroke="#0f357a">
        <path d="m63 53 20-14 23 7-20 14Z" fill="#97b4dd" />
        <path d="M79 52V32l12 4v20Z" fill="#7396cd" />
        <path d="M48 6 51 4l73 22v43l-3 2-73-22Z" fill="#85a9e2" />
        <path d="m48 6 73 22v43L48 49Z" fill="#143266" />
        <path d="m51 10 67 20v35L51 45Z" fill="#b8d7ff" stroke="none" />
        <path d="M51 32q28-10 41 10t26 1v22L51 45Z" fill="#699ffa" stroke="none" />
        <path d="M51 43q22-15 44 6 13 13 23 8v8L51 45Z" fill="#1649f4" stroke="none" />
      </g>
      <g transform="matrix(1 .306 -.88 .626 40 74)" stroke="#305798">
        <rect width="51" height="13" rx="2" fill="white" />
        <path d="M3 4h45M3 7h45M3 10h45" strokeDasharray="2 1" />
      </g>
    </g>
  );
}

export const routes = [
  {
    title: routeTitles[0],
    label: "Plans only",
    caption: "You cut & build",
    Art: Blueprints,
  },
  {
    title: routeTitles[1],
    label: "Flat-pack kit",
    caption: "Pre-cut boards",
    Art: Parcel,
  },
  {
    title: routeTitles[2],
    label: "Pro assembly",
    caption: "Ready to use",
    Art: Installed,
  },
];

export function RouteArt({ route, divider }: { route: number; divider: boolean }) {
  const { Art } = routes[route];
  return (
    <svg
      fill="none"
      className="fk-route-art"
      viewBox="0 0 168 112"
      strokeWidth="1.55"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="m9 72 44-30 110 34-44 31Z" fill="#426297" opacity=".16" />
      <Art divider={divider} />
    </svg>
  );
}

type PickerProps = {
  route: number;
  setRoute: (route: number) => void;
  divider: boolean;
  sample: boolean;
};

export function BuildPicker({ route, setRoute, divider, sample }: PickerProps) {
  const active = route ? 1 : 0;
  const target = active ? "#kit-route-1" : sample ? "#kit-files" : "#kit-brief";
  return (
    <div className="fk-picker">
      <div className="fk-levels" role="group" aria-label="Choose plans or a flat-pack kit">
        {routes.slice(0, 2).map(({ label, caption }, i) => (
          <button
            type="button"
            key={label}
            aria-label={label}
            aria-pressed={active === i}
            onClick={() => setRoute(i)}
          >
            <RouteArt route={i} divider={divider} />
            <strong>{label}</strong>
            <span>{caption}</span>
            {active === i && <Check size={13} weight="bold" />}
          </button>
        ))}
      </div>
      <div className="fk-next" aria-live="polite">
        <span>{active ? "Preview · Cut, labeled and packed" : "Blueprints, CAD and cut list"}</span>
        <a href={target}>
          {active ? "Pick a supplier" : sample ? "View plans" : "View brief"}
          <ArrowDown size={15} />
        </a>
      </div>
    </div>
  );
}
