# Format rules

One list of what every page must satisfy. `deck.py build` enforces it in layers and fails on a **FAIL**:

1. `check_slides.py` reads the `.pptx` (**file**).
2. `check_pages.py` checks where every picture comes from (**source**, run before render in `deck.py build` even when LibreOffice or `pdftoppm` page checks cannot) and reads the rendered pages, which is what the reader sees (**page**). `check_pages.py --selftest` proves those checks can fail.
3. **look**: no script can judge it. Before a deck is called done, a fresh reviewer (the `critic` agent, reader
   mode) reads every rendered page against the look rows, then the user decides.

When the user corrects something, add a row here; if a script can test it, add the check and a case that fails it.
An exception is written where it applies, with a reason and a date (for a picture: `waiver:` in `media/sources.yaml`).

| Item | Rule | How |
|---|---|---|
| Figure caption | below the figure, centred, `Fig. N.` in order | file |
| Figure caption distance | within 0.5 in of the figure above it | page |
| Table caption | above the table, centred, `Table N.` in order | file |
| Table values | every column after the first is centred, header included; row labels left | file |
| Table style | horizontal rules only, no fills, full content width, units in the header. A header `Group :: Column` is drawn as a merged group | file |
| Picture size | embedded pictures are resampled to 300 dpi at the size shown | done by the build |
| In-deck links | every `#name` link has a slide with `Anchor: name` | file (the build stops) |
| Figure number | a page with a picture has `Fig.` or `Scheme` (outline pages excepted) | file |
| Fonts | theme fonts only, never under the theme's smallest size | file |
| Text | no `·`, ellipsis or `$...$`; no file paths or internal IDs | file |
| Appendix | tables or raw multi-panel figures, not bullet lists | file |
| Heading stack | heading, second line and rule stay within 0.3 in of each other | page |
| Overlap | no text on text, no text on a picture (single panel letters excepted), nothing off the page | page |
| Side pages | a side-page figure fills 85% of the height or 90% of its width budget | page |
| Data figures | anything resolving into `analysis/` is linked only as PDF and only through a `results/` folder link (both `![](...)` and `Panel:`); never a direct `analysis/` path, never a non-PDF, never a `media/` copy whose `source:` is under `analysis/` or `results/` (no waiver) | source (FAIL) |
| Locked figures | in a frame project (`decision-frames/` above the deck), every data figure matches its `lock.yaml` (`draft.py`); `figures: draft` in YAML turns not-locked into WARN and adds `DRAFT` to every content page footer; `figures: draft` with no unlocked figure is a WARN (remove it from the final deck) | source (FAIL; WARN if `figures: draft`) |
| PDF rasterization | PDFs convert to PNG only during build via `pdf-to-png.lua` (and `postprocess.py` for `Panel:`) into the untracked `_raster/` folder; missing or failed `pdftoppm` stops the build | build |
| Panels | each panel is its own figure; a 3rd panel uses `Panel: <path>` in `::: notes`; white borders cropped in PNG pixels (never PowerPoint crop property), one scale, `0.3` in margin; `A`, `B`, `C` are PowerPoint text at theme size (`figure.panel_letter.size`), excluded from heading checks (never pre-compose data panels) | build, file, page |
| Picture source | photos and borrowed figures are listed in `media/sources.yaml` with an existing `source:` (or `waiver:` when not from `analysis/`/`results/`) | source |
| Diagrams | built by a script under `illustration/` that does not read from `results/` or `analysis/` (comments ignored), and passing the `scientific-illustration` layout check | source |
| Text columns | no two columns of bullets | look |
| Headings | H1 names the part (`From raw to number - ...` for how data becomes a number); H2 names what this page shows, only that: the samples or junctions, not their results | look |
| Heading 2 length | 45 characters at most, no sentence (`.` at the end or `;`), no value in nm or % | source |
| Diagram kind | box logic only where there is nothing to show; a page about processing images shows the images | look |
| Annotation | no titles or notes drawn on a figure; a value may be written inside a plot where it reads better (a step between its two peaks); a scale bar may stay | look |
| Panel alignment | frames of stacked panels share left edge and width | look |
| Data plots | axis range fits the data: no large empty stretch beside the features being compared | look |
| Meaning of colour | one colour per meaning across the deck, with a legend | look |
