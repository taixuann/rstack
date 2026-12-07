# Research Space

Reproducible scientific research workspace powered by `rstack`.

## Structure

- `projects/<name>/` — Individual research projects, each with its own `README.md` (`state:`), `AGENTS.md`, `CLAUDE.md`, `data/raw/`, `docs/`, and `analysis/`.
- `literature-knowledge/` — Cross-project lab wiki for shared protocols, methods, and reference notes.
- `tools/` — Workspace-local tools and virtual environments (listed in `tools/README.md`).
- `research-profile.md` — Your research defaults (citation style, target journals, statistics, figure conventions), created by `/rstack:setup-research`.

## Quick start

1. Run `/rstack:setup-research` to configure your `research-profile.md` and check external tools.
2. Initialize a project with `/rstack:init projects/<name>`.
3. Run `/rstack:research-mode` inside a project to execute the playbook matching its current phase.
4. Use `/rstack:wiki-mode` to maintain cross-project protocols in `literature-knowledge/`.
