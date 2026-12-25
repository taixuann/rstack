# Build, check and look

1. Copy `../assets/quarto-slides/` into the deck's folder, never over an existing `outline.md`: `docs/reports/<question>/presentation/<date>_<slug>/` for a report deck, `docs/writing/<piece>/slides/<YYYY-MM-DD>/` for a manuscript talk, `decision-frames/slides/` in a frame project. Drawn figures go in that folder's `illustration/<figure>/`.
2. Fill `slides.qmd` (its `README.md` explains the directives; `slide-theme:` picks the look), then `quarto render slides.qmd`.
3. `python3 ../scripts/check_slides.py _output/slides.pptx` exits 0; each `WARN` is fixed or is a real scientific term.
4. Look at every page. A passing check is not enough: no overlap of text, wires or corners, no title baked into an image under its panel letter, no badge or highlight nobody asked for.
   ```bash
   soffice=/Applications/LibreOffice.app/Contents/MacOS/soffice  # or soffice on PATH
   "$soffice" --headless --convert-to pdf --outdir <tmp> <slides.pptx> && pdftoppm -png -r 60 <tmp>/slides.pdf <tmp>/page
   ```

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
