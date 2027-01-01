# Three-style 3D schematics

For a structure figure that needs shading or several looks (journal hero figure, `examples/device-structure`). Needs Blender for `clay` and `cad-line`; `flat-vector` does not. Simpler figures (steps, lattices, blocks) are plain SVG and need none of this.

## 3 Switchable Styles (Set in `illustration.yaml`)

| Style ID | Visual Signature | Engine | Typical Venue Fit |
|---|---|---|---|
| **`clay`** | Soft Matte / Clay 3D: high-roughness satin/matte shading, crevice AO, **noise-free alpha-tinted glass** (zero Cycles grain, zero mirror glare) | `blender_kit.py` → `sci_illus.py` | *Nature*, *Nat. Nanotechnol.*, *Nat. Commun.* |
| **`cad-line`** *(recommended default)* | Hybrid Matte 3D + **per-material darker hue-matched Freestyle borderlines** (`svg.stroke` from `materials.yaml`: blue→dark blue, gold→bronze, violet→deep purple, rose→crimson; auto-skipped on `atomic_cluster` & `bond_stick`) | `blender_kit.py` (Freestyle) → `sci_illus.py` | *Science*, *Sci. Adv.*, *Adv. Mater.*, *Nat. Biomed. Eng.* |
| **`flat-vector`** | Pure axonometric/2D vector geometry with flat shaded faces and uniform strokes (zero raster noise, 100% Illustrator-editable) | `sci_illus.py` | *Nature Electronics*, *IEEE*, Typst/Illustrator |

## Camera & Projection Modes

Pick explicitly in `illustration.yaml` (`camera.mode`):
- **`ortho-front` / `ortho-top` (2D Orthographic):** Zero foreshortening — atomic cross-sections, planar slabs, aligned strips.
- **`ortho-iso` (2.5D Isometric Orthographic, default):** Parallel edges with crisp depth and zero distortion — 1T1R cells, exploded stacks, 2D FETs.
- **`persp-34` (3D Telephoto Perspective, `lens >= 45 mm`):** Natural depth for hero bio-tissue/curved-mesh scenes.

## Project folder

```text
<destination>/illustration/<slug>/
├── illustration.yaml                # Declarative config: styles, camera, canvas (mm), geometry, materials
├── build_<slug>.py                  # Constraint-snapped builder deriving shared BoxBounds once
├── renders/<style>/<slug>.{svg,pdf}  # SVG is source; PDF is deliverable (PNG only on request; Blender raw renders stay PNG)
└── <slug>.html                      # Standalone interactive viewer (built by scripts/build_viewer.py)
```

The rstack project dashboard (`dashboard/rstack.html`) **automatically shows an `Illustrations` tab only when at least one folder under `docs/` or `decision-frames/` in an `illustration/` (or `docs/illustrations/`) folder has an `illustration.yaml`**. Opening any card launches its interactive `<slug>.html` viewer to toggle **`clay` / `cad-line` / `flat-vector`**, **Single vs Compare All**, inspect materials & YAML, and open `.pdf`/`.svg` (and `.png` if generated).

## Standard Workflow

1. **Write `illustration.yaml`:** Choose journal width preset (`mm`), `styles`, `default_style`, `camera.mode`, `geometry` parameters, and `materials` keys from `scripts/materials.yaml`.
2. **Compute shared `BoxBounds` constraints once:** Derive child components from parent edges (`gate` & `mos2` from `drain.x1 .. source.x0`, `filament` base from `drain.z1`, real bond cylinders via `add_bond_cylinders`). Never hardcode independent overlapping offsets.
3. **Overlay consistent vector annotations:** Use `ortho_callout_rich()` (orthogonal H/V elbows only, margin-aligned columns, neutral dark ink `#0F172A`, contact dots on every electrical terminal including ground, native `baseline-shift="sub"`/`"super"` for formulas).
4. **Render, export & generate viewer:** Run your builder + `scripts/export_illustration.py` (writes PDF; add `--png --grayscale` only if the user asks) + `scripts/build_viewer.py <figure folder>`.
5. **Visually inspect ALL styles + grayscale proof** at print scale before accepting.


`scripts/check_geometry.py` knows only the transistor layout of the example (boxes named `drain`, `source`, `gate`, `mos2`): on any other figure it passes without checking anything. Do not report it as a check there.

Read also `anti-patterns.md`, `design-tokens.md`, `material-palettes.md` and `qa-rubric.md`.
