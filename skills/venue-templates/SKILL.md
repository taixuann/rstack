---
name: venue-templates
description: "Find and record a journal's current rules for a materials or devices manuscript (length, abstract, figures, references, required sections and statements) from its official author instructions, and pick a LaTeX template. Use in Paper preparation, when choosing a venue, or when checking a draft or PDF against venue rules."
license: MIT
compatibility: "validate_format.py needs Python 3.11+ and the Poppler tools (pdfinfo, pdffonts) to inspect a PDF."
metadata:
  adapted-from: "K-Dense-AI/claude-scientific-writer, skill venue-templates 1.3 (MIT, (c) K-Dense Inc.)"
  changes: "cut to journals; life-science, machine-learning, grant and poster material removed; workflow rewritten for rstack"
---

# Venue templates

Venue rules change. Nothing in this skill is the rule; the journal's own page is. This skill is the way to find the rule, record it, and check against it.

## The currency rule

Before writing any limit, style-file name, required section or statement into `target.md`:

1. Fix the exact journal, the article type (article, communication, letter, review) and the stage (initial submission, revision, accepted).
2. Open the journal's official author instructions. Not a publisher-wide page when the journal has its own.
3. Record the URL and the date checked in `target.md`.
4. A rule you did not find on that page is `TODO: unknown`. Never fill it from memory, from another journal of the same publisher, or from an older year.

## Article type first

The rules depend on the article type, so settle it before the currency rule. Read `references/article-types.md`: ask the user which family they are writing (research, review, proposal, post-pub, other), then the venue's exact label for it. Record both in `target.md` as `article_family` and `article_type`. A type that the journal's page does not list is `TODO: unknown`, whatever other journals call it.

## What to record

Length (words or pages, and what counts), abstract length and form, title limit, number of figures and tables, reference style and limit, required sections and their order, required statements (data availability, author contributions, competing interests, funding, AI-use disclosure), supporting-information rules, graphical abstract or table-of-contents entry if asked, file formats, and whether the first submission is format-free.

## Scope: Nature and ACS

This skill covers two publishers, Nature (Springer Nature) and ACS. Their official guideline values, each with a source URL and date, are in `references/specs/` (`nature.md`, `acs.md`, `README.md` lists the gaps). A value marked `not specified` there is `TODO: unknown` here. Another publisher: follow the currency rule above and record it in `target.md`.

`references/article-types.md` lists which article types those specs cover. Review, perspective, proposal and correction types are not covered: read the journal's page.

`references/nature_science_style.md` describes how Nature papers are structured; use it for the checklist and the scaffold questions, never to write text for the user.

## Quarto paper project

One writing piece is one Quarto project rooted at `docs/writing/<piece>/`: manuscript, SI, review rounds and slides share one `references.bib`, one `style/` and one `media/`. Look is defined in `style/` (read `style/README.md` in the template); the `.qmd` files hold text only. Nothing is numbered or cited by hand. Needs Quarto 1.4+ and xelatex.

```
assets/quarto-paper/            copy into docs/writing/<piece>/
├── _quarto.yml                 shared: output-dir, render list, bibliography, filters, pdf geometry, pre/post-render
├── references.bib
├── style/                      reference docx x2, preambles, style.lua, labels.lua, compose_panels.py,
│                               make_reference_docx.py, postprocess.py, CSL files, README.md
├── figures/design/             all authored artwork (SVG): schemes, structures, composites
├── media/                      figures.yml (+ sources.lock.yaml, _composed/ once built)
├── publication/
│   ├── manuscript/  si/        _metadata.yml (reference-doc, csl, numbering) + the .qmd
│   ├── review/                 reviewer rounds: <round>/ comments (input, immutable) and the response
│   └── submitted/              <round>/ outputs frozen by scripts/freeze.py
├── slides/YYYY-MM-DD/        slides.qmd, built to pptx; every <date>_<name> file of a deck sits in its date folder
├── scripts/freeze.py
└── archived/                   old history, never edited (not in the template)
```

