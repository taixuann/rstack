### Frame gate & lock lifecycle (`analysis-control`)

Mandatory control wrapper around the 5 verbatim playbooks (`experiment-log.md`, `analysis-plan.md`, `analysis-run.md`, `analysis-review.md`, `analysis-reconcile.md`) and `lock-and-record.md`. Applies whether invoked standalone (`/analysis-control F<NN>`) or from `$frame-mode`.

## Gate 0 — Mandatory Pre-Run Approval (strict, no bypass)

**Hard rule:** Before running ANY script, modifying ANY `analysis/` folder, or writing ANY `results/<slug>/` output, complete both sub-steps below. No exceptions or silent defaults.

### Sub-step 0a — Pre-step: collect & check all inputs (never guess)
1. **Action kind:** ask first whether this is a **new analysis**, **`rerun`**, **`lock`**, or **`package`**.
2. **Frame:** which `decision-frames/F<NN>-<slug>/` owns this work?
3. **Data folders & intake check:** which `data/raw/YYYY-MM-DD/` folders and sample IDs? Check whether each folder already has `.intake.log` — if **not**, ask whether to run raw-intake first (`data-control`). Confirm matching profiles and pull `stamp` + `display:` summary chips via `data-control`.
4. **Experimental observations (`log.md`):** ask *"What did you see/observe on the recording date(s)?"* — deviations, drift, bubbles, tip changes, scratches, reagent age, weird events (`[user]`, cause never asserted). Append to the frame's single `log.md`.
5. **Existing `analysis/` check & plan:** inspect existing `analysis/` folders so placement/naming stays consistent (no `docs/` subfolder inside any `analysis/` folder). Confirm PSPP pillar (`processing | structure | properties | performance` or `cross-analysis`), kind (`overlay | extract | fit | statistical-test | cross-analysis`), equation/model (or `none (raw overlay)`), **error/statistical verify metric + accepted range**, and **internal + external comparisons**.

### Sub-step 0b — Approval step: full brief & last call (HARD STOP)
1. **Print the full pre-run brief** (one screen, everything visible before running):
   - Action kind, frame, question, hypothesis
   - Data folders, `.intake.log` status, file counts, `data-control` summary chips, any unmatched/missing profiles
   - Dated observations from `log.md` + any remaining `TODO: unknown`
   - Exact atomic folder(s) (`analysis/<pillar>/<metric>/samples/<sample-id>/`) and/or `analysis/cross-analysis/<slug>/`
   - Exact outputs to write (`results/<slug>/README.md`, `analysis.md`, `log.md`) and provenance tier (`draft` vs `locked`)
2. **Ask:** *"Is there anything else to add or change before we run?"*
3. **STOP and wait for explicit user approval.** Proceed only after the user explicitly replies OK.

## Post-Run Review & Discussion Loop

After approval:
1. Open the owning `analysis/` folder, validate `inputs.yaml` (`scripts/check_analysis_inputs.py`), and run the analysis + executable checks.
2. Return the quantitative numbers, figures, check/verification table, and any caveats from the frame's `log.md`.
3. **Ask the user directly:** *"What do you think of these results, and do you want any changes?"*
   - If changes are requested → iterate in `draft` mode (no extra provenance snapshot per tweak) and re-present.
   - Never write `Your reading:` or decide a hypothesis for the user.

## Provenance tiers — record only on `lock` / `complete`

To avoid provenance bloat while keeping every cited result reproducible:

| Tier | When used | Provenance written | Allowed in `frame.md` / paper? |
|---|---|---|---|
| **`draft`** (default while iterating) | Exploring parameters, plotting tweaks, trying fits | **None** (overwrites working output in place inside `analysis/`) | No — labeled `draft` |
| **`locked`** (or `complete`) | User approves a result card for `results/<slug>/` or a decision | **One immutable snapshot** (`run_id`, hashed inputs, scripts, lib, environment, check log, figure/table hashes) | Yes — `results/<slug>/README.md` cites this `run_id` |

If a `locked` result must change later, leave the old snapshot intact and create a new `locked` snapshot (updating `run_id` in `results/<slug>/README.md` and noting why).
