# DC I-V

The first measurement of [the pathway](../electrical.md): dual sweeps, 0 to +V to −V to 0, one file each, read through a `data-control` profile. Two stages, each with its own script. The second starts when the user has accepted the types of the first.

| Stage | Answers | Read | Script |
|---|---|---|---|
| Pre-analysis | what each cycle, junction and device is | [pre-analysis/identify.md](pre-analysis/identify.md) | [pre-analysis/identify.py](pre-analysis/identify.py) |
| Analysis | the values of each type, then extract, overlay, fit | [analysis/analysis.md](analysis/analysis.md) | [analysis/dc_iv.py](analysis/dc_iv.py) |

## Ask about the recording day

DRAFT (not yet confirmed by the owner).

Before typing junctions, ask what happened on each recording date and save the answers. Confirm the fixed settings from [electrical.md](../electrical.md) (voltage range, current limit, sweep order and rate, cycles per junction, junctions per device), then ask:

1. Were probe tips changed, cleaned, or worn during the session?
2. Were there contact problems on any junction or row/column?
3. Was the current limit changed between sweeps or devices?
4. Were any junctions damaged or already shorted before the sweep?
5. Were any sweeps odd, interrupted, or repeated out of order?
6. Did humidity or temperature change during the session?

## Figures

Figure names are PDF file stems under `figures/` (without `.pdf`). Under `junctions/`, `<junction>` is the junction id matched by `data.junction`.

| Order | Figure | Shows | When |
|---|---|---|---|
| 1 | `dc-junction-map` | one square per junction, coloured by type, corner mark for then short | first (`crossbar`) |
| 2 | `dc-junction-grid` | every cycle of each junction overlaid at its row and column, linear signed current | first (`crossbar`) |
| 3 | `dc-junction-grid-log` | same crossbar grid on a shared log `\|I\|` axis | on request (`identify.py --scale log` or `both`) |
| 4 | `junctions/<junction>` | every cycle of one junction in order measured, going out and coming back | on request (`identify.py --plots junctions --junctions r2-c2`) |
| 5 | `junctions/<junction>-log` | same junction panels on a log `\|I\|` axis | on request (`identify.py --scale log` or `both`) |
| 6 | `dc-iv-method` | overview of cycle types, junction naming, device map, and branches by type | on request (`dc_iv.py` files mode) |
| 7 | `dc-extract` | current at a read voltage per junction, with median and quartiles per group | on request (`dc_iv.py extract` or `compare`) |
| 8 | `dc-vth-vmem` | `Vth` per junction for volatile switching sweeps | on request (`dc_iv.py extract --value vth`) |
| 9 | `dc-vth-nvmem` | `Vth` per junction for non-volatile switching sweeps | on request (`dc_iv.py extract --value vth`) |
| 10 | `dc-hysteresis-vmem` | hysteresis ratio per junction for volatile switching sweeps | on request (`dc_iv.py extract --value hysteresis`) |
| 11 | `dc-hysteresis-nvmem` | hysteresis ratio per junction for non-volatile switching sweeps | on request (`dc_iv.py extract --value hysteresis`) |
| 12 | `dc-overlay` | median curve and 25 to 75% band per group (MJ junctions only) | on request (`dc_iv.py overlay` or `compare`) |
| 13 | `dc-fit` | points with spread and fitted line (`exp`, `arrhenius`, or `loglog`) | on request (`dc_iv.py fit` or `compare --fit`) |
| 14 | `dc-main-method` | extract, overlay, and fit on one page | on request (`dc_iv.py compare`) |

## Check order

1. Start with `dc-junction-map` and `dc-junction-grid`. Open `junctions/<junction>` (and `-log` to inspect the ten-times rule) for any junction in doubt or with a short steady run.
2. When the user approves `dc-junction-map` and `dc-junction-grid`, that accepts the junction types. Record any manual overrides in the sample's `judgements.yaml` and rerun `identify.py` before approving. To look at a doubtful junction first, draw it outside the draft (`--out` a temporary folder): a junction figure in the draft has to be approved or removed before the map and grid can be approved.
3. Only after types are accepted do values follow: `dc_iv.py` mean I-V, `extract`, `overlay`, and `fit`.
4. If any junction type changes after approval, make a new version of `dc-junction-map` and `dc-junction-grid`, and of every value, table, and figure that follows from them.

## Run from the analysis folder

Copy the scripts and their runtime config files into `<unit>/scripts/` so a locked result can be rerun without the plugin folder. Leave `example/` out of the copy. `draft.py` hashes everything tracked inside `<unit>/scripts/` (including `scripts/themes/`) and strips `__pycache__` and `*.pyc`.

Copy from the rstack checkout (no example data, no AFM `.ibw` files):

```bash
RSTACK=<path-to-rstack>
UNIT=analysis/properties/dc-iv
mkdir -p "$UNIT/scripts/themes"
cp "$RSTACK"/skills/device-analysis/properties/electrical/dc-iv/pre-analysis/{identify.py,identify.yaml,crossbar.py} \
   "$RSTACK"/skills/device-analysis/properties/electrical/dc-iv/analysis/dc_iv.py \
   "$RSTACK"/skills/device-analysis/structure/afm/afm.py \
   "$RSTACK"/skills/data-control/scripts/validate_profile.py \
   "$RSTACK"/skills/scientific-illustration/scripts/fig.py \
   "$RSTACK"/skills/figures/presets/nature-single.yaml \
   "$UNIT/scripts/"
cp "$RSTACK"/skills/scientific-illustration/themes/*.yaml "$UNIT/scripts/themes/"
```

Before the first run, write three files. `samples/ex1/device.yaml` (paths are relative to it; the other keys are in [identify.md](pre-analysis/identify.md)):

```yaml
configuration: crossbar
crossbar: {rows: 6, cols: 6}
data:
  junction: 'r(\d+)-c(\d+)'
  profile: ../../../../../data/profiles/<profile>.yaml    # the project's frozen copy
  inputs: inputs.yaml
  root: ../../../../..
  judgements: judgements.yaml    # this sample's calls
figure:
  plots: [map, grid]    # junction figures only when asked
```

`samples/ex1/inputs.yaml` lists every raw file under `raw_files:` (paths from the project root, `data/raw/...`). `samples/ex1/judgements.yaml` starts as `{}` and holds the user's calls for that sample. A figure made at the unit level (extract, overlay, fit) also needs `$UNIT/inputs.yaml`, listing the raw files it reads.

Run the copies from the project root with `-B` so Python writes no bytecode. The first command draws the map and grid; the other two are on request:

```bash
python3 -B "$UNIT/scripts/identify.py" --config "$UNIT/samples/ex1/device.yaml" --out "$UNIT/samples/ex1"
python3 -B "$UNIT/scripts/dc_iv.py" data/raw/<files>.txt --out "$UNIT/samples/ex1" \
  --config "$UNIT/samples/ex1/device.yaml"
python3 -B "$UNIT/scripts/dc_iv.py" extract "$UNIT/groups.yaml" --out "$UNIT" --read 0.2 \
  --config "$UNIT/samples/ex1/device.yaml"    # groups.yaml: see analysis/analysis.md; with several groups each names its judgements
```

Every `dc_iv.py` subcommand (`extract`, `overlay`, `fit`, `compare`) needs `--config`: the copies have no bundled data profile. When `figure.preset` is not set in `device.yaml` or `--preset`, `identify.py` uses the copied `nature-single.yaml`.

Note: `identify.py --selftest`, `crossbar.py`, and `dc_iv.py --selftest` read `example/profile.yaml` when run inside the plugin. Do not copy `example/` into `<unit>/scripts/`.
