import {
  ArrowClockwise,
  ArrowsHorizontal,
  BoxArrowUp,
  Cube,
  Package,
  Stack,
} from "@phosphor-icons/react";
import { type CSSProperties, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { draw, profiles, type View } from "./furnitureDrawing";
import { clamp, type Kit } from "./furnitureKit";
import { reducedMotion } from "./motion";
import { drawPackage } from "./parcel";

const initialView: View = [0.57, 0.51];
const parcelView: View = [0.38, 0.63];
const turns: Record<string, [number, number]> = {
  ArrowLeft: [-16, 0],
  ArrowRight: [16, 0],
  ArrowUp: [0, 14],
  ArrowDown: [0, -14],
};

type DraftProps = {
  kit: Kit;
  amount: number;
  boxed: boolean;
  view: View;
  setView: (view: View) => void;
};

function Draft({ kit, amount, boxed, view, setView }: DraftProps) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const drag = useRef<{ x: number; y: number; view: View } | null>(null);
  const shape = useMemo(() => profiles(kit), [kit]);
  useLayoutEffect(() => {
    const node = canvas.current;
    if (!node) return;
    function paint() {
      if (!node?.isConnected) return;
      if (boxed) drawPackage(node, kit, shape, view, amount);
      else draw(node, shape, view, amount);
    }
    paint();
    const observer = new ResizeObserver(paint);
    observer.observe(node);
    // The dimensions and the box print are drawn text, so draw them again when their fonts arrive.
    document.fonts.addEventListener("loadingdone", paint);
    return () => {
      observer.disconnect();
      document.fonts.removeEventListener("loadingdone", paint);
    };
  }, [shape, kit, view, amount, boxed]);
  const move = (origin: View, x: number, y: number) =>
    setView(
      boxed
        ? [clamp(origin[0] - x * 0.006, -1.07, 1.07), clamp(origin[1] + y * 0.006, 0.26, 1.13)]
        : [origin[0] - x * 0.009, clamp(origin[1] + y * 0.008, 0.14, 1.31)],
    );
  return (
    // biome-ignore lint/a11y/noInteractiveElementToNoninteractiveRole: arrow keys turn the drawing, so assistive technology must pass them through
    <canvas
      ref={canvas}
      role="application"
      tabIndex={0}
      onPointerDown={(e) => {
        drag.current = { x: e.clientX, y: e.clientY, view };
        e.currentTarget.setPointerCapture(e.pointerId);
      }}
      onLostPointerCapture={() => {
        drag.current = null;
      }}
      onPointerMove={(e) => {
        const d = drag.current;
        if (d) move(d.view, e.clientX - d.x, e.clientY - d.y);
      }}
      onKeyDown={(e) => {
        const step = turns[e.key];
        if (step) {
          e.preventDefault();
          move(view, ...step);
        }
        if (e.key === "Home") setView(boxed ? parcelView : initialView);
      }}
      aria-label={`${
        boxed
          ? "Flat-pack box with numbered boards, wood glue, test pieces and assembly manual."
          : "Plywood monitor riser."
      } Drag or use arrow keys to rotate.`}
    />
  );
}

type Props = { kit: Kit; revision: number; boxed: boolean };

/** Fig. 01: the exploded riser for plans, or the box that opens for a flat pack. */
export default function KitView({ kit, revision, boxed }: Props) {
  const home = boxed ? parcelView : initialView;
  const target = boxed ? 100 : 76;
  const [amount, setAmount] = useState(boxed ? 0 : 76);
  const [view, setView] = useState(home);
  const frame = useRef(0);
  const previousRevision = useRef(revision);
  function adjust(end: number, start = amount) {
    cancelAnimationFrame(frame.current);
    if (reducedMotion()) {
      setAmount(end);
      return;
    }
    const time = performance.now();
    const update = (now: number) => {
      const t = clamp((now - time) / (boxed ? 850 : 600), 0, 1);
      setAmount(Math.round(start + (end - start) * t * t * (3 - 2 * t)));
      if (t < 1) frame.current = requestAnimationFrame(update);
    };
    frame.current = requestAnimationFrame(update);
  }
  // biome-ignore lint/correctness/useExhaustiveDependencies: only a newly described kit replays the motion; `boxed` is fixed per mount
  useEffect(() => {
    if (revision !== previousRevision.current) {
      previousRevision.current = revision;
      setView(home);
      adjust(target, 0);
    } else if (target !== amount) {
      adjust(target);
    }
    return () => cancelAnimationFrame(frame.current);
  }, [revision]);
  return (
    <figure id="kit-view">
      <figcaption className="fk-mono">
        <span>
          <b>Fig. 01</b> {boxed ? "Flat-pack kit" : "Monitor riser"}
        </span>
        <button
          type="button"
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
          <button type="button" onClick={() => adjust(0)}>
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
          <button type="button" onClick={() => adjust(100)}>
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
          style={{ "--amount": `${amount}%` } as CSSProperties}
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
