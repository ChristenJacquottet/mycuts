import { PDFDocument, type PDFFont, rgb, StandardFonts } from "pdf-lib";
import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";
import { context2d } from "./furnitureDrawing";
import { guideParts, type Kit, steps } from "./furnitureKit";
import GuidePlate from "./GuidePlate";
import MyCutsMark from "./MyCutsMark";

const blue = rgb(0.086, 0.286, 0.957),
  ink = rgb(0.043, 0.129, 0.235),
  muted = rgb(0.19, 0.3, 0.415);
const rule = rgb(0.67, 0.77, 0.9),
  paper = rgb(0.937, 0.965, 1);
const reminders = [
  "Cut the test pieces from the same sheet as the boards. Mark the best fit.",
  "Stand the base on a flat surface. Both legs should touch it evenly.",
  "Check each joint without glue first. The deck should sit flat with no gaps above the legs.",
  "Let the glue cure fully. This prototype has not been load-tested. Check the build before use.",
];

// Use exactly the same four SVG plates as the reader. Render only the diagrams
// to print resolution. Keep the rest of the page as searchable text and paths.
function artwork(kit: Kit) {
  const surface = document.createElement("div");
  const root = createRoot(surface);
  try {
    flushSync(() =>
      root.render(
        <>
          <MyCutsMark />
          {[0, 1, 2, 3].map((i) => (
            <GuidePlate index={i} kit={kit} key={i} />
          ))}
        </>,
      ),
    );
    const [logo, ...plates] = surface.querySelectorAll("svg");
    const paths = Array.from(logo.querySelectorAll("path"), (p) => p.getAttribute("d") ?? "");
    return {
      paths,
      plates: plates.map((svg) => {
        svg.setAttribute("width", "2160");
        svg.setAttribute("height", "1120");
        svg.setAttribute("font-family", "Arial, sans-serif");
        svg.removeAttribute("style");
        return new XMLSerializer().serializeToString(svg);
      }),
    };
  } finally {
    root.unmount();
  }
}

async function illustration(doc: PDFDocument, svg: string) {
  const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml;charset=utf-8" }));
  try {
    const img = new Image();
    img.src = url;
    await img.decode();
    const canvas = document.createElement("canvas");
    canvas.width = 2160;
    canvas.height = 1120;
    context2d(canvas).drawImage(img, 0, 0, 2160, 1120);
    const png = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/png"));
    if (!png) throw new Error("The illustration could not be drawn.");
    return await doc.embedPng(await png.arrayBuffer());
  } finally {
    URL.revokeObjectURL(url);
  }
}

export async function downloadGuide(kit: Kit, delivery: boolean) {
  const doc = await PDFDocument.create();
  const { width, depth, height } = kit;
  const size = `${width} × ${depth} × ${height} mm`;
  doc.setTitle(`MyCuts | Monitor riser | ${size} | Assembly guide`);
  doc.setAuthor("MyCuts");
  doc.setLanguage("en-US");
  const body = await doc.embedFont(StandardFonts.Helvetica);
  const bold = await doc.embedFont(StandardFonts.HelveticaBold);
  const mono = await doc.embedFont(StandardFonts.CourierBold);
  const { paths, plates } = artwork(kit);
  const chapters = steps(kit, delivery);
  for (const [i, [title, detail]] of chapters.entries()) {
    const page = doc.addPage([612, 792]);
    const text = (
      label: string,
      x: number,
      top: number,
      fontSize = 12,
      font: PDFFont = body,
      color = ink,
      right = false,
    ) => {
      page.drawText(label, {
        x: right ? x - font.widthOfTextAtSize(label, fontSize) : x,
        y: 792 - top,
        size: fontSize,
        font,
        color,
      });
    };
    const line = (top: number) =>
      page.drawLine({
        start: { x: 42, y: 792 - top },
        end: { x: 570, y: 792 - top },
        thickness: 0.8,
        color: rule,
      });
    function paragraph(
      label: string,
      x: number,
      start: number,
      width: number,
      fontSize: number,
      leading: number,
    ) {
      let top = start;
      let current = "";
      for (const word of label.split(" ")) {
        const next = current ? `${current} ${word}` : word;
        if (body.widthOfTextAtSize(next, fontSize) > width) {
          text(current, x, top, fontSize, body, muted);
          current = word;
          top += leading;
        } else current = next;
      }
      if (current) text(current, x, top, fontSize, body, muted);
    }
    for (const path of paths) {
      page.drawSvgPath(path, { x: 42, y: 755, color: blue, scale: 0.55 });
    }
    text("mycuts", 75, 58, 23, bold);
    text("ASSEMBLY GUIDE", 570, 54, 11, mono, muted, true);
    line(79);
    text("MONITOR RISER", 42, 107, 11, mono, blue);
    text(size, 570, 107, 11, mono, muted, true);
    page.drawImage(await illustration(doc, plates[i]), {
      x: 42,
      y: 390,
      width: 528,
      height: (528 * 280) / 540,
    });
    page.drawRectangle({
      x: 42,
      y: 390,
      width: 528,
      height: (528 * 280) / 540,
      borderColor: rule,
      borderWidth: 0.65,
    });
    text(`0${i + 1}`, 42, 459, 26, mono, blue);
    text(title, 94, 459, 32, bold);
    paragraph(detail, 42, 496, 528, 16, 23);
    let x = 42;
    for (const [id, name] of guideParts(kit, i)) {
      page.drawCircle({
        x: x + 11,
        y: 207,
        size: 11,
        color: paper,
        borderColor: rule,
        borderWidth: 0.8,
      });
      text(id, x + 11 - mono.widthOfTextAtSize(id, 10) / 2, 588.5, 10, mono, blue);
      text(name, x + 29, 589, 12, bold);
      x += bold.widthOfTextAtSize(name, 12) + 47;
    }
    page.drawRectangle({ x: 42, y: 88, width: 528, height: 78, color: paper });
    page.drawRectangle({ x: 42, y: 88, width: 3, height: 78, color: blue });
    text(`CHECK BEFORE ${i === 3 ? "USE" : `STEP 0${i + 2}`}`, 60, 648, 10.5, mono, blue);
    const check =
      i === 0 && delivery
        ? "The tab should slide in by hand and stay snug. Keep both test pieces."
        : reminders[i];
    paragraph(check, 60, 671, 490, 12.5, 17);
    line(726);
    text("MYCUTS  /  PROTOTYPE  /  18 MM PLYWOOD", 42, 751, 10, mono, muted);
    text(`0${i + 1} / 04`, 570, 751, 11, mono, blue, true);
  }
  const url = URL.createObjectURL(
    new Blob([(await doc.save()) as Uint8Array<ArrayBuffer>], { type: "application/pdf" }),
  );
  const link = document.createElement("a");
  link.href = url;
  link.download = `mycuts-riser-${width}x${depth}x${height}-assembly.pdf`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}
