import { ArrowRight, Check, DownloadSimple } from "@phosphor-icons/react";
import { useState } from "react";
import ExternalLink from "./ExternalLink";
import { isSample, type Kit } from "./furnitureKit";
import { RouteArt, routes } from "./furnitureRoutes";
import { kitBrief, quoteRequest } from "./kitBrief";
import Supplier from "./Supplier";
import { installGuide, plansZip, repo } from "./site";

const suppliers = ["Home Depot", "Lowe’s", "Menards"];

type Props = { kit: Kit; route: number; setRoute: (route: number) => void };

/** Fig. 03: plans, a flat pack, or a flat pack plus separately arranged assembly. */
export default function BuildOptions({ kit, route, setRoute }: Props) {
  const [supplier, setSupplier] = useState("Home Depot");
  const { width, depth, height, divider } = kit;
  const sample = isSample(kit);
  const dimensions = `${width} × ${depth} × ${height} mm`;
  const delivery = route > 0;
  const assembly = route === 2;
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
          Save your choices in a kit brief. Cutting, delivery and installation are previews. No
          orders or bookings are placed.
        </p>
        <a href="#pricing" className="fk-cost-link">
          See how pricing works <ArrowRight size={17} />
        </a>
        <div className="fk-routes">
          {routes.map(({ title }, i) => (
            <div key={title} className="fk-route" id={`kit-route-${i}`} data-active={route === i}>
              <button
                type="button"
                className="fk-route-choice"
                aria-label={title}
                aria-describedby={`kit-detail-${i}`}
                aria-pressed={route === i}
                onClick={() => setRoute(i)}
              >
                <span className="fk-mono">0{i + 1}</span>
                <span className="fk-radio">{route === i && <Check weight="bold" />}</span>
                <RouteArt route={i} divider={divider} />
                <strong>{title}</strong>
                <span className="fk-description" id={`kit-detail-${i}`}>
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
                    <ExternalLink className="fk-outline" href={installGuide}>
                      Local build instructions
                    </ExternalLink>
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
                      type="button"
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
                    type="button"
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
                "data:text/plain;charset=utf-8," +
                encodeURIComponent(kitBrief(kit, route, supplier))
              }
              download={`mycuts-riser-${width}-brief.txt`}
            >
              Save kit brief <DownloadSimple size={20} />
            </a>
            {delivery && (
              <a
                className="fk-request"
                href={
                  "data:text/plain;charset=utf-8," +
                  encodeURIComponent(quoteRequest(kit, route, supplier))
                }
                download={`mycuts-${width}-quote-request.txt`}
              >
                Save quote request <DownloadSimple size={19} />
              </a>
            )}
            {assembly && (
              <ExternalLink
                className="fk-request"
                href="https://www.thumbtack.com/k/furniture-assembly/near-me/"
              >
                Find a pro on Thumbtack
              </ExternalLink>
            )}
          </div>
        </div>
        <p className="fk-third-party">
          The suppliers and assembly service are examples. Listing them here doesn’t imply a
          partnership.{" "}
          <a
            href={`${repo}/blob/main/apps/landing/public/suppliers/CREDITS.md`}
            target="_blank"
            rel="noopener noreferrer"
          >
            Logo credits
          </a>
        </p>
      </div>
    </section>
  );
}
