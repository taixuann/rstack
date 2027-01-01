### Frame gate & lock lifecycle (`analysis-control`)

Mandatory control wrapper around the 5 verbatim playbooks (`experiment-log.md`, `analysis-plan.md`, `analysis-run.md`, `analysis-review.md`, `analysis-reconcile.md`) and `lock-and-record.md`. Applies whether invoked standalone (`/analysis-control F<NN>`) or from `$frame-mode`.

## Gate 0 — Mandatory Pre-Run Approval (strict, no bypass)

**Hard rule:** Before running ANY script, modifying ANY `analysis/` folder, or writing ANY `results/<slug>/` output, complete both sub-steps below. No exceptions or silent defaults.

### Sub-step 0a — Pre-step: collect & check all inputs (never guess)
1. **Action kind:** ask first whether this is a **new analysis**, **`rerun`**, **`lock`**, or **`package`**.
2. **Frame:** which `decision-frames/F<NN>-<slug>/` owns this work?
3. **Data folders & intake check:** which `data/raw/YYYY-MM-DD/` folders and sample IDs? Check whether each folder already has `.intake.log` — if **not**, ask whether to run raw-intake first (`data-control`). Confirm matching profiles and pull `stamp` + `display:` summary chips via `data-control`.
4. **Experimental observations (`log.md`):** owned by the main branch before any draft opens.
   - If `frame-mode`'s `frame-analysis.md` step 1 already collected and committed observations for these recording dates, reuse those entries here and do not ask again.
   - Otherwise, for each recording date of the raw folders involved: if `log.md` already holds that date, show that entry and ask only whether anything is missing; else ask *"What did you see or observe on <date>?"* (deviations, drift, bubbles, tip changes, scratches, reagent age, weird events). Append a dated entry to the frame's `log.md` with the user's words marked `[user]` (never state a cause), and commit `log.md` on the main branch.
5. **Existing `analysis/` check & plan:** inspect existing `analysis/` folders so placement/naming stays consistent (no `docs/` subfolder inside any `analysis/` folder). Confirm PSPP pillar (`processing | structure | properties | performance` or `cross-analysis`), kind (`overlay | extract | fit | statistical-test | cross-analysis`), equation/model (or `none (raw overlay)`), **error/statistical verify metric + accepted range**, and **internal + external comparisons**.

### Sub-step 0b — Approval step: full brief & last call (HARD STOP)
1. **Print the full pre-run brief** (one screen, everything visible before running):
   - Action kind, frame, question, hypothesis
   - Data folders, `.intake.log` status, file counts, `data-control` summary chips, any unmatched/missing profiles
   - Dated observations from `log.md` + any remaining `TODO: unknown`
   - Exact atomic folder(s) (`analysis/<pillar>/<metric>/samples/<sample-id>/`) and/or `analysis/cross-analysis/<slug>/`
   - Exact outputs to write: in the draft the analysis folder and `results/<slug>/README.md`; on the main branch, at the lock, the `analysis.md` index row and the `decisions.tsv` row (`draft.py lock` writes them). The frame's `log.md` and `analysis.md` plan are edited on the main branch, never in a draft. Provenance tier (`draft` vs `locked`)
   In a frame set up with frame-mode's `frame-setup.md`, the approved setup pages are part of this brief: link them instead of retyping.
2. **Ask:** *"Is there anything else to add or change before we run?"*
3. **STOP and wait for explicit user approval.** Proceed only after the user explicitly replies OK.

## Post-Run Review & Discussion Loop

After approval:
1. Open a draft (`draft.py open`, [lock-and-record.md](lock-and-record.md)). In the draft, open the owning `analysis/` folder, validate `inputs.yaml` (`python3 <rstack>/skills/analysis-control/scripts/check_analysis_inputs.py <inputs.yaml>`; `<rstack>` is the plugin folder), and run the analysis + executable checks.
2. Return the quantitative numbers, figures, check/verification table, and any caveats from the frame's `log.md`.
3. **Ask the user directly:** *"What do you think of these results, and do you want any changes?"*
   - If changes are requested → iterate in the same draft (no extra provenance snapshot per tweak) and re-present.
   - If the user rejects the draft → run `draft.py discard <project> analysis/<pillar>/<metric> --rejected-by-user --reason "<their reason>"` ([lock-and-record.md](lock-and-record.md)).
   - If the user says lock → run `draft.py lock` ([lock-and-record.md](lock-and-record.md)).
   - Never write `Your reading:` or decide a hypothesis for the user.

## Provenance tiers: a draft or a lock

| Tier | Where it lives | Provenance written | Allowed in `frame.md`, slides, paper? |
|---|---|---|---|
| **`draft`** (default while iterating) | the draft worktree, branch `draft/<...>` | None; git commits are the history | Only a review deck (`figures: draft`) |
| **`locked`** (or `complete`) | the main folder, after `draft.py lock` | `analysis/.../lock.yaml` | Yes; `results/<slug>/README.md` cites its `run_id` |

A locked result is not final for ever: open a new draft, change it, review, lock again ([lock-and-record.md](lock-and-record.md)).
