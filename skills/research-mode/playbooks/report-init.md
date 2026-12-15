### Report init

Phase: explore, last (and in design, for a new question or setup report). Turn an unclear goal into a scoped `docs/reports/<question>/` folder tailored to what the work actually needs, then hand follow-up tasks and records to **Project admin**. This playbook writes documents only. It never touches `data/raw/` or `analysis/`.

Specific principles: `principle-question-first`, `principle-subtract-before-you-add`, `principle-ask-do-not-fill`. Skills: `interrogate`, `brainstorming`, `hypotheses`, `what-if-oracle` (for rough feasibility and risks), `learn-mode`, `scientific-critical-thinking`.

| File | Holds |
|---|---|
| `docs/reports/<question>/README.md` | Intention (`[user]`), selected report scope (`procedure/`, `analysis/`, `results/` or `N/A`), hypotheses, and status |

1. **Context pull.** Before any question or idea, run the **Context pull** (`SKILL.md`) on the topic: the registries, then `qmd` on the project, `literature-knowledge` and any `predecessors`. Show the user the Context note first: what can be used now, what is excluded, what was found, what is unknown.
2. **Interview and frame.** Run `interrogate` (interview mode) and `brainstorming` with the user — offering quick-select options or freeform answers — to classify the report and decide what it actually needs:
   - What is the specific **Objective** of this report, what decision does it support, and what counts as success? (Do not leave Objective vague; downstream design and procedures anchor to it.)
   - Does it need background reading? That goes to `learn-mode` and `docs/understanding/`; link the note from the report README. There is no `fundamental/` folder in a new report.
   - Does it need a procedure (`procedure/<slug>.md`) or, for a hardware or software setup, `method/design.md` — and if so, which parts: sample preparation, hardware setup, software setup, or experimental procedure?
   - Does it need `analysis/` and `results/` (or is it purely a hardware/software setup report)?
   If scope is still unclear, ask again here, and re-run the Context pull when the topic shifts.
3. **Open the report folder.** Ask the user for a short slug (`<question>`, e.g. "setup-4-probe-measurement"); never overwrite an existing folder. Create `docs/reports/<question>/README.md` from `templates/report/README.md`. Fill Intention in the user's own words (`[user]`); mark unneeded sections `N/A`.
4. **Create only needed sub-areas.**
   - If background reading is needed: list the concepts in the report README and point learning work to `learn-mode` (`docs/inputs/` → `docs/understanding/`). Legacy `fundamental/` folders remain readable (flagged `WARN` by `check_layout.py`) and move to `docs/understanding/` when that report is next touched.
   - If a procedure or setup design is needed: note the required building blocks (sample, hardware, software, procedure) and hand off to **Experimental design** when entering `design`.
   - If `hypotheses` / `experimental-design` apply (research/experiment reports): draft falsifiable hypotheses (citing `references.yaml` / `claims.md`) and rough feasibility (samples, repeats, time, consent/ethics).
5. **Hand off to Project admin.** Run **Project admin** (Tasks + Keeping records) to turn the needed work (setup, purchases, `learn-mode` topics, design, analysis) into concrete tasks in `docs/rstack/tasks.md`, update the project `README.md`, and log the decision in `docs/rstack/decisions.tsv`.
6. **Exit check (when closing explore or freezing a study report).** Assemble the chain (problem → gap → question → method → milestones), run `interrogate` on it and `scientific-critical-thinking` on the weakest claim, and offer the `explore → design` state change (**Project admin**).

**Reply:** the report folder opened, which sections are active vs `N/A`, tasks/decisions logged via **Project admin**, and what is still `TODO: unknown`.

## Done when

Checked by `scripts/verify_playbook.py` (start it with `start report-init question=<slug>`). Items: file (a glob with a match), newfile (a match written in this run: the Context pull note), decision (a new `decisions.tsv` row).

- file docs/reports/{question}/README.md
- newfile docs/inputs/*_inquiry_*.md
- decision
