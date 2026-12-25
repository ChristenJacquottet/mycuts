# MyCuts / Made to Measure

Approved landing page · 24 December 2026

Start with a furniture idea, turn it into a measured plan, then choose how much of the build to take on.

[Open the offline design review](index.html) after downloading the folder. Choose a view to inspect it at full size. The images record design intent and the interaction checklist describes the behavior.

[Desktop](desktop.webp) · [Phone](phone.webp) · [Flat pack](flat-pack.jpg) · [Open kit](open-kit.jpg) · [Manual](manual.jpg) · [Pricing](pricing.jpg)


[Example four-page assembly guide](sample-guide.pdf) · [Supplier marks and terms](marks.md)

![Approved MyCuts desktop view](desktop.webp)

## Design decisions

The drawing should explain the product before the reader scrolls. Keep the joinery mark, cobalt drafting grid, birch, ink and fine dimension lines. The exploded view belongs to plans. The flat pack arrives in a labeled box that opens. Installation belongs in Fig. 03.

Keep all three paths connected to the same design. Offer plans and CAD, a shipped CNC-cut kit with supplies and illustrated instructions, or a separate installation quote. Show the supplier choices and the independent installer directory in context.

An assembly guide should feel like a printed document. Put Fit, Base, Deck and Glue in the toolbar above the sheet. Retain the page number, step-specific illustrations, parts key and four-page PDF for the current configuration. The footer carries the drawing through to pricing, local setup and MCP instructions.

## Product integration

Keep the existing showcase, kit archives, fabrication checks and self-hosting instructions reachable. The front door can share a site with the generated showcase under a separate path. Verify all paths under the project subdirectory as well as at the server root.

## Review checklist

- [ ] Change size, divider and cable notch. Switch between drawing, exploded parts, closed box and opened package without losing the plan.
- [ ] Download a standard sample archive, then try a custom brief. Never label a custom brief as cut-ready CAD. Keep sample plans and physical qualification limits clear.
- [ ] Page through the manual on a phone. Expand and close it, use the keyboard and download the PDF. Verify all four pages match the dimensions and parts.
- [ ] Open pricing, installation and MCP help via the footer or a direct link. Preserve the kit on return. Treat pricing as free local plans and separate supplier and assembly quotes. No implied partnership, actual order or automatic booking.
- [ ] Check the approved desktop and phone views, keyboard focus, reduced motion and narrow layouts down to 320 px. Confirm links work on a fresh load and the console stays clean.

## Source history

The first commit adding this folder preserves the editable React study in `prototype/`. Use the history of this directory to recover that version if the components have moved into the product. The desktop and phone captures are the visual reference. The source study uses independent motion and browser controls where needed. Product navigation, sample generation and final hosting paths belong to the application.
