### Decision frame

Phase: any. Output: `decision-frames/` in the project root, one folder per decision. A project that has this folder uses it instead of **Literature review** → **Report init** and `docs/reports/`; phase gates stay.

Specific principles: `principle-question-first`, `principle-ask-do-not-fill`, `principle-exploratory-vs-confirmatory`, `principle-raw-data-is-read-only`. Skills: `interrogate` (interview mode), `hyperresearch`, `hypotheses`, `experimental-design`, `statistical-analysis`, `uncertainty-and-units`, `zotero-cli`, `learn-mode`, `abstraction-pspp`.

Layout: Frame 0 is the project, so it has no folder: `decision-frames/frame.md`, `resources.md`, `log.md` and `slides/`. Each later decision has its own folder `F01-<name>/` with `frame.md`, the page that follows the frame from question to decision, plus `literature.md`, `design.md`, `analysis.md`, `arguments.md`, `procedure/`, `results/` and `slides/`. What the user can explain lives in `docs/understanding/`; what others say lives in `docs/literature-review/`.

`log.md` is one append-only log for all frames. Heading: `## YYYY-MM-DD HH:MM:SS · F01 · type`, with type experiment, analysis, meeting, literature, decision, problem or change (a departure from the plan). Meeting notes go to `docs/inputs/` as kind supervisor; the log says what they changed. Frame 0 questions come from `templates/frame/questions.md`, copied to `docs/inputs/` for the user to fill.

Markdown is the only source. The dashboard canvas is built from it, so never add a JSON or YAML index for it. Start files from `templates/frame/`.

**Frame 0: the project** (`decision-frames/frame.md` and `resources.md`, with `docs/understanding/` and `docs/literature-review/`). `frame.md` gives the direction only.

It rarely changes. The user fills it; draft only from their files and leave `(yours)` where they have not said. Keep their words. Go in this order.

Ask a question only when the user can answer it: aim and resources first, then first understanding, then after the literature review, then with the supervisor, then hypotheses. Do not ask for "advantages" or "limitations"; they are too general.

1. **A. Aim.** The four section A questions of `abstraction-pspp`, each with who answers it: the question, why it matters and who asked; novelty, performance or scale-up, against what, and what the user expects; layers and what matters in each; time and what should exist by then. Optional: earlier work. Sections: A aim, B understanding and literature review, C hypotheses and direction. What the literature shows can send you back to change A.
2. **Understanding objectives** live in `docs/understanding/questions/`, one file per question (`README.md` above it is the table of contents, one table per topic, rewritten by `frames.py build`), not in the frame: front matter with id, layer, topic, depth and status, body with `What I know now` and the user's answer. Ask one question at a time. Topics: (basics, processing, structure, properties, performance), each with a how and a why question from the research question (`abstraction-pspp`, understanding). Section B of `frame.md` holds only the objective, what is known, what is missing, and after the literature what was unexpected and whether A changes. Depth is **light** (say what it is and why it matters), **standard** (explain how it works and read the data) or **deep** (explain the model and defend it against rivals). Status is **understand**, **not sure**, **don't understand** or **not considered**. A proposed depth ends with "?" until the user confirms it. Mechanism is asked inside the questions, not as its own topic. A supporting layer has no performance target, but its understanding objectives still count. Notes grow as one file per topic in the same folder.
3. **Literature review:** rounds under `docs/literature-review/rounds/` with `README.md` holding what is known across them (`abstraction-pspp`, literature review), mainly run with `hyperresearch`. Build the brief from section A and the understanding table, one job per status: **understand** and **not sure**: check it (confirmed, corrected or disputed); **don't understand**: fill it, or say it stays open; **not considered**: go beyond the user's words. For that last job search by the behaviour, without the user's mechanism words, list every family of explanation and approach, include neighbouring materials and fields, and question the categories the user left out. Record others' performance with test conditions, and where papers disagree. The hyperresearch report stays where hyperresearch writes it; the round links it and holds the findings in the same PSPP layout. A finding is a lead until the paper page is checked. Ask before starting a run: it sends the questions off this machine.
4. **Resources.** `decision-frames/resources.md`, for every frame, in four parts: equipment (with its software, or standalone); materials, tools and consumables; raw chemicals; stock solutions and standard reagents. Analysis software is not listed; research-mode's setup covers it. The user gives every item; an unknown is written `TODO: unknown`, never guessed. Unknowns are listed by `frames.py check` and matter when a procedure needs the value. This replaces `docs/reports/resources.yaml`.
5. **Hypotheses and direction** (`frame.md`). Use `abstraction-pspp`: it asks, the user writes. A direction is one route, `Route | Pre | Main | Post | Structure | Properties | Performance`; pre and post are optional. Each hypothesis names, under `Needs`, the understanding questions it depends on. After the review: compare against what, and is it new and important. With the supervisor: what is out of scope and how many samples are affordable. Last: tables `ID | Level · PSPP | Question | Hypothesis | Rival | Wrong if | Frame | Needs` for each layer. Say so when a hypothesis was written after results existed.
6. **Gate.** The user approves Frame 0 before any design.

**Stages of Frame 0.** `frames.py` writes the current one and the understanding counts by layer into the root `README.md`; frames after F00 wait for stage 7.

| Stage | The user does | Move on when |
|---|---|---|
| 1. Aim and resources | answers A, lists devices, chemicals, solutions | A is answered |
| 2. First understanding | sets each question's depth and status | every row has both |
| 3. Literature review | reads and checks; says what to compare against and what is new | no important gap is unnamed and a new search round finds no new mechanism family; log `F00 · literature` |
| 4. Supervisor slides | sends goal, gaps, literature investigated, **possible directions** and questions (`slides/outline.md`) | the outline is filled and sent |
| 5. Supervisor review | records comments in `docs/inputs/` (kind supervisor, `frame: F00`); settles scope and samples | Frame 0 is revised |
| 6. Hypotheses | writes them with rivals and "wrong if" | each can be tested with the resources |
| 7. Choose | picks the first frame and its actions | log `F01 · decision` |

A small, cheap test is allowed before Frame 0 is finished when it answers what reading cannot. "Good enough" is the user's call; the script only sees filled boxes.

**Frame 1, 2, …: answer part of it**

1. **Pick** the question IDs; set `parent:`.
2. **Design** from the resources in `procedure/`: **Pre step**, **Main step**, **Post step**.
3. **Plan the analysis before any data** in `analysis.md`: `Quantity | Model or equation | Verification | Internal comparison | External comparison | Statistics`. A fit reports its errors (χ², residuals, standard error). Compare an external value only when a standard value exists; otherwise only the trend.
4. **Run and analyse** with **Experiment log**, **Raw intake** and **Analysis run**. Scripts and runs stay in `analysis/`; `results/<figure>/` links to them.
5. **Decide** with the supervisor's comments (in `docs/inputs/`, noted in `log.md`). The decision opens the next frame.

**Reply:** the frame written, the output of the check, and what is still `(yours)`.

Run `frames.py check <project>` and `frames.py build <project>` (in this skill's `scripts/`). The dashboard rebuilds the canvas itself.

## Done when

- cmd python3 {scripts}/frames.py --selftest
- file decision-frames/frame.md
- decision
