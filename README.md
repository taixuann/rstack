# rstack

The research counterpart to [pstack](https://github.com/cursor/plugins/tree/main/pstack). pstack helps you write less, higher quality code. rstack helps you run research projects the same way: state the question, pick a playbook, delegate deliberately, and verify every number against a file.

rstack has 20 playbooks, 27 principles and one agent (`critic`, six modes), plus 26 bundled domain skills. You never pick among them by hand: `/rstack:research-mode` reads the project's state and the task, then picks the playbook. For project learning notes use `/rstack:learn-mode`; for cross-project lab wiki protocols use `/rstack:wiki-mode`; for meta workflow governance use `/rstack:playbook-control`.

## The four parts

```mermaid
flowchart LR
  D["2. Design<br/>question, hypothesis, power, protocol"] --> A["1. Analysis<br/>plan, run, review, package"]
  M["3. Admin<br/>tasks, docs, state gates"] -.keeps in step.-> D
  M -.keeps in step.-> A
  S["4. Support<br/>figure it out, correct, reflect"] -.improves.-> D
  S -.improves.-> A
```

| Part | Use it when | Playbooks |
|---|---|---|
| **1. Analysis** | You have data and need figures and claims you can defend | `analysis-plan`, `analysis-run`, `analysis-review`, `package-results`, and the `critic` agent. Every figure gets its own provenance folder |
| **2. Experimental design** | You are choosing what to measure, how many, and how to test it | `experimental-design`, with `statistical-power`, `hypotheses` and `what-if-oracle` |
| **3. Project admin** | You need the project to stay organised and in sync | `project-admin` (tasks, docs, exit review, phase briefs; the only writer of `tasks.md`, mirrored to Todoist), plus `init` and `setup-research` |
| **4. Support** | The task matches no playbook, or the method itself needs fixing | `playbook-control` (`figure-it-out`, `correct`, `reflect`, `skill-creator`) |

Before and after those four, rstack also covers the literature loop (`literature-review`, `inquiry`, `report-init`) and raw-data intake (`raw-intake`), the write phase (`paper-preparation`, `paper-writing`, `paper-critique`, `paper-reconcile`, `paper-package`, `presentation`, `peer-review`, `reviewer-response`; the user writes every paragraph), plus `experiment-log`, `using-rstack` (intent router), `learn-mode` (project understanding) and `wiki-mode` (cross-project lab wiki). The full list is in [docs/references/playbooks.md](docs/references/playbooks.md).

## Principles

Every part follows a small set of principles, stored in `skills/research-mode/principles/`. Some apply everywhere, some to one part only. [docs/guide/06-principles.md](docs/guide/06-principles.md) lists them.

## Install these separately

rstack coaches papers and slides but never writes their prose; it does not view raw files or search the web itself. It calls these tools, which install outside rstack. Without one, only the step that uses it is skipped. `/rstack:setup-research` lists which are missing.

| Tool | Used for | Where it installs | How |
|---|---|---|---|
| [`/hyperresearch`](https://github.com/jordan-gibbs/hyperresearch) | Literature search and deep research (**Literature review**, **Inquiry**) | Python CLI + vault in `~/academic-space` (or `research-space` root so projects share one vault) | `pip install hyperresearch`, then `hyperresearch install` in that folder |
| [raw-viewer](https://github.com/taixuann/raw-viewer) | Inventory and look at `data/raw/` (**Raw intake**) | Global CLI on `PATH` (`~/.local/bin/raw-viewer`) + macOS app | Follow that repository's README; `setup-rawviewer` configures each project |
| `zotero-cli` | Read and write the Zotero library (papers, annotations) | Global CLI on `PATH` (`~/.local/bin/zotero-cli`), installed as a `uv` tool from [zotero-mcp](https://github.com/54yyyu/zotero-mcp). rstack bundles only the `zotero-cli` skill | `uv tool install zotero-mcp-server`, then see `zotero-cli` skill for first-run check |
| [`qmd`](https://github.com/tobi/qmd) | Local hybrid search over each project (excluding `**/data/**`) and `wiki/` (**Inquiry**) | Global Node/Bun CLI on `PATH` (`@tobilu/qmd`). rstack bundles only the `qmd` skill | `npm install -g @tobilu/qmd` (update: `npm update -g @tobilu/qmd`), then `qmd collection add` and `qmd embed` |
| `figrecipe` | Publication-quality figures, presets, and `figrules` checks (**Analysis plan**, **Analysis run**) | Workspace `tools/figrecipe/` (with `.venv/bin/python` and `presets/` used by `rstack_run.py`) | Clone/install into `research-space/tools/figrecipe` and create `.venv` (`uv sync` / `pip install -e .`) |
| `doc-coauthoring` | Co-authoring `docs/understanding/`, `fundamental/`, and lab `wiki/` (**learn-mode**, **wiki-mode**, **Report init**) | Global (`~/.claude/skills/doc-coauthoring/`) or project (`.claude/skills/doc-coauthoring/`) | Copy `doc-coauthoring` from [anthropics/skills](https://github.com/anthropics/skills) into global or project skills |
| [`claude-scientific-writer`](https://github.com/K-Dense-AI/claude-scientific-writer) | Posters, grants, thesis chapters (planned, not built) | A Claude Code plugin | `claude plugin marketplace add K-Dense-AI/claude-scientific-writer` |
| Todoist (MCP) | Mirror of `tasks.md` | Your host's MCP connector list | Add the Todoist connector in your host |

The optional domain skills (`neurokit2`, `lab-hardware-cad`, `analytical-method-validation`, `iso-standards-readiness`, `scholar-evaluation`) are listed with their sources in `skills/research-mode/references/skills-manifest.yaml`.

## Install

One command per host (GitHub: `taixuann/rstack`):

```bash
claude plugin marketplace add taixuann/rstack && claude plugin install rstack@rstack   # Claude Code
```

```bash
codex plugin marketplace add taixuann/rstack && codex plugin add rstack@rstack   # Codex
```

```bash
agy plugin install https://github.com/taixuann/rstack   # Antigravity (converts the Claude Code manifest)
```

```bash
hermes plugins install taixuann/rstack --enable && hermes plugins auto-update on   # Hermes (per bot: hermes -p <bot> ...)
```

Hermes loads the skills as `rstack:<name>`. Claude-only names (`Agent`, `AskUserQuestion`, the Stop hook) map to Hermes tools in [the adapter](skills/research-mode/references/hermes-adapter.md); each entry skill points at it. `hermes plugins update rstack` updates by hand.

Or run `bash scripts/install.sh [claude|codex|antigravity|hermes|all]` from a clone to install or update on every host present (Antigravity: clones into `~/.gemini/config/plugins/rstack`).

Claude Code leaves auto-update off for third-party marketplaces. Turn it on in `/plugin` > Marketplaces > `rstack`, or update once with `claude plugin update rstack@rstack`. In Claude Code on the web, declare rstack in the repo's `.claude/settings.json` (`extraKnownMarketplaces` and `enabledPlugins`); it loads from the second session on.

## Get started

1. Run `/rstack:setup-research` to write your research profile.
2. Start a project with `/rstack:init projects/res_<name>`.
3. Use `/rstack:research-mode` whenever you do research that needs rigor. Commands take the `rstack:` prefix.

New here? The [guide](docs/guide/README.md) walks through a first task. Stuck? Ask `/rstack:research-help`.

## A project at a glance

A project's `README.md` carries a research state: explore → design → analysis → write → closed. Work must fit the state, and a state changes only at a gate you approve.

| Folder | Holds |
|---|---|
| `data/raw/` | Raw data. Immutable |
| `docs/inputs/` | What came in: proposals, supervisor notes. Never edited |
| `docs/literature-review/` | One folder per paper, cross-paper notes, search reports |
| `docs/rstack/` | The tasks, the project's documents (`phase:` in front matter), `reviews/`, and decisions |
| `analysis/` | Derived work, each number traced to a script. [How it runs](docs/guide/analysis-runner.md) |
| `.rstack/provenance/` | One folder per figure run: inputs with hashes, scripts, environment, log, checks, review |

## Docs

- [Docs index](docs/README.md) and [Guide](docs/guide/README.md): modes, scripts by phase, and a first task step by step
- [Playbooks](docs/references/playbooks.md) and [the analysis runner](docs/guide/analysis-runner.md)
- [State charts](docs/references/statechart/README.md) of the project states (TLA+ models)

## Maintainers

Edit `rstack/` in the `research-space` repo, then `scripts/check_plugin.py` and `scripts/publish.sh [--push]`. Never use `git subtree push`: that repo's history contains skills that cannot be redistributed.

## Credits

- **Principles.** The 27 principles are written by the maintainer, taixuann.
- **Domain skills.** Most of the bundled domain skills are adapted from K-Dense's [scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills) and [claude-scientific-writer](https://github.com/K-Dense-AI/claude-scientific-writer) (MIT). Each adapted skill records its `upstream` and license in its own front matter; `LICENSE` lists the rest (zotero-mcp, Anthropic's `skill-creator`, Pele).
- **Workflow and modes.** Adapted from pstack (cursor/plugins, MIT License, (c) 2026 Lauren Tan).
