# Design

The rules every theme follows. Sizes, colours and positions are not here: `themes.md`.

## Layout rules

- White background, the theme's colours only, no gradients, no shadows, no decorative icons or images.
- **Never use 2-column text/bullet slides.** Text-only slides stay single-column (≤4-5 short lines). Prefer clean diagrams (numbered outline, swimlane directions, workflow with stars on data-saving steps, visual status cards/roadmap) or full-width tables. Use `:::: {.columns}` only for **2 side-by-side images** or **1 image + short text**.
- A figure grows into the space of a missing band and its caption follows; a very wide image already fills the width, so redraw it taller to make it bigger. Compared figures get the same kind of page.
- No headers floating over panels; panel letters sit at each panel's top left.
- A tall or near-square figure (a junction grid, a stack of panels) goes on a side page: add `Layout: side` to the slide's notes. The figure takes the full height; the heading, the rule directly under it, and the caption sit in a right-hand column. One main figure, optionally a second small one (a summary map) as the second column: it goes under the caption. No body text, table or band. A figure wider than about 1.5:1 gains little.

## Text and symbols

- Separator `" - "`; no middle dot, no ellipsis.
- Never `$...$`. In body and tables use Pandoc: `*R*~s~`, `cm^2^`, Unicode Greek. In headings, `Subtitle:`, `Caption:`, bands and `Ref:` use plain Unicode and name a subscripted symbol in words. In SVG diagrams use italic and `baseline-shift`.

## Tables

Journal style: horizontal rules only (under the header, between row groups, at the bottom); no fills; bold header and group names written once, blank cells below; every value column centred, units in the header; full width. `Table: ...` in the notes puts the `Table N.` caption above.

## Footer

Right: `n / total` on every page but the title. Left: `Ref: Author (Year), Journal` only for outside sources. No internal paths.

## Readability

Dark text on white with strong contrast; check a theme's greys on the rendered page. Meaning never rests on colour alone. Check that text inside figures still reads on the rendered page at small size.
