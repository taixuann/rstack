# Set up rstack

1. Install the plugin: `/plugin marketplace add <path to research-space>`, then `/plugin install rstack@research-space` (or `bash rstack/scripts/install.sh [claude|codex|antigravity|all]`).
2. Run `/rstack:setup-research`. It bootstraps the `research-space/` workspace if needed (`projects/`, `literature-knowledge/`, `tools/`, `AGENTS.md`, `CLAUDE.md`, `README.md`), writes `research-profile.md` (citation style, statistics defaults, figure conventions) in the research-space root, optionally writes `~/.config/rstack/models.md` on T3 Code (or `~/.claude/rules/rstack-models.md` on non-T3 hosts), and checks which external tools/skills are missing.
3. Open a project and start with `/rstack:using-rstack` (if intent is unclear) or `/rstack:research-mode`.

## External tools and skills (where each lives)

Every tool, its install command, repo link and licence is in `skills/research-mode/references/tools.yaml` (table in the README under "Install these separately"). Check what is installed with `python3 skills/research-mode/scripts/tools_catalog.py check <workspace> --all`. `doc-coauthoring` is a skill: see `skills-manifest.yaml`.

Installing changes nothing until you invoke a skill.
