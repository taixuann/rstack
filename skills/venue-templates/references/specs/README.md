# Publisher specs index

Official author-guideline values for two publishers. Read on **2026-11-29**. Each value has a source key. The key table is at the top of each file.
Use these to set style files (reference.docx, preamble.tex, CSL). Do not take values from `../nature_science_style.md`: it describes structure and was not checked against these pages.

| File | Scope |
|---|---|
| [nature.md](nature.md) | Nature, Nature Communications, Nature Materials, Nature Nanotechnology, Nature Electronics, Scientific Reports |
| [../article-types.md](../article-types.md) | Which article types these specs cover (Article, Communication, Letter) and the families they map to |
| [../output-requirements.md](../output-requirements.md) | What a built docx, pdf and pptx must satisfy; `scripts/check_output.py` checks it |
| [acs.md](acs.md) | JACS, ACS Nano, ACS Applied Materials & Interfaces, Nano Letters, Chemistry of Materials, ACS Applied Electronic Materials, Langmuir |

Each file: publisher-wide rules, then journal differences, then one side-by-side table.

## Read this first

- Nature gives two sets of print figure sizes: 90 / 180 / 170 mm (formatting guide) and 89 / 183 / 247 mm (final-submission page). Both are kept and tagged by stage.
- Nature Materials, Nanotechnology and Electronics: initial submission has no format rules. Final text must be Word or LaTeX, not PDF.
- ACS gives figure sizes in points and inches. mm values are marked **derived**.
- ACS expects figures embedded in the text at first submission (Fast Format).
- Nano Letters states its length limit two ways (see `acs.md`).

## Gaps (all marked `not specified` in the files)

**Both publishers**
- Manuscript page size and margins: no guideline page states them.
- Embedded-font, PDF/A, PDF/X and metadata checks for the manuscript: not stated (only figure fonts for Nature; TOC EPS for ACS).

**Nature family**
- Line numbers: only Nature (and PDF initial files) say to add them. Nature Communications, Nature Materials, Nanotechnology, Electronics and Scientific Reports: not specified.
- Nature column layout, page numbering and print-table width: not specified.
- Nature Communications: figure text size, panel-label size, legend limit are not given. Only widths, dpi and formats are.
- Nature Materials, Nanotechnology, Electronics: legend word limit (says "the limit of the article type"), title limit, SI size cap, initial-file size cap, single/double column mm width (only "at most 180 mm" panels).
- Scientific Reports: figure widths in mm, figure font size, SI naming beyond "Supplementary Table S1".
- Bold legend title rule: not stated for figure legends.
- Colour-figure print fee amount: not stated.

**ACS**
- Font and line spacing for every journal except JACS (Times, Symbol, 1.5 or double) and Langmuir (single or double).
- Line numbers, LaTeX rules, equation format (the "ACS Math Style Sheet" was not read).
- Accepted figure file formats, colour mode (RGB/CMYK) for figures, panel-label style.
- Caption length limit, bold title, panel descriptions, units and `n`.
- Table width limit.
- SI: file types, size cap, numbering (only Langmuir states Figure S1 / Table S1 and S1, S2 page numbers), single-PDF rule (only Langmuir).
- Abstract limit: Chemistry of Materials and Langmuir Articles. Word or page limit: AMI, Chemistry of Materials. Reference caps: all except ACS AEM.
- TOC graphic requirement for AMI, Nano Letters, ACS AEM and Langmuir Articles.
- ACS Word template contents (margins, fonts): the `.dotx` files were not downloaded.

**Blocked pages (no values taken)**
- `pubs.acs.org/page/4authors/submission/software.html`, `/page/publish/fast_format`, `/series/styleguide`: Cloudflare security check, HTTP 403, also in the in-app browser. No bypass attempted.
- `researcher-resources.acs.org/publish/fast_format`, `/graphics`, `/supporting_information`, `/document_templates`, `/style_guide`: HTTP 403.

**Not fetched (could hold more values)**
- Nature "brief guide" PDFs, the Nature Portfolio sizing page, ACS Math Style Sheet, ACS Style Quick Guide, Word/LaTeX `achemso` templates.

## Quarto notes

- Build the manuscript for submission as Word or LaTeX for Nature Materials, Nanotechnology, Electronics (final) and Scientific Reports (revision). A PDF only works at initial submission.
- Figures: export vector with embedded TrueType 42 fonts (Nature). Matplotlib `pdf.fonttype = 42`.
- ACS SI: Langmuir wants one PDF with a cover page. For the other ACS journals use one PDF anyway and number pages S1, S2 as a safe choice. That is not a rule from the guidelines.
