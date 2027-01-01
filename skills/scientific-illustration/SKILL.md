---
name: scientific-illustration
description: "Creates publication-grade conceptual scientific illustrations, schematics and procedure logic diagrams (NOT data plots) using a config-driven, 3-style pipeline (`clay` Soft Matte 3D, `cad-line` Hybrid 3D + Freestyle Edge Lines, `flat-vector` Axonometric SVG) backed by a single `materials.yaml` library, constraint-snapped `BoxBounds` components, flexible 2D/2.5D/3D camera modes, landmark-pinned orthogonal annotations, and an interactive `docs/illustrations/<slug>/` viewer wired conditionally into the rstack dashboard. Delivers vector PDF (SVG kept as the checked source file; PNG only on request or for Blender raster renders)."
summary: "Config-driven multi-style scientific illustrations: clay 3D, cad-line 3D+edges, and flat-vector SVG with interactive viewer."
category: core
role: workflow
allowed-tools: Read, Write, Edit, Bash, python
license: MIT
version: 2.0.0
author: taixuann
metadata:
  adapted-from: "Inspired by JLSteenwyk/iris (illustrate-science, MIT) landmark-coordinate and monochrome-QA principles"
---

# Scientific Illustration

Figures that explain **what a system is, how it is made, and how it is measured**. Never measured data: plots come from `figures`, from real data.

## Before drawing

Say three things: the **layer** (material, device, circuit), **what it shows**, and **where it will be seen** (slide, paper, report). Then pick one row. Callers name the row; its rules live here.

| It shows | Figure | Material | Device | Circuit | Example |
|---|---|---|---|---|---|
| What it is | structure | molecule, lattice | layer stack, layout | block diagram, schematic | `examples/material-structure`, `device-structure`, `circuit-structure` |
| What connects | wiring | | | boards, instruments, leads | rules only |
| How it is made | step illustration | processing | fabrication | assembly | `examples/steps.py` with `device-processing`, `circuit-processing` |
| What is done, in what order | procedure logic diagram | any layer | | | `assets/procedure_diagram.py` |
| How raw data becomes a result | analysis logic diagram | any layer | | | rules only |
| What a frame measures, computes and compares | goal and overview | any layer | | | `../scientific-slides/assets/frame-setup/overview_diagram.py` (edit its YAML only) |

"Rules only": no example yet. Say so, and never improvise a weaker picture where the user already has a figure script: copy that script.

Not covered here (mechanism figures, context pictures): say so before drawing one. Other diagram kinds (sequence, state, tree, timeline, quadrant) use `vendor/diagram-design/SKILL.md` (MIT, Cathryn Lavery).

## Read

| For | File |
|---|---|
| Do and do not, common and per figure type | `references/rules.md` (read every time) |
| Molecules, crystals, the correctness check | `references/chemical-structures.md` |
| Block diagram, schematic, netlist | `references/circuit-figures.md` |
| Procedure / analysis logic | `references/procedure-logic.md`, `references/analysis-logic.md` |
| 3D with three styles, Blender | `references/styles-3d.md` |

## Look and content are files

| | Where | Holds |
|---|---|---|
| Look | `themes/<name>.yaml` | fonts, colours, materials, line widths, spacing, smallest text, width where seen |
| Content | `<script>.yaml` beside each figure script | names, layers, steps, pins, structures, positions |

A deck with `slide-theme: minimal` gets the figure theme of the same name; `--theme <name>` or `theme:` in the figure's YAML overrides it. Add a theme as `themes/<name>.yaml` with `extends: default` and only what differs; a misspelt setting stops the build. A new look or content change edits YAML; only a new shape needs code. 2D skeletal formulae keep the ACS settings in every theme. The three-style 3D example keeps its own `illustration.yaml` and `materials.yaml`.

## Workflow

1. Read `references/rules.md` and the example's folder.
2. `python3 scripts/fig.py new examples/<folder>/<script>.py <destination>/illustration/<figure>` (`slides/illustration/…`, `docs/writing/<piece>/illustration/…`; `docs/illustrations/` with no destination). Figures that already exist stay where they are.
3. Edit the YAML, then run the script (`python3 <script>.py <out>`). It stops on text over text, a line through text, a wire through a box, text outside the figure, text too small once placed, or a failed science check (structure, netlist). Set `target_width_mm` to where it will be seen.
4. **Open the PDF and look at it** (render a temporary preview if needed; export PNG only when the user asks): the checks do not judge layout, and they miss text over a filled shape and curved lines.
5. Say what was checked, against which source, and what is assumed.

`python3 examples/check.py` rebuilds every example and tests the layout check itself; run it after changing anything here. Molecules need `rdkit`, lattices `ase`, schematics `schemdraw`.
