# Procedure logic diagrams

The order of work for fabrication, characterization, or both in one run. Start from `../assets/procedure_diagram.py`: copy it next to the figures and edit `SPEC`. The step rules come from `abstraction-pspp` (`experimental-design.md`, procedure steps).

- **Pre / Main / Post**, each a labelled frame. Something done once per session (a reference or baseline) has its own Pre frame.
- **★ measurement data, ☆ check data** (pass or fail, not a result), each with a short name (`★ measurement`, `☆ check: contact`). No mark on a step that saves nothing; a sample code is not data. The legend explains both.
- It ends with the last post step. No analysis, fitting or data processing.
- **Gate first:** a condition needed before step 1 (people, hazards) stands in its own box.
- A check that can fail says what to do then, or shows its way back; a repeat shows its loop-back arrow and which steps it covers.
- **`ENVIRONMENT`**, borderless, top right, including what was not logged.
- **Setup under each node**, borderless: force and measure, range and step, limits, integration time, AC amplitude, frequency range. Say whether values are proposed or logged.
- One colour per meaning across a deck, with a legend.
- Every value comes from the frame's `procedure/`; a missing one is `TODO: unknown`.
- When a figure already exists, keep its style and layout and edit only what was discussed.
