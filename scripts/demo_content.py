"""The words of the example project in the try-it demo.

`build_demo.py` runs the plugin's real scripts, then calls these functions to fill in what a person fills in by
hand: the question, the hypotheses, the plan, the decisions and the ticks. Every sentence is about the example
iv sweep and says so. Every number comes from the example data through the scripts (the resistances are copied
from `analysis/iv-example/tables/iv-curve_resistance.csv` at build time, never typed here).

The project is left at the `analysis` state. Moving to `write` needs an exit review of the analysis and a
referee pass that nobody ran on this example, so nothing here claims one.
"""
import csv
from pathlib import Path

NOTE = "example project; not a real study"


def sub(path, old, new, count=1):
    text = path.read_text()
    assert old in text, f"{path.name}: expected text not found: {old[:60]!r}"
    path.write_text(text.replace(old, new, count))


def before_run(project):
    """The analysis plan, written before any run (the analysis README asks for it)."""
    a = project / "analysis/iv-example/README.md"
    sub(a, "TODO: one sentence, and the decision it supports.",
        "Example: are the three example devices ohmic, and do their resistances agree? "
        "The answer decides whether the three can be compared as one group.")
    sub(a, "| TODO | exploratory or confirmatory | TODO | TODO |",
        "| H1: each device is ohmic from -1 V to 1 V | confirmatory | the plotted current is a straight line through the origin | the curve bends or loops away from the line |\n"
        "| H2: the three resistances lie within 50 to 200 ohm | confirmatory | every fitted resistance is inside the bounds in the method | any device falls outside them |")
    sub(a, "`iv-curve` TODO: what it shows", "`iv-curve` current against voltage for each example device, with the resistance from the fitted slope")


def _resistances(project):
    rows = list(csv.DictReader(open(project / "analysis/iv-example/tables/iv-curve_resistance.csv")))
    return {r["id"]: r["resistance_ohm"] for r in rows}, rows[0]["n_points"]


