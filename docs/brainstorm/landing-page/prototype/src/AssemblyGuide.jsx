import { useRef, useState } from "react";
import {
  ArrowClockwise,
  ArrowLeft,
  ArrowRight,
  ArrowsOutSimple,
  X,
  DownloadSimple,
} from "@phosphor-icons/react";
import GuidePlate from "./GuidePlate";
import MyCutsMark from "./MyCutsMark";
import { steps, guideParts } from "./furnitureKit";
import "./guide.css";

const stages = ["Fit", "Base", "Deck", "Glue"];
export default function Guide({ kit, delivery }) {
  const [index, setIndex] = useState(0);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState(false);
  const guide = steps(kit, delivery);
  const dialog = useRef(null);
  const title = guide[index][0];
  const detail = guide[index][1];
  async function download() {
    if (exporting) return;
    setExporting(true);
    setError(false);
    try {
      const { downloadGuide } = await import("./guidePdf");
      await downloadGuide(kit, delivery);
    } catch {
      setError(true);
    } finally {
      setExporting(false);
    }
  }
  function page(big) {
    return (
      <div
        className="fk-guide"
        onKeyDown={(e) => {
          if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
            e.preventDefault();
            setIndex((i) =>
              Math.min(3, Math.max(0, i + (e.key === "ArrowLeft" ? -1 : 1))),
            );
          }
        }}
      >
        <div className="fk-reader-bar">
          <div className="fk-index" role="group" aria-label="Assembly steps">
            {stages.map((label, i) => (
              <button
                key={label}
                aria-label={"Step " + (i + 1) + ". " + guide[i][0]}
                aria-current={i === index ? "step" : undefined}
                onClick={() => setIndex(i)}
              >
                <span>0{i + 1}</span>
                {label}
              </button>
            ))}
          </div>
          <button
            disabled={exporting}
            className="fk-pdf"
            title="Download the four-page assembly guide"
            aria-label="Download assembly guide PDF"
            onClick={download}
          >
            <DownloadSimple size={18} />
            {exporting ? "…" : "PDF"}
          </button>
          <button
            className="fk-zoom"
            title={big ? "Close guide" : "Expand guide"}
            onClick={() =>
              big ? dialog.current.close() : dialog.current.showModal()
            }
            aria-label={big ? "Close guide" : "Enlarge assembly guide"}
          >
            {big ? <X size={20} /> : <ArrowsOutSimple size={20} />}
          </button>
        </div>
        {error && (
          <p role="alert">
            The PDF couldn’t be saved. Try downloading it again.
          </p>
        )}
        <article
          className="fk-sheet"
          aria-label={"Assembly guide, page " + (index + 1)}
        >
          <div className="fk-guide-heading">
            <span>
              <MyCutsMark />
              mycuts
            </span>
            <span className="fk-mono">Assembly guide</span>
          </div>
          <div className="fk-step-drawing" key={index}>
            <GuidePlate kit={kit} index={index} />
          </div>
          <div className="fk-explain" aria-live="polite">
            <h3>
              <span className="fk-mono">0{index + 1}</span>
              {title}
            </h3>
            <p>{detail}</p>
            <div className="fk-part-key">
              {guideParts(kit, index).map(([id, name]) => (
                <span key={name}>
                  <b>{id}</b>
                  {name}
                </span>
              ))}
            </div>
          </div>
          <div className="fk-folio fk-mono">
            <span>Monitor riser</span>
            <span>
              {kit.width} × {kit.depth} × {kit.height} mm
            </span>
            <span>0{index + 1} / 04</span>
          </div>
        </article>
        <div className="fk-step-actions">
          <button
            aria-label="Previous step"
            disabled={!index}
            onClick={() => setIndex(index - 1)}
          >
            <ArrowLeft size={18} />
            <span>Previous</span>
          </button>
          <button onClick={() => setIndex((index + 1) % 4)}>
            {index === 3 ? "Start over" : "Next step"}
            {index === 3 ? (
              <ArrowClockwise size={18} />
            ) : (
              <ArrowRight size={18} />
            )}
          </button>
        </div>
      </div>
    );
  }
  return (
    <div className="fk-manual" id="assembly-guide">
      {page(false)}
      <dialog
        ref={dialog}
        aria-label="Illustrated assembly guide"
        onClick={(e) => {
          if (e.target === dialog.current) dialog.current.close();
        }}
      >
        {page(true)}
      </dialog>
    </div>
  );
}
