---
name: frame-mode
description: "Early draft, not yet tested: an entry point for a project with decision-frames/ that loops through understanding, literature, direction, test and decision. Use only when the user types /frame-mode. For now, init, learn-mode, literature-review and research-mode are used directly."
---

# Frame mode

For projects with `decision-frames/`. A project without it uses `research-mode`; to start one here, use the **init** skill with `--frames`.

Commands run from the project folder; `<rstack>` is the plugin folder, the one that holds `skills/`. `draft.py` is `python3 <rstack>/skills/analysis-control/scripts/draft.py`, `frames.py` is `python3 <rstack>/skills/research-mode/scripts/frames.py`, `deck.py` is `python3 <rstack>/skills/scientific-slides/scripts/deck.py`.

The project has no phase `state:`. Each frame has its own status, and work loops until a decision closes the frame. `abstraction-pspp` is the shared vocabulary of every part.

## From data to slides

Frame mode owns this order. Do not skip a step or take a shortcut around it.

```text
data-control -> analysis-control (draft branch, figures in analysis/) -> draft.py link -> the user says "lock" -> scientific-slides
```

1. **data-control:** raw intake and profiles, on the main branch. `data/raw/` is read-only.
2. **analysis-control:** `draft.py open`, then run and plot in the draft worktree, one draft per analysis (several can be open together). Run the `device-analysis` command-line tool where it has the analysis, the skill's scripts where it does not. Figures are PDF, follow the preset of the `figures` skill (`nature-single` or `nature-open`; an override needs the user's approval), and stay in `analysis/`.
3. **Result links:** `draft.py link` makes each figure a card uses its own relative symlink in `results/<card>/figures/`, never a copy. Commit them in the draft.
4. **Review and lock:** a `critic` review (the user may skip it with a reason), then `draft.py lock` only when the user says "lock". It writes the result-index row of `analysis.md` and the `decisions.tsv` row on the main branch.
5. **Slides:** `playbooks/slides.md`. They read PDF figures through `results/` and draw nothing.

## Three processes of a frame

| Process | Playbook | When | Leaves |
|---|---|---|---|
| 1. Setup | `playbooks/frame-setup.md` | a new frame, or one with information missing; data ready or waiting | `tasks.md`, `frame.md` (intention, goal, question, samples), `analysis.md` (one table per characterization), setup tag `frame/F<NN>-setup/v<N>` via `frames.py lock` |
| 2. Analysis | `playbooks/frame-analysis.md` | setup approved and data ready | locked analyses, result cards |
| 3. Report | `playbooks/slides.md` | at the end of 1 and 2, and for supervisor decks | the frame deck |

## Start

1. Read `decision-frames/frame.md` and the last entries of `log.md`, which hold the current state. For everything else run the **qmd** skill's *Project pull*; do not read the project folder by folder.
2. Run `frames.py check <project>`.
3. Say where the project is and offer one next step. Do only the part the user picks.

## Parts

| Part | Use | Goes in | Comes out |
|---|---|---|---|
| Init | **init** skill, `--frames` | aim and resources | section A, `resources.md`, seed questions |
| Understanding | **learn-mode** | one question | what the user can explain and what is open |
| Literature | **literature-review** | section A, open points, known papers | checked claims, gaps, new questions |
| Direction | `frame.md` section C | what is understood and found | the user's hypotheses, rivals and "wrong if" |
| Test (F01, F02, …) | **experimental-design** (as-run events go straight into `F<NN>/log.md`) | one hypothesis and the resources | design, frame `log.md` observations |
| Design | `playbooks/engineering-design.md` (external `text-to-cad`) | a part the frame needs | `design/<part>/`: source, cut file, technical drawing |
| Data | **data-control** (profiles, raw intake, metadata, display summaries) | raw data | `data/profiles/index.yaml` + profiles, sealed `data/raw/`, verified `summarize`/`stamp` |
| Analyse | **analysis** (recorded processing methods) and **analysis-control** (draft; PSPP atomic + `cross-analysis/` + frame `log.md` reconciliation; draft branch, review, lock) | `frame.md`, `log.md`, raw data via `data-control` | `analysis/<pillar>/<metric>/samples/<id>/`, `analysis/cross-analysis/<slug>/`, `lock.yaml`, `results/<card>/figures` links, qualitative read back to `frame.md` |
| Set up a frame | `playbooks/frame-setup.md` | the user's intention, goal, question and focus | `frame.md`, `analysis.md`, setup pages |
| Report | `playbooks/slides.md` (reuses `presentation`, `scientific-slides`) | `outline.md`, understanding, literature, results | the frame deck at each stage; a supervisor deck as outline, `.pptx` when asked |
| Decide | `frame.md`, `log.md` | results and supervisor comments | the decision that opens the next frame |

Understanding and literature come back in every frame. Read a research-mode playbook at `../research-mode/playbooks/<name>.md`; its phase gates do not apply here, its data, approval and integrity rules do.

The full frame layout and the test steps are in `../research-mode/playbooks/decision-frame.md`.

## Possible work

Work the user may want goes straight into the frame's `frame.md`, section C, as a route in the **Route decisions** table (`Route | Decision | Starts when`): `do` = chosen to run, `idea` = recorded, not chosen. Use the user's words, with the step order below the table if the user gave one. The user decides `do` or `idea`; never fill in a hypothesis. A route gets a frame number (`F01`, ...) only when it becomes its own frame. No separate file.

## Rules

- **Processing methods live in the `device-analysis` skill, and the `device-analysis` command-line tool runs them.** Read the skill before planning or running how a value is obtained. Use the tool where it has the analysis (`device-analysis analyses list`); use the skill's own scripts where it does not or it is not installed. Both follow the same method rules. When the user agrees how a new kind of data is processed, record it in the skill, with its script and an example.
- The user writes hypotheses, answers and decisions. Ask; never fill them in.
- Ask in batches: one numbered list with every open question, answered in any order. Never one question per turn.
- Find what the project already knows with the **qmd** skill before asking or reading folders.
- Ask before anything leaves the machine, and before raw data changes.
- After a change: append to `log.md`, then `frames.py build <project>`, both on the main branch. A draft never edits `log.md`, `analysis.md` or the dashboard.
- Every frame folder (`decision-frames/F<NN>-<slug>/`) has its own `tasks.md` (created from `../research-mode/templates/frame/tasks.md` at the start of frame setup). `docs/rstack/tasks.md` stays the project-level list: organize it by active Frame (`F00`, `F01`, …) with parked future frames and unlock gates; keep `## Phase: explore` solely as a compatibility wrapper for `sync_readme_tasks.py`.

**Reply:** what was written, what is still the user's to fill, and the one next step.