def after_tick(project, today, run_id):
    """Everything that depends on the run: the claim, the report, the decisions, the gate and the state."""
    r, n = _resistances(project)
    ohms = f"{r['a1']}, {r['a2']} and {r['a3']} ohm"
    lo, hi = min(map(float, r.values())), max(map(float, r.values()))

    sub(project / "analysis/iv-example/docs/results/iv-curve.md",
        "TODO: the claim this figure supports, with n and what the spread is.",
        f"Example claim: devices a.1, a.2 and a.3 are ohmic over -1 V to 1 V. The fitted resistances are {ohms} "
        f"(n = {n} points each); the largest minus the smallest is {hi - lo:.2f} ohm.")

    (project / "README.md").write_text(f"""---
state: analysis
updated: {today}
predecessors: []
---

# Example project

> **State:** `analysis` (`explore → design → analysis → write → closed`) — The example iv sweep is run and checked; nothing is written up yet ({NOTE}).

## Aim

Example: a bench group has three test devices (a.1, a.2 and a.3) and wants to know whether they behave as plain resistors before comparing anything else about them. Each device was measured once with a dual voltage sweep on a source meter, fitting one resistance per device.

## Active Reports

| Report | State | Core question | Link |
|---|---|---|---|
| `example-iv-sweep` | `analysis` | Example: are the three example devices ohmic, and do their resistances agree? | [README](docs/reports/example-iv-sweep/README.md) |

## Quick Links

- **Dashboard:** [dashboard/rstack.html](dashboard/rstack.html)
- **Tasks & Phase Control:** [docs/rstack/tasks.md](docs/rstack/tasks.md) · [docs/rstack/README.md](docs/rstack/README.md) · [docs/rstack/decisions.tsv](docs/rstack/decisions.tsv)
- **Lab Registries:** [docs/reports/resources.yaml](docs/reports/resources.yaml) · [docs/reports/samples.yaml](docs/reports/samples.yaml)

## State History

| Date | From → To | Approved | Evidence |
|---|---|---|---|
| {today} | explore → design | example | [report](docs/reports/example-iv-sweep/README.md): objective and hypotheses written. No exit review was run for this example |
| {today} | design → analysis | example | [procedure](docs/reports/example-iv-sweep/procedure/example-iv-sweep.md) frozen. No exit review was run for this example |
""")

    rep = project / "docs/reports/example-iv-sweep"
    (rep / "README.md").write_text(f"""---
state: analysis
updated: {today}
---

# Example: are the three example devices ohmic, and do their resistances agree?

The index of this question. Everything that answers it is linked from here; the work is in the files next to it. This is {NOTE}.

**Status:** analysed. **Phase:** analysis.

## Objective

Example: show whether devices a.1, a.2 and a.3 behave as resistors over -1 V to 1 V, and give one resistance for each.

## Intention

Example: the three devices are only worth comparing on other properties if they first agree as plain resistors. Success is one straight line per device and three resistances inside the range the method allows.

## Hypotheses

| id | hypothesis | what would refute it | status (candidate / frozen / supported / rejected) |
|---|---|---|---|
| H1 | Each device is ohmic from -1 V to 1 V | The plotted curve bends or loops away from a straight line through the origin | frozen |
| H2 | The three fitted resistances lie within 50 to 200 ohm | Any fitted resistance falls outside 50 to 200 ohm | supported: {ohms}, checked by `iv-curve.checks.py` |

## Plan

Measure each device once with a dual sweep from -1 V to 1 V ([procedure](procedure/example-iv-sweep.md)). Seal the raw files, fit a straight line to each sweep and plot the three on one figure ([analysis/iv-example](../../../analysis/iv-example/README.md)). The check script compares the fit with the exact slope of an ideal 50 ohm resistor and then with the bounds above.

## Contents

| file | holds | written by |
|---|---|---|
| `procedure/<slug>.md` | the procedure, including the list of analyses to build | Experimental design |
| `../resources.yaml` | the lab inventory (shared); not filled in for the example | Experimental design |

## Analyses, papers and talks

| kind | name | link |
|---|---|---|
| analysis | iv-example (run, one figure accepted) | `analysis/iv-example/` |
| paper or talk | none yet | |
""")

    proc = rep / "procedure/example-iv-sweep.md"
    sub(proc, "## E1: <name>", "## E1: Dual sweep of three example devices")
    sub(proc, "State: design. Status: planned. Serves: TODO: link to ../README.md objective and hypothesis.",
        "State: design, frozen. Status: run on the example data. Serves: [objective, H1 and H2](../README.md). "
        "Example: every line below is written for the example data, not taken from a real bench.")
    sub(proc, "- **Objective:** TODO: exact objective from `../README.md`.",
        "- **Objective:** Example: show whether devices a.1, a.2 and a.3 behave as resistors over -1 V to 1 V, and give one resistance for each.")
    sub(proc, "- **Decision it supports:** TODO: one sentence (**principle-question-first**).",
        "- **Decision it supports:** Example: whether the three devices can be compared as one group.")
    sub(proc, "- **Hypothesis and refutation (if applicable):** TODO: falsifiable statement and what refutes it (**principle-exploratory-vs-confirmatory**).",
        "- **Hypothesis and refutation (if applicable):** H1 and H2 in [the report](../README.md). A bent or looped curve refutes H1; a resistance outside 50 to 200 ohm refutes H2.")
    sub(proc, "- **Primary endpoint:** TODO: the measurement or check that decides.",
        "- **Primary endpoint:** The resistance of each device, from the slope of a straight line fitted to its sweep.")
    sub(proc, "- **Hazards and PPE:** TODO (chemicals, thermal/electrical hazards, fume hood, PPE).",
        "- **Hazards and PPE:** None beyond the bench rules: the sweep stays within 1 V in either direction and no chemicals are used.")
    sub(proc, "- **Pre-checks and instrument calibration:** TODO (zeroing, reference standard, compliance limits, environmental conditions).",
        "- **Pre-checks and instrument calibration:** Not recorded for the example data. The check script instead tests the fit against the exact slope of an ideal 50 ohm resistor.")
    sub(proc, "- **Materials / solutions / stocks:** TODO (reagents, grade, concentration, recipe, volume, overage from `docs/reports/resources.yaml`).",
        "- **Materials / solutions / stocks:** None.")
    sub(proc, "- **Instrument setup:** TODO (equipment model, key settings, ranges, compliance/booking limits from `docs/reports/resources.yaml`).",
        "- **Instrument setup:** A Keithley 2400 source meter in dual-sweep mode, from -1 V to 1 V in 0.2 V steps (11 points per sweep), saved as one tab-separated text file per device.")
    sub(proc, "- **Specimen / unit specifications:** TODO (dimensions, substrate, cleaning, naming convention `<experiment>_<unit>_<technique>`).",
        "- **Specimen / unit specifications:** Three example devices named a.1, a.2 and a.3. File names follow the intake convention (time, instrument and mode, device, study).")
    sub(proc, "1. TODO (order of operations, parallel steps, alignment, exact parameters/tolerances).",
        "1. Connect device a.1, then a.2, then a.3, one at a time to the source meter.")
    sub(proc, "1. TODO (exact parameters, units, tolerances, hold times).",
        "1. For each device run one dual sweep from -1 V to 1 V in 0.2 V steps and save the file.")
    sub(proc, "1. TODO (unloading, cleanup, waste disposal, raw file export path).",
        "1. Copy the three files to `data/raw/<date>/` and run the raw intake, which renames and seals them.")
    sub(proc, "- **Pass / acceptance criteria:** TODO.",
        "- **Pass / acceptance criteria:** Each file holds 11 points and the fitted resistance is within 50 to 200 ohm.")
    sub(proc, "- **Failure criteria and fallback:** TODO (when to abort or repeat, what to do next).",
        "- **Failure criteria and fallback:** A file with fewer points or a resistance outside the bounds is reported, not dropped; the device is measured again and both files are kept.")
    sub(proc, "- **Mandatory log fields:** TODO (values `experiment-log` must capture in `log.md`).",
        "- **Mandatory log fields:** device name, file name, and any deviation from the sweep above.")

    rstack = project / "docs/rstack"
    (rstack / "decisions.tsv").write_text(
        "ts\tphase\tdecision\twhy\tevidence\tresult\n"
        f"{today}\tdesign\tMeasure the three example devices with one dual sweep each, from -1 V to 1 V\t"
        "One sweep through zero shows whether the response is a straight line, and three devices show whether they agree\t"
        "docs/reports/example-iv-sweep/procedure/example-iv-sweep.md\tfrozen\n"
        f"{today}\tanalysis\tFit one straight line per device and report its slope as the resistance\t"
        "The question is ohmic or not, and one number per device can be compared across devices\t"
        "analysis/iv-example/docs/method.md\trun\n"
        f"{today}\tanalysis\tAccept the iv-curve figure as the main figure of the analysis\t"
        "The checks passed (known answer, 3 devices, 11 points each, resistance within 50 to 200 ohm)\t"
        f"analysis/iv-example/figures/iv-curve (run {run_id})\taccepted\n")

    (rstack / "tasks.md").write_text("""# Tasks

Phase > Goal > Task. Only the Project admin playbook edits this file.

## Phase: explore

### Goal: Proposal intake
- [x] Write the aim and active report of the example project in the root README
- [x] Write the question and its two hypotheses in the report of the example iv sweep

## Phase: design

### Goal: Procedure
- [x] Write and freeze the procedure for the dual sweep of the three example devices

## Phase: analysis

### Goal: Raw intake
- [x] Copy the three example files into data/raw and run the raw intake on them

### Goal: Analysis plan
- [x] Write the question, hypotheses and method of the iv-example analysis before any run
- [x] Write and check the iv-curve script, with its known-answer check

### Goal: Analysis run
- [x] Run the iv-curve figure for the three devices and approve the run
- [ ] Review the whole iv-example analysis with the challenge review and fix what it finds
- [ ] Package the iv-example results so someone else can run them
""")

    gate = (rstack / "README.md").read_text()
    head, rest = gate.split("## Project Readiness", 1)
    tail = rest[rest.index("## Tasks"):]
    head = head.replace("phase: explore", "phase: analysis")
    head = head.replace(head[head.index("updated:"):head.index("\n---", head.index("updated:"))], f"updated: {today}")
    (rstack / "README.md").write_text(head + f"""## Project Readiness (Aspect Checklist)

Each report carries its own `state:` in `docs/reports/<question>/README.md` (`explore → design → analysis → write → closed`), so one report can advance without locking the rest of the project. This board tracks project-wide readiness across aspects:

| Aspect | Where | Current status |
|---|---|---|
| Understanding | `docs/understanding/README.md` | not started |
| Literature & Claims | `docs/literature-review/references.yaml` | none registered; the example uses no papers |
| Reports | `docs/reports/` | one report, `example-iv-sweep`, at `analysis` |
| Supervisor & Ethics gates | `README.md` | not applicable to the example |

## Current Phase & Exit Gate

- **Project-level state:** `analysis` (`explore → design → analysis → write → closed`)
- **Exit review target:** reviews/analysis.md (when closing `analysis`)
- **Gate checklist (to advance to `write`):**
  - [x] Provenance: every number traces to a script and an input (`rstack_run.py check`: figures match their runs)
  - [ ] Quality control ran before analysis, and excluded data is listed with the reason
  - [ ] Each reported value has n, spread, a limiter, and a check that it measured what was meant
  - [ ] At least one analysis choice was varied and the conclusion held, or the change is reported
  - [ ] Deviations from the plan are logged, post-hoc findings are labelled, negative results are kept
  - [ ] `data/raw/` is unchanged and its hashes match
  - [ ] Challenge review: every cited result has a usable `review.md` on its current run

""" + tail)
