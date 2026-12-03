# rstack in Hermes

rstack is written for Claude Code. In Hermes, read this file once per session before you follow an rstack skill, then map each Claude name with the tables below. If a name has no row, drop it and say so. Never pass a field the tool schema rejects.

`<rstack>` is the folder that holds `skills/`, `agents/`, `scripts/` and `docs/`. Installed as a Hermes plugin it is `$HERMES_HOME/plugins/rstack` (`~/.hermes/profiles/<bot>/plugins/rstack` for a bot). Skills load as `rstack:<name>`.

## Tools

| Claude Code | Hermes |
| --- | --- |
| `Agent`, `Task` tool, `subagent_type` | `delegate_task`. One entry in `tasks` per subagent; several entries run in parallel. Children know nothing of this chat: put every path, the question, and the skill file to read in `context`. |
| `AskUserQuestion` | `clarify`. One call holds up to 5 independent questions. Without `clarify` (cron, one-shot), ask in plain text and stop. |
| Run another rstack skill (`/rstack:name`, "the **name** skill") | `skill_view` with `rstack:<name>`. For a subagent, give the absolute path of `<rstack>/skills/<name>/SKILL.md` to read. |
| `agents/critic.md` as a subagent | A `delegate_task` entry whose `context` starts with "Read `<rstack>/agents/critic.md` and follow it", then the mode, the thing to review, and the one file it may write. Its `model: sonnet` and `effort: high` lines are advice; see Models. |
| `Read`, `Grep`, `Glob`, `Write`, `Edit`, `Bash` | `read_file`, `search_files`, `search_files` (target files), `write_file`, `patch`, `terminal`. |
| `WebFetch`, `WebSearch` | `web_extract`, `web_search`. Pages that need JS or a login: `browser_exec`. |
| TodoWrite | `todo_list`, or keep the list in your reply. |
| Background agents, waiting on them | `delegate_task` results come back as a new message between turns. End the turn with a one-line status. Never poll. |
| `${CLAUDE_PLUGIN_ROOT}` | `<rstack>` (above). |
| `.claude/` project folders, `~/.claude/skills/` | Hermes: `$HERMES_HOME/skills/`. A skill rstack names as external (`doc-coauthoring`, `qmd`, `zotero-cli`) is found with `skills_list`; if missing, say so and skip only that step. |

## Subagents

- Children cannot spawn children and cannot call `clarify`. The chat that runs the skill owns every spawn; a delegate that would spawn returns the request instead.
- Read-only brief ("review, do not edit"): put "Read-only: do not edit, create or delete files" in `context`. The critic may write only its one review file.
- `delegate_task` returns a summary, not a diff. Check `git status --porcelain` and the files yourself before you trust a report.
- Parallel fan-out (swarm, arena, interrogate, reflect reviewers): one `tasks` entry per worker, in one call.

## Models

`setup-research` writes the model file to `~/.claude/rules/rstack-models.md`. In Hermes write it to `$HERMES_HOME/rstack-models.md` and read it at the start of a run if it exists. Hermes has two modes; look at the `delegate_task` task items.

- **Routed** (items have `option`; the `advanced-delegation` plugin): map each role's model and effort to the route named `<family>-<effort>` (`sonnet-high`, `opus-xhigh`). No exact route: the same family's nearest, and say so. Never switch family.
- **Single-model** (no `option`): every child runs on one model. Put the effort in `context` ("work at high effort") and say once that the panel is single-model.

Default for this bot is small or medium effort. Raise it only when Tai asks.

## Hooks

The Stop hook in `hooks/hooks.json` does not run in Hermes. Before you declare a playbook done, run it by hand from the project folder:

```
python3 <rstack>/skills/research-mode/scripts/verify_playbook.py check
```

`start` writes the marker when a playbook begins; `check` reports what is missing.

## Left out in Hermes

`skill-creator` description optimisation (`run_eval.py`, `improve_description.py`) shells out to `claude -p`. Skip it unless the `claude` CLI is on the PATH.

## House rules that win over a step

Ask before sending anything outside the chat. Never handle secrets by hand. Ask before creating cron jobs or changing config. The user writes every paragraph of a paper; that rule does not bend.
