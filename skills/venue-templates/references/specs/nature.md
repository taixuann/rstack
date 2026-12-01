# Nature (Springer Nature) manuscript and SI specs

Access date for every source: **2026-11-29**. Values were read from the pages below. Nothing is from memory.
`not specified` means the page does not state it. The "where looked" is given.
Stage tags: **initial** = first submission. **final** = after acceptance in principle (AIP).
Nature-family initial submissions are format-free. Final rules are what a build must meet.

## Sources

| Key | URL |
|---|---|
| N-FMT | https://www.nature.com/nature/for-authors/formatting-guide |
| N-INI | https://www.nature.com/nature/for-authors/initial-submission |
| N-FIN | https://www.nature.com/nature/for-authors/final-submission |
| N-SI | https://www.nature.com/nature/for-authors/supp-info |
| N-FIG | https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/ |
| N-ED | https://www.nature.com/documents/Extended_Data_guide.pdf |
| NC-ART | https://www.nature.com/ncomms/submit/article |
| NC-SUB | https://www.nature.com/ncomms/submit/how-to-submit |
| NM-CON | https://www.nature.com/nmat/content |
| NM-FMT | https://www.nature.com/nmat/submission-guidelines/aip-and-formatting |
| NM-INI | https://www.nature.com/nmat/submission-guidelines/initial-formatting |
| NM-PREP | https://www.nature.com/nmat/submission-guidelines/preparing-your-submission |
| NN-CON | https://www.nature.com/nnano/content |
| NN-FMT | https://www.nature.com/nnano/submission-guidelines/aip-and-formatting |
| NE-CON | https://www.nature.com/natelectron/content |
| NE-FMT | https://www.nature.com/natelectron/submission-guidelines/aip-and-formatting |
| SR | https://www.nature.com/srep/author-instructions/submission-guidelines |

