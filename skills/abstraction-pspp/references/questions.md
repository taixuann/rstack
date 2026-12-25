# Question list

Pick the ones the research question needs. Add the user's own as they come.

## First meeting (section A of frame 0)

Ask yourself first: write your guess, then take the gaps to whoever has the answer. Say them in your own words. What to change (pre, main, post) comes later, with the directions.

| # | Question | Who answers |
|---|---|---|
| 1 | What is the research question, why does it matter, and who asked it? | who asked (write the name) |
| 2 | Is it something new, better performance or scale-up? Which performance or property, compared with what? What do you expect from this project? | supervisor first, then you |
| 3 | Which layer is main and which support it, and what do we care about in each? | both |
| 4 | How long do we work on this, and what should we have by then? | supervisor |
| Optional | Which earlier work or paper do we continue from? | supervisor |

Do not ask what result is enough: results cannot be known in advance. Ask about time and what should exist by then, and revise as results come.

Results are not fixed in advance. Alon (2009) describes research as leaving the straight path from question to answer and often ending at a better problem. Whitesides (2004) writes the paper outline at the start and keeps rewriting it as the plan.

## Your own idea (no supervisor yet)

Ask these first, then the first-meeting list above.

1. What did you see or read that started it?
2. What is new, and why is it important? New but unimportant: ask why nobody did it.
3. What do you already know, and what is missing?
4. What is the cheapest first look?

## Processing
- Supporting-layer compatibility: which forms, grades, or subtypes of the material or lower-layer part exist, and what are their compatibility, advantages, and limitations under this layer's processing (target quality, failure risks) and use conditions?
- Which route makes it: wet or dry, bottom-up or top-down?
- How do we control it precisely? For each stage: target (thickness, geometry), knob, how it is checked, spread between samples.
- Pre (optional): does the substrate already come patterned? What if the pattern changes?
- Main: what sets the thickness and the geometry?
- Post (optional): is anything changed after making it? What if it is done another way, or not at all?

## Structure
- Does this device operate mostly on its own (internal environment), or is it coupled to an external environment / target (and which one)?
- If coupled, what minimal structure and properties of the external target matter, and how do they interact with the device's structure and properties (interface mechanism and confounders)?
- Chemical: what is it made of, how is it bonded?
- Physical: thickness, roughness, order, defects; for a device, the stack, the interfaces and the geometry.
- Basic check: optical microscopy, AFM, FTIR, Raman.
- Advanced, only for a named question: XPS, UPS, NMR and others.
- Which of these change when the processing changes?

## Properties
- Which category does the question need (electrical, electrochemical, ionic, optical, mechanical, thermal)?
- Which change in structure should change it?
- Basic or advanced: to be split per category later.

## Performance
- What must this layer do? It depends on the kind of device. A memristor: switching voltage, on/off ratio, retention or relaxation time, endurance, yield. A sensor: sensitivity, selectivity, detection limit, response time.
- How many samples, and what spread, before a difference counts?
- Compared with what?

## For the supervisor
- What would make us stop or change direction?
- What is out of scope? Is pre or post processing in scope?
- How many samples and how much material can we afford?

## After data
- What are the numbers and their errors, and did the fit pass its check?
- Internal comparison: against what of our own?
- External comparison: against which paper, under which conditions?
- Which rival is ruled out, and which is still open?
- What is the next hypothesis or question, and what decides it?

## Open in the model

- **Hypothesis = Frame-Transition Engine (`[user]` `2026-12-22`, queued for `v4`):** Only create a new Frame at a real **Hypothesis + Decision** turning point (dates group inside frames). Nodes show *what* you ran/found; **Hypotheses & real forks (`chosen / rejected / testing / parked`) stay on the *frame*** — keeping the main canvas clean.
- **2-Lane Characterization → Hypothesis Pipeline (`[user]` `2026-12-22`, queued for `v4`):** From raw data: **(1) Raw Overlay** (internal A-vs-B / cycle / device check + external *trend* shape) AND **(2) Quant. Analysis** (`3B` gate: model/equation, fit verification, extracted numbers ± error → internal Δ + external quantitative benchmark). Both lanes + comparison combine into a **Qualitative Decision → Next Hypothesis**.
- **Cross-Cutting Statistics (`[user]` `2026-12-22`, queued for `v4`):** Statistics is NOT one isolated box — it sits inside **Experimental Design** (sample count `n`, batch/device spread before deciding/pivoting) AND inside **`Performance ★`** (yield, `D2D / S2S / B2B` CDFs, ratio histograms, `SE / SD / 95% CI`).
- **Universal Project-Opening Sequence (`[user]` `2026-12-21`, queued for `v4`):** Trace down supporting layers → **`Q1`** base fab control & verify + **`Q2`** added-factor control → **`★`** basic `Structure` (Dimensions/Surface via `AFM+OM`; Composition/Identity via `Raman` cheap → `XPS` direct) + **`○`** Future Levers → **`≥1`** Property domain matching physical principle.
- `[?]` Map **`Device` (`L2`)** solid-state characterization tools & headline `Performance` metrics in a matching companion section.
- `[?]` Decide where **coupled/environmental** tests (`T`-dep, `RH`, `D₂O` isotope, gas) sit cleanly (`Controlled Environment` axis vs. `Properties` branch).
- `[?]` Add **Statistical / Reproducibility** parameters (`n`, `SD/CI`, `c2c / d2d / s2s / b2b`) explicitly as a cross-cutting reliability gate.
