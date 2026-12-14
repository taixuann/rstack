# Analyse

You check and seal the raw files, agree an analysis plan, then run one figure at a time. Every figure gets its own provenance folder, and nothing counts as accepted until you have seen it.

Accepted results are filed under the report folder from chapter 2. The assistant runs the scripts. You approve each step.

## Steps

1. **Seal the raw files.** Put the instrument files in `data/raw/<YYYY-MM-DD>/`. The assistant runs a dry run first and changes nothing. It reports counts and one or two typical old and new names. Approve the folder, and it applies the renames. Each move is hash-checked, and any mismatch rolls every move back. File contents never change. The folder is sealed with `.intake.log`. It then links the folder in the report's `log.md` and logs the decision.
2. **Plan the analysis.** The assistant interviews you and writes the plan. Tell it what the analysis decides, what you expect, and what would surprise you. The plan is not run until you approve it.
3. **Pick the inputs.** `inputs.yaml` is yours. List each file the analysis may use, with an `id`, a `path`, a `label` and a `legend`. It is the only place inputs are listed.
4. **Run one figure.** Each figure is one task. Tasks run in three groups. `Check` comes first, then `Main`, then `Verify`. The runner refuses a main run while a check task is open. It copies the inputs record, scripts, library, environment, log and outputs into one provenance folder for that run.
5. **Read the result.** The checks have two layers. The first tests the core calculation on synthetic data with a known answer. The second tests the real output against the criteria in `docs/method.md`. Replay reruns the saved scripts on the saved selection and compares the figure data. A failed run is kept in its own folder. The live `figures/` folder goes back to how it was.
6. **Look and tick.** Diagnostic `Check` tasks are verified automatically by their check script and ticked without bothering you unless a check fails. For `Main` and `Verify` figures, the assistant shows you the figure, `checks.txt` and any style override; after your OK the assistant ticks the task, adds the run to the README, and writes `docs/results/<figure>.md` with a claim for you to fill in.
7. **Review when it matters.** Routine runs need only the built in self-check. Write a review when a run is contested, surprising or about to be cited. An independent `critic` agent reviews one run or the whole analysis. It never reviews its own work.
8. **File the accepted results.** The assistant reconciles all accepted runs into `docs/results.md`. It then updates `docs/reports/<question>/results/README.md` and the Hypotheses table in the report `README.md`. You see each hypothesis marked supported or rejected.

## The raw file name

Raw files are renamed to this pattern.

```text
YYYYMMDD-HHMMSS_instrument.mode_[device-id]_library.study[_r.[remarks]][_f.[flags]][_NNN].ext
```

Files that match `backup*`, `*.tmp`, `~*` or are empty go to `.quarantine/`. A file with an unreadable name or a name collision stays where it is and is listed for you.

## What the analysis README holds

```text
# <analysis name>
## Question      <question: one sentence, and the decision it supports>
## Hypotheses
| hypothesis             | supports if | refutes if |
| <falsifiable sentence> | <result>    | <result>   |
## Tasks
### Check
- [ ] `<figure>` <what it checks>
### Main
- [ ] `<figure>` <what it shows>
### Verify
## Runs
| run id | inputs | note | status |
## Links         docs/method.md, docs/plan-review.md, inputs.yaml
```

## Files after this step

The analysis name and figure names are real. A domain folder groups related analyses.

```text
data/raw/
└── <YYYY-MM-DD>/
    ├── <renamed raw files>
    ├── .quarantine/
    └── .intake.log

analysis/
├── colors.yaml
├── lib/
│   ├── load.py
│   ├── style.py
│   ├── figrules.py
│   └── plot-config.yaml
└── electrochemistry/
    └── cv-scanrate-kinetics/
        ├── README.md
        ├── inputs.yaml
        ├── docs/
        │   ├── method.md
        │   ├── plan-review.md
        │   └── results/<figure>.md
        ├── scripts/
        │   ├── cv_calc.py
        │   ├── cv-scanrate.py
        │   ├── cv-scanrate.checks.py
        │   └── check/
        │       ├── cv-data-check.py
        │       └── cv-data-check.checks.py
        ├── figures/
        │   └── cv-scanrate/                <figure>.png, .pdf, .yaml, <figure>_data/, run.txt
        └── tables/

.rstack/
└── provenance/
    └── cv-scanrate-kinetics_cv-scanrate/
        └── <timestamp>/
            ├── run.yaml
            ├── inputs.yaml
            ├── checks.txt
            ├── command.txt
            ├── env.txt
            ├── log.txt
            ├── style_overrides.json
            ├── config/
            ├── lib/
            ├── scripts/
            └── outputs/

docs/reports/effect-of-protonation/
└── results/
    └── README.md                           <one row per accepted result>
```

The folder shapes match the real project. The `docs/` folder inside the analysis follows the playbook. In the real project the report owns the result pages.

**Next** [Literature and writing](../guide/05-literature-and-writing.md), the guide chapter on the write phase.

**Reference** [raw-intake](../../skills/research-mode/playbooks/raw-intake.md), [analysis-plan](../../skills/research-mode/playbooks/analysis-plan.md), [analysis-run](../../skills/research-mode/playbooks/analysis-run.md), [analysis-review](../../skills/research-mode/playbooks/analysis-review.md), [analysis-reconcile](../../skills/research-mode/playbooks/analysis-reconcile.md)
