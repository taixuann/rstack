### Frame setup (frame-mode, process 1)

Sourcing: rung 1 (bundled). Collects what a frame needs into `frame.md` and `analysis.md`, whether the data exists or not. It runs no analysis.

Specific principles: `principle-question-first`, `principle-ask-do-not-fill`, `principle-the-user-writes-the-prose`, `principle-exploratory-vs-confirmatory`, `principle-raw-data-is-read-only`.

## 0. Ask first, before writing or drawing anything

One question at a time:

1. **Intention:** why this frame now.
2. **Goal:** what should be known when it closes.
3. **Main question:** one, at most two. Every branch of the frame comes out of it. Do not write a separate question for each layer.
4. **Focus:** which PSPP layers this frame solves (`abstraction-pspp`) and which characterizations.
5. **Hypotheses:** each with its "wrong if". The user writes them; `(yours)` until then.

A frame uses only the layers it solves. Never add a layer, such as Performance, to fill a table or a diagram. Work that is possible but not now goes under `## Later` in `frame.md`, not on a page.

Read what exists first (Frame 0, logs, sample notes, `data/raw/`) so the questions are short and the tables can be pre-filled. An inferred value is marked `(proposed)`; what the user has not said stays `(yours)`.

**The folder** is `decision-frames/F<NN>-<slug>/`: `frame.md` (from `../../research-mode/templates/frame/frame.md`), `analysis.md` (from `../../analysis-control/assets/frame-analysis-template.md`), `log.md` and `procedure/`.

## 1. Samples (`frame.md`, one table)

One table for conditions and measurements together. It is also the `Samples` page of the deck, written as in the template. A sample is always named by its ID.

| Columns | Rule |
|---|---|
| `Sample` first, `Date` (deposition or fabrication) last | not recorded: `no log` |
| `Pre`, `Main`, `Post` | only what **differs** between the samples, named after the real step; `Pre` and `Post` only when such a step exists |
| one group per characterization | the **standard setup** of that characterization, the same words for every sample measured with it (`50 µm, r4, r6`, `10 µm, random`). Not measured: `not done` |

- Write a grouped header as `Group :: Column`. Headers hold names only; setup values go in the cells.
- Few columns: merge what belongs together into one cell (`5 cyc, 0.25 V, 60 s`).
- A characterization has one standard setup. Extra or exploratory runs and secondary settings (a current limit, other scan sizes) stay in `frame.md`. A sample truly measured differently says so in its cell.
- **Still to measure** (no data yet, or part of it): one `Plan:` line in the page notes, naming the measurement and samples at the standard setup. No status words per cell and no separate page.

Read values and counts from the raw files, never from memory. Check each raw folder is sealed (`.intake.log`), else ask to run raw intake (`data-control`). Say in the samples table which samples have data, part of it, or none yet; what is still to measure goes on the `Plan:` line below.

Write the procedure in `procedure/` under `## Pre step`, `## Main step` and `## Post step`, the same split as the table (as run when the samples exist, as planned when they do not; `none` for a step that does not exist).

## 2. Analysis per characterization (`analysis.md`)

One section per characterization in focus, each with the same five rows:

| Row | Holds |
|---|---|
| Raw | what is measured, on which samples, the raw folders |
| Processing | how the raw data becomes a value; from the `device-analysis` skill when its method is recorded there |
| Number | the value and its unit, with its error |
| Compare | which samples against which (change one thing at a time); statistics (what repeats, n, spread); literature at matched conditions |
| Verify | the check and its accepted range, before the number is used |

If there is one sample per condition, say that repeats on it give no spread between samples. Samples that differ in more than one thing are not compared, and say so.

Then `## Relations`: the same table for each value **against** another (for example a structure number against a property number). A relation whose measurement is missing is kept, marked `waiting`.

- Set each check and accepted range before any number is seen. A later change keeps the old value and says `changed after seeing results, <date>: <why>`.
- A plan written after the data was looked at says so at the top.
- A measurement not yet chosen is designed with `experimental-design` into `procedure/`.

## 3. Show and approve

**At least the `Goal and Overview` and `Samples` pages, plus one `From raw to number - <technique>` page per characterization in focus that has a recorded method, always come out of setup**, even with no data: `scientific-slides`' `python3 <rstack>/skills/scientific-slides/scripts/deck.py frame <frame>/slides` makes the deck from the template in `../../scientific-slides/assets/frame-setup/`; fill `slides/illustration/overview/overview_diagram.yaml` from `analysis.md`, and the `Samples` table in `slides.qmd` from `frame.md`. Unknown is `(yours)`, not done is `todo: true`. Do not draw it by hand and do not edit the script. **After every edit of the YAML, run `python3 overview_diagram.py renders` in `slides/illustration/overview/`:** `deck.py frame` drew the picture once, from the template, and `deck.py build` only checks the sources and renders `slides.qmd`. It never redraws the diagram, so the deck keeps the old picture until you do.

For each characterization in focus that has a recorded method (`afm`, `dc-iv`), run:

```bash
python3 <rstack>/skills/scientific-slides/scripts/deck.py method <frame>/slides <technique>
```

It runs the skill's own script on that technique's committed example folder (never this study's samples), copies the `*-method.pdf` to `slides/media/method-<technique>.pdf`, writes `slides/media/method-<technique>.source.txt`, and records it in `slides/media/sources.yaml`. Add one page per technique to `slides.qmd` (no middle dot, no file paths, no frame IDs on the visible page):

```markdown
## From raw to number - AFM

![](media/method-afm.pdf)

::: notes
Subtitle: Step height and roughness processing
Caption: Fig. 1. AFM processing chain drawn from example data, not this study's samples.
:::
```

(Number `Fig. N.` in order of appearance, and keep the `Subtitle:` to 45 characters or fewer. A characterization with no recorded method gets no picture; list it in the `Plan:` line on `Samples` as `method not recorded`.)

These are the setup pages ([slides.md](slides.md), frame deck). The example method pages let pass ranges be set before any own number is seen; setup still runs no analysis of the study's data. At lock, each example method picture is replaced by this frame's own locked method figure linked through `results/<card>/figures/`, and the example data wording is removed; if no method figure was locked, the example page stays, still labelled. The user approves; set `status: active` in `frame.md`, log `## <date time> · F<NN> · decision` in `decision-frames/log.md`, then `python3 <rstack>/skills/research-mode/scripts/frames.py check <project>` and `... frames.py build <project>`, on the main branch. `<rstack>` is the plugin folder, the one that holds `skills/`.

## Done when

- The user has answered intention, goal, main question and focus, or the reply lists what is open.
- Every sample in focus has its data or says `not done`, and what is still to measure is on the `Plan:` line.
- `frames.py check` reports nothing for this frame, or the reply lists what it reports.
- Every characterization in focus has its five rows, and every check a range or `(yours)`.
- The `Goal and Overview` page is built from the template and shows every value in `analysis.md`.
- The `Samples` page follows the template; every ID and value on it comes from a file or the user.
- Every characterization in focus with a recorded method has its `From raw to number - <technique>` page generated via `deck.py method` from example data (never this study's samples) and labelled as example data in its caption; any with no recorded method is listed in `Plan:` as `method not recorded`.
- The deck is built and every page was looked at.

**Next:** [frame-analysis.md](frame-analysis.md), for what has data.
