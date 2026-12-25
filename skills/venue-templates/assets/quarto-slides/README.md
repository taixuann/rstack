# quarto-slides

A Quarto presentation built to `.pptx` on a 16:9 widescreen canvas (`13.333 in x 7.5 in`, `0.89 in` margins). Copy this folder to `docs/reports/<question>/presentation/<date>_<slug>/` (for lab reports) or `docs/writing/<piece>/slides/<YYYY-MM-DD>/` (for talks), then run `quarto render slides.qmd`.

- `slides.qmd` is the content:
  - Slide 1: Title slide (`kicker:`, `title:`, `subtitle:`, `date:` in YAML front-matter).
  - Content slides: single-line `##` Section/Topic Header (`H1`, `24 pt` Bold `#000000`), `Subtitle:` directive (`H2`, `16 pt` Bold `#1F4E8C`), 1–3 panels with top-left `A`/`B`/`C` (`24 pt` Regular `#000000`), center-aligned journal-style `Fig. N.` caption (`14 pt` Bold+Regular), band (`Summary:` / `Key points:` only when asked, `Question:` for a supervisor decision;, `12 pt` Bold `#1F4E8C` + `16 pt` text), 2-column `text-only` Method & Log layout (`12 pt` uppercase `#1F4E8C` kickers + `16 pt` bullets), `12 pt` right footer slide number (`n / total`), and `Ref:`-only left footer. Keep `source:` in YAML/notes only (never rendered on visible slides).
  - Tables are journal style (horizontal rules only, no fills, numbers right-aligned, units in the header). Put `Table: ...` in the notes for the `Table N.` caption; a blank first cell continues the row group above.
  - Zero shadow effects on any shape, picture, or divider rule; use `" - "` as separator (no `·`, ellipsis or `$...$`; write `*R*~s~`, `cm^2^`); figure zone `h = 3.92 in` with a takeaway band, up to `4.64 in` without one.
  - End on a Conclusions / Summary slide (never a bare `"Thank You"` slide).
- `postprocess.py` applies the exact `Pt()` typography and layout geometry for all 5 archetypes (`title`, `figure-compare`, `figure-full`, `figure-text`, `text-only`).
- Figures are read in place from `analysis/` by relative path. Do not copy them.
- Verify the rendered deck with `python3 <rstack>/skills/venue-templates/scripts/check_output.py _output/slides.pptx`.

This is the presentation style. The writing style (manuscript, SI) is `../quarto-paper/`.
