### Presentation

Phase: analysis or write, kind: slides. Output: `docs/reports/<question>/presentation/<date>_<slug>/slides.qmd` -> `.pptx` (default via `venue-templates/assets/quarto-slides/`, or `docs/writing/<piece>/slides/<YYYY-MM-DD>/` for a paper). The user gives every title and line of text; you build the structure, place the figures, and verify the build.

Specific principles: `principle-the-user-writes-the-prose`, `principle-report-before-prose`, `principle-subtract-before-you-add`, `principle-ask-do-not-fill`, `principle-explain-the-number`, `principle-color-means-one-thing`, `principle-slide-caption-and-takeaway`, `principle-one-slide-one-job`. Skills: `interrogate` (interview mode), `brainstorming`, `scientific-slides`, `venue-templates`, `number-check`. Agent: `critic` (talk mode).

Choose the mode from the task:

- **lab-report** (analysis or write phase): group/lab update from current analysis figures, `method/` (`procedure/`), and **Experiment log** (`log.md`). Does **not** require a frozen paper `report-approved` gate or full `critic`.
- **talk** (write phase): conference, seminar, or defense talk. Requires the full structured-argument pipeline, approved report, `critic`, and gates.

Every deck follows `scientific-slides`: **Opening** (Slide 1 Title slide, no footer) + **Body** (fixed 2-line header: single-line H1 `24 pt` Section/Topic + single-line H2 `16 pt` Slide Focus/Subtitle above divider rule; fixed uniform figure zone `y = 1.52..5.44 in`, `h = 3.92 in` with `A`/`B`/`C` `24 pt` top-left letters and NO floating blue banners; centered `Fig. N.` / `Scheme N.` `14 pt` caption below figures; optional `QUESTION`/`SUMMARY`/`KEY POINTS` takeaway band; zero shadows; `" - "` instead of `·`; max ~40 words / 4–5 `16 pt` bullets per slide, split rather than shrink font) + **Closing** (**Summary / Conclusions & Next Steps**, never a bare `"Thank You"` slide). Content slides show `n / total` (`12 pt`) in the right footer and `Ref:` only in the left footer (never internal `data/raw/` or `analysis/` paths on visible slides; keep provenance in YAML `source:` and speaker notes).

#### Mode 1: lab-report

1. **Brainstorm and Interrogate.** Confirm Audience, One Key Takeaway, and Narrative Spine (**SCR**, **Funnel + Answer**, or **Answer First**). Draft the H1 Topic + H2 Focus sequence and verify it passes the **ghost-deck test**.
2. **Locate files, figures, `method/` (`procedure/`), and Experiment log (`log.md`).** Confirm the output folder (`docs/reports/<question>/presentation/<date>_<slug>/` or `docs/writing/<piece>/slides/<YYYY-MM-DD>/`) and copy `venue-templates/assets/quarto-slides/`. Locate figures in `analysis/` (read in place by relative path, never copied). Pull verified setup, measurement conditions, and deviations from `method/` (`procedure/`) and **Experiment log** (`log.md`). If any method/log details are missing or incomplete in **lab-report** mode, warn and mark `TODO: unknown`, queue a follow-up task for **Project admin**, and do not block.
3. **Gap check ("ask what else is needed").** Confirm with the user whether a 2-column **Method and experiment log** slide, an extra plot, or a schematic is needed before building.
4. **Build `slides.qmd` -> render `.pptx` -> check.** Build Slide 1 (Title slide), optional/recommended 2-column Method & Experiment Log slide, Body Results slides (`A`/`B`/`C` panel letters, centered `Fig. N.` captions, `SUMMARY`/`KEY POINTS`/`QUESTION` bands, internal provenance in YAML `source:` and speaker notes only), and Closing **Summary and next steps** slide. Run `quarto render slides.qmd`, run `number_check.py` when numbers are cited, and run `venue-templates/scripts/check_output.py <slides.pptx>`.
5. **Hand off to `Project admin`.** Log the deck and any open gaps in `docs/rstack/decisions.tsv`, push follow-up tasks to `docs/rstack/tasks.md`, and refresh `docs/reports/<question>/README.md`.

