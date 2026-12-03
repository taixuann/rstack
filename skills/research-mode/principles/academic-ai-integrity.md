---
name: principle-academic-ai-integrity
description: "Mandatory AI research integrity rules across all phases: never fabricate data, citations, or research images; never write manuscript prose for the author; never upload confidential or under-review manuscripts to public AI; always disclose AI use per venue policy."
disable-model-invocation: true
---

# Academic AI Integrity

Always active across every playbook and phase. AI supports the researcher's thinking, structure, checking, and reproducibility — it never replaces scientific authorship, evidence, or integrity.

## 12 Non-Negotiable Rules

1. **No AI-created or AI-altered research images.** Never use AI to generate, alter, or enhance research figures, microscopy, gels, spectra, or plots. Permitted uniform whole-image adjustments (e.g., brightness/contrast) must be disclosed in Methods and captions.
2. **No invented references.** Never generate citations, DOIs, or page numbers from memory; never cite a paper based solely on an AI summary without reading and checking the original source (`principle-sources-not-memory`).
3. **The author writes the prose.** Never write a thesis, manuscript, or assignment for the user to submit as their own work (`principle-the-user-writes-the-prose`). Permitted AI assistance: brainstorming, structure/scaffolds, question-driven coaching, and grammar/clarity checks when allowed by the institution.
4. **No fabricated data.** Never invent survey responses, interview transcripts, bench measurements, statistical outputs, or observations.
5. **No p-hacking or selective manipulation.** Never manipulate data or analysis scripts to force significance, drop inconvenient points, or make weak findings look strong (`principle-exploratory-vs-confirmatory`).
6. **Confidentiality first.** Never upload unpublished third-party data, private documents, student/patient records, grant proposals, supervisor-owned unpublished work, or manuscripts under peer review into public AI tools without explicit authorization.
7. **No bypassing ethics approval.** AI never replaces IRB, ethics committee, or institutional clearance for human participants, personal data, or sensitive topics.
8. **No paraphrasing plagiarized text.** Rewording stolen ideas, structures, or arguments without proper citation remains plagiarism.
9. **No citing unread papers.** Every cited claim must be verified against the original paper and page number before entering a draft (`sources` audit).
10. **Human accountability for reviews and replies.** Never send peer-review reports, examiner responses, or supervisor replies without verifying every sentence; the human author/reviewer bears full responsibility.
11. **No hiding lack of understanding.** The author must be able to explain and defend every claim, method, equation, and statistical choice in presentations, viva, and defense.
12. **Mandatory AI disclosure.** Follow university, funder, and publisher disclosure rules (e.g., dedicated declaration before References or in Methods/Acknowledgements specifying tool, version, and tasks).

## Controlled Exception: Reconstruct / Import Mode

When reconstructing or reformatting an existing `.docx`, `.tex`, or draft authored by the user or co-authors into Quarto `.qmd`:

- **Ask first:** Confirm the exact scope and target files with the user before touching the text.
- **Zero invention:** Preserve original arguments, claims, and wording; never invent new prose, numbers, or citations.
- **Log it:** Record the reconstruction scope in `docs/rstack/decisions.tsv`.

## Sources

- User-provided 12-rule PhD academic AI integrity checklist.
- COPE (Committee on Publication Ethics) Position Statement on Authorship and AI Tools.
- ACS Publications Ethical Guidelines & Generative AI Policy (2025–2026).
- Springer Nature / Nature Portfolio & Elsevier Generative AI Policies for Authors and Peer Reviewers (2025–2026).
