# Start a project

You run `/rstack:init` in a new folder. The assistant creates the standard folders, interviews you about the project, and writes the first front docs from your answers.

The project ends this chapter in the `explore` state. Nothing has been read, designed or measured yet.

<video controls preload="metadata" width="1280" height="720" poster="../../site/public/video/init-walkthrough-poster.png" src="../../site/public/video/init-walkthrough.mp4" aria-label="Recorded walkthrough of /rstack:init: the command, the folders and files it creates, and the README it writes. 40 seconds, no sound.">Your browser cannot play this video. <a href="../../site/public/video/init-walkthrough.mp4">Download the MP4</a> (40 seconds, no sound).</video>

The same output is written out below.

## Steps

1. Open the assistant in a new project folder and type `/rstack:init`. The assistant confirms the folder and whether it is new. For an existing folder it lists what is there and never renames, moves or overwrites.
2. The assistant runs the init script. It creates the folders, `README.md`, `AGENTS.md`, `CLAUDE.md`, the phase control file and the task list. It skips anything that already exists and says so. Real output from a scratch run:

   ```text
   $ python3 skills/research-mode/scripts/init_project.py example-project --title "Example project"
   created: README.md, AGENTS.md, CLAUDE.md, docs/rstack/README.md, docs/rstack/tasks.md, dashboard/rstack.html
   skipped (already exist): nothing
   ```

3. The assistant interviews you. It asks in short rounds of one to four related questions, with a recommended answer first, and skips what it already knows. If you are unsure, say "you suggest". The question groups are listed below.
4. Your answers are saved word for word in `docs/inputs/<date>_interview_<slug>.md`. Each session gets a new dated file. The file is never edited afterwards.
5. The assistant writes your answers into the front docs. Anything you did not answer stays `TODO: unknown` with an owner, you or your supervisor. It never invents devices, subject counts, rates, dates or citations.
6. The assistant challenges the scope with `interrogate`. It asks whether the work is too big for the time, whether the work packages are separable, and whether anything your supervisor expects is missing. Points only your supervisor can answer become a task.
7. The assistant appends rows to `docs/rstack/decisions.tsv` for the folder creation, the interview and each document it wrote.

## The interview

These groups come from the question bank. One question from each is quoted.

| Group | A question you will see |
|---|---|
| Context and goal | "What is the project in one or two sentences, and who is it for (thesis, paper, prototype, grant)?" |
| Scope and work packages | "What is out of scope?" |
| Stack and methods | "What do you already know well, and what do you need to learn?" |
| Milestones and time | "What is the riskiest or slowest step?" |
| Resources and constraints | "Which equipment, lab access, software, and budget do you have?" |
| What is already known | "Which claims in the field do you doubt or find unclear?" |
| Risks and feasibility | "What would make you change the plan?" |

If you do not yet know your work packages, the assistant proposes candidates and marks them as proposals. Name each one in plain words. No codes such as WP1.

## What the answers become

The saved interview starts with front matter and your words.

```text
---
created: <date>
kind: interview
voice: user
source: interview
topic: <topic>
confirmed: user
---
```

The root `README.md` then gets these sections.

```text
# <project title>
## Goal & Context          <background, stakeholders, stack, constraints>
## Aim & Milestones        <3 to 5 objectives, milestones with dates>
## Understanding           <a table: Basic, Core, Advanced>
## <work package, plain words>
### <research question, as a sentence>
## State history
```

`docs/rstack/README.md` holds the phase state and the checklist for leaving `explore`. `docs/rstack/tasks.md` is rewritten with tasks for your project.

The first rows of `docs/rstack/decisions.tsv` look like this.

```text
ts	phase	decision	why	evidence	result
<time>	explore	<create the folders>	<why>	<path>	<result>
<time>	explore	<save the interview>	<why>	<path>	<result>
```

## Where the project stands

`README.md` says `state: explore`. The phase order is explore, design, analysis, write, closed. The exit checklist in `docs/rstack/README.md` lists what must be true before you move to `design`.

Next you read the literature and scope each question.

## Files after this step

```text
<project>/
├── README.md                   state: explore
├── AGENTS.md
├── CLAUDE.md
├── analysis/
├── dashboard/
│   ├── rstack.html
│   └── views/
├── data/
│   └── raw/
└── docs/
    ├── figures/
    ├── inputs/
    │   └── <date>_interview_<slug>.md
    ├── literature-review/
    │   ├── hyperresearch-reports/
    │   └── papers/
    ├── reports/
    ├── rstack/
    │   ├── README.md
    │   ├── tasks.md
    │   └── decisions.tsv
    ├── understanding/
    └── writing/
```

The tree is the captured output of the scratch run. The interview file and `decisions.tsv` appear after the interview.

**Next** [Read and scope](./02-read-and-scope.md)

**Reference** [init](../../skills/init/SKILL.md), [interrogate](../../skills/interrogate/SKILL.md), [project-admin](../../skills/research-mode/playbooks/project-admin.md)