1. Copy `assets/quarto-paper/` into `docs/writing/<piece>/`. Never over a folder that holds earlier submitted or review files: move those to `archived/` first.
2. Style: build `style/manuscript.docx` from the journal's own Word template with `make_reference_docx.py` (the ACS Word template is US Letter, 1 in margins; ACS is a US publisher, so use Letter for the ACS manuscript and SI; no Nature page states a size). Take page, font, spacing, citation and figure rules from `references/specs/`, not from the `.qmd`.
3. Numbers: figures, schemes, tables, equations and sections are numbered by `style/labels.lua` (`{#fig:x}`, `@fig:x`, `@fig:x [B]`). The SI prefix "S" is set in `si/_metadata.yml` (`numbering: prefix`). Never type "Figure 1".
4. Citations: `[@key]`. Set `csl:` per document: `american-chemical-society.csl` (superscript, titles, DOI; matches a JACS proof) or `nature.csl`, for the manuscript and the SI alike. `nature-brackets.csl` if a journal wants [1]. Add `shortjournal` (CASSI) to each `.bib` entry.
5. Figures: describe each in `media/figures.yml` with its panels. Every panel names its source: `analysis` (promoted artifact under `analysis/`), `design` (under `figures/design/`, all authored artwork, SVG preferred) or `external` (with `origin`). `compose_panels.py` builds `media/_composed/<name>.png` (plus `.svg` and a vector `.pdf` when a panel is SVG; PDF output uses the `.pdf`) with panel letters (case, bold, font per publisher) and records source hashes in `media/sources.lock.yaml`; a changed source is reported until you `--accept` it.
6. `quarto render` writes `_output/publication/<doc>/<doc>.docx` and `_output/slides/<date>/slides.pptx`; add `--to pdf` for PDF. The docx is the reference look. Open it in Word to check.
7. Git: one repository at the project root; `_output/`, `media/_composed/` and large binaries are not tracked. At a submission run `python3 scripts/freeze.py <round>`: it needs a clean tree and unchanged figure sources, builds, copies to `publication/submitted/<round>/`, hashes, commits and tags `<piece>/<round>`. It never pushes.

Citation and numbering rules per publisher: `references/specs/citations.md`. Page, margin, alignment, table and figure-size requirements for the built docx and pdf: `references/output-requirements.md`; check a build with `scripts/check_output.py <file> --publisher acs|nature [--widths 9,14]`. Figure size is never typed in a qmd: `width:` in `media/figures.yml` sets it by panel count.

## Presentation project

Slides are the second style kind. Copy `assets/quarto-slides/` to `docs/reports/<question>/presentation/<date>_<slug>/` (read its `README.md`), fill `slides.qmd`, `quarto render slides.qmd`. Text and figures live in the qmd; the look lives in `postprocess.py`. Requirements: `references/output-requirements.md`. Page types, headings, bands and captions are `scientific-slides`' rules.

1. Copy the template into the deck's folder; never over an existing `outline.md`. Drawn figures go in that folder's `illustration/<figure>/` (`scientific-illustration`); data plots are read in place from `analysis/`.
2. `quarto render slides.qmd` (Beamer is optional, only when a venue requires LaTeX PDF: templates in `scientific-slides`).
3. `python3 scripts/check_output.py _output/slides.pptx` exits 0; each `WARN` is fixed or is a real scientific term.
4. Look at every page:
   ```bash
   soffice=/Applications/LibreOffice.app/Contents/MacOS/soffice  # or soffice on PATH
   "$soffice" --headless --convert-to pdf --outdir <tmp> <slides.pptx> && pdftoppm -png -r 60 <tmp>/slides.pdf <tmp>/page
   ```

## Check a PDF

```bash
python scripts/validate_format.py --file main.pdf --max-pages 8
```

It reports the page count and the embedded fonts. Its built-in venue presets are for conferences and grants and do not apply here; pass the limit from `target.md`. It cannot prove margins or font sizes.
