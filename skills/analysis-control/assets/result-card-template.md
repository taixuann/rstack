# <Result title>

Part of [analysis.md](../../analysis.md). Question / hypothesis: [frame.md](../../frame.md). Experimental log: [log.md](../../log.md).

- **PSPP pillar:** `<processing | structure | properties | performance | cross-analysis>`
- **Kind:** `<overlay | extract | fit | statistical-test | cross-analysis>`
- **Provenance:** `draft` *(change to `locked (<run_id>)` in the draft when the user says lock; `draft.py lock` checks that it names its own run)*
- **Source run(s):** `analysis/.../samples/<sample-id>/` — or `analysis/cross-analysis/<slug>/` *(compact counts for large batches, e.g. `q19: 593 files`)*
- **Figure / data:** `figures/<name>.pdf`, one relative symlink per file the card uses, made by `draft.py link` (`figures/<sample-id>__<name>.pdf -> ../../../../../analysis/<pillar>/<metric>/samples/<sample-id>/figures/<name>.pdf`), never a copy and never a folder link

## 1. Equation / model

For screening/overlay analyses (e.g. raw I-V overlays), write `none (raw overlay)` and list grouping/color rules. For fits or derived metrics, state the exact equation, masking/background rule, fixed parameters, and assumptions before accepting any number.

- Formula: `TODO`
- Assumptions / fixed settings: `TODO`

## 2. Verification gate (errors and/or statistics)

Use the verification metrics suited to this analysis (fit errors such as reduced $\chi^2$, $R^2$, residual RMS, or statistical checks such as `n`, spread, CI, effect size, `p`/FDR). `draft.py lock` reads this table: `Measured` starts with a number, `Accepted range` is `[lo, hi]`, `lo..hi`, `>= x`, `> x`, `<= x`, `< x` or one value (a count), and `Pass?` says `pass` for a value inside it. A word check (`units | match | match`) passes when both cells are the same word. Never move a range to pass: if a check fails and the user chooses to lock it as failed, write `fail: <reason>` in `Pass?` (the agent passes `--accept-failed` only on the user's word). Bare `fail`, an empty reason, an inside-range `fail`, or an unreadable value or range is refused.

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
- **Your reading:** `(yours)` *(the user writes it after the lock; the lock hashes the card without this text)*
