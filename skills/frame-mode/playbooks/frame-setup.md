### Frame setup (frame-mode, process 1)

Sourcing: rung 1 (bundled). Collects what a frame needs into `frame.md` and `analysis.md` through rounds of questions, shows it on slides, and locks it when the user says so. The data may exist or not. It runs no analysis.

Specific principles: `principle-question-first`, `principle-ask-do-not-fill`, `principle-the-user-writes-the-prose`, `principle-exploratory-vs-confirmatory`, `principle-raw-data-is-read-only`.

## 0. Question rounds, before writing or drawing anything

First create `decision-frames/F<NN>-<slug>/tasks.md` from `../../research-mode/templates/frame/tasks.md` (replace `F<NN>` with the frame ID) and show it to the user. Tick each agent task as you finish it, with its evidence on the same line after `Evidence:`. Only the user closes `You have read the documents` and `Lock`; a document counts as complete only when it is verified and the user has read it.

Setup is a discussion in rounds: pull what is known, ask everything at once, the user answers, refine, ask again, until the frame files can be written. Never ask one question per turn, and do not use a multiple-choice tool for a round: it holds too few.

**Pull first.** Run the **qmd** skill's *Project pull* with the study's topic, its samples and each characterization. Directly read only `resources.md`, the sample files and the list of `data/raw/`.

**Use brainstorming during questioning.** Invoke the **brainstorming** skill and run its moves (gap, transfer, inversion, constraint, failure, measurement, composition, mechanism, simplification) on what is known and on each round of answers. Add the best as numbered questions marked `(proposed)`. Do not produce its ranked shortlist unless the user asks for it.

**Round 1: one message, every question, numbered.** As many as the frame needs, grouped:

| Group | Asks about |
|---|---|
| Why | intention, what should be known when the frame closes, what is out of scope |
| Question and focus | the main question (one, at most two), the PSPP layers (`abstraction-pspp`) and characterizations this frame solves |
| Hypotheses | each with its rival, what would show it wrong, and which measurement shows that (`Shown by`; `not planned yet` is fine) |
| Samples | per sample: `level` (`material`, `device`, or `circuit`), `structure` bottom to top, `configuration` (`crossbar` or `single`) and crossbar `rows`/`cols`, junction `area`, how and when made (`date`, `differs`), what is still to make |
| Measurements | the standard setup of each characterization, what is measured or still waiting |
| Analysis | the number wanted, what it is compared with, repeats, the pass range, which figures they want to see |
| Understanding | what the user expects and why, and what they cannot explain yet (`interrogate`) |

- Each question carries what the project already holds, as a proposed answer with its source, so the user can reply "ok" or correct it. A hypothesis or a pass range is never proposed as an answer.
- Questions generated from the **brainstorming** skill's moves are marked `(proposed)`. Rivals from those moves are marked `(proposed)` and enter the hypotheses table only when the user accepts.
- An existing frame whose hypotheses table lacks the `Rival` column adds it. A frame with no hypothesis writes `none (exploratory): <why>` in `Hypothesis`, `Rival`, and `Wrong if`.
- Numbers stay the same in later rounds, so the user can answer "3: ok, 7: no, because ..." in any order, skip freely, and write "don't know".

**Later rounds.** Say back what you understood in a few lines, run the **brainstorming** moves on the new answers, then send one numbered list of what is still open: unanswered items, contradictions with the notes or data, and follow-ups their answers raise (a counter-case, a missing control, a second reading of a result, new `(proposed)` questions). A skipped or unknown item stays `(yours)` and does not block, except the hypothesis table: before the lock, `Hypothesis`, `Rival` and `Wrong if` hold the user's words (`none known yet` is fine) or `none (exploratory): <why>`. Stop when nothing open would change the frame files, or when the user says it is enough.

**Keep the answers.** Save each round verbatim in `docs/inputs/<date>_interview_f<nn>-r<round>.md` (lower case; never edited), with front matter `created`, `kind: interview`, `voice: user`, `source: interview`, `topic`, `report: none`, `confirmed: user` and re-index (`qmd update && qmd embed`), so no later session asks the same thing again.

A frame uses only the layers it solves. Never add a layer, such as Performance, to fill a table or a diagram. Work that is possible but not now goes under `## Later` in `frame.md`, not on a page. An inferred value is marked `(proposed)`; what the user has not said stays `(yours)`.

**The folder** is `decision-frames/F<NN>-<slug>/`: `tasks.md` (from `../../research-mode/templates/frame/tasks.md`, created first), `frame.md` (from `../../research-mode/templates/frame/frame.md`), `analysis.md` (from `../../analysis-control/assets/frame-analysis-template.md`), `log.md` and `procedure/`.

## 1. Samples (`decision-frames/samples.yaml` and `frame.md`)

Write one shared `decision-frames/samples.yaml` for all frames of the project. Add samples; never remove existing entries or guess unknown values. `level`, `configuration` (for `device`), and `crossbar` size must be real values. Unknown `structure`, `area`, or `made` stays written as `(yours)`.

```yaml
devices:                       # sample id -> entry; ids match the Sample column of each frame.md
  ex1:
    level: device              # material | device | circuit: picks the analysis skill
    structure: [bottom electrode, film, top electrode]   # bottom to top
    configuration: crossbar    # crossbar | single (device level)
    crossbar: {rows: 6, cols: 6}   # only for crossbar
    area: (yours)              # junction area
    made: {date: (yours), differs: (yours)}
```

`decision-frames/samples.md`, when there is one, is the planning list of what exists or is considered; `samples.yaml` records the samples a frame uses. A `tasks.md` made from an older template lacks lines: add them from the template.

