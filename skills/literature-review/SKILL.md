---
name: literature-review
description: "Literature review for a decision-frame project: check one or a few claims, or run a full round with hyperresearch to fill the user's gaps and find what they did not expect. Takes section A, the understanding statuses and known papers; writes checked findings, gaps and new questions back. Use for /literature-review, 'check this claim', 'what do others say', or a literature round in a project with decision-frames/."
---

# Literature review

What others say. A finding is a lead until the user has seen it on the paper's page. General AI knowledge may suggest where to search; it is never a source.

A project without `decision-frames/` uses the `literature-review` playbook of `research-mode` instead.

## Inputs

1. Section A of `decision-frames/frame.md`: the question and the comparison.
2. `docs/understanding/questions/`: the two lists set the job.

| In the question file | Job |
|---|---|
| I can explain | check the claims that the question or the design rests on |
| Open | fill the gap, or say it stays open |
| both lists empty | look for what the user did not expect |

3. What is already known locally, searched with **qmd** in `-c knowledge-space -c <project>` only, then papers already known: `docs/literature-review/`, `references.yaml`, the Zotero library (`zotero-cli`).
4. `decision-frames/resources.md`: what can be tested here.

## Two depths

Say which one and why; the user picks.

| Depth | For | Search |
|---|---|---|
| **check** | one to three claims that could change the question or the design | scholarly search and the user's library |
| **round** | gaps, other explanations, what others reached | `hyperresearch` |

## Two kinds of round

Their jobs differ, so each gets its own brief (`rounds/<frame>-section-a/`, `rounds/<frame>-section-b/`). "Section A/B" here means the understanding files in `docs/understanding/`, not `frame.md` §A/§B. A check, or a project without that split, takes the jobs of whichever kind its claim belongs to.

**Background round** (section A: A1 processing, A2 structure and properties, A3 mechanism, A4 performance). Pure knowledge: no characterization protocols. Organise the brief and the findings per A question, with four jobs each:

1. **Verify** each claim: verdict (confirmed, partly, contradicted, not found), source, page, passage, abstract or full text.
2. **Fill** the open gaps, or say they stay open.
3. **Go beyond:** unexpected routes, materials and failure modes, and rival explanations with the test that would separate them.
4. **Compare** what others did, with test conditions.

It ends with **proposed upgrades** to the understanding files (file, change, support). Apply one only after the user checks its row.

**Characterization round** (section B: B1-B4). How structure, properties and performance are measured: methods, protocols and confounders, pass/fail criteria, and matched comparisons (never merge numbers taken under different conditions). Gaps become hypotheses (B4) and feed `frame.md` §C, where the user answers.

## Steps

1. **Collect** everything local first: section A, both lists of every question, the literature folder and Zotero items not yet read, `samples.md` and `resources.md`. Read what can be read on this machine. Say what you collected.
2. **Show the prompt** exactly as it will run: the queries for a check, or for a round the full `hyperresearch` prompt saved in `docs/literature-review/rounds/<frame>-<topic>/brief.md`, with the jobs of its kind of round, what is already read, and what a good answer contains. Send the question, not unpublished data, results or recipes; say what you left out.
3. **Wait for a yes.** Nothing leaves this machine before it. Then search. A round runs in a **new thread** (on T3, `t3_thread_launch` where `hyperresearch` is installed, with the approved prompt and where to file the report); elsewhere, in this chat. Follow steps 4 to 7 of `../research-mode/playbooks/literature-review.md` (run, file, Zotero candidates, chase references). Search by the behaviour without the user's mechanism words, include neighbouring materials and fields, and search for disagreement.
4. **Quote.** For each finding: claim, source, page, the passage, and what was read (abstract, full text, one figure). A claim read only in an abstract stays open.
5. **The user checks.** Only the user marks a row checked. Then: confirmed, corrected, disputed or open.
6. **Write back**, as in `abstraction-pspp` (`../abstraction-pspp/references/literature-review.md`):
   - `docs/literature-review/README.md`: each row names its question ID (`new` for one no question asks yet, updated once its file exists). Claims, gaps filled, explanations not thought of with the test that would separate them, others' performance with test conditions, disagreements.
   - New questions as new files in `docs/understanding/questions/`, with both lists empty.
   - `frame.md`: ask what was unexpected and whether A changes (section B), then what to compare against and whether it is new and important (section C). The user answers.
   - `decision-frames/log.md`: a `literature` entry. A round's entry is `F00 · literature`.
7. **Verify.** `../research-mode/scripts/frames.py build <project>`, and `check_references.py` when `references.yaml` exists.

A paper never moves a line into `I can explain`; only the user saying it does.

**Reply:** the depth, what each claim or gap now says and how far it was read, what waits for the user's check, and the new questions.
