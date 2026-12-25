import { ArrowRight, ArrowUp, ArrowUpRight, Check, Copy, X } from "@phosphor-icons/react";
import { useEffect, useRef, useState } from "react";
import type { Kit } from "./furnitureKit";
import { Blueprint } from "./GuidePlate";
import MyCutsMark from "./MyCutsMark";
import { installGuide, repo } from "./site";
import "./workshopFooter.css";

const setup = `git clone ${repo}.git\ncd mycuts\njust setup`;
const agents: Record<string, string> = { Codex: "codex", "Claude Code": "claude" };
const register = (cli: string) =>
  `${cli} mcp add mycuts -- node "$PWD/apps/mcp/src/main.ts" --project "$PWD/out/agent-riser"`;
const costs = [
  [
    "Plans & files",
    "Free",
    "Use the sample plans or generate a custom set locally. You cover materials and any cutting you arrange.",
    "View plans",
  ],
  [
    "Flat-pack kit",
    "Shop quote",
    "Ask a CNC shop for the cost of plywood, glue, cutting, packing and delivery to your address.",
    "Plan a kit",
  ],
  [
    "Assembly",
    "Separate quote",
    "A local professional sets the price for assembly and setup. You can use Thumbtack to find one independently.",
    "Include assembly in brief",
  ],
];
function Code({ text, label }: { text: string; label: string }) {
  const code = useRef<HTMLElement>(null);
  const [state, show] = useState("");
  useEffect(() => {
    if (!state) return;
    const id = setTimeout(() => show(""), 2600);
    return () => clearTimeout(id);
  }, [state]);
  function selectCode() {
    if (code.current) getSelection()?.selectAllChildren(code.current);
  }
  async function copy() {
    try {
      if (navigator.clipboard?.writeText) await navigator.clipboard.writeText(text);
      else {
        selectCode();
        if (!document.execCommand("copy")) throw new Error();
        getSelection()?.removeAllRanges();
      }
      show("Copied");
    } catch {
      selectCode();
      show("Select Copy");
    }
  }
  return (
    <div className="fk-shell">
      <div>
        <span className="fk-mono">{label}</span>
        <button type="button" onClick={copy} aria-label={`Copy ${label}`} aria-live="polite">
          {state === "Copied" ? <Check /> : <Copy />}
          {state || "Copy"}
        </button>
      </div>
      <code ref={code}>{text}</code>
    </div>
  );
}
function Setup({ mcp }: { mcp: boolean }) {
  const [app, pick] = useState("Codex");
  return (
    <>
      <p>
        Run MyCuts on your computer. You’ll need Git, Node.js 24, pnpm 10, uv and just. The CAD
        engine takes about 700 MB on disk. If you’ve already set up MyCuts, skip to the agent
        commands.
      </p>
      <Code label="Local setup" text={setup} />
      <h3>Connect your agent</h3>
      <p>
        From the MyCuts folder, register the MCP server for one design folder. Run this once in Bash
        or PowerShell.
      </p>
      <div className="fk-agents" role="group" aria-label="Choose your coding agent">
        {Object.keys(agents).map((name) => (
          <button type="button" key={name} aria-pressed={app === name} onClick={() => pick(name)}>
            {name}
          </button>
        ))}
      </div>
      <Code key={app} label={`${app} registration`} text={register(agents[app])} />
      <p className="fk-example">
        Then ask {app} to make a 900 mm monitor riser and show you the cut list.
      </p>
      <a
        target="_blank"
        rel="noreferrer"
        href={mcp ? `${repo}#use-it-from-claude-code-or-codex` : installGuide}
      >
        Read the full setup guide <ArrowUpRight />
      </a>
    </>
  );
}
function Pricing({ kit, onSelect }: { kit: Kit; onSelect: (route: number) => void }) {
  return (
    <>
      <p>
        MyCuts runs locally for free. The cost of a physical kit depends on the shop, your materials
        and your location.
      </p>
      <div className="fk-estimate fk-mono">
        Monitor riser · {kit.width} × {kit.depth} × {kit.height} mm
      </div>
      {costs.map(([item, rate, detail, action], i) => (
        <div className="fk-fee" key={item}>
          <div>
            <h3>{item}</h3>
            <strong>{rate}</strong>
          </div>
          <p>{detail}</p>
          <button type="button" onClick={() => onSelect(i)}>
            {action}
            <ArrowRight size={17} />
          </button>
        </div>
      ))}
      <p className="fk-example">
        The preview saves a brief or quote request on your device. It doesn’t place an order or book
        a pro.
      </p>
    </>
  );
}

