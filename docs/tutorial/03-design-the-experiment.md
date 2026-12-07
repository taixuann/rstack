# Design the experiment

In the design phase you and the assistant write down what the lab has, what you will make and measure, and the exact steps. Nothing is made or measured here.

After the design is frozen, you log what you actually did against it. The log is the record of the real run.

## Steps

1. **Sketch the design first.** The assistant reads the report's `README.md`, especially its Objective. It runs `brainstorming` and `interrogate` with you to find missing parameters and weak assumptions before it looks anything up.
2. **Let it check what the lab already knows.** The assistant queries the project and the lab collection with `qmd` and saves the findings to `docs/inputs/<date>_inquiry_<experiment>-wiki.md`. Lab notes are labelled `[user]` or `[studies]`, never as published evidence. The procedure copies every value it needs from this file, so it stands alone at the bench.
3. **Fill the shared resources file.** `docs/reports/resources.md` is the general lab inventory. Tell the assistant which equipment, software, materials and chemicals you have. Anything short becomes a task. The file never holds report-specific beaker numbers or run labels. Its sections are listed below.
4. **List the samples.** Shared devices and library studies go in `docs/reports/samples.yaml`. Each report keeps its own `docs/reports/<question>/samples.yaml` with only its `r.[...]` remark patterns. No planned runs and no invented IDs.
5. **Write one procedure per experiment.** Each experiment gets a self-contained file, `procedure/<slug>.md`, with one `## E<n>` block per stage. Give the assistant the steps in order, the tolerance for each, and what counts as a pass or a failure. Say which analysis the data will need. That goes in the last block, so the analysis can be prepared before any data exists. A hardware or software setup report gets `method/design.md` instead.
6. **Attack the design.** The assistant runs `interrogate` on the design and `what-if-oracle` for failure modes and fallbacks. It plans the smallest end to end pilot first when one applies.
7. **Freeze and record.** The procedure is frozen. Later changes go in the log as deviations. The assistant logs the decision, creates the execution tasks, and asks whether to open a skeleton `analysis/<name>/` folder now.
8. **Log what you did.** After each bench session, tell the assistant what you did and on which date. It finds the report, the samples and the procedure steps involved. Anything you did not record stays `TODO: unknown`. It never copies numbers from the design as if they were measured.

## What the shared resources file holds

```text
# Resources
## Equipment & Software
### Equipment + Software (Coupled)     <e.g. a potentiostat and its control software>
### Equipment Only
### Software Only
## Materials, Tools & Consumables
## Raw Chemicals (as purchased)
## Standing Stock Solutions & Standard Reagents
## Characterization menu
## Safety and training
```

## What one procedure holds

The headings come from the procedure template.

```text
# Procedure
## E1: <name>
### 1. Objective and scope
### 2. Safety, pre-checks, and calibration
### 3. Materials, solutions, and instrument setup
### 4. Phase-structured procedure
### 5. Acceptance, failure criteria, and what to record
### 6. Data and analysis handoff
### 7. As-run log
```

## What the log holds

The log is one dated section per session, appended as work happens.

```text
# Log
## <YYYY-MM-DD> E1, <operator>
<samples used, actual values with units, instruments: yours>
<deviation: what changed, why, what it may affect>
```

Raw measurements never go in the log. They go in `data/raw/` in the next chapter. When an experiment ends, the assistant states which questions it answers and which stay open. You sign off.

## Files after this step

```text
docs/
├── inputs/
│   └── <date>_inquiry_<experiment>-wiki.md
└── reports/
    ├── resources.md
    ├── samples.yaml
    └── effect-of-protonation/              <question>
        ├── README.md
        ├── fundamental/
        ├── procedure/
        │   ├── protonation-condition-screening.md
        │   └── protonation-scanrate-kinetics.md
        ├── samples.yaml
        └── log.md
analysis/
└── <name>/                                 optional skeleton
```

The two procedure file names are real. Their content is not shown.

**Next** [Analyse](./04-analyse.md)

**Reference** [experimental-design](../../skills/research-mode/playbooks/experimental-design.md), [experiment-log](../../skills/research-mode/playbooks/experiment-log.md), [inquiry](../../skills/research-mode/playbooks/inquiry.md)
