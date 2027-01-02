# F<NN> analysis

Part of [frame.md](frame.md). Experimental observations and raw folders: [log.md](log.md). Run logs and scripts live in `analysis/`.

## 1. Analysis by characterization

Set each check and its accepted range before any number is seen; a later change says `changed after seeing results, <date>: <why>`. `(proposed)` marks what the user has not confirmed. Samples and their data are in `frame.md`.

### <characterization> (<PSPP layer>)

| Step | Plan |
|---|---|
| Raw | `<what is measured, samples, data/raw/<date>>` |
| Processing | `<how raw data becomes the value>` |
| Number | `<value, unit, error>` |
| Compare | `<which samples; statistics: n, spread; literature>` |
| Verify | `<check -> accepted range> (checkpoint 1)` |
| Figures | `<stems in order; (proposed) until confirmed>` |

## 2. Relations

### <value> against <value>

| Step | Plan |
|---|---|
| Raw | `<what is measured, samples, data/raw/<date>>` |
| Processing | `<how raw data becomes the value>` |
| Number | `<value, unit, error>` |
| Compare | `<which samples; statistics: n, spread; literature>` |
| Verify | `<check -> accepted range> (checkpoint 1)` |
| Figures | `<stems in order; (proposed) until confirmed>` |

## 3. PSPP -> characterization -> result map

```mermaid
flowchart LR
  P["Processing: <knob or route>"] --> S1["Structure: <technique 1>"]
  P --> S2["Structure: <technique 2>"]
  S1 --> R1["results/<slug-1>"]
  S2 --> R2["results/<slug-2>"]
  R1 & R2 --> R3["results/<cross-slug>"]
  R3 --> D["Internal + External comparison -> Decision"]
```

## 4. Result index

| Result card | PSPP | Kind | Equation / model | Verify metric & valid range | Headline result | Provenance | Status |
|---|---|---|---|---|---|---|---|
| [results/<slug-1>/](results/<slug-1>/README.md) | Structure | overlay / fit | `none (raw overlay)` or `<equation>` | `<counts/units check or error/stat metric + valid range>` | `TODO: run` | `draft` | pending |
| [results/<cross-slug>/](results/<cross-slug>/README.md) | P -> S | cross-analysis | `<equation or model>` | `<error or stat metric + valid range>` | `TODO: run` | `draft` | pending |

*(For large batches such as screening sweeps, summarize counts in tables — e.g. `q19 (593 sweeps)` — rather than pasting hundreds of IDs on one line.)*

## 5. Frame-level synthesis

- **Internal comparison:** `TODO` (cross-card comparison: A vs B, control/blank, spot-to-spot, or trend across conditions).
- **External comparison:** `TODO` (matched literature condition, value or trend, with citation key).
- **Experimental log caveats:** `TODO` (cite dated entry from [log.md](log.md) for any outlier, artifact, or deviation).
- **Your reading:** `(yours)`
