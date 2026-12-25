### Slides (frame-mode)

Sourcing: rung 1 (bundled). Adapts `skills/research-mode/playbooks/presentation.md` for `decision-frames/` projects; reuses `scientific-slides` (`skills/scientific-slides/assets/quarto-slides/`) with no separate slide engine.

Scope: `decision-frames/slides/` (Frame 0) or `decision-frames/FXX-<name>/slides/` (later frames). Phase gates from `research-mode` do not apply; data, approval, provenance, and user-authorship rules do.

Specific principles: `principle-the-user-writes-the-prose`, `principle-report-before-prose`, `principle-subtract-before-you-add`, `principle-ask-do-not-fill`, `principle-explain-the-number`, `principle-color-means-one-thing`, `principle-slide-caption-and-takeaway`, `principle-one-slide-one-job`. Skills: `scientific-slides`, `interrogate` (interview mode), `number-check` (when numbers are cited).

## Deck rules

All slide rules (page types, coverage table, headings, bands, captions, tables, plain wording) are in `scientific-slides` (profile `proposal` for a supervisor deck); so are building and checking (its build reference). This playbook adds only what frame projects need.

## Possible work on slides

Source: the **Route decisions** table in the frame's `frame.md`, section C.

- What is **actively being proposed** gets its own slide with H1 `Proposed`, before the appendix. If it has a step order, show it as a procedure logic diagram (`scientific-illustration`; a gated order shows its gates and "pass" arrows).
- The **full list** goes on one appendix slide as a journal table (`Route | Decision | Starts when`), with `do` and `idea` explained in the caption, in plain words: no `F` IDs, levels or framework terms.

## Workflow: outline-first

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
3. **Populate `slides.qmd` from `outline.md` and existing results.** Every title and line of text is the user's (`principle-the-user-writes-the-prose`). Read figures in place from `analysis/` (or `results/` links) by relative path — never copy them. Pull conditions and deviations from the frame's `procedure/` and `log.md`; mark missing details `TODO: unknown`. For a formal external talk (conference, seminar, defense), switch to **Mode 2: talk** in `skills/research-mode/playbooks/presentation.md`.
4. **Build and verify.** Run `deck.py build <dir>` (render and check together; see the `scientific-slides` build reference), run `number-check` when measured numbers are cited, and run:
   ```bash
   python3 <rstack>/skills/scientific-slides/scripts/check_slides.py _output/slides.pptx
   ```
   Fix any reported failure. Then render every page to PNG and look at it (commands in the `scientific-slides` build reference). Fix what you see, render again, and only then report.
5. **Log.** Append a `decision-frames/log.md` entry noting the rendered deck and open items, and run `frames.py build <project>`.

## Figures on slides

Name the type and draw it with `scientific-illustration` (*Before drawing*), into `slides/illustration/<figure>/`. A procedure slide shows representative settings, labelled as such; a results slide reports what was actually logged.

## Reply

State the mode (`outline` or `build`), the path to `outline.md` (and `_output/slides.pptx` if built), open items still in `## 5. Questions for you`, any `TODO: unknown` gaps, and (in build mode) the `check_slides.py` / `number-check` results, and what you saw on the page images.

## Done when

- **Outline mode:** `outline.md` is updated with `(fill)` preserved for unanswered items, `## 5. Questions for you` is the only full list of open supervisor questions (`tasks.md` keeps one pointer row), `log.md` has an entry if anything changed, and `frames.py build <project>` ran cleanly.
- **Build mode:** all outline-mode items plus `_output/slides.pptx` exists and `python3 skills/scientific-slides/scripts/check_slides.py _output/slides.pptx` exits 0, and every page was looked at as PNG after the last edit.
