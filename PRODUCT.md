# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Delegated: Astro for the landing page plus Starlight for the docs section, built from the repo's own markdown. The user was offered the choice and left it to the implementer. The site code lives in `site/` inside this repository. Hosting is GitHub Pages, under a `/rstack` base path (a merge to `main` deploys it).

## Users

Researchers (graduate students, lab members, independent scientists) who already work with an AI coding assistant such as Claude Code, Codex, Antigravity or Hermes and are deciding whether to adopt rstack. They arrive from a GitHub link or a recommendation, usually with one question: what is this, and will it fit how I work.

Jobs on the site:
1. Understand what rstack does and what it does not do (it never writes the user's prose).
2. Install it on their host with one command.
3. Find the right playbook, skill or guide chapter for the task at hand.

## Product Purpose

rstack is a research plugin for AI assistants. It is the research counterpart to pstack: where pstack helps write less, higher-quality code, rstack helps run research projects the same way. The user states the question, `research-mode` reads the project state and picks one playbook, work is delegated deliberately, and every number is checked against a file. Success for the site is that a visitor can install rstack or find the playbook they need without reading the repository.

## Positioning

Every number in a result is verified against a file, and the work is labelled by how it was checked. A generic AI assistant gives an answer; rstack ties each claim to evidence the researcher can open, and shows how far that evidence was checked.

## Operating Context

- A project's `README.md` carries a research state: explore, design, analysis, write, closed. Work must fit the state, and a state changes only at a gate the user approves.
- Four parts form the main path (Design, Analysis, Writing, Presentation); Admin and Support run around all of them.
- Installed per host with one command (Claude Code, Codex, Antigravity, Hermes). `/rstack:research-mode` is the entry point.
- External tools (hyperresearch, qmd, raw-viewer, zotero-cli, figrecipe and others) install separately and are listed in `skills/research-mode/references/tools.yaml`.

## Capabilities and Constraints

- Counts come from `plugin.json`: 21 playbooks, 27 principles, one agent (`critic`, six modes), 26 bundled domain skills. The site must never hardcode a count that can drift; a site check script fails the build on mismatch.
- Content sources: `skills/research-mode/playbooks/`, `skills/*/SKILL.md`, `docs/guide/`, `docs/references/playbooks.md`, `skills/research-mode/references/tools.yaml`.
- Evidence labels used by rstack: `[user]`, `[source-checked]`, `[verified: cite]`.
- Repository rules: the plugin check keeps a list of retired names that must not appear in repo files, so describe visual styles in plain words and avoid brand names of other products.
- The built site must add little to the plugin install size; `node_modules` and `dist` stay out of git.
- No network calls in built pages beyond what the host needs.
- Undecided: custom domain, analytics (default none).
- The site has two voices. The landing page persuades: a soft gradient hero, rounded cards and isometric figures, one deep green accent. The docs are read: quiet, ruled, no boxes around prose. `/demo/` is a generated try-it dashboard on example data, with its own flat style (`skills/research-mode/references/dashboard-style.md`). `DESIGN.md` has the rules for each.

## Brand Commitments

Name is lowercase `rstack`. Author is taixuann, licence MIT. Voice is plain and exact: short sentences, no hype, no emoji. The repo README is the existing source of tone.

## Evidence on Hand

- The README, the guide chapters in `docs/guide/`, the playbook table, the Mermaid parts diagram, and the tool catalog are real content to reuse.
- Absent, and not to be fabricated: user testimonials, case studies, download counts, adopter logos, screenshots of a live project.

## Product Principles

1. Show the evidence, not the claim: wherever the site states something about rstack, it points to the file that backs it.
2. Two clicks from the landing page to any playbook, skill or guide chapter.
3. Generated from the repo, never copied by hand, so the site cannot disagree with the plugin.
4. Quiet where people read: the docs and the demo have no decoration. The landing page may be soft and bright (gradient, rounded cards, one accent word in italic serif), but decoration never carries meaning and never delays the install command or the way to a playbook.
5. Install before explain: the one-line install per host is always within reach.

## Accessibility & Inclusion

Keyboard focus visible everywhere, reduced-motion respected (the hero drift, scroll-in fades and hover lifts all stop, and nothing is hidden without script), light and dark mode, no horizontal scroll at 390px width. Readers include non-native English speakers, so copy stays plain.
