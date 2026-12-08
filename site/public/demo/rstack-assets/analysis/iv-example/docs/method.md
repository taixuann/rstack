Part of [README](../README.md).

# Method

## How it answers

TODO: what is computed and why this method. Assumptions, n for each comparison, effect size, correction for many comparisons, units. Name the sampling and the subject, session or batch structure so no replicate counts as independent when it is not.

## Checks

Written before any data is looked at. One row per check task in the README.

| Check | Pass | Fail, then |
|---|---|---|
| TODO | TODO | exclude the unit, change the method, or stop |

## Figures and tables

One `### <figure>` block per figure or table, with the lines below. `rstack_run.py run` is refused until Objective and Why are written.

- Objective: what the figure shows or decides, in one sentence.
- Why: the hypothesis or check it serves.
- Compares: what is compared, the quantity and unit on each axis.
- Frame: closed box or open L-frame, with the reason.

### iv-curve

- Objective: TODO what this figure shows or decides
- Why: TODO the hypothesis or check it serves

## Limits

TODO: confounds, what the data cannot show.

## Exclusions

Each exclusion: the unit, the criterion, the run that showed it. Raw data is never edited.

## Deviations

Empty until the analysis departs from this plan. Each entry: what changed, why, date.

### iv-curve

- Objective: Show current against voltage for each of the three example devices, and the resistance from the fitted slope.
- Why: Check that the example devices are ohmic and within the expected 50 to 200 ohm range before any comparison.
- Compares: current (A, scaled to mA) against voltage (V), one line per device.
- Frame: closed box, because the data crosses zero.
