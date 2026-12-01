# quarto-slides

A Quarto presentation of figures, built to pptx. Copy this folder to `docs/reports/<question>/presentation/<date>_<slug>/` (or, for the slides of a paper, into `docs/writing/<piece>/slides/<YYYY-MM-DD>/`), then `quarto render slides.qmd`.

- `slides.qmd` is the content: one `##` per slide, two figures in columns, the label of each figure as its caption. Metadata: `report-date`, `source`. A line starting `Condition:` as the first paragraph of the notes is moved onto the slide under the figures (pandoc cannot place text beside a columns block).
- `postprocess.py` is the look: header, date, rule, labels above the figures, condition line, source and page number in the footer. Positions are on a 1920 x 1080 px canvas; the constants at the top (font, colours) are the style. Change the look there, never in the qmd.
- Figures are read in place from `analysis/` by relative path (five levels up from `docs/reports/<question>/presentation/<piece>/`). Do not copy them.
- Needs the font named in `FONT` on the machine that opens the pptx. No pptx renderer is bundled: open the file in PowerPoint or Keynote to check.

This is the presentation style. The writing style (manuscript, SI) is `../quarto-paper/`.
