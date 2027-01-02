# DC I-V

The first measurement of [the pathway](../electrical.md): dual sweeps, 0 to +V to −V to 0, one file each, read through a `data-control` profile. Two stages, each with its own script. The second starts when the user has accepted the types of the first.

| Stage | Answers | Read | Script |
|---|---|---|---|
| Pre-analysis | what each cycle, junction and device is | [pre-analysis/identify.md](pre-analysis/identify.md) | [pre-analysis/identify.py](pre-analysis/identify.py) |
| Analysis | the values of each type, then extract, overlay, fit | [analysis/analysis.md](analysis/analysis.md) | [analysis/dc_iv.py](analysis/dc_iv.py) |

## Ask about the recording day

These add to the general questions in the frame-analysis playbook. Confirm the fixed settings from [electrical.md](../electrical.md) (voltage range, current limit, sweep order and rate, cycles per junction, junctions per device), then ask:

1. Were probe tips changed, cleaned, or worn during the session?
2. Were there contact problems on any junction or row/column?
3. Was the current limit changed between sweeps or devices?

## Figures

Figure names are PDF file stems under `figures/` (without `.pdf`). Under `junctions/`, `<junction>` is the junction id matched by `data.junction`. Figures are approved in two checkpoints, followed by the frame-analysis `comparisons` checkpoint.

| Checkpoint | Figure | Shows | When |
|---|---|---|---|
| 1 (read check) | `dc-junction-map` | one square per junction, coloured by type, corner mark for then short | `crossbar` only |
| 1 (read check) | `dc-junction-grid` | every cycle of each junction overlaid at its row and column, linear signed current | `crossbar` only |
| 1 (read check) | `dc-junction-grid-log` | same crossbar grid on a shared log `\|I\|` axis | `crossbar`, on request (`--scale log` or `both`) |
| 1 (read check) | `junctions/<junction>` | every cycle of one junction in order measured, going out and coming back | `crossbar`: doubtful junctions only (short steady run, noisy, or one the user names). `single`: all junction sweeps |
| 1 (read check) | `junctions/<junction>-log` | same junction panels on a log `\|I\|` axis | on request (`--scale log` or `both`) |
| 2 (values) | `dc-iv-method` | overview of cycle types, junction naming, device map, and branches by type | on request (`dc_iv.py` files mode) |
| 2 (values) | `dc-extract` | current at a read voltage per junction, with median and quartiles per group | after checkpoint 1 (`dc_iv.py extract` or `compare`) |
| 2 (values) | `dc-vth-vmem` | `Vth` per junction for volatile switching sweeps | after checkpoint 1 (`dc_iv.py extract --value vth`) |
| 2 (values) | `dc-vth-nvmem` | `Vth` per junction for non-volatile switching sweeps | after checkpoint 1 (`dc_iv.py extract --value vth`) |
| 2 (values) | `dc-hysteresis-vmem` | hysteresis ratio per junction for volatile switching sweeps | after checkpoint 1 (`dc_iv.py extract --value hysteresis`) |
| 2 (values) | `dc-hysteresis-nvmem` | hysteresis ratio per junction for non-volatile switching sweeps | after checkpoint 1 (`dc_iv.py extract --value hysteresis`) |
| 2 (values) | `dc-overlay` | median curve and 25 to 75% band per group (MJ junctions only) | after checkpoint 1 (`dc_iv.py overlay` or `compare`) |
| 2 (values) | `dc-fit` | points with spread and fitted line (`exp`, `arrhenius`, or `loglog`) | after checkpoint 1 (`dc_iv.py fit` or `compare --fit`) |
| 2 (values) | `dc-main-method` | extract, overlay, and fit on one page | after checkpoint 1 (`dc_iv.py compare`) |

## Check order

