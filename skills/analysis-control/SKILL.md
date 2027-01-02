---
name: analysis-control
description: "Draft-branch analysis engine for decision-frames/ projects: owns the draft worktree, result card, lock, provenance snapshot, later check, and discard lifecycle for atomic (analysis/<pillar>/<metric>/samples/<sample-id>/) and cross-analysis (analysis/cross-analysis/<slug>/) runs, run only after the user approves the plan, reconciled with the frame log.md."
license: MIT
compatibility: "check_analysis_inputs.py, draft.py and card.py need Python 3.11+ and PyYAML; draft.py needs git."
metadata:
  sourcing: "rung 4 (new bundled skill built on abstraction-pspp + data-control)"
  status: "draft"
---

# Analysis control

Engine for verified analyses in `decision-frames/` projects. Invoke **standalone** (`/analysis-control F<NN>`) or from **`frame-mode`**. For the step order inside a frame, see [../frame-mode/playbooks/frame-analysis.md](../frame-mode/playbooks/frame-analysis.md).

Commands run from the project folder. `<rstack>` is the plugin folder, the one that holds `skills/`.

**Hard stop (no bypass):** never run an analysis script, touch `analysis/`, or write `results/<slug>/` until the user has seen the plan and said to go (stage 1 of [frame-analysis.md](../frame-mode/playbooks/frame-analysis.md); standalone, show the same plan first).

## What it owns

- **Draft branch:** `draft/<slug>` in worktree `<project>.drafts/<slug>/` (one per analysis; several may be open together, each editing only its own `analysis/` folder, `analysis/lib/`, and its result cards).
- **Result card:** `decision-frames/F<NN>-<slug>/results/<card>/README.md` with Verification gate and relative PDF symlinks in `figures/` (never copies).
- **Approve:** merges approved figures into main (`--no-ff`), writes no `lock.yaml`, keeps the draft open, and creates one annotated tag per figure (`frame/F<NN>-analysis/<unit-slug>/<figure-key>/v<N>`).
- **Lock:** merges the main branch in, enforces review/waiver, raw inputs, `figures.yaml`, card ranges, and checks, then merges into main and writes the `analysis.md` index row and `docs/rstack/decisions.tsv` row.
- **Provenance:** `analysis/.../lock.yaml` (SHA-256 of files, raw inputs, cards, checks, env) plus figure snapshot in `.rstack/provenance/<analysis>/<run_id>/`.
- **Later check:** verifies locked analyses, raw inputs, result cards, and records have not drifted.
- **Discard:** commits the draft's work to the draft branch, records one dated line with the reason and recoverable commit sha in the frame's `log.md` on main, sets ignored files and the review deck aside in `<project>.drafts/discarded/`, then removes the worktree and branch.

`analysis/` holds execution and results only (no `docs/` subfolder); questions, hypotheses, observations (`log.md`), and decisions stay in `decision-frames/`.

## `draft.py` commands

```bash
python3 <rstack>/skills/analysis-control/scripts/draft.py open    <project> analysis/<pillar>/<metric> --frame F<NN>-<slug>
python3 <rstack>/skills/analysis-control/scripts/draft.py link    <project> decision-frames/F<NN>-<slug>/results/<card> analysis/<pillar>/<metric>
python3 <rstack>/skills/analysis-control/scripts/draft.py approve <project> analysis/<pillar>/<metric> --figure figures/<name>.pdf [--figure ...] --approved-by-user [--note TEXT]
python3 <rstack>/skills/analysis-control/scripts/draft.py lock    <project> analysis/<pillar>/<metric> --approved-by-user --run-id <run_id> --check "<cmd>" (--review FILE | --waiver "<reason>") [--raw-waiver "<reason>"] [--accept-failed]
python3 <rstack>/skills/analysis-control/scripts/draft.py discard <project> analysis/<pillar>/<metric> --rejected-by-user --reason "<why>" [--frame F<NN>-<slug>]
python3 <rstack>/skills/analysis-control/scripts/draft.py record  <project> analysis/<pillar>/<metric> --run-id <run_id> [--note TEXT]
python3 <rstack>/skills/analysis-control/scripts/draft.py check   <project>
```

Input validation: `python3 <rstack>/skills/analysis-control/scripts/check_analysis_inputs.py <path/to/inputs.yaml>`.

## References and assets

| Area | Reference | Template(s) |
|---|---|---|
| Plan, run, check, review, decide | [../frame-mode/playbooks/frame-analysis.md](../frame-mode/playbooks/frame-analysis.md) | [assets/frame-analysis-template.md](assets/frame-analysis-template.md), [assets/result-card-template.md](assets/result-card-template.md), [assets/frame-log-template.md](assets/frame-log-template.md) |
| Draft / lock / discard / package | [references/lock-and-record.md](references/lock-and-record.md) | [assets/analysis-log-template.md](assets/analysis-log-template.md) |
| Layout & `inputs.yaml` | [references/layout.md](references/layout.md) | [assets/atomic-inputs-template.yaml](assets/atomic-inputs-template.yaml), [assets/cross-inputs-template.yaml](assets/cross-inputs-template.yaml) |

## Rules

- **Ask; never fill** hypotheses, rivals, decisions, or `Your reading:`.
- **One shared `scripts/` per metric** (never copy scripts into `samples/<sample-id>/`).
- **`cross-analysis/` never reads `data/raw/` directly** (verified atomic `tables/` + `run_id` only).
- **Never edit locked files on main**; changes go through a draft. Nothing is pushed.
- **Quantitative before qualitative:** numbers, errors, and checks first, reconciled with the frame's `log.md`.

## Validation

```bash
python3 <rstack>/skills/analysis-control/scripts/check_analysis_inputs.py --eval <rstack>/skills/analysis-control/evals/layout-evals.yaml
python3 <rstack>/skills/analysis-control/scripts/draft.py --selftest
python3 <rstack>/skills/analysis-control/scripts/card.py --selftest
```