export default function WorkshopFooter({
  kit,
  setRoute,
}: {
  kit: Kit;
  setRoute: (route: number) => void;
}) {
  const panel = useRef<HTMLDialogElement>(null);
  const [info, show] = useState("");
  const titles: Record<string, string> = {
    pricing: "Pricing",
    install: "Run MyCuts locally",
    mcp: "Install the MCP server",
  };
  useEffect(() => {
    function sync() {
      const dialog = panel.current;
      if (!dialog) return;
      const target = location.hash.slice(1);
      if (["pricing", "install", "mcp"].includes(target)) {
        show(target);
        if (!dialog.open) dialog.showModal();
        dialog.scrollTop = 0;
      } else if (dialog.open) dialog.close();
    }
    sync();
    window.addEventListener("hashchange", sync);
    return () => window.removeEventListener("hashchange", sync);
  }, []);
  function select(i: number) {
    setRoute(i);
    const id = i === 0 ? "kit-parts" : `kit-route-${i}`;
    history.replaceState(history.state, "", `#${id}`);
    panel.current?.close();
    requestAnimationFrame(() => document.getElementById(id)?.scrollIntoView({ block: "start" }));
  }
  return (
    <>
      <footer className="fk-end">
        <div className="fk-wrap">
          <div className="fk-directory">
            <div className="fk-signature">
              <a href="#workshop" className="fk-brand">
                <MyCutsMark />
                mycuts
              </a>
              <p>Open-source tools for designing and building plywood furniture.</p>
            </div>
            <div className="fk-links">
              <span className="fk-mono">Workshop</span>
              <a href="#kit-parts">Kit contents</a>
              <a href="#assembly-guide">Assembly guide</a>
              <a href="#kit-services">Build options</a>
              <a href="#pricing">Pricing</a>
            </div>
            <div className="fk-links">
              <span className="fk-mono">Developers</span>
              <a href="#install">Run locally</a>
              <a href="#mcp">Install MCP</a>
              <a href={repo} target="_blank" rel="noreferrer">
                GitHub <ArrowUpRight />
              </a>
              <a href={`${repo}/issues`} target="_blank" rel="noreferrer">
                Report an issue <ArrowUpRight />
              </a>
            </div>
            <div className="fk-blueprint" aria-hidden="true">
              <Blueprint kit={kit} />
            </div>
          </div>
          <div className="fk-ruler" />
          <div className="fk-colophon">
            <span>© 2026 MyCuts</span>
            <a href={`${repo}/blob/main/LICENSE`} target="_blank" rel="noreferrer">
              Code license <ArrowUpRight />
            </a>
            <a href={`${repo}/blob/main/LICENSE-HARDWARE`} target="_blank" rel="noreferrer">
              Design license <ArrowUpRight />
            </a>
            <a href="#workshop">
              Back to top <ArrowUp size={16} />
            </a>
          </div>
        </div>
      </footer>
      {/* biome-ignore lint/a11y/useKeyWithClickEvents: closes on a backdrop click; Escape is built in */}
      <dialog
        className="fk-info"
        ref={panel}
        aria-labelledby="fk-info-title"
        onClick={(e) => {
          if (e.target === panel.current) panel.current?.close();
        }}
        onClose={() => {
          if (panel.current?.open) return; // reopened before this event arrived
          if (location.hash === `#${info}`)
            history.replaceState(history.state, "", location.pathname + location.search);
          show("");
        }}
      >
        <div className="fk-info-body">
          <div className="fk-info-head">
            <span className="fk-brand">
              <MyCutsMark />
              mycuts
            </span>
            <button type="button" aria-label="Close panel" onClick={() => panel.current?.close()}>
              <X size={21} />
            </button>
          </div>
          <h2 id="fk-info-title">{titles[info]}</h2>
          {info === "pricing" ? (
            <Pricing kit={kit} onSelect={select} />
          ) : (
            info && <Setup mcp={info === "mcp"} />
          )}
        </div>
      </dialog>
    </>
  );
}
