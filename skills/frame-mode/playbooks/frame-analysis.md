### Frame analysis (frame-mode, process 2)

Sourcing: rung 1 (bundled). Runs the plan of an approved frame setup, in five stages: observe and plan, run, check, review, decide. How a value is obtained is the `device-analysis` skill's; the branch, lock and records are `analysis-control`'s.

Specific principles: `principle-raw-data-is-read-only`, `principle-exploratory-vs-confirmatory`, `principle-prove-it-works`.

**Entry:** [frame-setup.md](frame-setup.md) is approved and at least one characterization has its data. What is `waiting` or blocked is left alone.

Commands run from the project folder; `<rstack>` is the plugin folder, the one that holds `skills/`. `draft.py` is `python3 <rstack>/skills/analysis-control/scripts/draft.py`.

## Folders

One analysis folder per measurement, sorted by layer and named by method: `analysis/<layer>/<method>/`, where the layer is `processing`, `structure`, `properties` or `performance` (`analysis-control`'s layout). For example `analysis/properties/dc-iv/` or `analysis/structure/afm/`. Create one only when it runs. A comparison between measurements is `analysis/cross-analysis/<slug>/`, made after both are locked, from their locked tables and run IDs, never from `data/raw/`.

## 1. Observe and plan (on the main branch, before any branch opens)

Send one message that asks and shows everything:

- **What did you see or observe on <date>?** for each recording date of the raw folders involved. If the frame's `log.md` already holds a date, show that entry and ask only what is missing.
- **The plan:** whether each is new, a rerun or a lock, the analyses and their folders, the raw folders and samples (intake status, `.intake.log`, and the `data-control` profile each file matches: `validate_profile.py check-index`, `summarize`; ask to run raw intake if missing, and list unmatched files), the method file each follows, the outputs, and the checks with their ranges from `analysis.md`. What is unknown is listed as unknown, never guessed.

Append the observations to the frame's `log.md` with the user's words marked `[user]` (never state a cause) and commit only that file (`git add <log.md> && git commit -m "log: observations" -- <log.md>`), so a rejected analysis never loses the notes. A project that ignores `log.md` keeps it uncommitted; say so.

Add the analysis tasks to the frame's `tasks.md`, one section per analysis folder, and commit that file:

```markdown
## Analysis: <layer>/<method>

- [ ] Observations saved for each recording date | Evidence:
- [ ] Plan shown and approved | Evidence:
- [ ] Run in a draft | Evidence:
- [ ] Checks run | Evidence:
- [ ] Review shown: slides and table | Evidence:
- [ ] Independent review, or why it was skipped | Evidence:
- [ ] You have read the results (user) | Evidence:
- [ ] Lock (user)
```

Tick each on the main branch as it happens, with its evidence, and commit `tasks.md`.

**Hard stop:** run nothing, and write nothing in `analysis/` or `results/`, until the user says to go.

## 2. Run

One draft per analysis folder: `draft.py open <project> analysis/<layer>/<method> --frame F<NN>-<slug>` (commit the frame first). A draft changes only its own analysis folder and result cards, so independent analyses run side by side, one subagent per draft, and lock one after the other.

Read the method file of the `device-analysis` skill (`structure/`, `properties/`) and ask the user for every choice it leaves open. **The command-line tool first, the skill second.**

- **Tool:** `device-analysis <object> <measurement> <operation> --config <yaml> --out analysis/<layer>/<method>/samples/<sample-id>/`. `device-analysis analyses list` names what it has.
- **Skill:** where the tool has no command for the quantity, or is not installed, run the method's script. Say in the card which one ran.
- **Both:** `inputs.yaml` names the raw files under `data/raw/` (`lock` refuses with none) and `figures.yaml` enters each figure. Commit the PDF figures with the recipe files beside them, and the CSV tables; not HTML views. A `control:` block (`frame`, `pillar`, `metric`, `sample_id`) in the config of the command-line tool, not of the skill's scripts, writes both files and `manifest.yaml`. Keep a run's config as `samples/<sample-id>/device.yaml`: the lock hashes it. Figures follow the preset of the `figures` skill. Add a `draft`, `rerun` or `failed` line to the folder's `log.md` after each run.

**A method with a stop inside it locks twice.** DC I-V is one:

1. **Types.** Run `identify`. The user's calls go in `analysis/properties/dc-iv/judgements.yaml` (`--judgements`), so they are locked with the result. When the user accepts the types, record it (`device-analysis electrical dc accept --identified <out>`; without the tool, write the date and the user's words in the result card), then check, review and lock.
2. **Values.** Open a new draft on the same folder for extract, overlay and fit from the accepted types. It is the next version of that analysis. Keep one result card per analysis folder: a lock needs every card that links the folder to name its run ID, so the second lock updates that card.

