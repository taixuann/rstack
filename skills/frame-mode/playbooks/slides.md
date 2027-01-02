### Report and slides (frame-mode, process 3)

Sourcing: rung 1 (bundled). Adapts `skills/research-mode/playbooks/presentation.md` for `decision-frames/` projects; reuses `scientific-slides` (`skills/scientific-slides/assets/quarto-slides/`) with no separate slide engine.

Commands run from the project folder; `<rstack>` is the plugin folder, the one that holds `skills/`. `draft.py` is `python3 <rstack>/skills/analysis-control/scripts/draft.py`, `frames.py` is `python3 <rstack>/skills/research-mode/scripts/frames.py`, `deck.py` is `python3 <rstack>/skills/scientific-slides/scripts/deck.py`.

Scope: `decision-frames/slides/` (Frame 0) or `decision-frames/FXX-<name>/slides/` (later frames). Phase gates from `research-mode` do not apply; data, approval, provenance, and user-authorship rules do.

Specific principles: `principle-the-user-writes-the-prose`, `principle-report-before-prose`, `principle-subtract-before-you-add`, `principle-ask-do-not-fill`, `principle-explain-the-number`, `principle-color-means-one-thing`, `principle-slide-caption-and-takeaway`, `principle-one-slide-one-job`. Skills: `scientific-slides`, `interrogate` (interview mode), `number-check` (when numbers are cited).

## The frame deck

One per frame (F01 and later), in the frame's `slides/`. The user reads the slides; the `.md` files hold the detail. No `outline.md`. `deck.py frame <frame>/slides` once; after each stage edit `slides.qmd`, `deck.py build <frame>/slides`, and look at every page. A review deck for a draft is `deck.py frame <frame>/review` inside the draft: it is never committed.

