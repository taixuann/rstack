# quarto-slides

A Quarto presentation built to `.pptx`. Make a deck with `scripts/deck.py new <dir>` and build it with `deck.py build <dir>`; do not copy this folder by hand. Sizes, colours and positions come from `themes/` (`slide-theme:` in the YAML); page rules are in `../../SKILL.md`.

- `slides.qmd` is the content:
  - Slide 1: Title slide (`kicker:`, `title:`, `subtitle:`, `date:` in YAML front-matter).
  - Content slides: `##` is the H1 topic line, `Subtitle:` the H2 line, then 1-3 panels or bullets, a `Caption:`, at most one band (`Summary:` / `Key points:` only when asked, `Question:` for a decision) and `Ref:` for outside sources. `source:` stays in the YAML and notes.
  - Tables are journal style (horizontal rules only, no fills, numbers right-aligned, units in the header). Put `Table: ...` in the notes for the `Table N.` caption; a blank first cell continues the row group above.
  - No shadows; `" - "` as separator (no `·`, ellipsis or `$...$`; write `*R*~s~`, `cm^2^`).
  - End on a Conclusions / Summary slide (never a bare `"Thank You"` slide).
- `postprocess.py` lays out the pages from the theme; `theme.py` loads it. Layouts: `title`, `figure-full`, `figure-compare`, `figure-text`, `text-only`.
- Figures are read in place from `analysis/` by relative path. Do not copy them.
- Every render runs `check_slides.py`; a `FAIL` fails it.

Page rules: `../../SKILL.md`.
