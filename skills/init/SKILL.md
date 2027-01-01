---
name: init
description: Starts a research project, or adds rstack to an existing one. Creates the standard folders and README.md, AGENTS.md and CLAUDE.md, then interviews the user to write the context, aims and milestones. Use for /init in a research project (instead of the built-in /init), or when the user wants to start, bootstrap, scaffold, or set up a new research project.
---

# Init

One command from an empty folder to a project with its front docs and a first interview. It replaces the old Scaffold and Proposal intake playbooks. In a research project use this, not the built-in `/init`: the built-in one writes a generic software `CLAUDE.md`.

State after init: `explore`. Init is a trigger, not a state.

## 1. Orient

First check that `qmd` is installed (`command -v qmd`). `qmd` is required: if it is missing, stop and tell the user to install it with `npm install -g @tobilu/qmd` before continuing. Do not fall back to reading files one by one.

Confirm the project folder (default: a new folder under `research-space/projects/`, named `<name>`) and whether it is new or existing. For an existing folder, list what is already there, and learn what it holds with the **qmd** skill's *Project pull* (register it first) instead of opening files one by one. For a new folder, pull from `literature-knowledge` only, so the interview does not ask what the lab already knows. Never rename, move, or overwrite. Map legacy folders instead of moving them (`manuscripts/` to `docs/writing/<piece>/`, `presentation/` to `docs/reports/<question>/presentation/<piece>/`, `docs/experiments` to `docs/reports/<question>/`; `scripts/check_layout.py` lists what does not fit) and ask before moving anything.

## 2. Create the structure

Run `../research-mode/scripts/init_project.py <project> [--title "<title>"]`. It stops if `qmd` is not installed (`npm install -g @tobilu/qmd`). Otherwise it creates the folders below with `.gitkeep`, then `README.md` (state `explore`), `AGENTS.md`, `CLAUDE.md` (a stub that imports `AGENTS.md`), `docs/rstack/README.md`, and `docs/rstack/tasks.md` (Phase > Goal > Task), syncs the inbox and task blocks, and builds the project dashboard `dashboard/rstack.html` (logs, tasks, decisions, figures, raw data, Devices, reports). `dashboard/rstack.html` is rebuilt after every lock. It skips anything that exists and says so. If it reports the blocks were not synced (an old `docs/rstack/README.md` without the markers), add the markers per `../research-mode/templates/project/rstack-README.md` and run `sync_readme_tasks.py`.

```
data/raw/                              immutable source measurements; never edit, never regenerate
docs/rstack/                           phase state & exit gate control (README.md), tasks.md, decisions.tsv, d-inquiry/
docs/reports/                          one folder per question (README.md, procedure/, log.md, results/), plus the shared resources.yaml and samples.yaml
docs/literature-review/papers/<cite>/  one folder per paper: README, annotations, alignment
docs/literature-review/hyperresearch-reports/ HyperResearch and deep-research reports (leads)
docs/literature-review/references.yaml which papers matter and why
docs/writing/                          manuscript drafts and talk notes
docs/figures/                          shared diagrams and figures
docs/inputs/                           the user's own words, dated, never edited
docs/understanding/                    project learning notes (`learn-mode`)
analysis/                              scripts, figures, tables
dashboard/views/                       custom views only (the `custom-view` playbook); `dashboard/rstack.html` is generated
```

`data/raw` holds measurements and `docs/literature-review` holds literature. Keep them separate. Derived data goes in `analysis/`, never back into `data/raw`.

**Frame projects (`decision-frames/`).** Add `--frames`. One init sets up the project and Frame 0; later frames start in frame setup. It also lays `decision-frames/frame.md`, `slides/outline.md` and `log.md`, `docs/literature-review/README.md`, the question file in `docs/inputs/`, `decision-frames/resources.md`, `decision-frames/samples.md`, `docs/understanding/` (`README.md` as contents, `questions/` with one file per question, asked one at a time), builds the canvas, and puts a "Finish Frame 0 first" block in the root `README.md`. It never overwrites; in an existing README it only inserts that block. Run section 3 (`qmd`) and section 7 (log, optional first commit with user approval, and `--check`) as usual. Instead of sections 4 to 6, init covers **aim and resources only**: ask the four section A questions of `abstraction-pspp` and the equipment, materials, chemicals and solutions together in one numbered list (using **brainstorming** moves on what is known and on the answers, adding the best as questions marked `(proposed)` without producing its ranked shortlist unless asked), then write the user's words into `frame.md` and the resources into `resources.md` (unknown stays `TODO: unknown`). Leave section B empty: understanding and literature fill it. Rewrite the seed questions around the research question and samples. Run `../research-mode/scripts/frames.py build <project>` after each change and `frames.py check <project>` to list what is missing. If asked to fill from what the project already holds, write `voice: assistant`, mark the source, leave unknown ones blank, and never guess the user's understanding. The next step is usually **learn-mode**, then **literature-review**.

