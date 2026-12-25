import { useEffect, useRef, useState, useMemo, useLayoutEffect } from "react";
import "./furniture.css";
import Guide from "./AssemblyGuide";
import WorkshopFooter from "./WorkshopFooter";
import { drawPackage } from "./parcel";
import MyCutsMark from "./MyCutsMark";
import {
  ArrowClockwise,
  ArrowDown,
  ArrowRight,
  ArrowUpRight,
  ArrowsHorizontal,
  Package,
  BoxArrowUp,
  Cube,
  DownloadSimple,
  Minus,
  Plus,
  Stack,
  Check,
  SlidersHorizontal,
} from "@phosphor-icons/react";
import {
  clamp,
  examples,
  parseKit,
  sizes,
  specs,
  standard,
  steps,
} from "./furnitureKit";
import { profiles, draw } from "./furnitureDrawing";
import Supplier from "./Supplier";
import { BuildPicker, RouteArt, routes } from "./furnitureRoutes";

const playground = "/kits/index.html";
const install =
  "https://github.com/ChristenJacquottet/mycuts#install-and-build-your-own";
const initialView = [0.57, 0.51];
const parcelView = [0.38, 0.63];
const smooth = () =>
  matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth";

function Link({ href, children, className }) {
  return (
    <a
      href={href}
      className={className}
      target="_blank"
      rel="noopener noreferrer"
    >
      {children}
      <ArrowUpRight size={17} />
    </a>
  );
}

function Draft({ kit, amount, boxed, view, setView }) {
  const canvas = useRef(null);
  const drag = useRef(null);
  const shape = useMemo(() => profiles(kit), [kit]);
  useLayoutEffect(() => {
    const node = canvas.current;
    function paint() {
      if (!node.isConnected) return;
      if (boxed) drawPackage(node, kit, shape, view, amount);
      else draw(node, shape, view, amount);
    }
    paint();
    const observer = new ResizeObserver(paint);
    observer.observe(node);
    return () => observer.disconnect();
  }, [shape, kit, view, amount, boxed]);
  const move = (origin, x, y) =>
    setView(
      boxed
        ? [
            clamp(origin[0] - x * 0.006, -1.07, 1.07),
            clamp(origin[1] + y * 0.006, 0.26, 1.13),
          ]
        : [origin[0] - x * 0.009, clamp(origin[1] + y * 0.008, 0.14, 1.31)],
    );
  const controls = !setView
    ? {}
    : {
        tabIndex: 0,
        onPointerDown: (e) => {
          drag.current = [e.clientX, e.clientY, view];
          e.currentTarget.setPointerCapture(e.pointerId);
        },
        onLostPointerCapture: () => (drag.current = null),
        onPointerMove: (e) => {
          const d = drag.current;
          if (d) move(d[2], e.clientX - d[0], e.clientY - d[1]);
        },
        onKeyDown: (e) => {
          const dir = {
            ArrowLeft: [-16, 0],
            ArrowRight: [16, 0],
            ArrowUp: [0, 14],
            ArrowDown: [0, -14],
          }[e.key];
          if (dir) {
            e.preventDefault();
            move(view, ...dir);
          }
          if (e.key === "Home") setView(boxed ? parcelView : initialView);
        },
      };
  return (
    <canvas
      ref={canvas}
      {...controls}
      aria-label={
        (boxed
          ? "Flat-pack box with numbered boards, wood glue, test pieces and assembly manual."
          : "Plywood monitor riser.") + " Drag or use arrow keys to rotate."
      }
    />
  );
}

