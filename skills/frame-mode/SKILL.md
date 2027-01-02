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
data-control -> analysis-control (draft branch, figures in analysis/) -> draft.py link -> draft.py approve (per checkpoint) -> the user says "lock" -> scientific-slides
```

1. **data-control:** raw intake and profiles, on the main branch. `data/raw/` is read-only.
2. **analysis-control:** `draft.py open`, copy the analysis skill's scripts into `<unit>/scripts/`, then run and plot in the draft worktree (one draft per analysis; several can be open together). Run the skill's scripts first; use the `device-analysis` command-line tool only when the user asks. Figures are PDF, follow the preset of the `figures` skill (`nature-single` or `nature-open`; an override needs the user's approval), and stay in `analysis/`.
3. **Link and approve per checkpoint:** `draft.py link` makes each figure a card uses its own relative symlink in `results/<card>/figures/`, never a copy. Run that checkpoint's `Verify:` checks and write their rows into the card's Verification gate before showing it. Show all figures and checks of the checkpoint together, then ask "What do you see in these?" and save the answer verbatim to `decision-frames/log.md` (`## YYYY-MM-DD HH:MM:SS · F<NN> · analysis`). On the user's OK, run `draft.py approve` with a repeated `--figure` (merges `--no-ff`, keeps the draft open, tags `v<N>` per figure), then tick each figure's task with its tag as evidence, and put the pages on the slides (`figures: draft` until lock). The last checkpoint is `comparisons` (internal and external; fill `## 4. Comparisons`).
4. **Review and lock:** a `critic` review (the user may skip it with a reason), result question rounds saved to `docs/inputs/`, the user reads the results, then `draft.py lock` only when the user says "lock" (refuses if the frame has `tasks.md` with a missing or unticked `## Analysis: <layer>/<method>` section, other than `Lock (user)`, or a `TODO` bullet in `## 4. Comparisons`; accepts a `fail: <reason>` row only with `--accept-failed` on the user's word). It writes `lock.yaml`, the result-index row of `analysis.md` and the `decisions.tsv` row on the main branch. After lock, ask once about `playbooks/keep-method.md`.
5. **Slides:** `playbooks/slides.md`. Adds an `Analysis plan` page before running, per-figure pages with `figures: draft` after each checkpoint is approved, and drops `figures: draft` once locked. Slides read PDF figures through `results/` and draw nothing.

## Three processes of a frame

| Process | Playbook | When | Leaves |
|---|---|---|---|
| 1. Setup | `playbooks/frame-setup.md` | a new frame, or one with information missing; data ready or waiting | `decision-frames/samples.yaml`, `tasks.md`, `frame.md` (intention, goal, question, samples, hypotheses with rivals and wrong if), `analysis.md` (one table per characterization, checks and figures in checkpoints), setup tag `frame/F<NN>-setup/v<N>` via `frames.py lock` |
| 2. Analysis | `playbooks/frame-analysis.md` (then `playbooks/keep-method.md` if wanted) | setup approved and data ready | approved figure tags, `comparisons` checkpoint, locked analyses (and `cross-analysis/<slug>` for relations), result cards |
| 3. Report | `playbooks/slides.md` | at the end of 1 and 2, and for supervisor decks | the frame deck |

## Start

1. Read `decision-frames/frame.md` and the last entries of `log.md`, which hold the current state. For everything else run the **qmd** skill's *Project pull*; do not read the project folder by folder.
2. Run `frames.py check <project>`.
3. Read each open frame's `tasks.md` and check for open drafts. If a task section is partly ticked or a draft is open, say so and offer to resume there.
4. Say where the project is and offer one next step. Do only the part the user picks.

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

- **Processing methods live in the analysis skill (`device-analysis` for the device level today).** Read the skill first before planning or running how a value is obtained, and run its scripts (copied into `<unit>/scripts/`). Use the `device-analysis` command-line tool only when the user asks. When an analysis turns out good, ask once whether to record the general method with `playbooks/keep-method.md`.
- The user writes hypotheses, answers and decisions. Ask; never fill them in.
- Ask in batches: one numbered list with every open question, answered in any order. Never one question per turn.
- Find what the project already knows with the **qmd** skill before asking or reading folders.
- Ask before anything leaves the machine, and before raw data changes.
- After a change: append to `log.md`, then `frames.py build <project>`, both on the main branch. A draft never edits `log.md`, `analysis.md` or the dashboard.
- Every frame folder (`decision-frames/F<NN>-<slug>/`) has its own `tasks.md` (created from `../research-mode/templates/frame/tasks.md` at the start of frame setup). `docs/rstack/tasks.md` stays the project-level list: organize it by active Frame (`F00`, `F01`, …) with parked future frames and unlock gates; keep `## Phase: explore` solely as a compatibility wrapper for `sync_readme_tasks.py`.

**Reply:** what was written, what is still the user's to fill, and the one next step.
