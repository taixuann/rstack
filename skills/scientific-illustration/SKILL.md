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

Conceptual figures and mechanism schematics explain **how a system is built or works** — never measured data plots (use `figures` for measured data). Every figure has its own folder with its builder and renders. An **illustration** looks like the real object; a **schematic** or logic diagram shows symbols, boxes and arrows. Neither ever carries a data curve or an invented waveform: plots come from `figures`, from real data.

## Two axes

Say both before drawing.

- **Layer:** material, device or circuit.
- **Shows:** structure (what it is) or processing (how it is made or put together). Order of steps and data handling are logic diagrams, not illustrations.

**Chemical and crystal structures:** `references/chemical-structures.md` (2D skeletal first).

**Examples:** `examples/material-structure` (molecules and lattices), `examples/device-structure` (3D, three styles), `examples/circuit-structure` (block diagram, schematic, netlist), `examples/circuit-processing` (assembly), and `assets/procedure_diagram.py` for a procedure logic diagram. The other cells have no example yet: say so, and do not improvise a weaker picture where the user already has a figure script; copy that script.

Diagrams these rules do not cover (sequence, state, tree, timeline, quadrant and more) use the bundled `vendor/diagram-design/SKILL.md` (MIT, Cathryn Lavery), with no highlight nobody asked for.

## Step illustrations

One kind for every layer: material processing, device fabrication, circuit assembly. It draws the real objects in 3D, step by step; it is not an exploded view (what the parts are) nor a procedure logic diagram (boxes and stars). Build it on `examples/steps.py`, which keeps these rules:

- Every step is anchored on the centre of its base object, and all centres of a row share one axis.
- Arrows run on that axis, of one length, with the same gap on both sides.
- An object is labelled in the step where it first appears, not again.
- Step titles are bold, `1. Bare pad`. No notes under the figure.

Circuit figures: `references/circuit-figures.md`.

## Structure figures

**Draw in 3D unless the view needs to be flat.** Both 2D and 3D are fine; 3D comes first.

| View | Answers | Usually |
|---|---|---|
| Assembled | how the parts connect | 3D |
| Exploded | which layers or parts there are, and their order | 3D |
| Top view | layout, spacing, dimensions | 2D |
| Cross-section | contact and thickness at one place | 2D |

- The caption or a label names the layer being drawn.
- Draw each thing by its nature: a solid film is a slab; a lattice or 2D material is atoms with bonds; a filament is a cluster of particles; a wire is a line that ends on terminals.
- Draw nothing that is not there; mark what is not confirmed `to confirm`.
- In device and circuit figures every connection touches: electrodes, traces, pads, wires. Nothing floats.
- Say `not to scale` when thicknesses or sizes are not in proportion.

## Figure types

Pick the type from the question the figure answers, then follow its rules. Callers (slides, reports, papers) only name the type.

| Type | Answers | Rules |
|---|---|---|
| Structure schematic | what is it? (stack, geometry, one component or an exploded view) | the sections below |
| Connection schematic | what connects to what? (boards, instruments, leads) | *Wiring Schematics* below |
| Procedure logic diagram | what is done, in what order? | `references/procedure-logic.md` |
| Analysis logic diagram | how does raw data become the final information? | `references/analysis-logic.md` |

The styles, camera modes and project folder below apply to the two schematic types.

## 3 Switchable Styles (Set in `illustration.yaml`)

| Style ID | Visual Signature | Engine | Typical Venue Fit |
|---|---|---|---|
| **`clay`** | Soft Matte / Clay 3D: high-roughness satin/matte shading, crevice AO, **noise-free alpha-tinted glass** (zero Cycles grain, zero mirror glare) | `blender_kit.py` → `sci_illus.py` | *Nature*, *Nat. Nanotechnol.*, *Nat. Commun.* |
| **`cad-line`** *(recommended default)* | Hybrid Matte 3D + **per-material darker hue-matched Freestyle borderlines** (`svg.stroke` from `materials.yaml`: blue→dark blue, gold→bronze, violet→deep purple, rose→crimson; auto-skipped on `atomic_cluster` & `bond_stick`) | `blender_kit.py` (Freestyle) → `sci_illus.py` | *Science*, *Sci. Adv.*, *Adv. Mater.*, *Nat. Biomed. Eng.* |
| **`flat-vector`** | Pure axonometric/2D vector geometry with flat shaded faces and uniform strokes (zero raster noise, 100% Illustrator-editable) | `sci_illus.py` | *Nature Electronics*, *IEEE*, Typst/Illustrator |

## Camera & Projection Modes

