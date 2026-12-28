---
name: analysis-control
description: "Draft PSPP-aligned analysis control plane for frame-mode: turns a decision frame's question, raw data (via data-control), and experimental observations (frame log.md) into self-contained atomic per-sample runs (analysis/<pillar>/<metric>/samples/<sample-id>/) and cross-analysis comparisons (analysis/cross-analysis/<slug>/), returning verified numbers and qualitative comparisons back to decision-frames/. Replaces analysis-plan, analysis-run, analysis-review, analysis-reconcile, and standalone experiment-log inside frame-mode."
license: MIT
compatibility: "check_analysis_inputs.py needs Python 3.11+ and PyYAML."
metadata:
  sourcing: "rung 4 (new bundled skill built on abstraction-pspp + data-control)"
  status: "draft"
---

# Analysis control (draft)

Can be invoked **standalone** (`/analysis-control F<NN>`) or from **`$frame-mode`**.

Owns the bridge from **decision frame** → **verified quantitative results** → **qualitative analysis back in the frame**, following `abstraction-pspp`:

```text
decision-frames/F<NN>-<slug>/
├── frame.md         (question, PSPP pillar, hypotheses, decision)
├── log.md           (ONE experimental log per frame: raw folders, bench events, weird observations)
├── analysis.md      (1-screen map: Mermaid diagram + result index table + frame synthesis)
└── results/<slug>/  (evidence card README.md: equation/model, error/stat verify gate,
                      result table, internal + external comparisons, log check, Your reading)

analysis/            (pure execution & results home; run logs stay inside analysis/ provenance)
├── <pillar>/<metric>/          (atomic: shared scripts/, per-sample samples/<sample-id>/)
└── cross-analysis/<slug>/      (combines verified atomic tables + run IDs; never data/raw/)
```

**Hard stop (no bypass):** Never run any analysis script, touch `analysis/`, or write `results/<slug>/` until **Gate 0** in [references/frame-gate.md](references/frame-gate.md) finishes and the user explicitly approves the full pre-run brief.

## Full playbooks (preserved verbatim in `references/`)

Nothing from the existing playbooks was rewritten or dropped. All 5 full playbooks live verbatim inside `skills/analysis-control/references/` (originals stay in `skills/research-mode/playbooks/` solely so `research-mode`, `docs/tutorial/`, and `site/scripts/collect/run.mjs` keep building until `research-mode` retires them):

| Stage | Full playbook | In `frame-mode` |
|---|---|---|
| Gate & Lock | [references/frame-gate.md](references/frame-gate.md) | **Mandatory Gate 0** (pre-run brief + user approval, no bypass), post-run feedback loop, and `draft` vs `locked` provenance |
| Experimental log | [references/experiment-log.md](references/experiment-log.md) | As-run experimental events & observations go directly into `decision-frames/F<NN>-<slug>/log.md` and are read before qualitative claims |
| Plan | [references/analysis-plan.md](references/analysis-plan.md) | Define atomic metric(s), `cross-analysis/` comparisons, and acceptance checks from `frame.md` |
| Run | [references/analysis-run.md](references/analysis-run.md) | Run shared `scripts/` per sample into `samples/<sample-id>/` and combine in `cross-analysis/<slug>/` |
| Review | [references/analysis-review.md](references/analysis-review.md) | Executable checks + `critic` (`analysis-run` mode) + unit/uncertainty sanity (`uncertainty-and-units`, `statistical-analysis`) |
| Reconcile | [references/analysis-reconcile.md](references/analysis-reconcile.md) | Reconcile outliers, artifacts, and surprises against `frame/log.md` and write qualitative judgement back into `frame.md` |
| Lock / Rerun / Package | [references/lock-and-record.md](references/lock-and-record.md) | Promote `draft` → `locked (<run_id>)` (compact batch summaries, update `analysis.md` Provenance column + `decisions.tsv`), safe `rerun` diffs, and `package` checks for slides/papers |

`analysis/` is purely an **execution and results environment** — questions, methods, hypotheses, rivals, and decisions live in `decision-frames/`, never duplicated in competing `analysis/.../docs/` narratives.

## Workflow

