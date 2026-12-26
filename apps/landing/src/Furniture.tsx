import {
  ArrowDown,
  ArrowRight,
  DownloadSimple,
  Minus,
  Plus,
  SlidersHorizontal,
} from "@phosphor-icons/react";
import { useEffect, useState } from "react";
import Guide from "./AssemblyGuide";
import BuildOptions from "./BuildOptions";
import ExternalLink from "./ExternalLink";
import "./furniture.css";
import {
  clamp,
  type Dimension,
  dividerMinWidth,
  examples,
  isSample,
  type Kit,
  parseKit,
  sizes,
  specs,
  standard,
} from "./furnitureKit";
import { BuildPicker } from "./furnitureRoutes";
import KitView from "./KitView";
import MyCutsMark from "./MyCutsMark";
import { reducedMotion } from "./motion";
import { explorer, installGuide, plansZip } from "./site";
import WorkshopFooter from "./WorkshopFooter";

type MeasureProps = {
  config: (typeof sizes)[number];
  value: number;
  update: (name: Dimension, value: number) => void;
};

function Measure({ config, value, update }: MeasureProps) {
  const [name, min, max, step] = config;
  const [edit, setEdit] = useState<string | null>(null);
  const apply = (n: number) => {
    update(name, clamp(Math.round(n), min, max));
    setEdit(null);
  };
  return (
    <div className="fk-measure">
      <label className="fk-mono" htmlFor={`fk-${name}`}>
        {name} <span>/ mm</span>
      </label>
      <div>
        <button
          type="button"
          aria-label={`Decrease ${name}`}
          disabled={value <= min}
          onClick={() => apply(value - step)}
        >
          <Minus />
        </button>
        <input
          type="number"
          min={min}
          max={max}
          id={`fk-${name}`}
          value={edit ?? value}
          onChange={(e) => {
            const val = e.target.value;
            setEdit(val);
            if (+val >= min && +val <= max) update(name, Math.round(+val));
          }}
          onBlur={() => (edit ? apply(+edit) : setEdit(null))}
          onKeyDown={(e) => {
            if (e.key === "Enter") e.currentTarget.blur();
          }}
        />
        <button
          type="button"
          aria-label={`Increase ${name}`}
          disabled={value >= max}
          onClick={() => apply(value + step)}
        >
          <Plus />
        </button>
      </div>
    </div>
  );
}