#### Mode 2: talk

1. **Brainstorm, Interrogate, and Target.** Write `docs/rstack/writing/<piece>/target.md` with `kind: slides`: event, minutes (max 1 slide/min budget), audience, one key takeaway sentence, narrative spine (**SCR**, **Funnel + Answer**, or **Answer First**), and claims. Ask what is missing and label `[user]`.
2. **Report, `method/`, and Experiment log.** A talk needs an approved report (built with **Paper preparation** steps 3 to 10, or `report: <piece>` in target). Run `number_check.py report <project> <piece>`. Gate `report-approved` via `writing.py gate <project> <piece> report-approved --approved-by-user`. No approved report means stop here. Locate figures in `figures.yaml` / `analysis/` (in place) and verify conditions/methods against `method/` (`procedure/`) and `log.md`.
3. **Outline interview and ghost-deck test.** Use `interrogate` in interview mode. Ask for the one thing the audience should remember, then one H1 Section/Topic + H2 Slide Focus line per slide. Check slide count against the minutes (`scientific-slides` timing rules). Write the user's lines verbatim to `docs/rstack/writing/<piece>/scaffold/outline.md`, labelled `[user]`. Run the **ghost-deck test**: reading only the H1 + H2 sequence in order must form one complete argument (Context/Gap -> Research Question -> Methods -> Results -> Discussion/Limitations -> Conclusions). Ask until each chosen claim has a slide and each result slide names its figure and report entries.
4. **Gap check ("ask what else is needed").** Confirm whether a Method/Setup slide, extra plot, or schematic is needed before building.
5. **Build `slides.qmd` -> render `.pptx` -> check.** Default path: copy `venue-templates/assets/quarto-slides/` into `docs/reports/<question>/presentation/<piece>/` and build `slides.qmd` -> `.pptx` with `quarto render slides.qmd` (Beamer is optional via `scientific-slides` templates when a venue requires LaTeX PDF). Include Slide 1 (Title slide), one `##` H1 Section/Topic + `Subtitle:` H2 Focus per body slide (the user's lines unchanged), figures with `A`/`B`/`C` panel letters, centered `Fig. N.` captions, optional `QUESTION`/`SUMMARY`/`KEY POINTS` bands, report-entry comments, and a **Conclusions / Summary & Next Steps** closing slide for Q&A (plus optional References, max 8/slide, and labeled Appendix after Conclusions). Flag any slide whose line has no figure or entry behind it rather than filling it. The user writes any further slide text (max ~40 words, 4–5 `16 pt` bullets, split rather than shrink font) and talk notes in `notes.md` or speaker notes. Develop by questions (self-sufficiency, figure readability, key number, what is spoken vs shown). Run `number_check.py draft <project> <piece> docs/reports/<question>/presentation/<piece>` and `venue-templates/scripts/check_output.py <slides.pptx>`. Gate `draft-ready` before critique.
6. **Critique, fixes, and pass.** Spawn a fresh `critic` in reader mode on the slides only, then a fresh `critic` in evidence mode with slides, report, and reader file (`docs/rstack/writing/<piece>/review/`). Walk findings with the user; apply only accepted mechanical fixes. Gate `critique-passed` via `writing.py gate <project> <piece> critique-passed --approved-by-user` and log findings in the ledger.
7. **Hand off to `Project admin`.** Log the deck, gates, and open gaps in `docs/rstack/decisions.tsv`, push follow-up tasks to `docs/rstack/tasks.md`, and refresh `docs/reports/<question>/README.md`.

**Reply:** the mode, the slide list with the figure on each, the open questions/gaps, the `number-check` and `check_output.py` results, and (for talk mode) the findings by severity and gate status.

## Done when

Checked by `scripts/verify_playbook.py` (start it with `start presentation deck=docs/reports/<question>/presentation/<date>_<slug>`). Items: file (rendered `.pptx`), cmd (`check_output.py` passes on `.pptx`), decision (a new `decisions.tsv` row).

- file {deck}/_output/slides.pptx
- cmd python3 {scripts}/../../venue-templates/scripts/check_output.py {deck}/_output/slides.pptx
- decision
