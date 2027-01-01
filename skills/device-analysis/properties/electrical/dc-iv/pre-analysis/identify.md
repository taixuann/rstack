# DC I-V pre-analysis: identify

What each cycle, junction and device is, before anything is analysed. The types and the rules are in [classification.md](../../classification.md); this page is how they are applied to the files.

## In: what a run needs

A run is **one device** (one sample). `identify.py` is a command-line tool; its two inputs are said plainly in the device's config (`device.yaml`): **which files** and **which configuration**.

| What | Key | Holds |
|---|---|---|
| Configuration | `configuration` | `crossbar` (two-terminal): grid, map and each junction's sweeps. `single` (any other two-terminal layout): each junction's sweeps only |
| The crossbar | `crossbar.rows`, `crossbar.cols`, `data.junction` | the size as made, and how a file name gives row and column |
| The files | `data.inputs` | file names: a list of paths or globs, or a YAML file of them (`analysis-control`'s `inputs.yaml` works), relative to `data.root` |
| How to read them | `data.profile` | a **`data-control` profile**: columns of quantity `voltage`, `current`, `time`, and the metadata of the current limit and the programmed voltages |

```yaml
# analysis/properties/dc-iv/samples/<sample-id>/device.yaml: paths are relative to this file
configuration: crossbar
crossbar: {rows: 6, cols: 6}
data:
  junction: 'r(\d+)-c(\d+)'
  profile: ../../../../../data/profiles/keithley-2400--usth-amsn_v2.yaml    # the project's frozen copy
  inputs: inputs.yaml
  root: ../../../../..        # where the paths in inputs.yaml start: the project
  judgements: ../../judgements.yaml
figure:
  preset: ../../../../../presets/PAPER.yaml
```

A new instrument needs no code: make its profile with `data-control`'s profile creator (`/rstack:data-control`). If it names the current-limit or programmed-voltage metadata differently, set `data.limit` or `data.programmed`. One file holds one cycle.

## Steps

1. Check that the device was measured with the fixed settings of the pathway ([electrical.md](../../electrical.md), step 1). Say which settings differ.
2. If the instrument has no profile yet, make one (`data-control`). Write the device's config and run `identify.py`. Each cycle gets a type, each junction the type of its steady behaviour, the device its counts.
3. **Look at the grid** for the whole device, then open a junction's own file for any you doubt.
4. Where you disagree, write it in the judgements file (`{junction: {cycle number|all|auto type or family: type}}`; the families `Mem` and `MJ` may be given, and the rule then splits them) and run again. The user's call wins and is recorded as theirs.
5. Done when the user accepts the types. Only then go on to [analysis](../analysis/analysis.md).

```bash
python3 identify.py --config device.yaml --out analysis/properties/dc-iv/samples/<sample-id> --preset <project preset.yaml>
python3 identify.py <files> --out UNIT --profile P.yaml --configuration single   # without a config
python3 identify.py --config device.yaml --out UNIT --scale log       # |I|; or linear (default), or both
python3 identify.py --config device.yaml --out UNIT --plots grid map    # any of grid, map, junctions
python3 identify.py --config device.yaml --out UNIT --junctions r2-c2 r5-c1   # only these get their own figure
python3 identify.py --selftest
(cd example && python3 ../identify.py --config device.yaml --out /tmp/dc-example)
```

## Figures

Every figure is drawn with figrecipe under a figure preset (`figure.preset` in the config, or `--preset`; default: the bundled `nature-single`). The preset sets fonts, spines, ticks and line widths; `identify.yaml` only sets the size of a cell. The preset used is copied to `config/`, and each figure keeps its recipe (`.yaml`) beside the PDF. All show the raw current as measured: nothing is smoothed or derived.

`figure.scale` (`--scale`) switches the current axis: `linear` (signed), `log` (`|I|`) or `both`. The log figures have `-log` in their name.

## Settings

Every threshold, colour and size is in [identify.yaml](identify.yaml): the rules of [classification.md](../../classification.md), the type colours and the figure layout. The device's config overrides any of them, with the same sections and keys; an unknown key stops the run. Record the config with the run.

## Out

| File | Holds |
|---|---|
| `figures/dc-junction-grid.pdf` | the whole crossbar: every cycle of each junction overlaid at its row and column, each cell on its own scale |
| `figures/dc-junction-map.pdf` | one square per junction, coloured by type |
| `figures/junctions/<junction>.pdf` | every cycle of one junction on its own panel in the order measured, red going out and blue coming back, titled with its sweep number, range and type (`tables/dc-sweep-types.csv` gives the file of each) |
| `tables/dc-sweep-types.csv` | each cycle: type, who judged it, hysteresis ratio, `Vth`, file |
| `tables/dc-junction-types.csv` | each junction: type, cycles, steady run, shares |
| `tables/dc-device-type.csv` | the device: its type and the count of every junction type |
| `tables/dc-files-<type>.txt` | the files that go on to the analysis, one list per type |

A crossbar device always gets both the grid and the map ([crossbar.py](crossbar.py) draws them).

## Reading the figures

Above each grid cell: the junction, its type and how many of its cycles are in the steady run. A line has the colour of its set voltage; with `figure.color_by: type` it has the colour of its cycle's type and the frame that of the junction. The log grid shows the ten-times rule, one decade between the way out and the way back. Look first at junctions with a short run, then open their own figure; a high-current cycle typed `MJ` after a switching cycle may be an ON state still held.
