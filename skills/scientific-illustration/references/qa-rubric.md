# Visual & Technical QA Rubric

Run `export_illustration.py <figure.svg>` to write the deliverable vector `<figure>.pdf` (keeping `<figure>.svg` as the checked source). Pass `--png` / `--grayscale` only when the user asks for raster proofs.

## 1. Automated Structural Checks (`export_illustration.py`)
- [ ] Valid XML/SVG with physical `mm` `width`/`height` and matching `viewBox`.
- [ ] All `<text>` elements meet the `≥ 5.5 pt` printed font floor (no tiny unreadable subscripts/notes).
- [ ] Clean export of the deliverable vector `.pdf` (`.svg` kept as source; `.png` only when requested or for Blender raster renders).
- [ ] PDF page size matches target journal width (`mm`) within `±0.5 mm`.

## 2. Visual & Art-Direction Inspection (Color Proof)
- [ ] **Camera & framing:** Chosen projection (`ortho-front`, `ortho-iso`, or `persp-34`) matches the scientific story; zero unintended perspective distortion; clean `≥ 3 mm` margin on all sides; nothing clipped.
- [ ] **Zero-blend annotation contrast:** Every label, symbol, and arrow reads cleanly at a glance (`≥ 7:1` contrast); no text blends into dark/busy 3D spheres or colored regions.
- [ ] **Typography & color consistency:** One font family (`Arial`/`Helvetica`); consistent size hierarchy; proper spacing around `<sub>`/`<sup>`; neutral dark ink default or strict one-meaning semantic colors.
- [ ] **Component alignment:** Multi-panel baselines, panel letters (`a/b/c`), gutters, and callout columns align on an explicit grid; zero crossing leader lines.
- [ ] **Material & lighting fidelity (Track A):** Satin metals show clear face-to-face shading without blown highlights; translucent dielectrics reveal internal filaments/gates cleanly; atomic clusters show soft ambient occlusion with zero cartoon outlines.

## 3. Monochrome & Silhouette Proof (`<figure>_gray.png`)
- [ ] **Silhouette recognition without labels:** Covering the text, can a domain reader still identify every functional layer, electrode, channel, and mechanism?
- [ ] **Grayscale separability:** Distinct materials (e.g., active metal vs oxide matrix vs inert electrode vs passivating shell) remain distinguishable by luminance alone.
- [ ] **Scientific honesty:** No invented micrographs, no uncalibrated scale bars on conceptual drawings, no unverified data curves presented as measurements.
