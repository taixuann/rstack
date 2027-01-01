# Build, check and look

Every deck is made and built with `../scripts/deck.py`. **Never hand over a deck that was not built this way: the check is part of the render.**

| Step | Command |
|---|---|
| New deck | `python3 ../scripts/deck.py new <dir>` |
| Frame-setup deck | `python3 ../scripts/deck.py frame <dir>` |
| Method figure from example data (`afm`, `dc-iv`) into `<dir>/media/` | `python3 ../scripts/deck.py method <dir> <technique>` |
| Old deck, new layout and checker (`slides.qmd` untouched, old files kept in `.old/`) | `python3 ../scripts/deck.py update <dir>` |
| After every edit | `python3 ../scripts/deck.py build <dir>` |

`<dir>` is `docs/reports/<question>/presentation/<date>_<slug>/` for a report deck, `docs/writing/<piece>/slides/<YYYY-MM-DD>/` for a manuscript talk, `decision-frames/slides/` in a frame project. Drawn figures go in its `illustration/<figure>/`; `slides.qmd` directives are explained in its `README.md`.

`build` first runs `check_pages.py --sources <dir>` (even when LibreOffice or `pdftoppm` page checks cannot run), checking every `![](...)` and `Panel:` line against the hard rules in `references/format-rules.md`: data figures must be PDF linked through `results/` (never direct `analysis/`, never non-PDF, never a `media/` copy whose `source:` is under `analysis/` or `results/`, even with a waiver), locked in frame projects (`figures: draft` turns lock checks to `WARN` and puts `DRAFT` in every content page footer), and `illustration/` builder scripts must not read from `results/` or `analysis/`.

During `quarto render`, `pdf-to-png.lua` converts PDF `![](...)` figures to PNG inside the untracked `_raster/` folder using `pdftoppm -png -singlefile -scale-to 4000`, and `postprocess.py` does the same for PDF `Panel:` lines before `shrink_pictures` resamples to 300 dpi at the shown size. A missing `pdftoppm` or failed conversion stops the build. `check_slides.py` checks the `.pptx`, then `deck.py build` renders page images to `_output/pages/` and runs `check_pages.py --pages <dir>`. Fix every `FAIL`; each `WARN` is fixed or is a real scientific term or draft figure. Then look at every page: a passing check is not enough (no overlap of text, wires or corners, no title baked into an image under its panel letter, no badge or highlight nobody asked for).

`.gitignore` in the deck template ignores `_raster/`, `_output/`, `.quarto/`, and `**/*.quarto_ipynb`; `deck.py update` delivers `pdf-to-png.lua` and ensures `_raster/` is ignored.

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
