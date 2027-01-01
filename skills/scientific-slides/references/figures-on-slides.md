# Plots and figures on a slide

A slide figure is read in seconds from a distance; it is not the paper figure.

## Figure page types (copy-paste blocks)

Every data figure is a PDF linked through `results/` (`decision-frames/<frame>/results/<card>/figures/<file>.pdf`, where `figures/` is a real folder of per-file symlinks). On any page with two or more figures, the engine draws `A`, `B`, `C` as PowerPoint text (never inside a picture) and the caption writes `(A)`, `(B)`, `(C)`. Leave a blank line after directives if free-form speaker notes follow.

### 1. One figure

```markdown
## Properties - Slide Title

![](../../results/<card>/figures/<figure>.pdf)

::: notes
Subtitle: Short label (45 chars max)
Caption: Fig. 1. What is shown, with setup, environment and sample count.
:::
```

### 2. Two panels (A, B)

```markdown
## Properties - Slide Title

:::: {.columns}
::: {.column width="50%"}
![](../../results/<card>/figures/<panel-a>.pdf)
:::
::: {.column width="50%"}
![](../../results/<card>/figures/<panel-b>.pdf)
:::
::::

::: notes
Subtitle: Short label (45 chars max)
Caption: Fig. 2. What is shown: (A) left panel; (B) right panel. Conditions and sample count.
:::
```

### 3. Three panels (A, B, C)

Pandoc drops a third `::: {.column}`, so put the third PDF on a `Panel:` line in `::: notes`.

```markdown
## Properties - Slide Title

:::: {.columns}
::: {.column width="50%"}
![](../../results/<card>/figures/<panel-a>.pdf)
:::
::: {.column width="50%"}
![](../../results/<card>/figures/<panel-b>.pdf)
:::
::::

::: notes
Panel: ../../results/<card>/figures/<panel-c>.pdf
Subtitle: Short label (45 chars max)
Caption: Fig. 3. What is shown: (A) first panel; (B) second panel; (C) third panel. Conditions and sample count.
:::
```

### 4. Side page with a maximized figure (A, B)

Main figure fills the slide height on the left; heading, rule, caption and inset sit in the right column.

```markdown
## Properties - Slide Title

:::: {.columns}
::: {.column width="65%"}
![](../../results/<card>/figures/<main>.pdf)
:::
::: {.column width="35%"}
![](../../results/<card>/figures/<inset>.pdf)
:::
::::

::: notes
Layout: side
Subtitle: Short label (45 chars max)
Caption: Fig. 4. (A) Main figure description and conditions. (B) Inset description.
:::
```

## Layout, letter, trim, size and caption rules

- **Panel letters:** On pages with two or more figures (types 2, 3 and 4), `postprocess.py` draws `A`, `B`, `C` as PowerPoint text using the theme value `figure.panel_letter.size` (`24` pt in `themes/default.yaml`, never hardcoded and never baked into a picture). For types 2 and 3, each letter sits above its panel's top-left corner (`panels.letter`); on side pages, `A` sits at the main figure's top-left corner and `B` sits immediately left of the inset's top-left corner.
- **Trim:** For types 2 and 3 (when there is no takeaway band), `trim_panels` crops the white border off the PNG copy made from the PDF inside the `.pptx`. Source PDFs are never modified. Panels with identical pixel dimensions share one bounding box so their axes stay aligned. The engine crops pixels directly and never uses PowerPoint's crop property (`<a:srcRect>`), because LibreOffice exports the uncropped picture to PDF.
- **Size and spacing:** Types 2 and 3 use one shared scale factor (inches per pixel) across all panels, with the theme's `panels` settings (`margin: 0.3` in, `gap: 0.15` in, `top: 1.45` in, `letter: 0.38` in, `bottom: 6.05` in). On type 4 (`Layout: side`), the main figure fills the slide height (minus `side.pad`) up to the width budget leaving `side.column_min` for the right column; the inset fills the remaining height below the caption.
- **Captions:** The caption sits directly below the figure (`lowest + 0.14` in on types 2 and 3, right below the rule on type 4, and between figure and footer on type 1). Write `(A) ...`, `(B) ...`, `(C) ...` in the caption whenever the engine draws letters.
- **No pre-composed panels:** Never compose data panels into one image or draw panel letters inside a figure (exception: a method figure or junction grid drawn by the `device-analysis` skill, locked like a data figure).

## Source and design rules

- One comparison per figure. Split a many-panel figure across pages.
- Export a new PDF figure from `analysis/` for the screen: larger labels, thicker lines, fewer elements. Link it **only as PDF** and **only through a `results/` folder link** (`decision-frames/<frame>/results/<card>/` in frame projects, `docs/reports/<question>/results/` in report projects). Never link `analysis/` directly, never use a non-PDF, and never copy it into `media/` (a `waiver:` in `media/sources.yaml` does not excuse a copy whose `source:` is under `analysis/` or `results/`). The build only converts PDF to PNG inside the untracked `_raster/` folder.
- In a frame project, data figures must also be **locked** (verified by `draft.py` `locked_problem`). A review deck sets `figures: draft` in YAML front matter: unlocked or changed-since-lock figures become `WARN` (PDF/`results/`/no-copy rules still `FAIL`), and every content page displays `DRAFT` in the footer. Once every figure is locked, remove `figures: draft`; the build warns (again at its end) when it is left in, because the final deck would keep the stamp.
- These rules apply to every deck (frame project or not) and to `Panel:` note lines as well as `![](...)`.
- Diagrams under `illustration/`, photos, and borrowed figures listed in `media/sources.yaml` stay allowed. A diagram must not contain measured data: builder scripts under `illustration/` must never read from `results/` or `analysis/` (comments ignored).
- Label lines and bars directly rather than through a legend where possible. At most 4-5 lines on one plot.
- Say what the reader needs: axis labels with units (keep unit casing), `n`, what the error bars are (SD, SEM or CI), the reference or baseline.
- Do not distort: bars start at zero; say when an axis is cut or logarithmic; same scales for things compared; no 3D, no dual y-axis without a reason said aloud.
- Colour means one thing across the deck. Colour-blind safe (blue and orange, not red and green) and readable in grayscale; add line style or marker where colour carries meaning.
- Sequential data: a uniform scale such as viridis. Data around a midpoint: diverging with a neutral middle. No rainbow.
- A complex figure may be built up over several pages, one element added at a time.
- A borrowed figure carries its citation in the `Ref:` footer and needs reuse permission.
