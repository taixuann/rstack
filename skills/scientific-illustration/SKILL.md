---
name: scientific-illustration
description: "Creates publication-grade conceptual scientific illustrations, schematics and procedure logic diagrams (NOT data plots) using a config-driven, 3-style pipeline (`clay` Soft Matte 3D, `cad-line` Hybrid 3D + Freestyle Edge Lines, `flat-vector` Axonometric SVG) backed by a single `materials.yaml` library, constraint-snapped `BoxBounds` components, flexible 2D/2.5D/3D camera modes, landmark-pinned orthogonal annotations, and an interactive `docs/illustrations/<slug>/` viewer wired conditionally into the rstack dashboard. Exports SVG, vector PDF, and 300/600 DPI PNG + grayscale QA proof."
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

## Workflow

1. Read `references/rules.md` and the example's folder.
2. Copy the example into the figure's folder and edit it. Every figure is one script that rebuilds it: `<destination>/illustration/<figure>/` (`slides/illustration/…`, `docs/writing/<piece>/illustration/…`; `docs/illustrations/` with no destination). Figures that already exist stay where they are.
3. Build, run the script's checks, then **open the PNG and look at it** at the size it will be seen.
4. Say what was checked, against which source, and what is assumed.

`python3 examples/check.py` rebuilds every example and runs their checks; run it after changing anything under `examples/`. Molecules need `rdkit`, lattices `ase`, schematics `schemdraw`.
