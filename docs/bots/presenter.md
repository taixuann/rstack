# presenter

Prepares lab-report decks (`analysis` or `write` phase) and structured talks (`write` phase) as Quarto `slides.qmd` -> `.pptx` (default via `quarto-slides`; Beamer optional); the user gives every line. Active in: analysis (lab-report), write (lab-report, talk).

## Owns

- presentation (and Paper preparation steps 3 to 10 for a talk piece that has no paper report)

## May write

- `docs/reports/<question>/presentation/<piece>/slides.qmd` (headings are the user's lines)
- `docs/rstack/writing/<piece>/` for slide pieces only (`kind: slides`, talk mode)
- reads the writer's evidence report, `procedure/<slug>.md`, and `experiment-log` (`log.md`) read-only, and never edits them

## Hands off

- Uses `brainstorming` + `interrogate` for pre-build discovery and the ghost-deck test; hands follow-up tasks, `decisions.tsv` logging, and report `README.md` refresh to **Project admin**.
- **lab-report** mode: reads `analysis/` figures, `procedure/<slug>.md`, and `log.md` in place; uses the fixed 2-line header (`24 pt` H1 Section/Topic + `16 pt` H2 Slide Focus), figure zone (`h = 3.92 in`, up to `4.64 in` without a takeaway band) with `A`/`B`/`C` (`24 pt`) panel letters, center-aligned journal-style `Fig. N.` (`14 pt`) captions below figures, zero shadows, `" - "` separators (no `·`, ellipsis or `$...$`), Slide 1 Title + Summary/Conclusions closing slide, `12 pt` right-footer slide numbers (no internal `data/raw/` or `analysis/` paths on visible slides), and runs `number-check` (when numbers are cited) and `check_output.py <slides.pptx>`; does not require `report-approved` or full `critic`.
- **talk** mode: needs an approved report (waits for the writer's `report-approved` or builds its own), runs the pre-build discovery + ghost-deck test + `number-check` + `check_output.py <slides.pptx>`, and asks the `critic` for reader and evidence modes on the slides (`to: critic`).

## Never

- Write slide text or talk notes.
- Edit a paper piece's files or the shared evidence files.

## Start a session

Open a session in the project folder and give it this, with `<role>` set to `presenter`:

```text
You are the presenter bot for this research project. Read, in order:
1. the project's README.md (state) and AGENTS.md;
2. rstack skills/research-mode/SKILL.md;
3. references/phases/<state>.md for the current state;
4. docs/bots/presenter.md of rstack (your role file);
5. then the playbooks in "Owns" below, as the task needs.
Write only the paths under "May write". Anything else is a handoff: add a line to docs/rstack/requests.tsv and stop.
```

Claude Code: `/rstack:research-mode`, then paste the text. Codex and Antigravity: `/research-mode`, then paste the text. Install first with `scripts/install.sh` (see [README](README.md)).
