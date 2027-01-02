---
frame: F<NN>
---

# F<NN> setup tasks

Tick each task as it finishes. Each agent task needs its evidence on the same line after `Evidence:`. Only the user closes the user tasks. A document counts as complete only when it is verified and the user has read it.

## Setup

- [ ] Question rounds answered and saved in `docs/inputs/` | Evidence:
- [ ] Samples in `decision-frames/samples.yaml` with every field (`level`, `structure`, `configuration`, `crossbar` if crossbar, `area`, `made`) | Evidence:
- [ ] `frame.md` intention, goal and main question | Evidence:
- [ ] `frame.md` hypotheses, rivals and "wrong if" (user's words, or `none (exploratory): <why>`) | Evidence:
- [ ] `frame.md` samples table matches `decision-frames/samples.yaml` | Evidence:
- [ ] Analysis plan in `analysis.md`, one map per characterization (raw, processing, number, compare, verify with ranges) | Evidence:
- [ ] Figures and checkpoints per characterization in `analysis.md` | Evidence:
- [ ] `procedure/` written | Evidence:
- [ ] Slide `Goal and Overview` | Evidence:
- [ ] Slide `Samples` | Evidence:
- [ ] Method slide per characterization (or `Plan:` says method not recorded) | Evidence:
- [ ] Slides built and every page looked at | Evidence:
- [ ] Documents verified (every number, sample ID and claim in `frame.md`, `analysis.md` and the slides checked against a file or the user's saved answers) | Evidence:
- [ ] `frames.py check` clean | Evidence:

## User

- [ ] You have read the documents (user) | Evidence:
- [ ] Lock (user)