AFM draws its method figure only when one run gets both `--step` and `--rough`.

## 3. Check

- Run the `Verify` checks. Write measured value, accepted range and pass or fail in the result card's Verification gate, in the form `draft.py` reads (`[lo, hi]`, `>= x`, ...). A failed check does not stop the other analyses: finish them and report all failures together. Never move a range to pass; a change follows the "changed after seeing results" rule.
- Every number carries its value, unit, spread and n (`uncertainty-and-units`, `statistical-analysis`). Recompute the main number from the saved tables.
- **Excluding data is the user's call.** Propose it with the evidence; write what was excluded and why in the card and the config.
- Offer a second explanation for each result, marked `(proposed)`.

## 4. Review

- `draft.py link . decision-frames/F<NN>-<slug>/results/<card> analysis/<layer>/<method>` in the draft; commit. Fill the card. Leave `analysis.md` and `decisions.tsv` alone.
- Show a review deck (`figures: draft`, [slides.md](slides.md)) in the untracked `decision-frames/F<NN>-<slug>/review/`, and a short table of the numbers and checks in chat.
- Start the `critic` agent (analysis-run mode) on the draft; it writes `analysis/<layer>/<method>/review.md` with `blocking: 0` in its front matter once its blocking findings are fixed. It may be skipped for a plain overlay plot, or by the user with a reason. Set any outlier or surprise against the frame's `log.md` and say what that does and does not explain.
- **Question rounds** on the results, as in setup: one numbered list, with the **brainstorming** skill's moves on what came out (a rival, a missing control, what would prove it wrong), until nothing open would change the result or the user says it is enough.

## 5. Decide (only on the user's word)

- **Changes:** keep working in the same draft (re-run, re-link if figures changed, re-review if figures, tables or scripts changed).
- **Reject:** `draft.py discard <project> analysis/<layer>/<method> --rejected-by-user --reason "<their reason>"`. The work stays recoverable and the observations stay on the main branch.
- **Lock:** first ask whether they have read the results and tick that task with their words. Then set `Provenance: locked (<run_id>)` in each card, check each `inputs.yaml` (`check_analysis_inputs.py`), commit, `draft.py lock <project> analysis/<layer>/<method> --approved-by-user --run-id <run_id> --check "<command>" (--review analysis/<layer>/<method>/review.md | --waiver "<reason>")` ([lock-and-record.md](../../analysis-control/references/lock-and-record.md)). It writes the result-index and `decisions.tsv` rows on the main branch, tags `frame/F<NN>-analysis/<unit-slug>/v<N>` and rebuilds the dashboard.

Then, on the main branch, one analysis at a time: [slides.md](slides.md) for its deck page, and propose what the result means for `frame.md`. The user writes the conclusion.

## Cases

| Case | Do |
|---|---|
| a locked result must change | open a new draft, show what moved and why, review, lock again |
| the tool cannot do a quantity | the skill's script does it, in the same draft, with the same record; say so in the card |
| new data or a new sample arrives | update the samples table (frame-setup step 1) on the main branch, then run it in a new draft |
| the plan needs a new quantity | add it in `analysis.md` with its check on the main branch, ask, then run it in a draft |

## Done when

A processing method the user settled or changed is recorded in the `device-analysis` skill (and the tool), or the reply says it still has to be. Every characterization with data is locked, or its card says why not; `draft.py check <project>` is clean; no draft branch is left open without the user knowing.
