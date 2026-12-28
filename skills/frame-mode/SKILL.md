---
name: frame-mode
description: "Early draft, not yet tested: an entry point for a project with decision-frames/ that loops through understanding, literature, direction, test and decision. Use only when the user types /frame-mode. For now, init, learn-mode, literature-review and research-mode are used directly."
---

# Frame mode

For projects with `decision-frames/`. A project without it uses `research-mode`; to start one here, use the **init** skill with `--frames`.

The project has no phase `state:`. Each frame has its own status, and work loops until a decision closes the frame. `abstraction-pspp` is the shared vocabulary of every part.

## Start

1. Read `decision-frames/frame.md`, the last entries of `log.md`, and `docs/understanding/README.md`.
2. Run `../research-mode/scripts/frames.py check <project>`.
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
| Analyse | **analysis-control** (draft; PSPP atomic + `cross-analysis/` + frame `log.md` reconciliation) | `frame.md`, `log.md`, raw data via `data-control` | `analysis/<pillar>/<metric>/samples/<id>/`, `analysis/cross-analysis/<slug>/`, qualitative read back to `frame.md` |
| Report | `playbooks/slides.md` (reuses `presentation`, `scientific-slides`) | `outline.md`, understanding, literature, results | outline (default); `.pptx` only when asked |
| Decide | `frame.md`, `log.md` | results and supervisor comments | the decision that opens the next frame |

Understanding and literature come back in every frame. Read a research-mode playbook at `../research-mode/playbooks/<name>.md`; its phase gates do not apply here, its data, approval and integrity rules do.

The full frame layout and the test steps are in `../research-mode/playbooks/decision-frame.md`.

## Possible work

Work the user may want goes straight into the frame's `frame.md`, section C, as a route in the **Route decisions** table (`Route | Decision | Starts when`): `do` = chosen to run, `idea` = recorded, not chosen. Use the user's words, with the step order below the table if the user gave one. The user decides `do` or `idea`; never fill in a hypothesis. A route gets a frame number (`F01`, ...) only when it becomes its own frame. No separate file.

## Rules

- The user writes hypotheses, answers and decisions. Ask; never fill them in.
- One question at a time.
- Ask before anything leaves the machine, and before raw data changes.
- After a change: append to `log.md`, then `frames.py build <project>`.
- In `decision-frames/` projects, organize `docs/rstack/tasks.md` by active Frame (`F00`, `F01`, …) with parked future frames and unlock gates; keep `## Phase: explore` solely as a compatibility wrapper for `sync_readme_tasks.py`.

**Reply:** what was written, what is still the user's to fill, and the one next step.
