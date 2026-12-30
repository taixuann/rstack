# Format rules

One list of what every page must satisfy. `deck.py build` enforces it in layers and fails on a **FAIL**:

1. `check_slides.py` reads the `.pptx` (**file**).
2. `check_pages.py` reads the rendered pages, which is what the reader sees (**page**), and where every picture
   comes from (**source**). `check_pages.py --selftest` proves those checks can fail.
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
| Table style | horizontal rules only, no fills, full content width, units in the header | file |
| Figure number | a page with a picture has `Fig.` or `Scheme` (outline pages excepted) | file |
| Fonts | theme fonts only, never under the theme's smallest size | file |
| Text | no `·`, ellipsis or `$...$`; no file paths or internal IDs | file |
| Appendix | tables or raw multi-panel figures, not bullet lists | file |
| Heading stack | heading, second line and rule stay within 0.3 in of each other | page |
| Overlap | no text on text, no text on a picture (single panel letters excepted), nothing off the page | page |
| Side pages | a side-page figure fills 85% of the height or 90% of its width budget | page |
| Picture source | read from `analysis/` or `illustration/`, or listed in `media/sources.yaml` | source |
| Diagrams | built by a script under `illustration/` and passing the `scientific-illustration` layout check | source |
| Text columns | no two columns of bullets | look |
| Headings | H1 names the part (`Analysis - ...` for how data becomes a number); H2 names what this page shows, only that: the samples or junctions, not their results | look |
| Diagram kind | box logic only where there is nothing to show; a page about processing images shows the images | look |
| Annotation | no titles or notes drawn on a figure; a value may be written inside a plot where it reads better (a step between its two peaks); a scale bar may stay | look |
| Panel alignment | frames of stacked panels share left edge and width | look |
| Data plots | axis range fits the data: no large empty stretch beside the features being compared | look |
| Meaning of colour | one colour per meaning across the deck, with a legend | look |
