# Output requirements: what a built manuscript, SI, docx and pdf must satisfy

Writing (manuscript, SI, review): `assets/quarto-paper/`. Slides have their own rules and template in `scientific-slides`.

`scripts/check_output.py <file> --publisher acs|nature [--widths 9,14]` checks the rows marked **checked**. Run it on every built docx and pdf before a freeze.

## Writing: manuscript and SI

| Requirement | ACS | Nature | Where it is set | Checked |
|---|---|---|---|---|
| Page size | US Letter 8.5 x 11 in (the ACS Word template and the JACS proof) | not specified | reference docx; `papersize` in `_quarto.yml` | yes (ACS) |
| Margins | 1 in = 2.54 cm on all four sides. Never copy an old SI's 1.25 in right margin | not specified | reference docx; `geometry` in `_quarto.yml` | yes (ACS) |
| Font and spacing | Times 12 pt. Double spacing for the manuscript (`TA_Main_Text`), single for the SI | not specified | reference docx styles | no |
| Alignment | Running text Justify, set on the paragraph. Headings, title, authors and the contents list stay left or centred as styled | not specified | `style/postprocess.py` | yes |
| Tables | Journal style (see *Tables* below), kept with its caption | not specified | `style/postprocess.py` | yes |
| Figure size | Printed width by panels: 9 cm for one panel, 14 cm for two or more in a row. One rule for the whole paper, so panels look alike. Never typed in a qmd | not specified | `width:` in `media/figures.yml` (stored in the PNG, read by `style/labels.lua`) | yes (`--widths`) |
| Panel letters | Upper case, regular, Arial, over the left edge of each panel | lower case, bold | `label:` in `media/figures.yml` | no |
| Figure and table numbers, cross-references | Automatic (`style/labels.lua`). SI prefix "S". Never typed | same | `numbering:` in `_metadata.yml` | no |
| Citations | Superscript, official `american-chemical-society.csl`, manuscript and SI alike; `shortjournal` (CASSI) on each bib entry | `nature.csl` superscript, or `nature-brackets.csl` if the journal asks for [1] | `csl:` in `_metadata.yml` | no |
| SI page numbers | S1, S2, ... in the footer | not specified | reference docx footer | no |
| Figure sources | Prefer SVG (analysis `.svg` + `.pdf`); an SVG panel stays vector in the PDF, Word gets the 600 dpi PNG twin. Every panel names its source; sha256 in `media/sources.lock.yaml`; a changed source blocks a freeze | same | `style/compose_panels.py`, `freeze.py` (in the project `scripts` folder) | yes (`--check`) |

## Tables (manuscripts, SI and reports)

Every table is a journal table. A venue's own instruction wins where it differs.

- Horizontal rules only: under the header, between row groups and at the bottom. No top rule, no vertical lines, no fills, no banding.
- Bold header. In a grouped table the group name is bold in the first column and written once; the cells below it stay blank. A table without groups has no inner rules.
- Numeric columns right-aligned, text left. Units go in the header, not in the cells.
- A `Table N.` caption (bold label) above the table. Full content width.

| Output | How | Automatic | By hand |
|---|---|---|---|
| docx | `: Caption. {#tbl:x}` above the table | rules, widths, alignment, bold | units, blank cells; label comes from `style/labels.lua` |
| pdf | same source | no top rule, caption label from `style/labels.lua` | `--:` for numeric columns, `**bold**` header and group cells, `tbl-colwidths: [..]` for full width, `\midrule{}` at the start of a group's first cell |
| Markdown reports | `**Table N.**` line above the table | none | all of the above; the renderer draws the lines |

Two-level (spanner) headers are not automated in any output.

## Outputs

| Output | Requirement |
|---|---|
| pdf | Default primary manuscript output, built with Quarto (`quarto-paper` -> xelatex) from `.qmd`. Must match the publisher's page size, margins, and figure widths (`check_output.py`). |
| docx | Generated alongside `.pdf` when collaborating with supervisors/co-authors or when the journal requires Word submission. Open it in Word to check: pandoc and python-docx cannot show layout |
| tex | Optional source export when a venue mandates LaTeX source submission |
