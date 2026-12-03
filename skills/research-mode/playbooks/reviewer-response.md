### Reviewer response

Phase: closed. Answer reviewer comments on a submitted manuscript with full 1-to-1 traceability. Specific principles: `principle-academic-ai-integrity`, `principle-sources-not-memory`, `principle-the-user-writes-the-prose`.

1. **Build the R&R Traceability Matrix.** Record every comment in `docs/rstack/writing/<piece>/review/rr-matrix.tsv` (or `.md`): `ID | Reviewer | Comment | Action (change / clarify / disagree) | Manuscript location (file:line) | Evidence / Run ID | Status`.
2. **Execute changes and re-runs.** For each **change** action, the user updates the manuscript under `docs/writing/<piece>/` and quotes the new text with its exact location in the matrix. Rerun analyses in `analysis/` via `rstack_run.py` whenever a comment requires new numbers or controls.
3. **Disagree only with evidence.** Reply politely, specifically, and strictly from verified files/runs. Never send any response sentence without human verification (`principle-academic-ai-integrity` Rule 10).
4. **Verify consistency.** Run `number_check.py draft <project> <piece>` and a final **Peer review** check on the revised draft. Verify no number in the response letter differs from the manuscript.
5. **Hand off to Project admin.** Log the completed R&R round in `docs/rstack/decisions.tsv` and update `docs/rstack/tasks.md`.

*Design credit:* R&R traceability matrix pattern adapted from `Imbad0202/academic-research-skills` (CC BY-NC 4.0).

**Reply:** the R&R traceability matrix summary, point-by-point response status, `number-check` result, and any comment still open.

## Done when

Checked by `scripts/verify_playbook.py` (start it with `start reviewer-response piece=<piece>`). Items: file (R&R matrix), decision (a new `decisions.tsv` row).

- file docs/rstack/writing/{piece}/review/rr-matrix.*
- decision
