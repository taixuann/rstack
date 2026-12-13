---
name: swarm
description: "Fan out N parallel workers on independent slices or competing arms, drain them, and return one consolidated report. Use for /swarm, 'swarm this', or any task with parallel coverage, races, gauntlets, or exploration, such as one worker per paper, dataset, file, or sub-question."
---

# Swarm

In Hermes, read `skills/research-mode/references/hermes-adapter.md` once per session first. It maps the Claude Code names below to Hermes tools.

Open a todo list with: Frame, Fan out, Aggregate, Report.

## Frame
1. State the done predicate and the artifact or report the swarm returns.
2. Choose the shape: partition into slices, race N workers on identical briefs, or both. For a race declare the selection rule up front: `first pass`, `rank all`, or `best-of`.
3. Choose the worker model. On T3 Code, read the `swarm workers` line in `~/.config/rstack/models.md` (`$XDG_CONFIG_HOME/rstack/models.md` when set), or a playbook-named role (`literature workers`, `routine`, `critics`) when the caller specifies one, falling back to [Models](#models). For `auto` or `inherit-parent`, omit `target`. If `delegate_task` rejects an entry, fall back to the default and say so, then to another target of the same family from `orchestrator_capabilities`. On non-T3 hosts, read `~/.claude/rules/rstack-models.md` (`swarm workers` or the playbook-named role) when present.
4. Give each worker its own writable output location. When workers verify or measure something, the brief names the exact inputs (file versions, commit, dataset hash) and the method (sample count, what one sample is, order), and the worker records both.

## Delegation mechanism

On T3 Code, spawn all workers in one response via `delegate_task` (`mode: "async"`) with the step 3 `target` (left unset for `auto`/`inherit-parent`) and `isolation: "worktree"` for writers in a git repo. In Claude Science, use `host.delegate(...)` in the `repl` tool (run `help(host.delegate)` first; never guess its signature). On standalone Claude Code or Hermes, use the host's background subagent tool. If no sub-agent facility exists, run the workers one after another yourself and say the run was sequential. Every worker brief stands alone: goal, scope, exact slice, how to verify, what to report, and its own output path.

## Fan out
Spawn all workers in one step, in the background (or as `delegate_task` `mode: "async"` calls on T3 Code). Reports use `PASS`, `ISSUES`, or `BLOCKED`, each with evidence. A worker that can prove a defect lists every defect it can prove, not only the first. If a worker drops out, proceed with N-1 and note it.

## Aggregate
Read the terminal results. Drop a result that omits the inputs and method its brief names and respawn that worker once; after a second miss record a gap. A gap is not a pass. For coverage, every required slice needs a result. For a race, apply the declared rule. Do not paste raw worker output.

## Report
One consolidated report: result table, one-line issues, gaps or dropouts, and the race rule when used.

## Models

Role defaults on T3, stamped from `models.json`. A role line in `~/.config/rstack/models.md` (`$XDG_CONFIG_HOME/rstack/models.md` when set) overrides each one; `/setup-research` writes it. When missing, fall back to `~/.claude/rules/rstack-models.md` (or `$CODEX_HOME/rstack-models.md`). An entry splits at its first `/` into `providerInstanceId`, `model`, and `options` for `delegate_task`'s `target`; `inherit-parent` or `auto` omits `target`.

- swarm workers: `claudeAgent/claude-opus-5-5 effort=high`

---
Adapted from the pstack plugin (cursor/plugins, MIT License, (c) 2026 Lauren Tan), generalised for any domain and agent harness.
