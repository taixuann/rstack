### Frame analysis (frame-mode, process 2)

Sourcing: rung 1 (bundled). Runs the plan of an approved frame setup. The commands, gates and records are `analysis-control`'s; this page gives the order and the cases.

Specific principles: `principle-raw-data-is-read-only`, `principle-exploratory-vs-confirmatory`, `principle-prove-it-works`.

**Entry:** [frame-setup.md](frame-setup.md) is approved and at least one characterization has its data. What is `waiting` or blocked is left alone.

Commands run from the project folder; `<rstack>` is the plugin folder, the one that holds `skills/`. `draft.py` is `python3 <rstack>/skills/analysis-control/scripts/draft.py`.

## Run

One draft per analysis folder. Several can be open together: a draft changes only its own analysis folder and result cards, so they lock one after the other with no merge.

1. **Observations** (on the main branch, before the pre-run brief and before any branch opens): for each recording date of the raw folders involved:
   - If `decision-frames/F<NN>-<slug>/log.md` already holds that date, show that entry and ask only whether anything is missing.
   - Otherwise ask *"What did you see or observe on <date>?"*.
   Append a dated entry to the frame's `log.md` with the user's words marked `[user]` (never state a cause), and commit only that file on the main branch (`git add <log.md> && git commit -m "log: observations" -- <log.md>`) so a rejected analysis never loses the notes. A project that ignores `log.md` keeps it uncommitted; say so.
2. **Gate 0** (`analysis-control`, `../../analysis-control/references/frame-gate.md`): the approved setup pages and the observations from step 1 are part of the brief (do not ask for observations again); add the folders and outputs. Wait for the user's OK.
3. Ask to commit the frame if anything is uncommitted, then `draft.py open <project> analysis/<pillar>/<metric> --frame F<NN>-<slug>` for each analysis ([lock-and-record.md](../../analysis-control/references/lock-and-record.md)).
4. In the draft, run the analysis. **The command-line tool first, the skill second.**
   - **Tool:** `device-analysis <object> <measurement> <operation> --config <yaml> --out analysis/<pillar>/<metric>/samples/<sample-id>/`. `device-analysis analyses list` names the analyses it has; its README gives each command. It writes CSV tables and PDF figures under the preset.
   - **Skill:** where the tool has no command for the quantity, or is not installed, run the script of the `device-analysis` skill's method file (`structure/afm/`, `properties/electrical/`). Say in the card which one ran.
   - **Both:** the same method rules; the same record. `inputs.yaml` names the raw files under `data/raw/` (`lock` refuses with none) and `figures.yaml` enters each figure. AFM draws its method figure only when one run gets both `--step` and `--rough`. Add a `draft`, `rerun` or `failed` line to the analysis folder's `log.md` after each run. A `control:` block in the tool's config (`frame`, `pillar`, `metric`, `sample_id`) makes it write both, with `manifest.yaml`; a skill run has you write them. Commit the PDF figures with their `.yaml` and `_data/`, and the CSV tables; not the tool's HTML views. Figures follow the preset of the `figures` skill.
5. Run the `Verify` checks. Write measured value, accepted range and pass or fail in the result card's Verification gate, in the form `draft.py` reads (`[lo, hi]`, `>= x`, ...). Check units and uncertainty (`uncertainty-and-units`, `statistical-analysis`).
6. `draft.py link . decision-frames/F<NN>-<slug>/results/<card> analysis/<pillar>/<metric>` in the draft; commit. Fill the card. Leave `analysis.md` and `decisions.tsv` alone.
7. Show the user: a review deck (`figures: draft`, `slides.md`) in the untracked `decision-frames/F<NN>-<slug>/review/`.
8. `critic` review. The user may skip it with a reason. Set any outlier or surprise against the frame's `log.md` and say what it does and does not explain.
9. Decide (only on the user's word):
   - **User rejects:** run `draft.py discard <project> analysis/<pillar>/<metric> --rejected-by-user --reason "<their reason>"`. It commits the draft's work to the draft branch, records one dated line with the unit, reason and commit sha in the frame's `log.md` on the main branch, moves ignored files and the review deck to `<project>.drafts/discarded/`, then removes the worktree and branch.
   - **User asks for changes:** keep working in the same draft (re-run, re-link if figures changed, re-review if figures, tables or scripts changed).
   - **User says lock:** set `Provenance: locked (<run_id>)` in each card, commit, `draft.py lock ... --run-id <run_id>`. The lock writes the result-index row and the `decisions.tsv` row on the main branch, creates the annotated git tag `frame/F<NN>-analysis/<unit-slug>/v<N>` on the commit holding the lock and its records (never moving an old tag; if tagging fails it warns with the command to tag by hand without undoing the lock), and rebuilds `dashboard/views/decision-frames.html` and `dashboard/rstack.html` (gitignored, so they never block a later lock). Then, on the main branch, one analysis at a time: [slides.md](slides.md) for its deck page. Then propose what the result means for `frame.md`; the user writes the judgement.

## Cases

| Case | Do |
|---|---|
| a check fails | report the number and the range. Do not move the range to pass; a change follows the "changed after seeing results" rule |
| the user wants a change before lock | stay in the draft |
| the user rejects the draft | `draft.py discard <project> analysis/<pillar>/<metric> --rejected-by-user --reason "<their reason>"` (observations stay on the main branch, draft stays recoverable from the logged sha) |
| a locked result must change | open a new draft, show what moved and why, review, lock again |
| the tool cannot do a quantity | the skill's script does it, in the same draft, with the same record; say so in the card |
| new data or a new sample arrives | update the samples table (frame-setup step 1) on the main branch, then run it in a new draft |
| the plan needs a new quantity | add it in `analysis.md` with its check on the main branch, ask, then run it in a draft |

## Done when

A processing method the user settled or changed is recorded in the `device-analysis` skill (and the tool), or the reply says it still has to be. Every characterization with data is locked, or its card says why not; `draft.py check <project>` is clean; no draft branch is left open without the user knowing.
