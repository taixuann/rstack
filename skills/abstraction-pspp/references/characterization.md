# Characterization

The measurement that shows structure or properties. A method is not a type of structure or property: pick the property first (`structure.md`, `properties.md`), then the method.

## Table

One per characterization question:

`Technique | Target info | Raw -> Processing | Analysis / Model | Verification | Comparison (Int / Ext) | Time | Cost | Priority`

`Time` and `Cost` are relative (`low`, `med`, `high`); exact hours and fees stay `TODO: unknown` until confirmed. Priority by default: low time and cost is P1 (every sample), medium is P2 (samples that pass P1), high is P3 (representative samples and mechanism checks). If the question depends on a costlier technique, rank it higher and write why.

## Custom techniques

A setup you build or adapt yourself. Before its numbers count:

| Check | What to write down |
|---|---|
| Known reference | the part or signal with a known value it was tested on, and the result (goes in `Verification`) |
| Same across samples | settings, wiring and code version used for every sample in one comparison |
| Change | a changed setup is characterization tuning: check it again, and do not compare across versions without saying so |

Write `(custom)` after the name in the `Technique` column.

Electrochemical methods (CV, CA, EIS): `techniques-electrochemistry.md`.
