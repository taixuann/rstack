---
name: device-analysis
description: "Recorded data-processing methods for the device level, filed by PSPP layer: structure (AFM thickness and roughness) and electrical properties (junction types, the values of each type, and how DC I-V gives them), with scripts and examples. Use when processing such data, when planning how a value is obtained from raw data, when making the method figure or slide, or to record a newly agreed processing method."
license: MIT
compatibility: "Scripts need Python 3.11+, numpy, matplotlib, figrecipe, pymupdf, pillow, PyYAML and rsvg-convert."
metadata:
  sourcing: "rung 4 (write): the user's agreed processing, kept with the script that runs it"
---

# Device analysis

How raw data from a device becomes a value, agreed once and reused. Another level (material, circuit) gets its own skill. **Look here before planning or writing a processing script.** Where the run lives, how it is checked and locked is `analysis-control`.

**Skills first.** Run the scripts in this skill, copied into the analysis folder (`<unit>/scripts/`) so a locked result can be rerun. The `device-analysis` command-line tool (`device-analysis analyses list` names what it runs) is kept with no new features; use it only when the user asks.

Folders follow PSPP. Pick the layer and the property first, then the measurement.

| Layer | What | Values | Read |
|---|---|---|---|
| Structure | AFM | thickness (from step height), Sa, Sq | [structure/afm/method.md](structure/afm/method.md) |
| Properties | electrical (device level) | the pathway: DC I-V, classify, measure what the type needs, analyse | [properties/electrical/electrical.md](properties/electrical/electrical.md) |

Processing is a frame's samples table, not an analysis. There is no performance folder: a property file marks which values are performance.

**A two-terminal crossbar device is always shown twice:** the grid (every junction's curves at its row and column) and the map (one square per junction); the DC pre-analysis draws both.

## The shape of every analysis

**Pre:** decide what each sample or junction is, and list what goes on. **Main:** the three operations below. **Post:** set the results against other measurements, the sample conditions and the literature; the reading is the user's.

| Operation | Gives | Always shows |
|---|---|---|
| **Extract** | one number per unit (junction, spot, scan), then per group | every point, with median and spread, and n |
| **Overlay** | the curves themselves, per group | the middle curve with its spread band (or every curve), and n |
| **Fit** | model parameters: after extract (across groups), or alone on one representative curve | the points with their spread and the line; the interval and how it was made; on one curve, how the curve was chosen |

Never a bare mean or a bare line. Repeats on one unit are not independent: reduce them to one value first. One sample per condition gives no spread between samples; say so. A narrow interval does not show that a model fits: look at the line against the points. The group variable (thickness, temperature, humidity, compliance) changes one thing at a time.

## Use one

1. Read the method file. A method file may hold four sections: `Ask about the recording day`, `Figures`, `Check order`, and `Run from the analysis folder`. Ask the user for every choice it leaves open (for AFM: which region the tilt plane is fitted on).
2. Copy the method's scripts into `<unit>/scripts/` and run the copies into the analysis folder, in a draft. Declare its figures in `figures.yaml`.
3. A measurement with no row here: agree the processing with the user first, then record it.

Scripts read raw files through a `data-control` profile, not their own parser; a new instrument gets a profile there.

## Record a new or changed method

Only after the user agrees the processing. Follow [keep-method](../frame-mode/playbooks/keep-method.md) when capturing a method from a finished analysis. Edit this skill **in the rstack repository** (`playbook-control`), never in the installed plugin copy; other sessions get it after the plugin is updated.

1. `structure/<technique>/method.md` or `properties/<category>/<technique>/method.md`: the chain from raw data to each value, the choices the user makes, and how to run it (with the four sections above when recorded for frame analysis).
2. `<technique>.py` beside it: runs it, draws its method figure, and has a `--selftest` with known answers.
3. `example/` beside it: one raw file per kind of input. This repository is public: commit a real measurement only when the user says so. The self-test uses synthetic data.
4. A new property category gets `properties/<category>/<category>.md` (identify, values of each type, general analyses). A new technique or category gets a row in the table above.

Write only the general method. No project names, sample IDs or results.