Build the `frame.md` samples table from `samples.yaml`. One table for conditions and measurements together. It is also the `Samples` page of the deck, written as in the template. A sample is always named by its ID. `frames.py check` and `frames.py lock` verify every `Sample` ID in `frame.md` against `decision-frames/samples.yaml`.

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

One section per characterization in focus. Read the matching analysis skill's method file (`device-analysis` today) and its `## Figures` section when present. Write the same six rows:

| Row | Holds |
|---|---|
| Raw | what is measured, on which samples, the raw folders |
| Processing | how the raw data becomes a value; from the `device-analysis` skill when its method is recorded there |
| Number | the value and its unit, with its error |
| Compare | which samples against which (change one thing at a time); statistics (what repeats, n, spread); literature at matched conditions |
| Verify | the check, accepted range, and which checkpoint runs it, e.g. `<check -> accepted range> (checkpoint 1)` |
| Figures | the figure PDF stems grouped into checkpoints (for example, checkpoint 1: read check; checkpoint 2: values), following each sample's configuration in `samples.yaml` (`single`: sweeps only, no map or grid; `crossbar`: map and grid at that size, plus sweeps). Mark `(proposed)` until confirmed in a question round |

If there is one sample per condition, say that repeats on it give no spread between samples. Samples that differ in more than one thing are not compared, and say so.

Then `## Relations`: the same table for each value **against** another (for example a structure number against a property number). A relation whose measurement is missing is kept, marked `waiting`.

- Set each check and accepted range before any number is seen. A later change keeps the old value and says `changed after seeing results, <date>: <why>`.
- A plan written after the data was looked at says so at the top.
- A measurement not yet chosen is designed with `experimental-design` into `procedure/`.

## 3. Show, refine, lock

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

**Verify before asking the user to read or lock.** Check every number, sample ID and claim in `frame.md`, `analysis.md` and the slides against a file or the user's saved answers in `docs/inputs/`. Run `python3 <rstack>/skills/research-mode/scripts/frames.py check <project>`. Tick each agent task in `tasks.md` with its evidence on the same line. Do not tick `You have read the documents` or `Lock`; only the user closes those. A document counts as complete only when it is verified and the user has read it.

These are the setup pages ([slides.md](slides.md), frame deck). The example method pages let pass ranges be set before any own number is seen; setup still runs no analysis of the study's data. At lock, each example method picture is replaced by this frame's own locked method figure linked through `results/<card>/figures/`, and the example data wording is removed; if no method figure was locked, the example page stays, still labelled. Show the deck's path and one line per page, and take the comments as another round: edit the files, rebuild, verify, show again.

**Lock only when the user says "lock"**, on the main branch:

```bash
python3 <rstack>/skills/research-mode/scripts/frames.py lock <project> F<NN> --approved-by-user
```

It refuses without `--approved-by-user`, when any task other than `Lock` is unticked or an agent task has no evidence, when `frames.py check` reports anything for this frame (including missing or incomplete entries in `decision-frames/samples.yaml`), when not on the main branch, or when unrelated staged changes would be swept up. Otherwise it ticks `Lock`, sets `status: active` in `frame.md`, appends the `## <date time> · F<NN> · decision` entry to `decision-frames/log.md`, commits only this frame's files, `decision-frames/samples.yaml` and `decision-frames/log.md`, creates an annotated git tag `frame/F<NN>-setup/v<N>` (where `N` is the next unused number), and rebuilds `dashboard/views/decision-frames.html` and `dashboard/rstack.html`. A failure leaves nothing half done. Nothing is pushed. `<rstack>` is the plugin folder, the one that holds `skills/`.

**The user's reading.** Before asking for "lock", give the file paths and ask whether they have read `frame.md`, `analysis.md` and the slides. Only when they say so, tick `You have read the documents` with their words and the date as evidence.

**Change after lock.** `lock` unticks the list again, so every box, the reading too, is done anew for the next version. Discuss the change with the user, edit the frame files, re-verify (updating evidence in `tasks.md`) and have the user re-read what changed, then run `frames.py lock <project> F<NN> --approved-by-user` again. It creates `frame/F<NN>-setup/v<N+1>` and never moves or deletes an older tag.

## Done when

- `decision-frames/F<NN>-<slug>/tasks.md` was created from the template at the start and shown to the user, and every finished agent task is ticked with its evidence on the same line.
- Questions went out in numbered rounds using the **brainstorming** moves (no ranked shortlist unless asked), the answers are saved in `docs/inputs/`, and the reply lists what is still open.
- Every number, sample ID and claim in `frame.md`, `analysis.md` and the slides was verified against a file or the user's saved answers.
- The user read the documents and said "lock" (locked via `frames.py lock` as `frame/F<NN>-setup/v<N>` with the dashboard rebuilt), or the reply says the frame is not locked yet.
- Every sample in focus is entered in `decision-frames/samples.yaml` with every field (`level`, `structure`, `configuration`, `crossbar` if crossbar, `area`, `made`; unknown text stays `(yours)`), and the `frame.md` samples table matches it.
- Every sample in focus has its data or says `not done`, and what is still to measure is on the `Plan:` line.
- `frames.py check` reports nothing for this frame, or the reply lists what it reports.
- Every characterization in focus has its six rows (including `Figures` grouped into checkpoints for the configuration, confirmed or marked `(proposed)`), and every check a range or `(yours)`.
- The `Goal and Overview` page is built from the template and shows every value in `analysis.md`.
- The `Samples` page follows the template; every ID and value on it comes from a file or the user.
- Every characterization in focus with a recorded method has its `From raw to number - <technique>` page generated via `deck.py method` from example data (never this study's samples) and labelled as example data in its caption; any with no recorded method is listed in `Plan:` as `method not recorded`.
- The deck is built and every page was looked at.

**Next:** [frame-analysis.md](frame-analysis.md), for what has data.
