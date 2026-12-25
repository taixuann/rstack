# Design

`postprocess.py` sets all of this; change the look there, not by hand in the `.pptx`.

## Canvas and type

16:9, `13.333 x 7.5 in`, `0.89 in` margins (`11.55 in` content width). Arial, or Helvetica by `font:` in the YAML. Nothing below `10.5 pt`.

| Element | Style | Colour | Position |
|---|---|---|---|
| Title page kicker | 20 pt bold uppercase | `#1F4E8C` | `y=2.45` |
| Deck title | 44 pt bold (38 over 40 characters) | `#000000` | `y=2.90`, rule `y=4.45` |
| Author, date | 20 pt | `#1B2430` | `y=4.65` |
| H1 | 24 pt bold | `#000000` | `y=0.39` |
| H2 | 16 pt bold | `#1F4E8C` | `y=0.88`, rule `y=1.32` |
| Panel letters `A B C` | 24 pt regular | `#000000` | top left of each panel |
| Body | 16 pt | `#1B2430` | content area |
| Caption | 14 pt, `Fig. N.` bold, centred | `#1B2430` | below the figure |
| Band | 12 pt bold uppercase label, 16 pt text | `#1F4E8C`, `#1B2430` | `y=6.16` |
| Footer | 12 pt | `#6B7280` | bottom |

White background, those colours only, no gradients, no shadows. No decorative icons or images: a picture is there to show something.

**Figure zone:** `y=1.52..5.44` with a band; without one it may grow to `h=4.64` and the caption follows. An image wider than about 2.9:1 already fills the width; redraw it taller (about 2.55:1) to make it bigger. Compared figures get the same kind of page. No headers floating over panels.

## Text and symbols

- Separator `" - "`; no middle dot, no ellipsis.
- Never `$...$`. In body and tables use Pandoc: `*R*~s~`, `cm^2^`, Unicode Greek. In headings, `Subtitle:`, `Caption:`, bands and `Ref:` use plain Unicode and name a subscripted symbol in words. In SVG diagrams use italic and `baseline-shift`.

## Tables

Journal style: horizontal rules only (under the header, between row groups, at the bottom); no fills; bold header and group names written once, blank cells below; numbers right-aligned with units in the header; full width. `Table: ...` in the notes puts the `Table N.` caption above.

## Footer

Right: `n / total` on every page but the title. Left: `Ref: Author (Year), Journal` only for outside sources. No internal paths.

## Readability

Dark text on white (contrast at least 4.5:1, better 7:1). Meaning never rests on colour alone. Check that text inside figures still reads on the rendered page at small size.
