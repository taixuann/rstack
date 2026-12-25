# Literature review

What others say. It runs in every frame and gets narrower each time.

## Folder

```
docs/literature-review/
  README.md                 what we know now, across rounds
  rounds/F00-section-a/     background round: brief.md, checklist.md, findings.md
  rounds/F00-section-b/     characterization round
  rounds/F02-<topic>/       narrower; starts from what F00 found
  hyperresearch-reports/    raw outputs, never edited
  papers/                   one folder per paper
```

Each frame folder has a short `literature.md`: the question, a link to its round, and what it changed.

## One round

A round is one of two kinds, with different jobs (`../../literature-review/SKILL.md`): **background** (understanding A1-A4) or **characterization** (B1-B4).

1. **Brief** (`brief.md`): the objective and question, what is already known (from `README.md`, so it is not repeated), the gaps, and the prompt. A good question comes before a good search.
2. **Search**, mainly with `hyperresearch`. It sends the brief off this machine: show it and ask first.
3. **Jobs**, by kind of round. Common to both: check what I think I know; fill what I am missing; look for what I did not expect, searching by the behaviour without my mechanism words; record others' performance with test conditions; record where papers disagree, also with our own results and direction.
4. **Checklist** (`checklist.md`): `Claim | Source and page | Checked | Confirmed, corrected, disputed or open`. A finding is a lead until the page is checked.
5. **Update** `README.md`, then the frame's `literature.md`.

Later rounds come from arguments and new questions, including quantitative and qualitative results.