| After | Pages |
|---|---|
| [frame-setup.md](frame-setup.md) | `Goal and Overview` (one diagram), `Samples` (one table), and one `From raw to number - <technique>` page per characterization in focus with a recorded method (example data via `deck.py method`, never this study's samples; no recorded method goes in `Plan:` as `method not recorded`) |
| analysis plan ([frame-analysis.md](frame-analysis.md)) | `Analysis plan` page: what will be analyzed, the planned figures in order, and the checks (no measured values yet) |
| checkpoint approved, not yet locked | per-figure pages added to the frame deck with `figures: draft` in the YAML (`DRAFT` stamp); each checkpoint's `Verify:` rows were shown with its figures, and the last checkpoint is `comparisons`; an unapproved draft uses a review deck in the untracked `review/` folder, not `slides/` |
| lock | the same pages (each `From raw to number` picture replaced by this frame's own locked method figure linked through `results/<card>/figures/`, with the "example data" wording removed) and the results pages, figures from `results/`, on the main branch with `figures: draft` removed |

The templates are in `scientific-slides`, `../../scientific-slides/assets/frame-setup/`: `slides.qmd` (the deck's starting pages) and `overview_diagram.py` with its YAML.

- **Goal and Overview:** always from the template; edit its YAML only, never draw it by hand. It starts from the main question, shows only the layers the frame solves, and reads left to right: characterization, raw data, processed values, quantitative analysis, comparison (which samples, statistics, literature). **This page never has a caption**; its legend is in the picture.
- **Method page (`From raw to number - <technique>`):** during setup, run `deck.py method <frame>/slides <technique>` to draw the method figure from the recorded method's committed example data (never this study's samples), copy it to `media/method-<technique>.pdf` with its provenance note in `media/sources.yaml`, and label it as example data in its caption so pass ranges are set before any own number is seen. At lock, replace that page's picture with this frame's own locked method figure linked through `results/<card>/figures/` and remove the "example data" wording. If no method figure was locked, the example page stays, still labelled as example data. A characterization with no recorded method gets no picture during setup (listed in `Plan:` as `method not recorded`); agree and record the method first.

- **Analysis plan page:** added before running an analysis. Single column or compact table (no two-column text): what will be analyzed, the planned figures in order, and the checks. `Subtitle:` is 45 characters or fewer; no file paths, no frame IDs, and no measured values yet. A table needs its `Table:` line in the notes, or the build fails. Add a `QUESTION` band when the user must approve the plan.
- **Failed checks:** a figure or number from a lock with `failed_checks` says `check failed: <metric>` in its caption.
- **Per-figure pages:** added after a checkpoint is approved (`draft.py approve` with repeated `--figure`), while the analysis is not yet locked. One figure (or 2 to 3 panels) per page, PDF linked through `results/<card>/figures/`, `Subtitle:` 45 characters or fewer (label only, never a finding), and `Fig. N.` caption below saying what is shown and conditions. Keep `figures: draft` in the deck YAML until every figure on the deck is locked. No file paths and no frame IDs on visible pages.

Do not spread one characterization over separate plan, verification and data pages. Samples are named by ID. No file paths or frame IDs on a page, and no middle dot anywhere (the build fails). A table header written `Group :: Column` is drawn as a merged group above its columns.

## Every deck: slide rules

All slide rules (page types, coverage table, headings, bands, captions, tables, plain wording) are in `scientific-slides` (profile `proposal` for a supervisor deck); so are building and checking (its build reference). This playbook adds only what frame projects need.

## Every deck: where figures come from

```text
data-control -> analysis-control (draft) -> draft.py approve (per checkpoint) -> "lock" -> results/<card>/figures (one symlink per file) -> this deck
```

Hard rules, checked by `deck.py build`:

- A data figure is a **PDF** linked through `results/<card>/`. The deck never draws, composes or copies one, and `media/` holds no copy. The build only turns the PDF into a PNG.
- Each panel is its own figure; A, B, C are PowerPoint text. No composed multi-panel images.
- A figure must be **approved** (with `figures: draft` in the deck YAML, showing `DRAFT`) or **locked**. To change one, go back to `analysis-control`: open a draft, change, approve again (`v2`), review, lock.
- `figures: draft` in the YAML warns about unlocked figures and shows `DRAFT` on each page. Use it in a draft review deck (`review/`), and in the frame deck (`slides/`) while approved figures are not yet locked; remove it once every figure is locked (the build warns if it is left in).
- Diagrams (`scientific-illustration`: procedure, overview) are allowed and hold no measured data; a builder script that reads `results/` or `analysis/` fails the build.

Name the type and draw it with `scientific-illustration` (*Before drawing*), into `slides/illustration/<figure>/`. A procedure slide shows representative settings, labelled as such; a results slide reports what was actually logged.

## Frame 0 and supervisor decks: possible work

Source: the **Route decisions** table in the frame's `frame.md`, section C.

- What is **actively being proposed** gets its own slide with H1 `Plan`, before the appendix. If it has a step order, show it as a procedure logic diagram (`scientific-illustration`; a gated order shows its gates and "pass" arrows).
- The **full list** goes on one appendix slide as a journal table (`Route | Decision | Starts when`), with `do` and `idea` explained in the caption, in plain words: no `F` IDs, levels or framework terms.

## Frame 0 and supervisor decks: outline first

Only for these decks, not the frame deck above.

Do **not** build a `.pptx` deck until the user explicitly asks to render slides. While working through `docs/understanding/` and `docs/literature-review/`, only maintain `outline.md`.

### Mode 1: Outline (default)

1. **Create or open `outline.md`.** Copy `skills/research-mode/templates/frame/slides.md` to `decision-frames/slides/outline.md` (Frame 0) or `decision-frames/FXX-<name>/slides/outline.md` if missing.
2. **Maintain `## 5. Questions for you` as the single source of truth.** Record every open question to decide or confirm with the supervisor as a checklist item (`- [ ] **Topic:** question [linked IDs]`) inside `outline.md` section `## 5. Questions for you`. Do not duplicate the question list in `docs/rstack/tasks.md` — keep **one pointer row only** in `tasks.md` referencing `decision-frames/slides/outline.md` (or the active frame's `slides/outline.md`).
3. **Update sections 1–4 as evidence lands.** Keep the user's words and `(fill)` markers for anything unanswered (`principle-ask-do-not-fill`). Tie literature items to checked papers/rounds and gaps to open `docs/understanding/` notes or literature questions.
4. **Archive supervisor replies.** When the supervisor answers, save their reply in `docs/inputs/<date>_supervisor_<slug>.md` (`kind: supervisor`), check off the answered items in `## 5. Questions for you`, propagate confirmed facts to `frame.md`, `resources.md`, and affected understanding notes, append an entry to `decision-frames/log.md` (`meeting` or `decision`), and run `frames.py build <project>`.

### Mode 2: Build deck (only when the user asks)

Follow `skills/research-mode/playbooks/presentation.md` (**Mode 1: lab-report**) with these frame-mode bindings:

1. **Confirm the deck before building.** Do the `scientific-slides` pre-build questions and fill its coverage table in `outline.md`.
2. **Make the deck.** `scientific-slides`' `deck.py new` into the active frame's `slides/` folder (`decision-frames/slides/` or `decision-frames/FXX-<name>/slides/`); it does not overwrite `outline.md`. An existing deck gets `deck.py update`.
3. **Populate `slides.qmd` from `outline.md` and existing results.** Every title and line of text is the user's (`principle-the-user-writes-the-prose`). Link each data figure as PDF through the frame's `results/<card>/` — never a direct `analysis/` path and never a copy. Pull conditions and deviations from the frame's `procedure/` and `log.md`; mark missing details `TODO: unknown`. For a formal external talk (conference, seminar, defense), switch to **Mode 2: talk** in `skills/research-mode/playbooks/presentation.md`.
4. **Build and verify.** Run `deck.py build <dir>` (render and check together; see the `scientific-slides` build reference), run `number-check` when measured numbers are cited, and run:
   ```bash
   python3 <rstack>/skills/scientific-slides/scripts/check_slides.py _output/slides.pptx
   ```
   Fix any reported failure. Then render every page to PNG and look at it (commands in the `scientific-slides` build reference). Fix what you see, render again, and only then report.
5. **Log.** Append a `decision-frames/log.md` entry noting the rendered deck and open items, and run `frames.py build <project>`.

## Reply

For the frame deck: its path, the pages built, what you saw on each, and what is still `(yours)` or on the `Plan:` line. For a supervisor deck: the mode (`outline` or `build`), the path to `outline.md` (and `_output/slides.pptx` if built), open items still in `## 5. Questions for you`, any `TODO: unknown` gaps, and (in build mode) the `check_slides.py` / `number-check` results, and what you saw on the page images.

## Done when

- **Frame deck:** `deck.py build` reports no `FAIL` and every page was looked at as PNG after the last edit.
- **Outline mode:** `outline.md` is updated with `(fill)` preserved for unanswered items, `## 5. Questions for you` is the only full list of open supervisor questions (`tasks.md` keeps one pointer row), `log.md` has an entry if anything changed, and `frames.py build <project>` ran cleanly.
- **Build mode:** all outline-mode items plus `_output/slides.pptx` exists and `python3 skills/scientific-slides/scripts/check_slides.py _output/slides.pptx` exits 0, and every page was looked at as PNG after the last edit.
