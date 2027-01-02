# DC I-V analysis: values, then extract, overlay, fit

Starts from the file lists of [identify](../pre-analysis/identify.md), after the user has accepted the types.

## 1. Values from DC

**Only the switching (`mem`) and MJ types go on.** `Ohmic`, `Short`, `Noisy` and `Unidentified` are left out and only counted (yield, junction map).

| Type | How the value is obtained |
|---|---|
| vmem.T, nvmem.T | `Vth` per sweep: on the way out to +V, the voltage just before the **first** step where the current rises ten times or more (steps off 0 V, below 0.1 V, or ending under 100 nA do not count; up to the current limit). The −V side is listed apart (`Vth_negative_V`). A sweep without a + step has **no** `Vth`. Per junction the median of the sweeps that have one, **vmem and nvmem sweeps apart**; report how many do. The local log-log slope is the thing to look at when checking a sweep, not the definition |
| vmem.G, nvmem.G | hysteresis ratio per sweep (the largest of the two sides); per junction the median of its switching sweeps, vmem and nvmem apart. It depends on the range and the limit, so compare only at one setting |
| MJ, MJ.R | the +V to −V branch; mean per junction, then between junctions with its SD, at the setting (range, limit) most junctions have; current at the read voltages. `J` needs the junction area; `ln J` against thickness |

If junctions are to be set aside from the mean (for example those outside a factor of the others), agree the rule **before** reading values, or record that it was chosen afterwards.

The file lists (one per type: `dc-files-vmem.T.txt`, `vmem.G`, `nvmem.T`, `nvmem.G`, `MJ`, `MJ.R`) are the inputs of later analyses (overlays, fits, comparisons): start from them, not from the raw folder.

## 2. Main analysis: extract, overlay, fit

[Identify](../pre-analysis/identify.md) is the **pre** analysis, and section 1 turns each type into its values. The main analysis starts from the file lists and is three separate operations (`../../../../SKILL.md`). First **select** one condition per group: junction type, sweep type, range and current limit; note where groups differ.

| Command | Does | Figure and table |
|---|---|---|
| `extract` | current at a read voltage, one value per junction, per group n, median, quartiles | `dc-extract.pdf`: every junction, median and 25 to 75% bar; `dc-values.csv`, `dc-group-stats.csv` |
| `overlay` | the curves: median over junctions and the 25 to 75% band | `dc-overlay.pdf`; `dc-overlay.csv` |
| `fit` | `exp` (`beta`), `arrhenius` (`Ea`, x in kelvin) or `loglog` (slope), from a CSV table or one representative sweep | `dc-fit.pdf`: points and line; `dc-fit.csv` with the interval, how it was made, `r2` and the fit between neighbours |
| `compare` | the three on one page, the fit on the extracted values | the above and `dc-main-method.pdf` |

```bash
python3 dc_iv.py extract groups.yaml --out UNIT --read 0.2
python3 dc_iv.py overlay groups.yaml --out UNIT
python3 dc_iv.py fit UNIT/tables/dc-values.csv --model exp --x "thickness (nm)" --y I_uA --out UNIT
python3 dc_iv.py fit sweep_r1-c2.txt --model loglog --between 0.05 0.3 --out UNIT     # one representative sweep
python3 dc_iv.py compare groups.yaml --out UNIT --read 0.2 --fit exp
```

```yaml
# groups.yaml: at least three groups for a fit; paths are relative to this file
x_name: thickness (nm)
groups:
- {label: S1, x: 5.0, files: ["S1/*.txt"]}
- {label: S2, x: 12.0, files: ["S2/*.txt"], judgements: {r1-c2: {all: MJ}}}
```

With repeated x the interval comes from resampling the points at each x; with one point per x it is the standard error of the line. With one junction per group there is no spread between junctions, and the interval says little. `extract --value vth` does the same for the `Vth` of the switching junctions and `extract --value hysteresis` for their hysteresis ratio, always vmem and nvmem apart (a junction with sweeps of both counts in both): `dc-vth.csv`, `dc-vth-stats.csv`, `dc-vth-vmem.pdf`, `dc-vth-nvmem.pdf`, and the same with `hysteresis`. `overlay` takes MJ junctions only.

## Run

```bash
python3 dc_iv.py <one device's files> --out analysis/properties/dc-iv/samples/<sample-id> --judgements analysis/properties/dc-iv/samples/<sample-id>/judgements.yaml --preset <project preset.yaml>
python3 dc_iv.py --selftest
```

With files it runs identify, then writes the mean I-V of the MJ junctions (`dc-mean-iv.csv`) and the method figure (`dc-iv-method.pdf`).

## The method figure on a slide

Declare the figures (`figures.yaml`: `- name: dc-*`), lock them with the analysis, link them into `results/<card>/figures/`:

```markdown
## From raw to number - DC I-V

![](../results/<card>/figures/dc-iv-method.pdf)

::: notes
Subtitle: Cycle, junction, device, then by type
Caption: Fig. 2. DC I-V processing with real examples.
:::
```

It holds several measured panels on purpose, as a method figure drawn by this skill's script and locked like any data figure.
