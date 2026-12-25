# Build, check and look

Every deck is made and built with `../scripts/deck.py`. **Never hand over a deck that was not built this way: the check is part of the render.**

| Step | Command |
|---|---|
| New deck | `python3 ../scripts/deck.py new <dir>` |
| Old deck, new layout and checker (`slides.qmd` untouched, old files kept in `.old/`) | `python3 ../scripts/deck.py update <dir>` |
| After every edit | `python3 ../scripts/deck.py build <dir>` |

`<dir>` is `docs/reports/<question>/presentation/<date>_<slug>/` for a report deck, `docs/writing/<piece>/slides/<YYYY-MM-DD>/` for a manuscript talk, `decision-frames/slides/` in a frame project. Drawn figures go in its `illustration/<figure>/`; `slides.qmd` directives are explained in its `README.md`.

`build` renders, runs the check, and writes page images to `_output/pages/`. Fix every `FAIL`; each `WARN` is fixed or is a real scientific term. Then look at every page: a passing check is not enough (no overlap of text, wires or corners, no title baked into an image under its panel letter, no badge or highlight nobody asked for).

## Layouts `postprocess.py` detects

| Layout | From |
|---|---|
| `title` | first page with title, author, date and no image |
| `figure-full` | one image |
| `figure-compare` | 2-3 images side by side |
| `figure-text` | one image (left, about 58%) and text |
| `text-only` | bullets or a table |

## Beamer (only when a venue requires LaTeX PDF)

Start from `../assets/beamer_template_conference.tex` or `beamer_template_seminar.tex`, strip every sample text, `latexmk -pdf`. Code needs `[fragile]` frames; use `\\appendix` for backup pages. The page rules in `SKILL.md` apply; `check_slides.py` does not read PDF.
