# Procedure logic diagrams

The order of work for fabrication, characterization, or both in one run. Start from `../assets/procedure_diagram.py`: copy it next to the figures and edit `SPEC`. The step rules come from `abstraction-pspp` (`experimental-design.md`, procedure steps).

- **One Pre / Main / Post** for the whole procedure, also when fabrication and characterization run together.
- **A star on every node that saves data**, with a short name of what it saves (`reference`, `QC`, `result`). No star on the rest; a sample code or label is not data. The legend explains the star.
- It ends with the last post step. No analysis, fitting or data processing.
- **Gate first:** a safety or approval condition (people, hazards) stands before step 1.
- A check that can fail shows its way back; a repeat shows its loop-back arrow.
- **`ENVIRONMENT`**, borderless, top right. Say what was not logged (for example temperature and humidity).
- **Setup under each node**, borderless: representative settings such as force and measure, sweep range and step, compliance, NPLC, AC amplitude, frequency range.
- **One colour per meaning** everywhere in one deck, with a legend.
- Every value in a box comes from the frame's `procedure/`; a missing one is `TODO: unknown`.
- When a figure already exists, keep its style and layout and edit only what was discussed.

Other logic diagrams use the bundled `diagram-design` (MIT, `../../research-mode/vendor/diagram-design/SKILL.md`). One rstack override: no accent or highlight unless the user says what to highlight.