1. **Run Gate 0 (mandatory, no bypass — [references/frame-gate.md](references/frame-gate.md)).** Ask for the frame (`F<NN>-<slug>`), raw data folders & samples, **experimental observations on the recording date(s)** (`log.md`), and analysis/verify plan. Print the full pre-run brief and **STOP for explicit user approval**.
2. **Data & intake check via `data-control`.** Check whether each `data/raw/YYYY-MM-DD/` folder already has `.intake.log` (sealed). If **not**, ask whether to run raw-intake first (`data-control`), and ask what the user observed on that date (`F<NN>/log.md`). Read column mappings, units, delimiters, decimal locales, and header metadata directly from `data/profiles/*.yaml` (`validate_profile.py check-index`, `summarize`, `stamp`).
3. **Map the frame in `analysis.md`, check existing `analysis/` layout, and plan `results/<slug>/` cards.**
   - Inspect existing `analysis/` folders first so new work follows the project's organization (no duplicate/mismatched folders).
   - Start from [assets/frame-analysis-template.md](assets/frame-analysis-template.md) (1-screen Mermaid PSPP → characterization → result map + index table with **`Kind`**, **`Provenance`**, **`Status`**).
   - For simple overlay screening (e.g. raw I-V overlays), use `Kind: overlay`, `Equation / model: none (raw overlay)`, and lightweight checks (file counts, profile match, units, missing values). For fitted/derived metrics, state the exact **equation/model** and **error or statistical verification gate** in [assets/result-card-template.md](assets/result-card-template.md).
4. **Setup `analysis/` folder (no `docs/` inside) & validate `inputs.yaml`.**
   - Keep each `analysis/` folder clean and standard (`README.md`, `log.md` via [assets/analysis-log-template.md](assets/analysis-log-template.md) for run/status history, `inputs.yaml`, `scripts/`, `figures/`, `tables/` — **never create a `docs/` subfolder** inside any `analysis/` folder; experimental observations live in `decision-frames/F<NN>/log.md` and substantive thinking in `docs/inputs/`).
   - Atomic: `processing`, `structure`, `properties`, or `performance` (see [references/layout.md](references/layout.md)), shared `scripts/`, per-sample `samples/<sample-id>/` ([assets/atomic-inputs-template.yaml](assets/atomic-inputs-template.yaml)).
   - Cross-analysis: **verified tables + `run_id` only** — never `data/raw/` directly ([assets/cross-inputs-template.yaml](assets/cross-inputs-template.yaml)).
   - Validate contracts: `python3 scripts/check_analysis_inputs.py <path/to/inputs.yaml>`.
5. **Run in `draft` mode (after Gate 0 approval).** Open the owning `analysis/` folder, run scripts and executable checks without creating a new provenance snapshot on every exploratory tweak, and append a brief line to `analysis/.../log.md` (`draft` / `rerun` / `failed`).
6. **Return results & ask the user.** Present numbers, figures, verification table, and caveats from `log.md`. Ask: *"What do you think of these results, and do you want any changes?"* Iterate in `draft` mode until satisfied.
7. **`lock` / `rerun` / `package` ([references/lock-and-record.md](references/lock-and-record.md)).** Only once the user approves the result to keep/cite, record **one immutable provenance snapshot** (`run_id`, compact batch counts + hashes, scripts, checks, env), update the **`Provenance`** column in `analysis.md` (`draft` → `locked (<run_id>)`), append one row to `docs/rstack/decisions.tsv`, and leave `Your reading: (yours)` for the user's judgement before updating `frame.md`.

**Status:** `draft` — layout names (`cross-analysis/`, `samples/<sample-id>/`) and verification tables stay lightweight and evolvable. A dedicated `/log` skill can split out later if frame logging outgrows [assets/frame-log-template.md](assets/frame-log-template.md).

## Rules

- **Ask; do not fill hypotheses, rivals, or decisions** (the user writes them in `frame.md`).
- **One shared `scripts/` per metric** — never copy-paste scripts into individual `samples/<sample-id>/` folders.
- **`cross-analysis/` never reads `data/raw/` directly** — only verified atomic `tables/` with their `run_id`.
- **Quantitative before qualitative:** numbers + errors + checks first, then interpretation reconciled with `log.md`.

## Validation command

```bash
python3 scripts/check_analysis_inputs.py --eval evals/layout-evals.yaml
```