function Model({ kit, revision, boxed }) {
  const home = boxed ? parcelView : initialView;
  const target = boxed ? 100 : 76;
  const [amount, setAmount] = useState(boxed ? 0 : 76);
  const [view, setView] = useState(home);
  const frame = useRef();
  const previousRevision = useRef(revision);
  function adjust(end, start = amount) {
    cancelAnimationFrame(frame.current);
    if (smooth() === "instant") {
      setAmount(end);
      return;
    }
    const time = performance.now();
    const update = (now) => {
      const t = clamp((now - time) / (boxed ? 850 : 600), 0, 1);
      setAmount(Math.round(start + (end - start) * t * t * (3 - 2 * t)));
      if (t < 1) frame.current = requestAnimationFrame(update);
    };
    frame.current = requestAnimationFrame(update);
  }
  useEffect(() => {
    if (revision !== previousRevision.current) {
      previousRevision.current = revision;
      setView(home);
      adjust(target, 0);
    } else if (target !== amount) {
      adjust(target);
    }
    return () => cancelAnimationFrame(frame.current);
  }, [revision, boxed]);
  return (
    <figure id="kit-view">
      <figcaption className="fk-mono">
        <span>
          <b>Fig. 01</b> {boxed ? "Flat-pack kit" : "Monitor riser"}
        </span>
        <button
          onClick={() => {
            setView(home);
            adjust(target);
          }}
        >
          <ArrowClockwise size={16} />
          Reset view
        </button>
      </figcaption>
      <div className="fk-view">
        <Draft {...{ kit, amount, view, setView, boxed }} />
      </div>
      <div className="fk-slider fk-mono">
        <div className="fk-drag">
          <ArrowsHorizontal size={16} /> Drag to rotate
        </div>
        <div>
          <button onClick={() => adjust(0)}>
            {boxed ? (
              <>
                <Package size={21} weight="light" />
                Close box
              </>
            ) : (
              <>
                <Cube size={21} weight="light" />
                Assemble
              </>
            )}
          </button>
          <output htmlFor="fk-explode">{amount}%</output>
          <button onClick={() => adjust(100)}>
            {boxed ? (
              <>
                Open box
                <BoxArrowUp size={21} weight="light" />
              </>
            ) : (
              <>
                Explode
                <Stack size={21} weight="light" />
              </>
            )}
          </button>
        </div>
        <input
          id="fk-explode"
          type="range"
          min={0}
          max={100}
          value={amount}
          style={{ "--amount": amount + "%" }}
          aria-label={boxed ? "Box lid" : "Exploded view"}
          onChange={(e) => {
            cancelAnimationFrame(frame.current);
            setAmount(+e.target.value);
          }}
        />
      </div>
    </figure>
  );
}

function Measure({ config, value, update }) {
  const [name, min, max, step] = config;
  const [edit, setEdit] = useState(null);
  const apply = (n) => {
    update(name, clamp(Math.round(n), min, max));
    setEdit(null);
  };
  return (
    <div className="fk-measure">
      <label className="fk-mono" htmlFor={"fk-" + name}>
        {name} <span>/ mm</span>
      </label>
      <div>
        <button
          aria-label={"Decrease " + name}
          disabled={value <= min}
          onClick={() => apply(value - step)}
        >
          <Minus />
        </button>
        <input
          type="number"
          min={min}
          max={max}
          id={"fk-" + name}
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
          aria-label={"Increase " + name}
          disabled={value >= max}
          onClick={() => apply(value + step)}
        >
          <Plus />
        </button>
      </div>
    </div>
  );
}

const suppliers = ["Home Depot", "Lowe’s", "Menards"];
const plansZip = (width) => "/kits/downloads/mycuts-riser-" + width + ".zip";

