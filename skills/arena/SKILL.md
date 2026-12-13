---
name: arena
description: "Spawn N parallel candidates at the same task, pick a base, and graft the strongest parts of the losers into it. Use for /arena, 'arena this', or when one attempt at a non-trivial artifact (an experimental design, analysis plan, figure, draft, or code) would lock in the wrong shape."
---

# Arena

In Hermes, read `skills/research-mode/references/hermes-adapter.md` once per session first. It maps the Claude Code names below to Hermes tools.

Todo list: Frame, Fan out, Cross-judge, Pick, Graft, Verify.

## Frame
Every candidate gets the same prompt, so the prompt is the contract.
1. State the artifact each candidate produces.
2. Derive a rubric of 3-6 concrete, gradeable criteria for this task. The rubric is for the picker; candidates see only the task.
3. Choose the runners. On T3 Code, read the `arena runners` line in the model sheet (`~/.config/rstack/models.md`, or `$XDG_CONFIG_HOME/rstack/models.md` when set), defaulting to one runner per entry in [Models](#models). An `auto` or `inherit-parent` entry runs on the parent model (omit `target`). If `delegate_task` rejects an entry, fall back to another target of the same family from `orchestrator_capabilities` or drop it, keep at least two runners, and say so. On non-T3 hosts, choose at least two runners using `~/.claude/rules/rstack-models.md` (`arena runners`) when present: different models or settings when judgment-sensitive, the same one N times when generation-bound.
4. Give each candidate its own output location (`isolation: "worktree"` on T3 Code when working in a git repo, or `/tmp/arena-<slug>/candidate-<n>/` otherwise).

## Delegation mechanism

On T3 Code, spawn each candidate with `delegate_task` (`mode: "async"`) and the `target` parsed from its `arena runners` entry (splitting at the first `/` into `providerInstanceId`, `model`, and `options`; omit `target` for `inherit-parent` or `auto`). In Claude Science, use `host.delegate(...)` in the `repl` tool (run `help(host.delegate)` first; never guess its signature). On standalone Claude Code or Hermes, use the host's background subagent tool. If no sub-agent facility exists, run the workers one after another yourself and say the run was sequential. Every worker brief stands alone: goal, scope, exact slice, how to verify, what to report, and its own output path.

## Fan out
Spawn all candidates in one step. Each produces the artifact plus a short rationale naming the alternatives it considered and rejected. A candidate with no output is a dropout; proceed with N-1.

## Cross-judge
After all candidates finish, spawn one read-only judge, briefed to inspect only and change no file. On T3 Code, pick the first entry from `arena cross-judge pool` in the model sheet (defaulting to [Models](#models)) whose vendor differs from the parent chat's (`claude-fable-*` counts as Claude for vendor exclusion; `auto`/`inherit-parent` never judges). If `orchestrator_capabilities` names no `inheritedModel`, use the first concrete target and note that the vendor check did not run. If `delegate_task` rejects an entry, try another target of the same family from `orchestrator_capabilities`, then the next pool entry, or skip the judge and say so. On non-T3 hosts, pick a judge preferably from a different model than the one that did the work (or `arena cross-judge pool` in `~/.claude/rules/rstack-models.md`). The judge sees the rubric and candidates by label, scores each criterion, and recommends a base. A judge that agrees with a candidate has not verified it: models share errors, so the Verify step against the real artifact still decides. If no independent judge is possible, skip it and say so.

## Pick a base
Read every candidate end to end. Score against the rubric criterion by criterion, not on feel, and compare with the judge. Disagreement means someone is biased or the rubric was ambiguous; read both rationales. Pick the base easiest to extend without breaking invariants; if tied, prefer the simpler one.

## Graft
Walk each loser once more for what is worth porting, usually one or two things each. Fold them in by hand so the result keeps one coherent logic. If candidates converge, note the agreement and ship the consensus. If they diverge wildly, the frame was under-specified: reframe and rerun rather than averaging.

## Verify
Check the synthesised artifact against the real thing (run the analysis, open the file, test the claim). If it exposes a problem, either the frame was wrong or a graft was missed.

## Output
One artifact plus a synthesis note: the base and why, the judge's verdict (or that none ran), each graft and its source, what was rejected, convergence or dropouts, and the verification result.

## Models

Role defaults on T3, stamped from `models.json`. A role line in `~/.config/rstack/models.md` (`$XDG_CONFIG_HOME/rstack/models.md` when set) overrides each one; `/setup-research` writes it. When missing, fall back to `~/.claude/rules/rstack-models.md` (or `$CODEX_HOME/rstack-models.md`). An entry splits at its first `/` into `providerInstanceId`, `model`, and `options` for `delegate_task`'s `target`; `inherit-parent` or `auto` omits `target`.

- arena runners: `claudeAgent/claude-fable-5-2 effort=high`, `claudeAgent/claude-opus-5-5 effort=high`, `antigravity/gemini-4-neon thought_level=xhigh`
- arena cross-judge pool: `claudeAgent/claude-opus-5-5 effort=high`, `antigravity/gemini-4-neon thought_level=xhigh`

---
Adapted from the pstack plugin (cursor/plugins, MIT License, (c) 2026 Lauren Tan), generalised for any domain and agent harness.
