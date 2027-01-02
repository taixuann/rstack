### Keep a method (frame-mode)

Sourcing: rung 1 (bundled). Turns a good analysis into a reusable method inside the right analysis skill.

**When:** after an analysis locks, ask once: "should this go into the skill?" Run this only if the user says yes, or when they ask.

## 1. Ask in one round

Send one numbered message asking about how the raw data was treated and why the analysis worked:

1. What do you look at first in the raw data?
2. What makes a file or a measured unit bad or unusable?
3. What choice did you make at each step, and why?
4. Which figures should be shown, and in which order?
5. What did you check, and in what order (including where the user decides)?
6. What should be done differently next time?

Skip anything already settled in the analysis records and show what you inferred as `(proposed)`.

## 2. Draft the general method

Write only the general procedure. **Never include project data, results, or sample IDs** (use `ex1` style placeholders if an example is needed).

Include the four method-file sections:

- `## Ask about the recording day`
- `## Figures` (table: `Checkpoint | Figure | Shows | When`, where `Figure` is the PDF file stem)
- `## Check order` (which checkpoint runs each check before showing it, where the user decides before later steps, and any extra check beyond the `comparisons` checkpoint)
- `## Run from the analysis folder` (copy the method's scripts into `<unit>/scripts/` and run the copies)

If the script changed, update the script and its `--selftest` with synthetic data.

## 3. Put it in the right place

Pick the skill by level: **material**, **device**, or **circuit**.

- Only `device-analysis` exists today. For another level, save the draft note in the project's `docs/inputs/<date>_method_<slug>.md` and say so.
- Edit the skill on a branch in the rstack repository, **never** in the installed plugin copy.
- If no rstack checkout exists on this machine, save the note in `docs/inputs/<date>_method_<slug>.md` and say so.

## 4. Show before committing

Show the user the full text (and script diff, if any) before committing. Commit only after their OK.

## Done when

- The user saw the drafted method text and approved it, or declined.
- The change lives on a branch in the rstack repository (never the installed plugin copy), or in `docs/inputs/` with the reason stated.
- No project data, results, or sample IDs appear in the saved method.
