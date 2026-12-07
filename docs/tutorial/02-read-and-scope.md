# Read and scope

You read the key papers, let the assistant check your reading and search for what is missing, and write down the gap. Then you open one report folder for each question the study will answer.

The playbooks in this chapter are Literature review, Inquiry and Report init. You can start them by name, or type `/rstack:research-mode` and let it choose from the project state.

## Part 1. Review the literature

1. **Check what is already known.** The assistant runs the inquiry on `qmd`, for the project and for the lab collection, so the outside search does not repeat what you already have.
2. **Frame one brief.** With `brainstorming` and `interrogate` it interviews you, then writes `docs/rstack/d-inquiry/<date>_<inquiry-problems>.md`. The brief holds the questions, why they matter, what you have already read, and what a good answer must contain.
3. **Approve the run.** You see the brief and the proposed `/hyperresearch` prompt, and nothing runs until you say yes, because the run costs time and money. A light run comes first. This step needs the external tool `hyperresearch`.
4. **File the report as a lead.** The report goes under `docs/literature-review/hyperresearch-reports/` with `status: lead`. A lead is not a claim until a paper you read confirms it.
5. **Choose the papers.** The assistant lists candidate papers from the report. You decide which go into Zotero, and nothing enters Zotero without your approval. Read them and highlight by colour.
6. **Align your reading.** The assistant lines up your highlights with the paper text, one paper at a time, in `docs/literature-review/papers/<cite>/alignment.md`. It says your reading back to you in its own words and lets you correct it.
7. **Let the assistant test both readings.** It interviews you in short rounds. Each item is classed as confirmed, misconception, unknown, or the assistant's own error. Every statement carries a label that moves up only through review. The labels are `[user]`, `[assistant]`, `[source-checked]` and `[verified: cite]`.
8. **Map the gap.** The assistant writes `docs/literature-review/claims.md`. Each claim is one line with its source and a caveat. Claims come only from answered items and from statements at `[source-checked]` or above. You confirm them. It then runs `check_references.py` on `references.yaml` and logs the decision in `docs/rstack/decisions.tsv`.

## Part 2. Open a report folder per question

The assistant opens `docs/reports/<question>/` for each question. It runs `interrogate` and `brainstorming` with you to decide what the report needs. Tell it which of these you need.

- The report's Objective. The playbook asks "What is the specific **Objective** of this report, what decision does it support, and what counts as success?"
- A `fundamental/` folder for background concepts. Learning work goes to `learn-mode`.
- A `method/` part, and which parts of it. Sample preparation, hardware setup, software setup or experimental procedure.
- An `analysis/` and `results/` part, or none for a pure setup report.

You give a short slug for the folder. The assistant never overwrites an existing folder. It writes your intention in your own words and marks unneeded sections `N/A`. It drafts falsifiable hypotheses that cite your references, and a rough feasibility check. It then turns the needed work into tasks and logs the decision.

The report's `README.md` has these parts.

```text
# <question, as a sentence>
## Objective      <objective: one sentence, yours>
## Intention      <your words, labelled [user]>
## Hypotheses
| id | hypothesis             | what would refute it     | status    |
| H1 | <falsifiable sentence> | <result that refutes it> | candidate |
## Plan           <plan: yours>
## Contents
## Analyses, papers and talks
```

When you close `explore`, the assistant assembles the chain from problem to gap, question, method and milestones, and runs `interrogate` on it. It then offers the change from `explore` to `design`. Nothing moves until you approve.

## Files after this step

```text
<project>/
├── README.md
├── docs/
│   ├── inputs/
│   │   ├── <date>_interview_<slug>.md
│   │   └── <date>_inquiry_<about>.md
│   ├── literature-review/
│   │   ├── references.yaml
│   │   ├── claims.md
│   │   ├── hyperresearch-reports/
│   │   │   └── <YYYY-MM-DD>_hyperresearch_<slug>.md
│   │   └── papers/
│   │       └── <cite>/
│   │           ├── README.md
│   │           └── alignment.md
│   ├── reports/
│   │   └── effect-of-protonation/          <question>
│   │       ├── README.md
│   │       └── fundamental/
│   │           ├── README.md
│   │           ├── 01-eis-fundamentals.md
│   │           └── 02-cv-characterization.md
│   └── rstack/
│       ├── d-inquiry/
│       │   └── <date>_<inquiry-problems>.md
│       ├── decisions.tsv
│       └── tasks.md
```

The report folder name and the `fundamental/` file names come from the real project. Their content is not shown.

**Next** [Design the experiment](./03-design-the-experiment.md)

**Reference** [literature-review](../../skills/research-mode/playbooks/literature-review.md), [inquiry](../../skills/research-mode/playbooks/inquiry.md), [report-init](../../skills/research-mode/playbooks/report-init.md)
