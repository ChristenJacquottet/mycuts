export type Dimension = "width" | "depth" | "height";
export type Kit = Record<Dimension, number> & { divider: boolean; notch: boolean };
type Part = [name: string, count: number, width: number, height: number];

/** What riser.monitor.v1 can build in mm: smallest, largest, and the step of the − and + buttons. */
export const sizes: [Dimension, number, number, number][] = [
  ["width", 450, 1200, 10],
  ["depth", 180, 340, 10],
  ["height", 70, 180, 5],
];
export const standard: Kit = {
  width: 900,
  depth: 240,
  height: 110,
  divider: true,
  notch: true,
};
export const examples = [
  ["Compact", "Make a 450 mm wide monitor riser for a narrow desk, without a divider."],
  ["Two bays", "I need a 900 mm wide monitor riser with two storage bays."],
  ["Extra tall", "A desk shelf 800 mm wide, 260 mm deep and 160 mm tall."],
];
/** The narrowest riser the template builds with a center divider. */
export const dividerMinWidth = 466;
export const routeTitles = ["Plans only", "Flat-pack delivery", "Include assembly"];
/** True for the kits whose files are on this site, built by scripts/build_pages_site.py. */
export const isSample = ({ width, depth, height, divider, notch }: Kit) =>
  ((width === 450 && !divider) || (width === 900 && divider)) &&
  depth === 240 &&
  height === 110 &&
  notch;
export const clamp = (n: number, lo: number, hi: number) => Math.max(lo, Math.min(n, hi));
const factor = (unit = "") =>
  /^(in|")/.test(unit) ? 25.4 : unit === "cm" ? 10 : unit === "m" ? 1000 : 1;
export function parseKit(input: string): { kit?: Kit; error?: string } {
  const text = input
    .trim()
    .toLowerCase()
    .replace(/[”″]/g, '"')
    .replace(/(\d)-(?=[a-z])/g, "$1 ")
    .replace(/\b(millimet(er|re)s?)\b/g, "mm")
    .replace(/\bcentimet(er|re)s?\b/g, "cm");
  const kit: Kit = { ...standard };
  const number = '(\\d+(?:\\.\\d+)?)\\s*(mm|cm|inches|inch|in\\b|"|m\\b)?';
  const join = "\\s*(?:x|×|by)\\s*";
  const pair = text.match(new RegExp(`${number + join + number}(?:${join}${number})?`));
  let understood = false;
  if (pair) {
    const unit = pair[6] || pair[4] || pair[2];
    for (const [i, [key]] of sizes.entries()) {
      if (pair[i * 2 + 1])
        kit[key] = Math.round(+pair[i * 2 + 1] * factor(pair[i * 2 + 2] || unit));
    }
    understood = true;
  } else {
    const terms = ["wide|width|long|length", "deep|depth", "tall|height|high"];
    terms.forEach((term, i) => {
      const label = `\\b(?:${term})\\b`;
      const match =
        text.match(new RegExp(`${number}\\s*${label}`)) ||
        text.match(new RegExp(`${label}\\s*(?:of|is|:|=)?\\s*${number}`));
      if (match) {
        kit[sizes[i][0]] = Math.round(+match[1] * factor(match[2]));
        understood = true;
      }
    });
    if (!understood) {
      const dim = text.match(new RegExp(number));
      if (dim) {
        kit.width = Math.round(+dim[1] * factor(dim[2]));
        understood = true;
      } else if (/narrow|small|compact/.test(text)) kit.width = 450;
    }
  }
  if (
    !text ||
    (!understood &&
      !/riser|monitor|shelf|stand|divider|notch|cable|narrow|small|compact/.test(text)) ||
    /sofa|chair|closet|wardrobe|bookshelf|bed\b|dining table/.test(text)
  )
    return {
      error: "Try a monitor riser or desk shelf, such as “a riser 700 mm wide.”",
    };
  for (const [key, min, max] of sizes)
    if (kit[key] < min || kit[key] > max)
      return {
        error: `Choose a ${key} between ${min} and ${max} mm.`,
      };
  kit.divider =
    kit.width >= dividerMinWidth &&
    !/(?:without|no|remove|skip)[^,.]{0,20}divider|open (?:space|bay|bottom)|(?:one|1|single) bay/.test(
      text,
    );
  kit.notch = !/(?:without|no|remove|skip)[^,.]{0,15}(?:cable|notch)/.test(text);
  return { kit };
}

// The compiler rounds derived positions to 0.1 mm. Without the same rounding, some custom cut
// lists would differ from the generated files.
const tenth = (n: number) => Math.round(n * 10) / 10;

export function specs({ width, depth, height, divider }: Kit) {
  const inset = Math.max(45, tenth(width * 0.08));
  const railWidth = width - 2 * inset;
  const railHeight = height - 18 - tenth(Math.min(18, (height - 18) * 0.2));
  const parts: Part[] = [
    ["Top deck", 1, width, depth],
    ["Side leg", 2, depth, height],
    ["Rear rail", 1, railWidth, railHeight],
    ...(divider ? [["Center divider", 1, depth - 32, height] satisfies Part] : []),
  ];
  return { parts, railWidth, railHeight };
}

export function guideParts(kit: Kit, index: number): [mark: string, name: string][] {
  if (index === 0)
    return [
      ["1×", "Test tab"],
      ["1×", "Slotted gauge"],
    ];
  if (index === 3)
    return [
      ["+", "Wood glue"],
      [kit.divider ? "5×" : "4×", "Fitted boards"],
    ];
  return specs(kit)
    .parts.map(([name, count], i): [string, string] => [
      "ABCD"[i],
      count === 2 ? "Side legs" : name,
    ])
    .slice(index === 1 ? 1 : 0);
}

export function steps(
  { divider, notch }: Kit,
  delivery = false,
): [title: string, detail: string][] {
  return [
    [
      "Test the fit",
      delivery
        ? "Unpack the boards and two test pieces. Slide the tab into the 0.1 mm slot. If it sticks or wobbles, check with the shop before you build."
        : "Cut both test pieces first. Find the snug slot that slides on without force. If it differs from 0.1 mm per side, update the plans before cutting the boards.",
    ],
    [
      "Join the base",
      (divider ? "Slide divider D into the middle of rail C. " : "") +
        "Fit rail C into both legs B. Keep the tabs pointing up. Check the base sits square without glue.",
    ],
    [
      "Lower the deck",
      (notch ? "Face the cable notch toward the back. " : "") +
        "Line up all " +
        (divider ? "six" : "four") +
        " tabs and lower the deck straight down. Check that the tabs sit flush with the top.",
    ],
    [
      "Glue the joints",
      "Once everything fits, take it apart. Brush wood glue onto each tab and repeat steps 2 and 3. Follow the glue’s cure time. Load testing is still pending.",
    ],
  ];
}
