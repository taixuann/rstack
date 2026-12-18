You have `rstack` on T3 Code.

The model sheet below is the user's setting for every `rstack` subagent, `critic`, and panel seat.

Delegation:
1. The main chat runs the playbook itself: interviews, framing, quick one-file edits and final synthesis. Subagents do leaf work.
2. A playbook step with more than 2 independent works (files, datasets, papers, figures or folders that do not collide on one output) goes out in parallel through `delegate_task` (`mode: "async"`), using `swarm workers`, `literature workers`, or `routine`.
3. Start every working subagent, `critic`, and panel seat with `delegate_task` and the target from its role's line in the sheet, also when that line names this chat's own provider and model. Use `routine` for mechanical, formatting, bulk-reading, raw-intake, doc-sync and context-scout work. Native subagent tools (`Agent`, `spawn_agent`, `invoke_subagent`) run at this chat's model and level and cannot set reasoning options, so keep them for quick read-only lookups.

Read the sheet file only when no sheet is shown below, before the first subagent, `critic`, or panel in a session: `~/.config/rstack/models.md` (`$XDG_CONFIG_HOME/rstack/models.md` when set), falling back to `~/.claude/rules/rstack-models.md` (or `$CODEX_HOME/rstack-models.md` on Codex) when missing.

A `delegate_task` child is a leaf: it does the work itself and starts no subagent unless its brief names one.