Pick explicitly in `illustration.yaml` (`camera.mode`):
- **`ortho-front` / `ortho-top` (2D Orthographic):** Zero foreshortening — atomic cross-sections, planar slabs, aligned strips (e.g., Milano Fig. 6a–c).
- **`ortho-iso` (2.5D Isometric Orthographic, default):** Parallel edges with crisp depth and zero distortion — 1T1R cells, exploded stacks, 2D FETs.
- **`persp-34` (3D Telephoto Perspective, `lens >= 45 mm`):** Natural depth for hero bio-tissue/curved-mesh scenes.

## Where figures live

Every figure has its own folder, next to the thing that shows it: `<destination>/illustration/<figure>/`, for example `slides/illustration/eis-protocol/` or `docs/writing/<piece>/illustration/patch-stack/`. With no destination yet, use `docs/illustrations/<figure>/`. The folder holds the builder and its renders; a schematic also has `illustration.yaml`. Existing figures stay where they are unless the user asks to move them.

## Standard Project Folder (one figure)

```text
<destination>/illustration/<slug>/
├── illustration.yaml                # Declarative config: styles, camera, canvas (mm), geometry, materials
├── build_<slug>.py                  # Constraint-snapped builder deriving shared BoxBounds once
├── renders/<style>/<slug>.{svg,pdf,png,_gray.png}
└── <slug>.html                      # Standalone interactive viewer (built by scripts/build_viewer.py)
```

The rstack project dashboard (`dashboard/rstack.html`) **automatically shows an `Illustrations` tab only when at least one folder under `docs/` or `decision-frames/` in an `illustration/` (or `docs/illustrations/`) folder has an `illustration.yaml`**. Opening any card launches its interactive `<slug>.html` viewer to toggle **`clay` / `cad-line` / `flat-vector`**, **Color vs Grayscale QA**, **Single vs Compare All**, inspect materials & YAML, and open `.svg`/`.pdf`/`.png`.

## Standard Workflow

1. **Write `illustration.yaml`:** Choose journal width preset (`mm`), `styles`, `default_style`, `camera.mode`, `geometry` parameters, and `materials` keys from `scripts/materials.yaml`.
2. **Compute shared `BoxBounds` constraints once:** Derive child components from parent edges (`gate` & `mos2` from `drain.x1 .. source.x0`, `filament` base from `drain.z1`, real bond cylinders via `add_bond_cylinders`). Never hardcode independent overlapping offsets.
3. **Overlay consistent vector annotations:** Use `ortho_callout_rich()` (orthogonal H/V elbows only, margin-aligned columns, neutral dark ink `#0F172A`, contact dots on every electrical terminal including ground, native `baseline-shift="sub"`/`"super"` for formulas).
4. **Render, export & generate viewer:** Run your builder + `scripts/export_illustration.py --dpi 300 --grayscale` + `scripts/build_viewer.py <figure folder>`.
5. **Visually inspect ALL styles + grayscale proof** at print scale before accepting.

## Wiring Schematics (boards, instruments, leads)

`flat-vector`, with these on top of the rules above:

- One font (`Arial`), one size per label role, neutral ink (`#0F172A` names, `#475569` notes). No coloured headings.
- No boxes or pills around annotation text: labels sit in white space, and colour belongs to hardware and wires.
- Draw a real board or instrument from its own reference: outline, mounting holes, silkscreen, IC orientation, header pitch, pin labels (rotate them vertically where pins are close).
- Route every wire hole to hole and never across a board. Check each connection against the datasheet or hookup guide, and each wire's label against the terminal it reaches. Say which source you checked.

## Non-Negotiable Rules (see `references/anti-patterns.md`)

- **DO NOT** hardcode drifted offsets — derive every contacting component from shared `BoxBounds`.
- **DO NOT** use Cycles refractive glass (`transmission > 0, IOR > 1`) on conceptual boxes (creates grain); use `materials.yaml` noise-free alpha glass.
- **DO NOT** draw floating unconnected crystal atoms when representing covalent 2D lattices (MoS₂, graphene, h-BN) — add bond cylinders.
- **DO NOT** slash diagonal leader lines across active channels or let text blend into 3D/colored components (margin-align orthogonally, or enable `halo=True`).
- **DO NOT** use `dy`-hacked `<tspan>` subscripts/superscripts (`rsvg-convert`/Pango swallows adjacent spaces); `sci_illus.py` uses native `baseline-shift="sub"`/`"super"`.
- **DO NOT** fabricate micrographs or plot measured experimental data here (use `figures`).

## Reference Library

- `scripts/materials.yaml` — single machine-readable source of truth (3 styles + 27+ scientific materials with PBR + SVG tokens).
- `references/material-palettes.md` — full catalog of metals, oxides, dielectrics, 2D layers, polymers, bio-tissue, and atomic clusters.
- `references/design-tokens.md` — journal canvas presets (`mm`), camera presets, typography scale (`pt`), and orthogonal callout rules.
- `references/anti-patterns.md` — hard "What NOT to Do" checklist.
- `references/qa-rubric.md` — visual, monochrome, and export verification gates.
