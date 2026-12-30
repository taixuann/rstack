# quarto-slides

A Quarto presentation built to `.pptx`. Make a deck with `scripts/deck.py new <dir>` and build it with `deck.py build <dir>`; do not copy this folder by hand. Sizes, colours and positions come from `themes/` (`slide-theme:` in the YAML); page rules are in `../../SKILL.md`.

- `slides.qmd` is the content:
  - Slide 1: Title slide (`kicker:`, `title:`, `subtitle:`, `date:` in YAML front-matter).
  - Content slides: `##` is the H1 topic line, `Subtitle:` the H2 line, then 1-2 image panels (pre-compose 3 panels into one wide image — Pandoc drops a 3rd `::: {.column}`), a single-column bullet list (no 2-column text slides), a diagram, or a table; a `Caption:`, at most one band (`Summary:` / `Key points:` only when asked, `Question:` for a decision) and `Ref:` for outside sources. Put a **blank line** after `Subtitle:` / `Caption:` / `Table:` before free-form speaker notes so Pandoc keeps them in separate paragraphs. `source:` stays in the YAML and notes.
  - Tables are journal style (horizontal rules only, no fills, values centred, units in the header). Put `Table: ...` in the notes for the `Table N.` caption (leading `Table N.` is stripped automatically); a blank first cell continues the row group above.
  - No shadows; `" - "` as separator (no `·`, ellipsis or `$...$`; write `*R*~s~`, `cm^2^`).
  - End on a Conclusions / Summary slide (never a bare `"Thank You"` slide).
- `postprocess.py` lays out the pages from the theme; `theme.py` loads it. Layouts: `title`, `figure-full`, `figure-compare`, `figure-text`, `text-only`, and `side` (put `Layout: side` in the slide's notes).
- Figures are read in place from `analysis/` by relative path. Do not copy them.
- Every render runs `check_slides.py`, and `deck.py build` then runs `check_pages.py` on the rendered pages; a `FAIL` fails the build (`../../references/format-rules.md`).

Page rules: `../../SKILL.md`.
