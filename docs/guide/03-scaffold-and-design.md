# Scaffold and design

**Init.** `/rstack:init` creates `data/raw`, `docs/literature-review`, `docs/inputs`, `analysis`. `data/raw` is immutable.

**Design.** The Experimental design playbook writes into the question's folder `docs/reports/<question>/` (opened by Report init, whose `README.md` is the index): `procedure/<slug>.md` (one `## E<n>` block per stage; a hardware or software setup writes `method/design.md` instead) and `samples.yaml`, beside the shared `docs/reports/resources.yaml` (instruments, materials, chemicals, substrates and the characterization menu, each with a status and a last-checked date). Each block holds the objective and falsifiable hypothesis, safety and calibration, the materials and stock solutions, the phase-by-phase steps, acceptance and failure criteria, and the handoff to analysis. What was done goes into the report's `log.md`. Use `/arena` when two designs are plausible and `/interrogate` to attack the final one.
