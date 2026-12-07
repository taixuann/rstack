### Paper reconcile

Phase: write, stage: reconcile. Mandatory pre-submission verification gate (parallel to **Analysis reconcile**): enforces 1-to-1 parity between `docs/reports/<question>/` (Evidence) and `docs/writing/<piece>/` (Manuscript), confirming claim-faithfulness (`L3`), experiment-provenance alignment, `sources.lock.yaml` sha256 figure lock (zero AI images), 7-mode AI failure check, `number-check`, `check_output.py` on `.pdf`/`.docx`/`.tex`, and a changelog-backed AI disclosure statement. Any Report-Writing mismatch blocks submission until resolved in `analysis/` and `docs/reports/<question>/` first.

Specific principles: `principle-sources-not-memory`, `principle-explain-the-number`, `principle-prove-it-works`, `principle-academic-ai-integrity`. Skills: `sources`, `citation-management`, `number-check`, `venue-templates`, `show-me-your-work`. Reads `docs/writing/<piece>/`, `docs/reports/<question>/`, `docs/literature-review/`, `analysis/`. Writes `docs/rstack/writing/<piece>/review/`, `docs/writing/<piece>/media/sources.lock.yaml`, `docs/rstack/decisions.tsv`.

1. **Claim-faithfulness (`L3`) & citation audit (`sources` + `citation-management`).** Validate `docs/writing/<piece>/references.bib` with `citation-management` (`validate_citations.py`: every DOI resolves, no duplicate keys or missing fields). Run a `sources` audit on the full manuscript against Zotero / `docs/literature-review/papers/` notes and classify every cited claim as `supported`, **claim-not-supported** (real paper cited for a claim it does not make), **fabricated-reference**, or **anchorless** (missing page/locator). Save the provenance table to `docs/rstack/writing/<piece>/review/<date>-sources.md`. Any non-supported class blocks submission until the user fixes it.
2. **Experiment-provenance alignment & figure lock (`sources.lock.yaml`).**
   - Verify 100% of figures and panels in `docs/writing/<piece>/media/figures.yml` trace via sha256 (`media/sources.lock.yaml`) to `analysis/` outputs, run IDs, and immutable `data/raw/`. Confirm **zero AI-generated or AI-altered research images**; any permitted uniform whole-image brightness/contrast adjustment must be disclosed in Methods and the figure caption.
   - Grade every experiment-backed claim against `method/log.md` and `analysis/` as **ALIGNED**, **OVERSTATED** (e.g., single batch or modified SOP generalized too broadly), or **NOT SUPPORTED BY PROVENANCE**. Any overstated or unsupported claim blocks submission.
3. **7-mode AI research failure checklist & number check (`number-check`).** Run `number_check.py draft <project> <piece>` across the full manuscript (abstract, body, tables, captions, SI; 0 FAILs required). Explicitly verify off the 7-mode AI failure checklist (Lu et al., 2026 *Nature*): (1) implementation bugs, (2) hallucinated results, (3) shortcut reliance, (4) bug-as-insight reframing, (5) methodology fabrication, (6) frame-lock, (7) citation hallucinations.
4. **Build and check final output (`venue-templates`).** Render the final Quarto `.qmd` manuscript to `.pdf` (default primary output; also render `.docx` when collaborating with supervisors/co-authors or required by the venue, or compile `.tex` when the venue mandates LaTeX source). Run `venue-templates/scripts/check_output.py` on the built output (`--publisher <venue> --widths <w>`).
5. **Auto-draft AI disclosure statement & Project admin handoff.** Synthesize `docs/rstack/writing/<piece>/review/changelog.tsv` (accepted mechanical fixes / reconstruct actions) and `decisions.tsv` into a draft **AI Disclosure Statement** matching the venue policy in `target.md` (tool, version, tasks) for the user to verify and insert. Confirm no confidential third-party data appears without permission. Hand off to **Project admin** to record the pre-submission freeze in `docs/rstack/decisions.tsv`, close completed writing tasks in `docs/rstack/tasks.md`, and refresh `docs/reports/<question>/README.md`.

*Design credits:* `L3` claim-faithfulness, experiment-provenance alignment, and 7-mode failure checklist adapted from `Imbad0202/academic-research-skills` (CC BY-NC 4.0) & Lu et al. (2026, *Nature*); changelog-to-disclosure loop from `@Fred834567`.

**Reply:** the `sources` `L3` audit summary, experiment-provenance alignment & `sources.lock.yaml` sha256 status, 7-mode & `number-check` results, `check_output.py` result, AI disclosure draft status, and whether the manuscript is cleared for submission.

## Done when

Checked by `scripts/verify_playbook.py` (start it with `start paper-reconcile piece=<piece>`). Items: file (sources audit and figure lock), decision (a new `decisions.tsv` row).

- file docs/rstack/writing/{piece}/review/*-sources.md
- file docs/writing/{piece}/media/sources.lock.yaml
- decision