## 3. Register in qmd (required)

This step cannot be skipped. `qmd` is required: if it is not installed, stop and tell the user to run `npm install -g @tobilu/qmd`.

Check `qmd collection list` and `qmd collection show <name>`. If no collection points at `<project>` yet:
1. Run `qmd collection add <project-path> --name <project-name>`.
2. Add `ignore: ["**/data/**"]` under that collection in `~/.config/qmd/index.yml` (so `data/raw/` and everything under `data/` is never indexed).
3. Run `qmd update && qmd embed -c <project-name>`.

If a collection already exists, confirm it ignores `data/` and refresh it with `qmd update && qmd embed -c <project-name>`.

## 4. Interview

Read `../research-mode/references/explore-questions.md`. Run the interview with `interrogate` in interview mode, but send every open question at once as one numbered list, in the message itself, then further lists for what is still open. Use the **brainstorming** skill during the questioning: run its moves on what is known and on the answers, and add the best as questions marked `(proposed)`. Do not produce its ranked shortlist unless asked. Skip what the pull already answers, and put a proposed answer with its source beside a fact it half answers. Save the answers verbatim in `docs/inputs/<date>_interview_<slug>.md` (a new dated file per session, never edited, with the input front matter). If the user is unsure what the work packages are, use `brainstorming` to propose candidates and mark them as proposals.

Do not invent devices, subject counts, rates, dates, or citations. Anything unanswered stays `TODO: unknown` with an owner (the user or the supervisor).

## 5. Write the front docs

From the answers write directly into the root `README.md` (Aim and Active Reports) and `docs/rstack/README.md` (phase state & explore exit-gate checklist):

| Where | Holds |
|---|---|
| `README.md` | Clean 1-screen cover sheet only: `state:`, Aim, Active Reports (table linking to `docs/reports/<question>/README.md`), Quick Links, State History (no `Understanding` table, no manual `TODO: unknown` inbox, no task backlog, and no exit-gate checklists — all phase exit-gate checklists stay strictly inside `docs/rstack/README.md`) |
| `docs/rstack/README.md` | Current phase state, all phase exit-gate checklists (starting with `explore` → `design`), computed inbox (`<!-- inbox:start -->`), synced task block (`<!-- tasks:start -->`), and index of `tasks.md`, `decisions.tsv`, `d-inquiry/` |

Name each report in plain words ("Electrode fabrication", "Embedded acquisition"). No codes like WP1 or Q1.1. `research-grants` has useful section structure for aims and timelines.

Then fill the project facts in `AGENTS.md` that the interview answered (data protection and ethics rules when people are recorded; environment and the rerun command stay `TODO: unknown` until known). Replace the generic goals and tasks in `tasks.md` with ones for this project (the **Project admin** (Tasks job) playbook owns the file from here on), and run `../research-mode/scripts/sync_readme_tasks.py <project>`. Link new active reports in root `README.md`.

## 6. Challenge the scope

Run `interrogate` on the scope: is it too big for the time, are the work packages separable, is anything the supervisor expects missing? List the points only the supervisor can answer as a task.

## 7. Log, verify, and hand off

Append rows to `docs/rstack/decisions.tsv` (**show-me-your-work**) for the folder creation, the interview, and each document written. If you wrote or updated Markdown docs after section 3, run `qmd update && qmd embed -c <project-name>`.

Init does not run `git commit` on its own. If `<project>` is not a git repo yet, run `git -C <project> init` (or ask first if the user manages git separately), and make the first commit only when the user agrees.

Run `../research-mode/scripts/init_project.py <project> --check` (add `--frames` for frame projects) as the last step. It prints one `PASS`/`FAIL` line per item and exits `1` if any fails: standard folders, front docs, `dashboard/rstack.html`, `qmd` installed, a `qmd` collection pointing at `<project>`, `ignore` covering `data/`, a `qmd` search returning at least one result, and a git repo with at least one commit. Do not report done while it fails; fix each failed item (or tell the user what is waiting on their approval, such as the first commit) and rerun `--check`.

Read the tree back from disk. Offer the **Literature review** playbook next (for frame projects, usually **learn-mode**, then **literature-review**), and expect to revise `02` once the literature changes the plan.

**Reply:** the files written (as clickable paths), the `--check` output, what is still `TODO: unknown`, the weakest scope risk, and the next step.
