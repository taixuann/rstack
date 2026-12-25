# Experimental design

What a design must cover so that it can answer the question. Sample size, randomisation and the written procedure belong to the `experimental-design` skill.

One design per frame (`design.md`), covering all its branches:

1. **Resources** first: what we really have.
2. **Procedure** with pre, main and post step, in `procedure/`. Branches may share one procedure.
3. **What varies**: `Sample | Changed (for example CV cycles) | Fixed`.
4. **Analysis**: the plan in `analysis.md`.

These steps are how the work is done; the processing stages are what is changed.

Plan from the question back; run forwards.

| Question | Compare | Number | Characterization | Processing route: what changes, what stays fixed | What this cannot prove |
|---|---|---|---|---|---|

Check before running:

- Each question has a comparison, with its control or blank.
- Each number has a tool, a model or equation, and a verification (`analysis.md`).
- One thing changes between the samples compared.
- Every custom setup has been checked against a known reference (`characterization.md`).
- The procedure makes the samples the characterization needs: substrate, size, number, order (destructive measurements last).
- The record says what to write down during the run: real settings, events, observations, changes from the plan.
- A supporting layer is shown to be made the same way again before the main layer depends on it.

## Experimental log

The procedure is the plan; the log is what actually happened in each run. Write down:

| Item | What |
|---|---|
| Environment | room or fixture, temperature, humidity; say what was not logged |
| Setup | the real wiring, settings and code version |
| Observations | what you saw: phenomena, events, repeats, changes from the plan |

The log is read together with the quantitative analysis to reach the qualitative analysis (`analysis.md`). How to keep it: the `experiment-log` playbook.

## Procedure steps

A procedure is written for fabrication, for characterization, or for both in one run. It has one pre, main and post: steps of the work, not processing stages (sample numbers still follow processing).

| Step | What it holds |
|---|---|
| Pre | what must be done before the result: cleaning, masking, loading, reference check, mounting, contact check |
| Main | what builds the sample, what gives the result, or both |
| Post | until the sample is removed, stored or handed on |

- Every procedure states its statistics before it runs: how many samples (between-sample spread) and how many repeats on each (within-sample spread), and what is reported (mean with SD, SE or CI). If n is not known yet, write `TODO: unknown`; with one sample, claim no spread. Choosing n: `statistical-power`.
- One procedure covers one study: it yields the data for both routes, raw-data view and quantitative analysis (`analysis.md`).
- It runs from the first pre step to the end of the last post step. No analysis or data processing; those belong to `analysis.md`.
- Mark each step that saves data: ★ measurement data, ☆ check data (pass or fail, not a result). A sample code or label is not data.
- To draw it: `scientific-illustration`, procedure logic diagram.
