# Design

`postprocess.py` sets all of this; change the look there, not by hand in the `.pptx`.

## Themes

Every size, colour and position lives in a theme file, `assets/quarto-slides/themes/<name>.yaml`; no number is repeated here or in a script. Pick one with `slide-theme: <name>` in `slides.qmd`. `default` holds every setting; another theme writes `extends: default` and only what differs. A misspelt setting stops the build. The background is always white. To change the look of one deck, edit its copied `themes/`.

| Theme | Look |
|---|---|
| `default` | navy accent, dark rules |
| `minimal` | minimal: warm near-black, grey second line, hairline rules, no colour accent |

## Layout rules

- White background, the theme's colours only, no gradients, no shadows, no decorative icons or images.
- A figure grows into the space of a missing band and its caption follows; a very wide image already fills the width, so redraw it taller to make it bigger. Compared figures get the same kind of page.
- No headers floating over panels; panel letters sit at each panel's top left.

## Text and symbols

- Separator `" - "`; no middle dot, no ellipsis.
- Never `$...$`. In body and tables use Pandoc: `*R*~s~`, `cm^2^`, Unicode Greek. In headings, `Subtitle:`, `Caption:`, bands and `Ref:` use plain Unicode and name a subscripted symbol in words. In SVG diagrams use italic and `baseline-shift`.

## Tables

Journal style: horizontal rules only (under the header, between row groups, at the bottom); no fills; bold header and group names written once, blank cells below; numbers right-aligned with units in the header; full width. `Table: ...` in the notes puts the `Table N.` caption above.

## Footer

Right: `n / total` on every page but the title. Left: `Ref: Author (Year), Journal` only for outside sources. No internal paths.

## Readability

Dark text on white with strong contrast; check a theme's greys on the rendered page. Meaning never rests on colour alone. Check that text inside figures still reads on the rendered page at small size.
