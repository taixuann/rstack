# Output requirements: what a built manuscript, SI, docx and pdf must satisfy

Two style kinds, two templates. **Writing** (manuscript, SI, review): `assets/quarto-paper/`. **Presentation** (talks, report slides): `assets/quarto-slides/`. In both, the look lives in style files and the `.qmd` holds text only. Publisher values come from `specs/`; a value there marked `not specified` is `TODO: unknown` here and is not checked.

`scripts/check_output.py <file> --publisher acs|nature [--widths 9,14]` checks the rows marked **checked**. Run it on every built docx and pdf before a freeze.

## Writing: manuscript and SI

| Requirement | ACS | Nature | Where it is set | Checked |
|---|---|---|---|---|
| Page size | US Letter 8.5 x 11 in (the ACS Word template and the JACS proof) | not specified | reference docx; `papersize` in `_quarto.yml` | yes (ACS) |
| Margins | 1 in = 2.54 cm on all four sides. Never copy an old SI's 1.25 in right margin | not specified | reference docx; `geometry` in `_quarto.yml` | yes (ACS) |
| Font and spacing | Times 12 pt. Double spacing for the manuscript (`TA_Main_Text`), single for the SI | not specified | reference docx styles | no |
| Alignment | Running text Justify, set on the paragraph. Headings, title, authors and the contents list stay left or centred as styled | not specified | `style/postprocess.py` | yes |
| Tables | Full text width, centred. Number cells centred, text cells Justify. Caption above, kept with the table | not specified | `style/postprocess.py` | yes |
| Figure size | Printed width by panels: 9 cm for one panel, 14 cm for two or more in a row. One rule for the whole paper, so panels look alike. Never typed in a qmd | not specified | `width:` in `media/figures.yml` (stored in the PNG, read by `style/labels.lua`) | yes (`--widths`) |
| Panel letters | Upper case, regular, Arial, over the left edge of each panel | lower case, bold | `label:` in `media/figures.yml` | no |
| Figure and table numbers, cross-references | Automatic (`style/labels.lua`). SI prefix "S". Never typed | same | `numbering:` in `_metadata.yml` | no |
| Citations | Superscript, official `american-chemical-society.csl`, manuscript and SI alike; `shortjournal` (CASSI) on each bib entry | `nature.csl` superscript, or `nature-brackets.csl` if the journal asks for [1] | `csl:` in `_metadata.yml` | no |
| SI page numbers | S1, S2, ... in the footer | not specified | reference docx footer | no |
| Figure sources | Prefer SVG (analysis `.svg` + `.pdf`); an SVG panel stays vector in the PDF, Word gets the 600 dpi PNG twin. Every panel names its source; sha256 in `media/sources.lock.yaml`; a changed source blocks a freeze | same | `style/compose_panels.py`, `freeze.py` (in the project `scripts` folder) | yes (`--check`) |

## Outputs

| Output | Requirement |
|---|---|
| docx | The reference look and the file for submission. Open it in Word to check: pandoc and python-docx cannot show layout |
| pdf | Built with xelatex from the same qmd. Same page size, margins and figure widths as the docx. Page breaks and table splits differ from the docx; the docx is the submission file |
| pptx | See below |

## Presentation

| Requirement | Rule | Where it is set |
|---|---|---|
| Layout | One look for all slides of a report: header, date, rule, labelled figures, condition line, source and page number in the footer, on a 1920 x 1080 px canvas | `postprocess.py` constants |
| Text | Slide text, date, source and figure labels come from `slides.qmd`; the script only places them | `slides.qmd` |
| Figures | Read in place from `analysis/` by relative path, never copied | `slides.qmd` |
| Font | One family named in `FONT`; it must be installed where the pptx is opened | `postprocess.py` |
| Units | Figure labels keep unit case (`mV/s`). Never upper-case a label | `postprocess.py` |
| Check | No pptx renderer is bundled. Open in PowerPoint or Keynote | by hand |
