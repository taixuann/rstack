# <Result title>

Part of [analysis.md](../../analysis.md). Question / hypothesis: [frame.md](../../frame.md). Experimental log: [log.md](../../log.md).

- **PSPP pillar:** `<processing | structure | properties | performance | cross-analysis>`
- **Kind:** `<overlay | extract | fit | statistical-test | cross-analysis>`
- **Provenance:** `draft` *(change to `locked (<run_id>)` only after user approval)*
- **Source run(s):** `analysis/.../samples/<sample-id>/` — or `analysis/cross-analysis/<slug>/` *(compact counts for large batches, e.g. `q19: 593 files`)*
- **Figure / data:** `figure.pdf` (optional `data.csv`)

## 1. Equation / model

For screening/overlay analyses (e.g. raw I-V overlays), write `none (raw overlay)` and list grouping/color rules. For fits or derived metrics, state the exact equation, masking/background rule, fixed parameters, and assumptions before accepting any number.

- Formula: `TODO`
- Assumptions / fixed settings: `TODO`

## 2. Verification gate (errors and/or statistics)

Use the verification metrics suited to this analysis (fit errors such as reduced $\chi^2$, $R^2$, residual RMS, or statistical checks such as `n`, spread, CI, effect size, `p`/FDR).

| Metric | Measured | Accepted range | Pass? |
|---|---|---|---|
| `TODO: e.g. substrate RMS` | `TODO` | `TODO: confirm` | pending |
| `TODO: e.g. reduced chi^2 or R^2` | `TODO` | `TODO: confirm` | pending |
| `TODO: e.g. n, spread / CI` | `TODO` | `TODO: confirm` | pending |

## 3. Quantitative result

| Sample / group | Value | Unit | n | Spread | Run ID |
|---|---:|---|---:|---|---|
| `TODO` | `TODO` | `TODO` | `TODO` | `TODO` | `<run_id>` |

## 4. Comparisons

- **Internal comparison:** `TODO` (A vs B, blank/control, spot-to-spot, or repeated runs).
- **External comparison:** `TODO` (literature under matched conditions: value or trend + citation key).

## 5. Experimental log check

Cite any dated entry in [log.md](../../log.md) that affects this result (drift, tip change, bubble, scratch quality, reagent age, failed sweep). Write `none noted` only after checking.

## 6. Qualitative reading

- **Description (observations only):** `TODO`
- **Your reading:** `(yours)`
