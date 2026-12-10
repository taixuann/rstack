# Phase: design

**Entry check.** Explore exit passed: questions and candidate hypotheses exist.

**Playbooks, in order.**
1. Experimental design (brainstorm & interrogate → Inquiry via `qmd` on project and `-c literature-knowledge` → resources, `procedure/<slug>.md` + `samples.yaml` or hardware/software `method/design.md` → freeze & offer `analysis/` prep)
2. Experiment log (continues in the analysis phase while the experiments run: Inquiry + interrogate + brainstorming to route to the right report `log.md`, log deviations, and ask before linking data or running `Raw intake`)

**Reads and writes.** Reads `docs/rstack/` and `docs/reports/<question>/README.md`; the wiki is read only via Inquiry (`qmd -c literature-knowledge`), and the design/procedure note copies what it needs. Writes `docs/reports/<question>/` (`procedure/<slug>.md` or `method/design.md`, `samples.yaml`, `log.md`), and the shared `docs/reports/resources.yaml`, `docs/inputs/<date>_inquiry_<experiment>-wiki.md` (Inquiry's notes), `docs/rstack/tasks.md` (through project-admin). Rows are in `layout.md`; a playbook states its own subset.

**Starting tasks.** Freeze each question's hypotheses. Choose the design. Justify sample size. Write the analysis plan. Attack the design with `interrogate`. Plan data intake and ethics. Tailor them to the project.

**Exit gate angles.** Each is one adversary for `interrogate` (see `admin/exit-review.md`).

1. **Falsifiable.** Each hypothesis is a testable statement with the result that would refute it, frozen before any outcome data is examined.
2. **Controls and confounders.** What else could produce the effect (for a device: skin preparation, motion, contact pressure, temperature, operator)? Which are controlled, randomized, or recorded?
3. **Repeatability.** Replicates per condition, repeat measurements, calibration of the reference instrument, and how measurement uncertainty is reported.
4. **Pilot first.** The smallest end-to-end run is planned as its own experiment (type pilot) before the full run, with what it must show.
5. **Pre-stated analysis.** Comparisons, exclusions, and how results are shown are written before data. Exploratory and confirmatory work are separated.
6. **Ethics and data.** Consent and the approved plan exist. Raw data is immutable, identifiers are kept out, and storage is decided.
7. **Fallbacks.** Each major risk has a fallback and a trigger for using it.
8. **Materials and access.** Every item an experiment needs is in the shared `docs/reports/resources.yaml` with status `active` and a recent `checked` date, and in enough amount, not expired. Every stock has a recipe and a step that uses it. Each equipment booking fits its limit.
9. **Preparation.** The preparation plan names what depends on what, what waits, and what runs in parallel. A step with no owner or no time is a finding.
10. **Characterization chosen in advance.** The tiers and the rule that picks the units are written before any result, and each technique names the claim it supports.
11. **Self-contained.** A reader with only the note can run the experiment: materials, equipment and procedure are written out with every quantity's value, unit and source, there is no wiki path or link, and no `TODO: unknown` remains that the experiment needs.

**Done when.** The design note and analysis plan are frozen (`verify_playbook.py` for experimental-design passes).

**Skills.** Bundled (in rstack): `experimental-design`, `statistical-power`, `hypotheses`, `what-if-oracle`, `arena`, `interrogate`. External (install separately; use only if installed, and `setup-research` lists what is missing): `lab-hardware-cad`, `analytical-method-validation`, `iso-standards-readiness`.
