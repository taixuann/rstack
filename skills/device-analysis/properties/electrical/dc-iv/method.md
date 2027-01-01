# DC I-V

The first measurement of [the pathway](../electrical.md): dual sweeps, 0 to +V to −V to 0, one file each, read through a `data-control` profile. Two stages, each with its own script. The second starts when the user has accepted the types of the first.

| Stage | Answers | Read | Script |
|---|---|---|---|
| Pre-analysis | what each cycle, junction and device is | [pre-analysis/identify.md](pre-analysis/identify.md) | [pre-analysis/identify.py](pre-analysis/identify.py) |
| Analysis | the values of each type, then extract, overlay, fit | [analysis/analysis.md](analysis/analysis.md) | [analysis/dc_iv.py](analysis/dc_iv.py) |
