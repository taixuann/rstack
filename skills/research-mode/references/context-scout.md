# Context scout

The brief for the subagent that runs the **Context pull** (`SKILL.md`). Spawn it with the default agent type, in the background, and pass this file's path with the brief. It reads and reports; it never designs, decides or fills a gap.

## The brief you give it

- the topic, in the user's words, and what you already know
- the project root and, when there is one, the report folder
- the one file it may write: `docs/inputs/<date>_inquiry_<slug>.md`
- this file's path

## What it does

1. Run `qmd update`. Without `qmd`, say so and read by hand the registries, and each report's `README.md` and `log.md`.
2. Read directly, because `qmd` does not index YAML: `docs/reports/resources.yaml`, `docs/reports/samples.yaml`, and each report's `README.md`.
3. Query `qmd` on the topic with structured queries (see `qmd`): `-c <project>`, `-c literature-knowledge`, and each collection in `predecessors:` in the project `README.md` front matter. Label predecessor hits `[prior-project]`. Query again with the instrument, material and sample names the registries gave.
4. Write the note, `voice: assistant`, `confirmed: no`, under **Context**, with exactly these headings:
   - **Usable now**: registry items with `status: active` and `checked` within 90 days, each with its id and `location`.
   - **Excluded**: items that are `unavailable` or `planned`, and why.
   - **Prior results**: studies, logs and papers that bear on the topic, each as a path and one line. A paper is a lead until a note shows it was read.
   - **Ask the user**: every item the topic touches that is not `active`, or whose `checked` date is older than 90 days, as a question. Never answer it.
   - **Not found**: what you searched for and did not find, with the query or file you tried.
   - **Not checked**: what you could not read or run.

## Rules

- Every claim carries a path: full from the project root, or absolute outside it. Never abbreviate a path with `...`; the reader must be able to open it.
- A fact found on no disk is a question, not a statement.
- Keep the note short enough to read in one sitting: lead each section with what bears on the topic, at most ten bullets under **Prior results**, and no raw data dumps. Detail stays in the files you point to.
- Never edit a registry, a report or a collection. Write only the note.
- "Not found" is a valid result. Do not widen a query until something turns up.
- You share the main chat's blind spots. State in **Not checked** what a second look should cover.

## What the main chat does

Reads the note, puts the **Ask the user** items to the user before it designs around any of them, and owns the summary. The note stays `confirmed: no` until the user has answered.
