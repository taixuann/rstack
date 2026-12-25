---
name: abstraction-pspp
description: Turns a research question into the list of questions to think about and to ask the supervisor, following Processing, Structure, Properties, Performance from the user's Unified Abstraction Model. Use when a new research question arrives, when writing the directions of a project or a decision frame, before a supervisor meeting, or when the user asks which questions to ask about a material, device, circuit or application.
---

# Abstraction PSPP

Ask; do not answer. The user thinks and writes the directions, hypotheses and rivals. Never fill them in, and never state a mechanism or an expected result for them.

## Processing and procedure

| | Processing | Procedure |
|---|---|---|
| What it is | what you change on purpose to get a different material or device | how you carry it out so the result can be trusted |
| In the research | a variable in the question | the same between samples |
| Pre step or stage | patterning, plasma treatment, surface activation | cleaning, polishing, weighing, making buffers |

Test: if changing it asks a new question about the material, it is processing. The same act can be either: plasma is processing when you vary it, procedure when it is a routine clean.

## Two kinds of tuning

| | Processing tuning | Characterization tuning |
|---|---|---|
| What changes | thickness, material or stack, pre or post step | technique, measurement settings, analysis model |
| What you get | a new sample | different information on the same sample |
| Tracked in | the sample list (`decision-frames/samples.md` in Frame 0; `docs/reports/samples.yaml` from the report phase) | the characterization questions (B1 structure, B2 properties, B3 performance) |

## Characterization table

One per characterization question:

`Technique | Target info | Raw -> Processing | Analysis / Model | Verification | Comparison (Int / Ext) | Time | Cost | Priority`

`Time` and `Cost` are relative (`low`, `med`, `high`); exact hours and fees stay `TODO: unknown` until confirmed. Priority by default: low time and cost is P1 (every sample), medium is P2 (samples that pass P1), high is P3 (representative samples and mechanism checks). If the question depends on a costlier technique, rank it higher and write why.

## Concepts

| Component | Meaning |
|---|---|
| Objective | novelty, improve performance, or scale-up |
| Level | five: material, device, circuit, architecture, system & application. Work on the first three; four and five are named and parked. One or more main, others supporting. Lower properties feed the next level's structure; higher performance targets limit the choices below |
| Processing | what is changed before testing: pre, main, post |
| Structure | what was formed |
| Properties | how it responds; for a device, how the output follows the input |
| Performance | how well it works; one per level |
| Mechanism | why structure gives these properties; inside every level |
| Characterization | the measurement that shows structure or properties |

## How it works

```
question -> processing -> structure -> properties -> performance
                             |             |
                             characterization -> raw data
                                        |
                 analysis (numbers, fit checked, errors)
                                        |
              internal comparison  +  external comparison
                                        |
        qualitative judgement -> decision -> next hypothesis or question
```

The basic order is processing, structure, properties, performance. You may measure a property right after processing (an electrical test first) and check the structure later; until then the explanation stays open.

## Principles

- A number means little alone. **Internal comparison**: your own A against B, control or blank, two tools, two times. **External comparison**: the literature under matched conditions; compare numbers where a standard exists, otherwise trends.
- Quantitative before a firm qualitative claim: a rough look, then numbers with errors, then judgement with rivals ruled out.
- Mechanism: name what you want to explain; take clues from the layer below, then this layer; write at least two rivals; run the test that rules one out; say how deep you need to go. Never fix a list of mechanisms in this skill.
- Change one thing at a time.
- Start with a cheap, broad check before going deep.
- A result that does not repeat is fixed and re-run. A real, repeated surprise reopens the question.
- The one diagram is timeless. Dates, order of work and mistakes go in the project log.

## Main and supporting layers

The main layer has performance. A supporting layer has performance only if the question gives it a job of its own. Checking that it can be made the same way again belongs to experimental design.

## Frames

Frame 0 builds the first literature review and understanding and ends with processing routes and the first questions. Each later frame holds several related questions; a decision closes it; a branch may stay open into the next frame. Literature review and understanding grow in every frame from what the arguments raise, in the same documents.

## Three things in every frame

| Part | Role | Read |
|---|---|---|
| Literature review | what others say; narrower each frame | `references/literature-review.md` |
| Understanding | what the user can explain | `references/understanding.md` |
| Experimental design | how the frame's questions get answered | `references/experimental-design.md` |

Mechanism is an interaction: the structure and properties of the supporting and main layers, and their interface, together explain what the main layer does. It is argued, not a fifth box.

## When to use what

1. **First talk about a new question** (no slides): give the short list in `references/questions.md`, "First meeting". Nothing longer.
2. **Writing directions:** find the objective and layers, then walk the main layer: `references/processing.md`, `references/structure.md`, `references/properties.md`, `references/performance.md`. A supporting layer only where the main layer depends on it. A direction is one route; directions differ by their processing.
For understanding questions, start from the sample list and its comparisons (`references/understanding.md`).

3. **Before an experiment:** `references/experimental-design.md`.
4. **After data:** `references/analysis.md`, then `references/arguments.md` for the next question.

`references/model.md` is the user's full model; read it when a case does not fit.

Output: at most one page. Each question is marked **ask supervisor**, **I know**, **read** or **test**.