Not fetched: any PDF "brief guide" linked from journal pages (for example https://www.nature.com/documents/ncomms-submission-guide.pdf).

---

## Part 1. Publisher-wide rules (Nature Portfolio)

Rules below come from the Nature pages and the Nature Portfolio figure guide. The sister journals repeat them. Journal differences are in Part 2.

### 1.1 Manuscript

| Item | Value | Stage | Source |
|---|---|---|---|
| Page size | not specified (looked: N-FMT, N-INI, N-FIN, NC-SUB, SR) | | |
| Margins | not specified (same pages) | | |
| Font (Nature) | "standard" font, preferably 12-point Times New Roman | final | N-FMT, N-FIN |
| Font (Word, Nature Materials/Nano/Electronics) | all standard fonts accepted. Symbol font for Greek | final | NM-FMT |
| Font (LaTeX) | default Computer Modern, one `.tex` file, standard class files, no personal macros | final | NM-FMT, SR |
| Sub/superscripts | use real super/subscript format, not raised or lowered | final | N-FIN |
| Line spacing | Nature: double-spaced | initial and final | N-FMT |
| Line numbers | Nature: include line numbers in text. PDF: number all lines. The system numbers Word files | initial | N-FMT, N-INI |
| Paragraphs | single return between paragraphs. No indent. No page breaks at section ends | final | N-FIN |
| Columns | single-column text for Nature Communications and Scientific Reports. Nature: not specified | | NC-SUB, SR |
| Page numbers | Nature Communications and Scientific Reports: Arabic numeral in footer. Nature: not specified | | NC-SUB, SR |
| Initial file | one Word or PDF with text and figures. Nature: up to 30 MB. Legend with its figure | initial | N-FMT |
| Initial file (Nature family) | PDF, Word, or TeX/LaTeX as compiled PDF | initial | NM-INI |
| Final file | Nature: Word preferred, LaTeX accepted with PDF. Materials/Nano/Electronics: Word or LaTeX, **no PDF** | final | N-FIN, NM-FMT |
| Title (Nature) | at most two lines in print = 75 characters with spaces | | N-FMT, N-INI |
| Summary/abstract (Nature) | ~200 words, referenced, "Here we show" statement | | N-FMT |
| Article length (Nature) | 6-page article ~2,500 words text + 4 modest display items. 8-page ~4,300 words + 5–6 items. Page ~1,250 words | | N-FMT |
| References limit (Nature) | guideline up to 50 in main text. Methods-only refs not counted | | N-FMT |
| Methods (Nature) | guideline not above 3,000 words. Short bold subheadings. No figures or tables in Methods | | N-FMT |
| Section order (Nature, final) | title, authors, affiliations, bold first paragraph, main text, references, tables, figure legends, Methods, acknowledgements, funding, author contributions, competing interests, additional information, Extended Data legends | final | N-FIN |
| Reference style | numbered by order of appearance, superscript in text. Titles required. Article titles upright, first word capitalised. Journal names italic, abbreviated. Volume bold. List all authors unless more than five, then first author et al. | | N-FMT |
| BibTeX | do not submit `\bibliography`. Paste the `.bbl` list into the `.tex`. Numerical citation only. Not alphabetical | final | N-FIN |
| EndNote fields | remove linked fields (EndNote codes) before upload | final | N-FIN |

### 1.2 Figures

| Item | Value | Stage | Source |
|---|---|---|---|
| Print figure width, **Nature guide** | 90 mm single column, 180 mm double column, 170 mm full page depth | initial | N-FMT, N-INI |
| Print figure width, **final-submission page** | 89 mm single, 183 mm double, 120–136 mm column-and-a-half, 247 mm full page depth | final | N-FIN |
| Conflict | the two pages disagree (90/180/170 vs 89/183/247). Prefer the final-stage numbers when the paper is accepted. Check the editor's letter | | N-FMT vs N-FIN |
| Lettering | sans-serif, Helvetica or Arial, same font in all figures | final | N-FIN, N-FIG |
| Text size | 5 pt minimum, 7 pt maximum | final | N-FIN, N-FIG |
| Panel labels | 8 pt bold, upright, lower-case a, b, c | final | N-FIN, N-FIG |
| Label text | lower case, first letter capitalised, no full stop | | N-FMT |
| Line weight | 0.25 pt to 1 pt at final size | final | N-FIN |
| Raster resolution | minimum 300 dpi at final size. 300–600 dpi stated for PSD/TIFF/JPEG. Online proof maximum 450 dpi | final | N-FIN, N-FIG |
| Vector formats | AI, PostScript, EPS, PDF for line art. Do not rasterise | final | N-FIN |
| Raster formats | layered PSD or TIFF preferred. JPEG at highest quality if needed | final | N-FIN |
| Not accepted | Canvas, DeltaGraph, TeX, ChemDraw, SigmaPlot (convert to PS/EPS/PDF) | final | N-FIN |
| Colour mode | RGB recommended. CMYK allowed. Print converts RGB to CMYK | final | N-FIN, N-FIG |
| Fonts in files | do not outline text. Embed fonts (TrueType 2 or 42, not Type 3). Matplotlib: `pdf.fonttype = 42` | final | N-FIG |
| Axes | axis lines and tick marks. Units in parentheses, for example Data (unit). No background grid lines | | N-FIG |
| Colour | accessible palette. Avoid red-green. No coloured text | | N-INI, N-FIG |
| Scale bars | use scale bars, not magnification. Keep on separate editable layer | | N-FMT, N-FIG |
| Units in figures | single space between number and unit. SI. Thousands with commas | | N-FMT |
| Colour fee | print colour figures carry a fee. Amount not specified (looked: N-FMT) | | N-FMT |
| Initial figures | high-resolution files not required. Legible to referees. Use RGB, 300 dpi or higher, Arial or Helvetica, 5–7 pt, 90 mm and 180 mm, max height 170 mm | initial | N-INI |

### 1.3 Captions (legends)

| Item | Value | Source |
|---|---|---|
| Placement (initial) | legend with its figure on the same page | N-INI, N-FMT |
| Placement (final) | legends listed in the text file after the references. Not inside the figure file | N-FMT, N-FIN |
| Structure | brief title for the whole figure, then short description of each panel and the symbols | N-FMT |
| Methods in legends | none if a Methods section exists | N-FMT |
| Length | Nature: fewer than 300 words each | N-FMT |
| Statistics | define all error bars and statistics in the legend | N-FMT |
| Bold title | not specified for figure legends (looked: N-FMT). Table titles are bold | N-FMT |
| Units | one space between number and unit. SI | N-FMT |
| `n` | Nature Materials, Nanotechnology and Electronics ask for centre values, error bars, how calculated, **n number**, test used and P values | NM-FMT |

### 1.4 Tables

| Item | Value | Source |
|---|---|---|
| Placement | Nature: after references, one table per page, portrait, upright. Materials/Nano/Electronics and Nature Communications: at the end of the text file | N-FMT, NM-FMT, NC-SUB |
| Title | Nature: short one-line title in bold. Initial: short title sentence, details in footnotes | N-FMT, N-INI |
| Footnotes | symbols and abbreviations defined directly under the table, then essential notes, double-spaced | N-FMT |
| Statistics | describe error analysis and ranges in a table legend | NM-FMT, NC-SUB |
| Width | Nature: not specified for print tables (looked: N-FMT). Extended Data tables: 89 mm or 180 mm | N-ED, N-FIN |
| Colour in tables | Scientific Reports: not supported. Others: not specified | SR |
| Format | editable Word or LaTeX. Complex tables as separate Excel. Chemical-structure tables with `.cdx` | NM-FMT, NC-SUB |

### 1.5 Supporting Information

| Item | Value | Source |
|---|---|---|
| Role | peer-reviewed. Not copy-edited. Published as supplied | N-SI, NM-FMT |
| Nature rule on figures | SI should not contain figures. Extra figures go to Extended Data (max 10 items). Tables only if unsuited to Extended Data | N-FMT, N-FIN |
| Nature SI format | text and tables combined into one PDF (preferred). Also Word, txt, rtf | N-SI |
| Nature SI size | up to 30 MB per file. Total up to 150 MB. Prefers at most ten files. Images at most 640 × 480 px | N-SI |
| Nature SI numbering | "Supplementary Table 1" (own numbering, separate from main and Extended Data) | N-SI |
| Extra file | "SIGuide.doc" with a title and a summary of up to 50 words per file | N-SI |
| Required text | "Supplementary Information is available for this paper." in the additional-information block | N-FMT |
| Citation | mention each SI item at least once in the main text. Include the word "Supplementary" | NM-FMT, SR, NC-SUB |

### 1.6 What breaks a Word or Quarto build

| Check | Value | Source |
|---|---|---|
| Embedded fonts | embed TrueType 42. Not Type 3. Do not outline text | N-FIG |
| Flattened figures | do not flatten labels, scale or error bars into images. Editable layers | NM-FMT, N-FIG |
| Equations | Nature: use normal text or Symbol font. Equation Editor/MathType only if needed. Nature Materials/Nano/Electronics and Nature Communications: numbered in parentheses, in the main text. Scientific Reports: Word equations must be editable | N-FIN, NM-FMT, NC-SUB, SR |
| Citations | no linked reference fields | N-FIN |
| LaTeX | single `.tex`, no `\bibliography`, graphics not called at compile. Provide PDF too | N-FIN |
| PDF at final | not accepted as final text for Materials, Nano, Electronics | NM-FMT |
| Initial file size | Nature and Nature Communications: up to 30 MB. Scientific Reports: up to 3 MB | N-FMT, NC-SUB, SR |
| Extended Data figure | JPEG preferred, TIFF or EPS. RGB. At most 300 p.p.i. Up to 10 MB each. Max page 18 cm × 24 cm | N-FIN |
| PDF/A, PDF/X, metadata | not specified (looked: N-FIN, NM-FMT, SR) | |

---

## Part 2. Journal-specific differences

### Nature
Article. Rules as in Part 1. Initial submission is free of format rules.
Print figure size is stated two ways (see 1.2). Legends under 300 words.

### Nature Communications (NC-ART, NC-SUB)
- Main text: ideally at most 5,000 words, not counting abstract, Methods, references, legends. Title at most 15 words. Abstract at most 200 words, no references.
- Structure: Introduction, Results, Discussion (optional), Methods. Discussion has no subheadings.
- Legends: up to 350 words. References: guideline up to 70. Footnotes not used. Display items: up to 10 depending on length. Up to 4 if under 2,000 words. No schemes.
- Word: no template. Double-spaced, single-column, not justified, page numbers in footer, standard fonts, Symbol for Greek.
- Figures: one- or two-column. Single column 88 mm, double column 180 mm. Single-column at least 1,040 px, double at least 2,080 px. Page size 210 × 276 mm. TIFF at least 300 DPI for photos. Vector (EPS, AI, PDF) for line art. Line art as bitmap: 1,200 DPI. RGB for colour photos.
- Reference authors: list all unless six or more, then first author et al. BibTeX files not accepted.
- SI: one Word file if possible, else one PDF. Each file up to 30 MB, total up to 150 MB. Numbering "Supplementary Table 1", "Supplementary Fig. 2". Supplementary Notes only after consulting the editors. Title for tables. Title and caption for figures.
- Line numbers and margins: not specified.

### Nature Materials (NM-CON, NM-FMT)
- Article: main text up to 3,000 words. Abstract up to 150 words, unreferenced. Up to 6 display items. References up to 50. Methods are online.
- Structure: Introduction (no heading), Results, Discussion, online Methods.
- Figure panels: at least 300 dpi, at most 180 mm wide. Labels 5–7 pt sans-serif. Symbol font for Greek.
- Legend keys: use verbal cues ("open red triangles"), not visual cues.
- SI: one combined PDF for text, figures, simple tables. Supplementary Figures only if Extended Data is unsuitable. Each Supplementary Figure with legend fits one PDF page. Tables as Excel tabs or `.csv`. Items numbered sequentially: Supplementary Equation, Discussion, Notes (not numbered), Figure, Table, Video, Audio, Data, Software.
- Extended Data: up to 10 items.
- Initial: PDF, Word or compiled LaTeX PDF. Final: Word or LaTeX only.

### Nature Nanotechnology (NN-CON, NN-FMT)
- Article: abstract up to 150 words. Main text up to 3,000 words. Up to 6 display items. Extended Data up to 10. Methods up to 3,000 extra words. References guideline about 50.
- Structure: 4 to 6 topical headings. Avoid "Introduction", "Results", "Discussion". Last heading "Conclusions". Headings under 60 characters.
- Formatting page text is the same as Nature Materials (checked by line diff, only journal name differs).

### Nature Electronics (NE-CON, NE-FMT)
- Article: main text typically up to 3,500 words. Abstract about 150 words, unreferenced. Up to 6 display items. References guideline about 50.
- Structure: Introduction (no heading), a few short topical headings, Conclusions, Methods.
- Formatting page matches Nature Materials. Differences are SI table wording only (Excel workbooks or `.csv`) and a note that grant numbers may be acknowledged.

### Scientific Reports (SR)
- Main text up to 4,500 words. Title up to 20 words, one sentence. Abstract up to 200 words, unstructured, no references. Up to 6 keywords. Display items up to 8. References up to 60, not strictly enforced. Legends up to 350 words.
- Initial: one file up to 3 MB (Word preferred, LaTeX or PDF). Revised: single-column, unjustified text, page numbers in footer, Computer Modern for LaTeX. **No PDF text at revision.**
- Figures: separate files at revision. 300 DPI if possible. Vector EPS/AI for line art. Bitmap TIFF/JPG/PSD. Thinnest lines at least 1 pt. Panel letters bold lower case, same size as other text. No schemes. Figure widths in mm: not specified (looked: SR).
- Legend keys: use visual cues, not "open red triangles".
- Tables: editable, not images. No colour.
- SI: one combined file, preferably PDF. Maximum 50 MB. Title and author list on its first page. Numbering "Supplementary Table S1", separate from main numbering. Notes and Methods unnumbered. SI is not edited or typeset.

---

## Part 3. Journals side by side

| Item | Nature | Nat. Commun. | Nat. Mater. | Nat. Nanotechnol. | Nat. Electron. | Sci. Rep. |
|---|---|---|---|---|---|---|
| Summary/abstract | ~200 words, referenced | ≤200 words | ≤150 words | ≤150 words | ~150 words | ≤200 words |
| Title limit | 75 characters | ≤15 words | not specified | not specified | not specified | ≤20 words |
| Main text | ~2,500 (6 p) / ~4,300 (8 p) words | ideally ≤5,000 words | ≤3,000 words | ≤3,000 words | typically ≤3,500 words | ≤4,500 words |
| Display items | not specified as a cap | ≤10 | ≤6 | ≤6 | ≤6 | ≤8 |
| References | guideline ≤50 | guideline ≤70 | ≤50 | guideline ~50 | guideline ~50 | ≤60 (not strict) |
| Legend limit | <300 words | ≤350 words | not specified | not specified | not specified | ≤350 words |
| Single / double col. (mm) | 90 / 180 (89 / 183 final) | 88 / 180 | max width 180 | same as Mater. | same as Mater. | not specified |
| Figure text | 5–7 pt, panels 8 pt bold | not specified | 5–7 pt | 5–7 pt | 5–7 pt | no size. Lines ≥1 pt |
| Raster dpi | ≥300 | ≥300 (TIFF) | ≥300 | ≥300 | ≥300 | 300 if possible |
| Final text file | Word (LaTeX + PDF) | Word or LaTeX | Word or LaTeX | Word or LaTeX | Word or LaTeX | Word or LaTeX |
| SI form | one PDF + data files | one Word or one PDF | one combined PDF | one combined PDF | one combined PDF | one file, PDF preferred |
| SI figures | not allowed (use Extended Data) | allowed ("Supplementary Fig. 2") | only if Extended Data unsuitable | same as Mater. | same as Mater. | allowed ("Supplementary Table S1") |
| SI size cap | 30 MB/file, 150 MB total | 30 MB/file, 150 MB total | not specified | not specified | not specified | 50 MB |
| Initial file cap | 30 MB | 30 MB | not specified | not specified | not specified | 3 MB |
| Legend keys | not specified | not specified | verbal cues | verbal cues | verbal cues | visual cues |
| Margins, page size, line spacing (except Nature) | not specified | double (Word) | not specified | not specified | not specified | not specified |

Sources for the table: Part 1 and Part 2 keys above. Blank "not specified" cells mean the page text above does not state a value.
