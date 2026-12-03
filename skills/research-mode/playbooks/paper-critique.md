### Paper critique

Phase: write, stage: critique. Output: review files in `docs/rstack/writing/<piece>/review/`, and a draft the user revised until it passes. Nothing here edits the draft except an accepted mechanical fix. Enforce the parallel 1-to-1 Report-Writing sync rule (`analysis/` -> `report/` -> `writing/`): if a critique finding requires a new number, figure, or claim, update `analysis/` and `docs/reports/<topic>/` (`gate ... back-to-prepare` on the user's word) before updating `docs/writing/<piece>/`. Specific principles: `principle-the-user-writes-the-prose`, `principle-fixes-need-a-yes`, `principle-academic-ai-integrity`. Skills: `number-check`, `peer-review`, `scientific-critical-thinking`, `academic-humanizer`, `citation-management`, `swarm`, `audit` (optional cross-vendor check when confidentiality permits). Agent: `critic`. Reads the draft, `docs/reports/<topic>/`, `docs/rstack/writing/<piece>/`. Writes `docs/rstack/writing/<piece>/review/` and `findings.tsv`.

1. **Number check.** Validate the bibliography with `citation-management` (`validate_citations.py`), then run `number_check.py draft <project> <piece>` and save the output to `docs/rstack/writing/<piece>/review/<date>-numbers.txt`. Any FAIL stops here: the user fixes the draft first.
2. **Blind 4-group `/swarm` review.** Fan out 4 independent, blind worker groups (each writes only its own file, zero cross-visibility; use `audit` only when cross-vendor diversity is needed and confidentiality permits):
   - **Group 1 (reader):** receives the draft folder only; writes `<date>-reader.md` (what the paper claims, how, and with what limits).
   - **Group 2 (evidence):** receives the draft, `docs/reports/<topic>/`, and `<date>-reader.md`; runs `number-check` and claim/citation checks into `<date>-evidence.md`.
   - **Group 3 (referee panel):** 2–4 anonymized `critic` workers in referee mode (Journal-Fit + Evidence Rigor + 1 Hostile / Devil's Advocate red-team slot) using `peer-review`; each writes `<date>-referee-<id>.md`.
   - **Group 4 (prose):** receives the draft, `references/paragraph-quality.md`, and `academic-humanizer`; flags AI-isms and prose gaps into `<date>-prose.md` (never rewrites prose).
3. **Aggregator gate and consensus matrix.** Open each review file. Drop any finding lacking verified `file:line` evidence and note that it was dropped. Synthesize a consensus matrix (`docs/rstack/writing/<piece>/review/<date>-concerns.csv`, `concern x worker`) so issues raised by multiple groups rank first, then add confirmed findings to `findings.tsv`: `writing.py finding <project> <piece> add --round N --mode <mode> --severity <blocks|should-fix|note> --location file:line --text "..."`. A finding the ledger already holds as rejected is not added again unless there is new evidence; say so.
5. **Decide with the user, one finding at a time,** in order: blocks, should fix, note. The user decides each: fix it, or reject it with a reason in their own words. Record it: `writing.py finding <project> <piece> set <id> rejected --reason "..."`, or `set <id> fixed` after the user's edit and a re-check of that line. The user edits the text. You apply only accepted mechanical fixes and log every accepted mechanical change (file, line, before, after) to `docs/rstack/writing/<piece>/review/changelog.tsv` so **Paper reconcile** can auto-draft the AI Disclosure Statement.
6. **Understanding check.** Confirm the author can explain and defend every challenged claim, statistical choice, and method raised in the critique without relying on unverified AI summaries (`principle-academic-ai-integrity`).
7. **Run again** from step 1 after the user's edits, as the next round, with new files. Give each critic the ledger (`docs/rstack/writing/<piece>/findings.tsv`) so it does not raise a rejected finding again. If the count of open findings does not fall from one round to the next, stop and tell the user: the text or the report needs a decision, not another round.
8. **Pass and handoff.** Run `writing.py gate <project> <piece> critique-passed --approved-by-user` on the user's word. It refuses while the number check fails, a reader or evidence file is missing, or a finding that blocks is open. Run **Project admin** to log the gate in `docs/rstack/decisions.tsv` and update `docs/rstack/tasks.md`.
9. **After the critique.** The critic is one more reviewer. Tell the user the piece proceeds to **Paper reconcile** (provenance, claim-faithfulness, and AI disclosure lock) and to co-authors and the supervisor; their comments enter the same ledger with `--mode people`.

*Design credits:* Hostile/red-team panel and `concern x reviewer` matrix adapted from `AlexWortega/ai-peer-review-skill` (MIT); Journal-Fit & Devil's Advocate framing from `Imbad0202/academic-research-skills` (CC BY-NC 4.0); hostile-review -> purge AI-isms -> changelog-to-disclosure loop from `@Fred834567`.

**Reply:** the number-check result, the count of findings per file by severity, what the user fixed and rejected, what no critic could check, and whether it passed.

## Done when

Checked by `scripts/verify_playbook.py` (start it with `start paper-critique piece=<piece>`). Items: file (`findings.tsv`), decision (a new `decisions.tsv` row).

- file docs/rstack/writing/{piece}/findings.tsv
- decision