export default function Furniture() {
  const [kit, setKit] = useState<Kit>(standard);
  const [route, choose] = useState(() => {
    const kit = new URL(location.href).searchParams.get("kit");
    return kit === "box" ? 1 : kit === "installed" ? 2 : 0;
  });
  function setRoute(value: number) {
    choose(value);
    const url = new URL(location.href);
    if (value) url.searchParams.set("kit", value === 1 ? "box" : "installed");
    else url.searchParams.delete("kit");
    history.replaceState(history.state, "", url);
  }
  useEffect(() => {
    // The browser looked for the link's target before this page was drawn.
    document.getElementById(location.hash.slice(1))?.scrollIntoView({ block: "start" });
  }, []);
  const [revision, setRevision] = useState(0);
  const [prompt, setPrompt] = useState(examples[1][1]);
  const [error, setError] = useState("");
  const [dictating, showDictation] = useState(false);
  const { width, divider, notch } = kit;
  const { parts } = specs(kit);
  const sample = isSample(kit);
  function generate(text: string) {
    showDictation(false);
    const parsed = parseKit(text);
    setError(parsed.error || "");
    if (!parsed.kit) return;
    setKit(parsed.kit);
    setRevision((prev) => prev + 1);
    if (innerWidth < 900) {
      if (document.activeElement instanceof HTMLElement) document.activeElement.blur();
      requestAnimationFrame(() =>
        document
          .getElementById("kit-view")
          ?.scrollIntoView({ behavior: reducedMotion() ? "instant" : "smooth", block: "start" }),
      );
    }
  }
  function change(name: Dimension | "divider" | "notch", value: number | boolean) {
    const next = { ...kit, [name]: value };
    if (next.width < dividerMinWidth) next.divider = false;
    setKit(next);
    setError("");
    setPrompt(
      "A " +
        next.width +
        " × " +
        next.depth +
        " × " +
        next.height +
        " mm desk shelf, " +
        (next.divider ? "with" : "without") +
        " a divider, " +
        (next.notch ? "with" : "without") +
        " a cable notch.",
    );
  }
  return (
    <div className="furniture" id="workshop">
      <header>
        <div className="fk-wrap">
          <a className="fk-brand" href="#workshop">
            <MyCutsMark />
            mycuts
          </a>
          <nav>
            <a href="#kit-parts">Your kit</a>
            <a href="#kit-services">Build options</a>
            <a href="#pricing">Pricing</a>
            <ExternalLink
              href={explorer + (sample ? `#riser-${width}/parts` : "")}
              className="fk-outline"
            >
              Open playground
            </ExternalLink>
          </nav>
        </div>
      </header>
      <main>
        <div className="fk-hero fk-wrap">
          <div className="fk-story">
            <div className="fk-eyebrow fk-mono">Custom furniture</div>
            <h1>
              Your words,
              <br />
              <em>flat-packed.</em>
            </h1>
            <p>
              Describe your desk shelf. Get the plans to cut it yourself or have a flat-pack kit
              delivered.
            </p>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                generate(prompt);
              }}
            >
              <textarea
                rows={2}
                aria-label="Describe your monitor riser or desk shelf"
                placeholder="Describe a monitor riser or desk shelf…"
                value={prompt}
                onChange={(e) => {
                  showDictation(false);
                  setPrompt(e.target.value);
                  setError("");
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                    e.preventDefault();
                    generate(prompt);
                  }
                }}
              />
              <div>
                <button
                  type="button"
                  className="fk-mono fk-dictate"
                  onClick={(e) => {
                    const field = e.currentTarget.form?.querySelector("textarea");
                    field?.focus();
                    field?.select();
                    setError("");
                    showDictation(true);
                  }}
                >
                  Type or dictate
                </button>
                <button type="submit" className="fk-cta">
                  Build my kit <ArrowRight size={20} />
                </button>
              </div>
            </form>
            {dictating && (
              <p className="fk-voice" role="status">
                {/Windows/.test(navigator.userAgent)
                  ? "Press Windows + H to dictate a desk shelf or monitor riser."
                  : "Use your keyboard’s microphone to dictate a desk shelf or monitor riser."}
              </p>
            )}
            {error && (
              <p className="fk-error" role="alert">
                {error}
              </p>
            )}
            <div className="fk-examples">
              <span className="fk-mono">Try</span>
              {examples.map(([title, text]) => (
                <button
                  type="button"
                  key={title}
                  onClick={() => {
                    setPrompt(text);
                    generate(text);
                  }}
                >
                  {title}
                </button>
              ))}
            </div>
            <BuildPicker {...{ route, setRoute, divider, sample }} />
          </div>
          <KitView
            key={route > 0 ? "pack" : "plans"}
            kit={kit}
            revision={revision}
            boxed={route > 0}
          />
        </div>
        <div className="fk-strip">
          <div className="fk-wrap">
            <div className="fk-tune">
              <SlidersHorizontal size={22} />
              Fine-tune
            </div>
            {sizes.map((config) => (
              <Measure key={config[0]} config={config} value={kit[config[0]]} update={change} />
            ))}
            <a href="#kit-parts">
              See your kit <ArrowDown size={19} />
            </a>
          </div>
        </div>
        <section id="kit-parts" className="fk-wrap fk-kit">
          <div>
            <div className="fk-eyebrow fk-mono">Fig. 02 / Kit contents</div>
            <h2>
              {divider ? "Five" : "Four"} pieces.
              <br />
              <em>Zero screws.</em>
            </h2>
            <p>
              Tabs slide into matching slots. Wood glue holds the joints together. Your kit also
              includes two small test pieces to check the fit.
            </p>
            <div className="fk-checks">
              <label>
                <input
                  type="checkbox"
                  checked={divider}
                  disabled={width < dividerMinWidth}
                  onChange={(e) => change("divider", e.target.checked)}
                />
                Center divider{width < dividerMinWidth ? ` (${dividerMinWidth} mm minimum)` : ""}
              </label>
              <label>
                <input
                  type="checkbox"
                  checked={notch}
                  onChange={(e) => change("notch", e.target.checked)}
                />
                Cable notch
              </label>
            </div>
            <div className="fk-list" id="kit-files">
              <div className="fk-mono">
                <span>18 mm plywood</span>
                <span>Size / mm</span>
                <span>Qty</span>
              </div>
              {parts.map(([label, count, a, b], partIndex) => (
                <div key={label}>
                  <span>
                    <b className="fk-letter">{"ABCD"[partIndex]}</b>
                    {label}
                  </span>
                  <span>
                    {+a.toFixed(1)} × {+b.toFixed(1)}
                  </span>
                  <span>{count}</span>
                </div>
              ))}
            </div>
            {sample ? (
              <a className="fk-cta" href={plansZip(width)} download>
                Download {width} mm plans <DownloadSimple size={20} />
              </a>
            ) : (
              <ExternalLink href={installGuide} className="fk-cta">
                Generate custom files locally
              </ExternalLink>
            )}
            <p className="fk-note">
              {sample
                ? "Includes blueprints, a cut list, DXF files and STEP models."
                : "For custom sizes, save the kit brief below and use its settings in MyCuts."}{" "}
              Developer preview. Physical cut and load testing pending.
            </p>
          </div>
          <Guide key={`${revision}-${route > 0}`} kit={kit} delivery={route > 0} />
        </section>
        <BuildOptions {...{ kit, route, setRoute }} />
      </main>
      <WorkshopFooter kit={kit} setRoute={setRoute} />
    </div>
  );
}
