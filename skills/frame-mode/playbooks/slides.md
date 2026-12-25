### Slides (frame-mode)

Sourcing: rung 1 (bundled). Adapts `skills/research-mode/playbooks/presentation.md` for `decision-frames/` projects; reuses `scientific-slides` and `venue-templates` (`skills/venue-templates/assets/quarto-slides/`) with no separate slide engine.

Scope: `decision-frames/slides/` (Frame 0) or `decision-frames/FXX-<name>/slides/` (later frames). Phase gates from `research-mode` do not apply; data, approval, provenance, and user-authorship rules do.

Specific principles: `principle-the-user-writes-the-prose`, `principle-report-before-prose`, `principle-subtract-before-you-add`, `principle-ask-do-not-fill`, `principle-explain-the-number`, `principle-color-means-one-thing`, `principle-slide-caption-and-takeaway`, `principle-one-slide-one-job`. Skills: `scientific-slides`, `venue-templates`, `interrogate` (interview mode), `number-check` (when numbers are cited).

## Deck rules

- **Bands.** `Summary:` and `Key points:` are opt-in: add one only when the user asks. A `Question:` band that puts a decision to the supervisor stays on the slide it concerns (the questions may also be collected on a final decisions slide). Never delete an existing Question, Summary or Key points band from a deck unless the user names that slide or section.
- **Supervisor decks stay compact:** say what is needed and ask the questions. The user's concept framework and internal terms stay in `outline.md` and the notes, not on slides.
- **Appendix slides are compact tables,** not bullet walls.
- **Tables are journal tables** (`venue-templates/references/output-requirements.md`, *Tables*): horizontal rules only (under the header, between row groups, at the bottom), no fills; bold header and group names shown once; numbers right-aligned, units in the header; full width; `Table: ...` in the notes puts the `Table N.` caption above.
- **Look before reporting.** `check_output.py` passing is not enough: render the pages to PNG and look at every one.

## Possible work on slides

Source: the **Route decisions** table in the frame's `frame.md`, section C.

- What is **actively being proposed** gets its own slide with H1 `Proposed`, before the appendix. If it has a step order, show it as a procedure diagram (see *Protocol diagrams* below for the style; a gated order shows its gates and "pass" arrows).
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

1. **Confirm deck rules before building.** Follow `scientific-slides`: pre-build discovery (Audience, One Key Takeaway, Narrative Spine), ghost-deck test on the H1 + H2 sequence, Opening (Slide 1 Title) + Body (`24 pt` H1 / `16 pt` H2, figure zone `h = 3.92 in`, up to `4.64 in` without a band, `A`/`B`/`C` letters, centered `14 pt` `Fig. N.` captions, zero shadows, `" - "` instead of `·`, no ellipsis or `$...$`, ~40-word / 4–5 bullet cap) + Closing (**Summary / Next Steps & Questions for you**, never a bare `"Thank You"` slide), `n / total` right footer, `Ref:`-only left footer. Keep internal paths (`data/raw/`, `analysis/`) in YAML `source:` and speaker notes only.
2. **Copy `quarto-slides`.** Copy `skills/venue-templates/assets/quarto-slides/` into the active frame's `slides/` folder (`decision-frames/slides/` or `decision-frames/FXX-<name>/slides/`) alongside `outline.md` — do not overwrite `outline.md`.
3. **Populate `slides.qmd` from `outline.md` and existing results.** Every title and line of text is the user's (`principle-the-user-writes-the-prose`). Read figures in place from `analysis/` (or `results/` links) by relative path — never copy them. Pull conditions and deviations from the frame's `procedure/` and `log.md`; mark missing details `TODO: unknown`. For a formal external talk (conference, seminar, defense), switch to **Mode 2: talk** in `skills/research-mode/playbooks/presentation.md`.
4. **Render and verify.** Run `quarto render slides.qmd`, run `number-check` when measured numbers are cited, and run:
   ```bash
   python3 <rstack>/skills/venue-templates/scripts/check_output.py _output/slides.pptx
   ```
   Fix any reported failure. Then render every page to PNG and look at it (commands: `scientific-slides`, *Before handing a deck to a reader*). Fix what you see, render again, and only then report.
5. **Log.** Append a `decision-frames/log.md` entry noting the rendered deck and open items, and run `frames.py build <project>`.

## Protocol diagrams

Default layout for a characterization or fabrication procedure slide, unless the user asks for another. Start from `assets/procedure_diagram.py`: copy it next to the figures and edit `SPEC`.

- **Gate first:** a safety or approval condition (people, hazards) stands before step 1.
- **Part A**, dashed gray container: reference or baseline, run once per session (mount, measure, verify).
- **Part B**, dashed blue container: the sample loop, repeated per sample or replicate (mount, measure, compute or log, next), with a loop-back arrow. Steps are numbered through both parts.
- **Dashed arrow from A to B** naming the quantity compared, with its unit.
- **Legend** along the bottom, one colour per meaning everywhere in the deck: blue mount or attach, green measure, amber compute or next.
- **`ENVIRONMENT`**, borderless, top right. Say what was not logged (for example temperature and humidity).
- **Setup under each node**, borderless: representative settings such as force and measure, sweep range and step, compliance, NPLC, AC amplitude, frequency range. No boxed footer strip; the loop arrow stays clear of the text.

**Procedure slide or results slide:** a procedure slide shows representative settings, labelled as such. A results slide reports the settings and environment actually logged, and says `not logged` where they were not.

**Illustrations** (`scientific-illustration`) are of two kinds: one component or an exploded stack, or several components wired or connected together (its wiring rules apply).

**Other diagrams:** the bundled `diagram-design` (MIT, `../../research-mode/vendor/diagram-design/SKILL.md`). One rstack override: no accent or highlight unless the user says what to highlight.

Every value in a box comes from the frame's `procedure/`; a missing one is `TODO: unknown`. The symbol and label rules of `scientific-slides` apply inside the picture, where `check_output.py` cannot read them: look at the PNG.

## Reply

State the mode (`outline` or `build`), the path to `outline.md` (and `_output/slides.pptx` if built), open items still in `## 5. Questions for you`, any `TODO: unknown` gaps, and (in build mode) the `check_output.py` / `number-check` results, and what you saw on the page images.

## Done when

- **Outline mode:** `outline.md` is updated with `(fill)` preserved for unanswered items, `## 5. Questions for you` is the only full list of open supervisor questions (`tasks.md` keeps one pointer row), `log.md` has an entry if anything changed, and `frames.py build <project>` ran cleanly.
- **Build mode:** all outline-mode items plus `_output/slides.pptx` exists and `python3 skills/venue-templates/scripts/check_output.py _output/slides.pptx` exits 0, and every page was looked at as PNG after the last edit.