function Plan({ kit, sample, route, setRoute }) {
  const [supplier, setSupplier] = useState(suppliers[0]);
  const { width, depth, height, divider, notch } = kit;
  const { parts } = specs(kit);
  const dimensions = `${width} × ${depth} × ${height} mm`;
  const cutList = parts.map(
    ([name, n, a, b], i) =>
      `${"ABCD"[i]} · ${n} × ${name} (${+a.toFixed(1)} × ${+b.toFixed(1)} mm)`,
  );
  const delivery = route > 0;
  const assembly = route === 2;
  const instructions = delivery
    ? [
        `Source plywood and wood glue from ${supplier}.`,
        "Ask a local CNC shop to cut the parts, number each board and pack the kit for delivery.",
        assembly
          ? "Find a pro on Thumbtack to assemble and install the riser."
          : "Follow the illustrated assembly guide to build the riser.",
      ]
    : [
        "Supply your own plywood and glue. Review the CAD outlines and plan the toolpaths in CAM.",
        "Cut the test pieces first, then cut the boards and follow the assembly guide.",
      ];
  const request = [
    "Quote request for one plywood monitor riser",
    "",
    `Could you quote CNC cutting for one ${dimensions} monitor riser in nominal 18 mm plywood?`,
    ...cutList,
    "Please include two fit test pieces and " +
      (notch ? "a rear cable notch." : "no cable notch."),
    `I plan to source the plywood and wood glue from ${supplier}. What stock size do you recommend?`,
    "Please quote lead time and the cost to number the boards, pack them flat with the glue and test pieces, and deliver the kit.",
    assembly
      ? "I plan to arrange assembly separately through Thumbtack."
      : "I will assemble the kit myself.",
    "",
    "This is an estimate request only. Please wait for final drawings, measured stock thickness and approval before cutting.",
  ].join("\n");
  const summary = [
    "mycuts / Monitor riser — developer preview",
    dimensions + " • 18 mm nominal plywood",
    "Physical cut and load testing pending. Verify stock thickness and rebuild before cutting.",
    "Rear cable notch " + (notch ? "included" : "omitted"),
    "",
    ...cutList,
    "Two test pieces, wood glue, no screws.",
    "",
    "Build option / " + routes[route].title,
    ...(delivery ? ["Service preview only. No orders or bookings."] : []),
    ...instructions,
    "",
    "Assembly",
    ...steps(kit, delivery).map(
      ([title, note], i) => i + 1 + ". " + title + " — " + note,
    ),
    "",
    "Generate a custom package with MyCuts",
    install,
    "Template riser.monitor.v1",
    `--set width=${width} --set depth=${depth} --set height=${height} --set centerDivider=${divider} --set rearCableNotch=${notch}`,
  ].join("\n");
  const descriptions = [
    sample
      ? "Download the blueprints, cut list and CAD files. Choose your own materials, cut the parts and build it yourself."
      : "Save your custom brief and generate the blueprints, cut list and CAD files locally. You cut and build.",
    "Pick a supplier. A CNC partner cuts and numbers the boards, then packs them flat with glue and test pieces for delivery. Follow the illustrated guide to build it.",
    "Get the flat pack delivered. Find a local pro on Thumbtack to assemble and set up your riser. You arrange and pay for assembly separately.",
  ];
  return (
    <section className="fk-plan" id="kit-services">
      <div className="fk-wrap">
        <div className="fk-eyebrow fk-mono">Fig. 03 / Build options</div>
        <h2>
          Choose what you <em>do yourself.</em>
        </h2>
        <p>
          Save your choices in a kit brief. Cutting, delivery and installation
          are previews. No orders or bookings are placed.
        </p>
        <a href="#pricing" className="fk-cost-link">
          See how pricing works <ArrowRight size={17} />
        </a>
        <div className="fk-routes">
          {routes.map(({ title }, i) => (
            <div
              key={title}
              className="fk-route"
              id={"kit-route-" + i}
              data-active={route === i}
            >
              <button
                className="fk-route-choice"
                aria-label={title}
                aria-describedby={"kit-detail-" + i}
                aria-pressed={route === i}
                onClick={() => setRoute(i)}
              >
                <span className="fk-mono">0{i + 1}</span>
                <span className="fk-radio">
                  {route === i && <Check weight="bold" />}
                </span>
                <RouteArt route={i} divider={divider} />
                <strong>{title}</strong>
                <span className="fk-description" id={"kit-detail-" + i}>
                  {descriptions[i]}
                </span>
              </button>
              {i === 0 && (
                <div className="fk-route-action">
                  {sample ? (
                    <a className="fk-outline" href={plansZip(width)} download>
                      Get {width} mm files <DownloadSimple size={18} />
                    </a>
                  ) : (
                    <Link className="fk-outline" href={install}>
                      Local build instructions
                    </Link>
                  )}
                </div>
              )}
              {i === 1 && (
                <div
                  className="fk-suppliers fk-route-action"
                  role="group"
                  aria-label="Choose a supplier for delivery"
                >
                  {suppliers.map((name) => (
                    <button
                      key={name}
                      aria-label={name}
                      title={name}
                      aria-pressed={delivery && supplier === name}
                      onClick={() => {
                        setSupplier(name);
                        if (!delivery) setRoute(1);
                      }}
                    >
                      <Supplier name={name} />
                    </button>
                  ))}
                </div>
              )}
              {i === 2 && (
                <div className="fk-route-action">
                  <button
                    className="fk-installer"
                    aria-label="Plan installation with Thumbtack"
                    aria-pressed={assembly}
                    onClick={() => setRoute(2)}
                  >
                    <Supplier name="Thumbtack" />
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
        <div className="fk-handoff" id="kit-brief">
          <div aria-live="polite">
            <div className="fk-mono">{dimensions} / Monitor riser</div>
            <strong>
              {delivery
                ? `${supplier} · CNC cutting · Delivery${assembly ? " · Thumbtack assembly" : " · Self-assembly"}`
                : "Plans only · You cut and assemble"}
            </strong>
          </div>
          <div className="fk-exports">
            <a
              className="fk-cta"
              href={
                "data:text/plain;charset=utf-8," + encodeURIComponent(summary)
              }
              download={"mycuts-riser-" + width + "-brief.txt"}
            >
              Save kit brief <DownloadSimple size={20} />
            </a>
            {delivery && (
              <a
                className="fk-request"
                href={
                  "data:text/plain;charset=utf-8," + encodeURIComponent(request)
                }
                download={"mycuts-" + width + "-quote-request.txt"}
              >
                Save quote request <DownloadSimple size={19} />
              </a>
            )}
            {assembly && (
              <Link
                className="fk-request"
                href="https://www.thumbtack.com/k/furniture-assembly/near-me/"
              >
                Find a pro on Thumbtack
              </Link>
            )}
          </div>
        </div>
        <p className="fk-third-party">
          The suppliers and assembly service are examples. Listing them here
          doesn’t imply a partnership.
        </p>
      </div>
    </section>
  );
}

export default function Furniture() {
  const [kit, setKit] = useState(standard);
  const [route, choose] = useState(() => {
    const kit = new URL(location.href).searchParams.get("kit");
    return kit === "box" ? 1 : kit === "installed" ? 2 : 0;
  });
  function setRoute(value) {
    choose(value);
    const url = new URL(location.href);
    if (value) url.searchParams.set("kit", value === 1 ? "box" : "installed");
    else url.searchParams.delete("kit");
    history.replaceState(history.state, "", url);
  }
  useEffect(() => {
    const target = location.hash.slice(1);
    if (["assembly-guide", "kit-parts", "kit-services"].includes(target)) {
      document.getElementById(target)?.scrollIntoView({ block: "start" });
    }
  }, []);
  const [revision, setRevision] = useState(0);
  const [prompt, setPrompt] = useState(examples[1][1]);
  const [error, setError] = useState("");
  const [dictating, showDictation] = useState(false);
  const { width, depth, height, divider, notch } = kit;
  const { parts } = specs(kit);
  const sample =
    ((width === 450 && !divider) || (width === 900 && divider)) &&
    depth === 240 &&
    height === 110 &&
    notch;
  function generate(text) {
    showDictation(false);
    const parsed = parseKit(text);
    setError(parsed.error || "");
    if (!parsed.kit) return;
    setKit(parsed.kit);
    setRevision((prev) => prev + 1);
    if (innerWidth < 900) {
      document.activeElement?.blur();
      requestAnimationFrame(() =>
        document
          .getElementById("kit-view")
          .scrollIntoView({ behavior: smooth(), block: "start" }),
      );
    }
  }
  function change(name, value) {
    const next = { ...kit, [name]: value };
    if (next.width < 466) next.divider = false;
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
            <Link
              href={playground + (sample ? "#riser-" + width + "/parts" : "")}
              className="fk-outline"
            >
              Open playground
            </Link>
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
              Describe your desk shelf. Get the plans to cut it yourself or have
              a flat-pack kit delivered.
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
                  if (
                    e.key === "Enter" &&
                    !e.shiftKey &&
                    !e.nativeEvent.isComposing
                  ) {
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
                    const field =
                      e.currentTarget.form.querySelector("textarea");
                    field.focus();
                    field.select();
                    setError("");
                    showDictation(true);
                  }}
                >
                  Type or dictate
                </button>
                <button className="fk-cta">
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
          <Model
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
              <Measure
                key={config[0]}
                config={config}
                value={kit[config[0]]}
                update={change}
              />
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
              Tabs slide into matching slots. Wood glue holds the joints
              together. Your kit also includes two small test pieces to check
              the fit.
            </p>
            <div className="fk-checks">
              <label>
                <input
                  type="checkbox"
                  checked={divider}
                  disabled={width < 466}
                  onChange={(e) => change("divider", e.target.checked)}
                />
                Center divider{width < 466 ? " (466 mm minimum)" : ""}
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
              <Link href={install} className="fk-cta">
                Generate custom files locally
              </Link>
            )}
            <p className="fk-note">
              {sample
                ? "Includes blueprints, a cut list, DXF files and STEP models."
                : "For custom sizes, save the kit brief below and use its settings in MyCuts."}{" "}
              Developer preview. Physical cut and load testing pending.
            </p>
          </div>
          <Guide
            key={revision + "-" + (route > 0)}
            kit={kit}
            delivery={route > 0}
          />
        </section>
        <Plan {...{ kit, sample, route, setRoute }} />
      </main>
      <WorkshopFooter kit={kit} setRoute={setRoute} />
    </div>
  );
}
