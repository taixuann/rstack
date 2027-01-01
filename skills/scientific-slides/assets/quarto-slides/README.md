# quarto-slides

A Quarto presentation built to `.pptx`. Make a deck with `scripts/deck.py new <dir>` and build it with `deck.py build <dir>`; do not copy this folder by hand. Sizes, colours and positions come from `themes/` (`slide-theme:` in the YAML); page rules are in `../../SKILL.md`.

- `slides.qmd` is the content:
  - Slide 1: Title slide (`kicker:`, `title:`, `subtitle:`, `date:` in YAML front-matter).
  - Content slides: `##` is the H1 topic line, `Subtitle:` the H2 line, then one of the four figure page types (one figure, 2 panels, 3 panels via `Panel: <path>` in `::: notes`, or `Layout: side` with 65% main + 35% inset - copy-paste blocks and rules in `../../references/figures-on-slides.md`), a single-column bullet list (no 2-column text slides), a diagram, or a table; a `Caption:`, at most one band (`Summary:` / `Key points:` only when asked, `Question:` for a decision) and `Ref:` for outside sources. Put a **blank line** after `Subtitle:` / `Caption:` / `Table:` before free-form speaker notes so Pandoc keeps them in separate paragraphs. `source:` stays in the YAML and notes.
  - Review decks may set `figures: draft` in YAML front matter: unlocked or changed-since-lock figures become `WARN` instead of `FAIL`, and every content page shows `DRAFT` in the footer (PDF, `results/`, and no-copy rules still `FAIL`). Once every figure is locked, remove `figures: draft`; the build warns (again at its end) when it is left in, because the final deck would keep the stamp.
  - Tables are journal style (horizontal rules only, no fills, values centred, units in the header). Put `Table: ...` in the notes for the `Table N.` caption (leading `Table N.` is stripped automatically); a blank first cell continues the row group above.
  - No shadows; `" - "` as separator (no `·`, ellipsis or `$...$`; write `*R*~s~`, `cm^2^`).
  - End on a Conclusions / Summary slide (never a bare `"Thank You"` slide).
  - `[text](#name)` in a table cell jumps to the slide with `Anchor: name` in its notes (with a `Back` link there); `Section: <name>` starts a PowerPoint section.
- Pictures are resampled to 300 dpi at the size shown, so phone and tablet viewers can open them; the source figure files are not touched.
- `postprocess.py` lays out the pages from the theme; `theme.py` loads it. Layouts: `title`, `figure-full`, `figure-compare`, `figure-text`, `text-only`, and `side` (put `Layout: side` in the slide's notes).
- Data figures (anything resolving into `analysis/`) are linked **only as PDF** and **only through a `results/` folder link** (for both `![](...)` and `Panel:`). Never link `analysis/` directly, never use a non-PDF, and never copy them into `media/` (a waiver in `media/sources.yaml` does not excuse copies whose `source:` is under `analysis/` or `results/`). In a frame project (`decision-frames/` above the deck), they must also be locked (`draft.py`).
- Diagrams under `illustration/` (whose builder script never reads from `results/` or `analysis/`) and photos or borrowed figures listed in `media/sources.yaml` are allowed.
- During build, `pdf-to-png.lua` (and `postprocess.py` for `Panel:`) converts PDFs to PNG inside the untracked `_raster/` folder with `pdftoppm`, and `check_pages.py --sources` runs before render in `deck.py build`. A missing `pdftoppm` or failed conversion stops the build.

Page rules: `../../SKILL.md`.
