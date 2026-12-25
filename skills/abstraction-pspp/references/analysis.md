# Analysis

Structure, properties and performance all go through characterization, which gives data.

## Two kinds of data

| Kind | Used for |
|---|---|
| **Check data**: reference sample, contact check, a repeat for drift | pass or fail; it is not a result |
| **Measurement data** | gives the result |

Pre, main and post say when data is collected (procedure); check or measurement says what it is used for (results). Check data may sit in pre or post, wherever needed. There are no separate pre-results or post-results.

Measurement data goes `raw -> primary -> (model or theory applied) -> secondary` (the property). Applying the model is already processing of the main data. The levels follow CHADA ([CEN CWA 17815:2025](https://www.cencenelec.eu/media/CEN-CENELEC/CWAs/RI/2025/cwa17815_2025.pdf), a workshop agreement, not a standard): raw is what the instrument gives, primary is raw after corrections, secondary comes from applying a theory or model to primary data. "Check data" is not a CHADA term; its nearest is calibration data, measured on a reference sample.

## Two routes on measurement data

| Route | What you do | What you get |
|---|---|---|
| Raw-data view | plot the raw data together | a trend or a shape |
| Analysis | choose a model or equation, fit, verify, extract secondary data | numbers with errors |

Each route is compared twice. Internal: your own samples, controls, blanks, tools, times. External: the literature under matched conditions.

## Before the data

Write `Quantity | Model or equation | Verification | Internal comparison | External comparison | Statistics`, including what passes.

- Verification is more than one number: residuals and the error on each parameter, with χ² where noise is known.
- Percent error needs a true or standard value. Without one, compare trends.
- A failed check gives no number, whether it is check data or the check of a fit.
- A model or rule changed after seeing the data is labelled exploratory.

## Qualitative analysis

It combines the numbers and raw-data views with the run record: the procedure as done, the real setup, events and observations. Keep what you saw apart from what you think it means. The result goes into an argument (`arguments.md`).
