# Starting questions

`init_project.py --frames` writes each row as one file. Rewrite them around the research question, samples, and environment defined in `docs/understanding/README.md`.

Two sections, anchored at the main layer: **A** keeps pure physical/process reasoning free of characterization; **B** is the only place for measurement tools, protocols, controls, and hypotheses.

> **Scope:** This `A1–A4` / `B1–B4` + 2 topic notes (`environment`, `external-comparison`) layout is the **`main_layer: device` (`L2 device <-> L1 material`) profile**, distilled from one device project.
> **`L2 device <-> L3 circuit` coupling** and **`main_layer: circuit` (`L3`)** profiles are **not yet drafted or validated** — test and extend it when a circuit-heavy project arrives rather than assuming it covers `L3` as-is.

## A. Basic / General Knowledge

Pure physical and process reasoning — no characterization tools mixed in.

| ID | Layer | PSPP | Question |
|---|---|---|---|
| A1 | L2 device | Processing | How is it made? Full fabrication route (dry/wet, top-down/bottom-up, Pre / Main / Post), substrate/variants x processing compatibility, technique-specific trade-offs/failure traps, and internal fabrication interfaces. Route open Pre/Main/Post decisions straight to `decision-frames/slides/outline.md` §5. (No operational material properties or benchmark families mixed in.) |
| A2 | L2 device | Structure & Properties | What is each subject and how does it behave on its own? Higher-layer-focused S + P of lower-layer materials (plus benchmark families), main-layer device (S + P + `L2<->L3` boundary), and external target (S + P, if coupled). |
| A3 | L2 device | Mechanism | Why do they behave that way together? Interaction/interference between S + P across layers and subjects (internal x external), signal/transduction path, and back-propagation of lower-layer materials onto interaction/internal/external. Link external category comparison (`docs/understanding/external-comparison-<topic>.md`) rather than crowding A3. |
| A4 | L2 device | Performance | Concept-level only (no measurement protocol yet): what does "good" mean for the main-layer device, and how do A1-A3 govern each performance dimension? Link `docs/understanding/external-comparison-<topic>.md` for typical competing-category ranges; keep protocols and pass/fail criteria in B3. |

## B. Characterization & Hypotheses

Only here discuss lab measurements, protocols, safety limits, controls, and hypotheses.

| ID | Layer | PSPP | Question |
|---|---|---|---|
| B1 | L2 device | Structure | Which lab tools verify each structural feature, layer, and interface? |
| B2 | L2 device | Properties | What measurement protocol, safety limits, and confounders govern each property test? |
| B3 | L2 device | Performance | Which performance metrics compare against the benchmark, with what failure modes and pass/fail criteria? |
| B4 | L2 device | Hypotheses | Which gaps turn into controls in `decision-frames/samples.md` and `Question / Hypothesis / Rival / Wrong if` rows in `frame.md` §C? |