1. **Checkpoint 1 (is the data read correctly):**
   - For `crossbar`: draw `dc-junction-map`, `dc-junction-grid`, and `junctions/<junction>` for the doubtful junctions only (short steady run, noisy, or one the user names), not every junction. Add `-log` to inspect the ten-times rule when needed.
   - For `single`: draw the junction sweeps only (`junctions/<junction>`), with no map and no grid.
   - Record any manual overrides in the sample's `judgements.yaml` and rerun `identify.py`. Run checkpoint 1's `Verify:` checks before showing it. Show all figures and verification rows of checkpoint 1 together, then ask "What do you see in these?" and save the answer in `decision-frames/log.md`. When the user confirms the junction types, approve the map, grid, and doubtful sweeps in one `draft.py approve` call (repeated `--figure`). A figure already drawn is redrawn on every rerun, so it follows the latest calls.
2. **Checkpoint 2 (values):** only after checkpoint 1 is approved, run the planned `extract`, `overlay`, and `fit` figures together, run checkpoint 2's `Verify:` checks before showing it, show them together, ask "What do you see in these?", and approve them in one `draft.py approve` call (repeated `--figure`). The `dc_iv.py` files command also draws `dc-iv-method` (crossbar only): include it in that call, or do not run that command.
3. **Checkpoint 3 (`comparisons`):** run internal and external comparisons per `frame-analysis.md`, fill `## 4. Comparisons` in the result card, approve any comparison figure, and ask "What do you see in these?".
4. If any junction type changes after approval, make a new version of checkpoint 1 and of every value, table, and figure in checkpoint 2 that follows from them.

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

Before the first run, write three files. `samples/ex1/device.yaml` (paths are relative to it; `configuration` and `crossbar` come from `decision-frames/samples.yaml`; the other keys are in [identify.md](pre-analysis/identify.md)):

```yaml
data:
  samples: ../../../../../decision-frames/samples.yaml
  sample: ex1
  junction: 'r(\d+)-c(\d+)'
  profile: ../../../../../data/profiles/<profile>.yaml    # the project's frozen copy
  inputs: inputs.yaml
  root: ../../../../..
  judgements: judgements.yaml    # this sample's calls
figure:
  junctions: []    # crossbar: doubtful junctions get a sweep figure; a single sample always gets its sweeps
```

`samples/ex1/inputs.yaml` lists every raw file under `raw_files:` (paths from the project root, `data/raw/...`). `samples/ex1/judgements.yaml` starts as `{}` and holds the user's calls for that sample. A figure made at the unit level (extract, overlay, fit) also needs `$UNIT/inputs.yaml`, listing the raw files it reads.

Run the copies from the project root with `-B` so Python writes no bytecode. The first command draws checkpoint 1 (`crossbar`: map and grid; `single`: sweeps). For a doubtful crossbar junction, run it again with `--junctions <ids>` or list them in `figure.junctions`. The other two draw checkpoint 2 figures after checkpoint 1 is approved:

```bash
python3 -B "$UNIT/scripts/identify.py" --config "$UNIT/samples/ex1/device.yaml" --out "$UNIT/samples/ex1"
python3 -B "$UNIT/scripts/dc_iv.py" data/raw/<files>.txt --out "$UNIT/samples/ex1" \
  --config "$UNIT/samples/ex1/device.yaml"
python3 -B "$UNIT/scripts/dc_iv.py" extract "$UNIT/groups.yaml" --out "$UNIT" --read 0.2 \
  --config "$UNIT/samples/ex1/device.yaml"    # groups.yaml: see analysis/analysis.md; with several groups each names its judgements
```

Every `dc_iv.py` subcommand (`extract`, `overlay`, `fit`, `compare`) needs `--config`: the copies have no bundled data profile. When `figure.preset` is not set in `device.yaml` or `--preset`, `identify.py` uses the copied `nature-single.yaml`.

Note: `identify.py --selftest`, `crossbar.py`, and `dc_iv.py --selftest` read `example/profile.yaml` when run inside the plugin. Do not copy `example/` into `<unit>/scripts/`.
