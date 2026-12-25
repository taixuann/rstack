# style/

Everything that decides how the documents look. The `.qmd` files only use these names.

| File | Job |
|---|---|
| `manuscript.docx`, `si.docx` | Word reference-docs: page size, margins, fonts, spacing, caption and table styles, footer. `manuscript.docx` is built from the ACS Word template with `make_reference_docx.py`. US Letter. Check them in Word. |
| `preamble*.tex`, `style.lua` | The same for PDF (xelatex). `style.lua` maps style names to LaTeX. |
| `american-chemical-society.csl`, `nature.csl`, `nature-brackets.csl` | Official CSL files (citation-style-language/styles). ACS and Nature are superscript, for the manuscript and the SI alike; `nature-brackets` gives [1]. Set `csl:` per document in `_metadata.yml`. Journal short names come from `shortjournal` in `references.bib`. Other journals: `references/specs/citations.md` of the venue-templates skill. |
| `labels.lua` | Numbers figures, schemes, tables, equations and sections, and resolves the references to them. Config: the `numbering:` block of `_metadata.yml` (prefix, names, caption styles). |
| `compose_panels.py` | Pre-render: builds figures from source images with panel letters, and records every source in `media/sources.lock.yaml`. A figure with an SVG panel is composed as one SVG (panels stay vector, letters are text) and written as `.svg`, `.pdf` (used by PDF output, swapped in by `labels.lua`) and `.png` (600 dpi, for Word). Config: `media/figures.yml`. |
| `postprocess.py` | After render: docx touch-ups pandoc cannot do (journal-style tables, keep figure with caption). |
| `make_reference_docx.py` | Builds a reference-doc from a journal's own Word manuscript. |
| `../scripts/freeze.py` | At a submission: build, copy outputs to `publication/submitted/<round>/`, hash, commit, tag. |

## Writing numbered things

- Figure: `![Caption.](../../media/_composed/figure-1.png){#fig:name width=15cm}`. Scheme: `#sch:name`. Table: `: Caption. {#tbl:name}` above the table. Section: `# Title {#sec:name}`. Equation: `$$ ... $$ {#eq:name}`.
- Refer to them with `@fig:name`, `@tbl:name`, `@sec:name`, `@eq:name`. A panel letter goes after: `@fig:name [B]` gives "Figure 1B".
- Numbers and the word "Figure" are never typed. Order of appearance sets the number.
- `{#sec:contents}` on an empty div fills in the list of sections.
- Do not use `fig-`, `tbl-`, `eq-`, `sec-` ids: Quarto's own cross-referencing takes those.
- Citations are `[@key]` from `references.bib`. Never typed numbers.
- The metadata key is `numbering`, not `labels` (Quarto uses `labels`).

## Figures and where they come from

- Every figure in a `.qmd` is `media/_composed/<name>.png`, built from `media/figures.yml`. Panels are read in place, not copied.
- Each panel says where it came from: `kind: analysis` (a promoted artifact under `analysis/`), `design` (under `figures/design/`, all authored artwork, SVG preferred) or `external` (with `origin`: who made it, when, from what).
- `media/sources.lock.yaml` holds the sha256 of every source. If a source changes, the build prints CHANGED and keeps the old record until you run `python3 style/compose_panels.py --accept`. `freeze.py` refuses to freeze while anything is changed or unrecorded.

## Git

One repository at the project root. Not tracked: `_output/`, `media/_composed/`, `.quarto/`, large binaries (`*.pptx`, `*.key`). A submission is frozen with `scripts/freeze.py <round>`, which copies the outputs into `publication/submitted/<round>/` and tags the commit `<piece>/<round>`.
