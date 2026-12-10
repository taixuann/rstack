---
name: interrogate
description: "Adversarial review of a design, analysis, manuscript, or code: adversaries try to break it and only findings proven by a run or a traceable check survive. Also an interview mode that probes a person's understanding with counter-cases. Use for 'interrogate', 'interrogate me', 'adversarial review', 'challenge this', 'stress test this', 'find blind spots', or 'tear this apart'. Reports findings; does not apply fixes."
---

# Interrogate

In Hermes, read `skills/research-mode/references/hermes-adapter.md` once per session first. It maps the Claude Code names below to Hermes tools.

Adversaries try to break a work product. A finding survives only when a run or a traceable check proves it. Report findings; do not fix.

## Interview mode (probe a person's understanding)

Use when the target is what the user understands, not a document: "interrogate me", or the alignment step of the Inquiry playbook. No sub-agents.

1. Say in your own words what you think the user understands and which questions they raised, theme by theme. Mark your own reading separately and label it unverified.
2. Ask in short rounds of one to four questions, each built on the last answer. Test understanding with a counter-case, a number, or a "what would you expect if this were false?".
3. Record each item as one of: confirmed (agrees with the source), misconception (conflicts with the source, cite the page), unknown (neither side can say), or my error (the user corrected you).
4. Do not lecture. A misconception is shown with the passage that contradicts it, then the user decides.
5. Output the list of items with their class, ready to become the inquiry.

## Frame
Scope is what the user names; otherwise the current work product (latest diff, draft, or analysis). Restate the intent in your own words from the user's message and the artifacts; ask when unclear.

## Delegation mechanism

On T3 Code, read the `interrogate reviewers` line in `~/.config/rstack/models.md` (`$XDG_CONFIG_HOME/rstack/models.md` when set), defaulting to [Models](#models). Spawn one `delegate_task` (`mode: "async"`) per entry with the `target` parsed from that entry (splitting at the first `/` into `providerInstanceId`, `model`, and `options`; omit `target` for `inherit-parent` or `auto`) and `isolation: "worktree"` when probing code in a git repo (copying uncommitted changes into each worktree when reviewing working tree edits). If `delegate_task` rejects an entry, fall back to another target of the same family from `orchestrator_capabilities` or drop it, keep at least two reviewers, and say so. In Claude Science, use `host.delegate(...)` in the `repl` tool (run `help(host.delegate)` first; never guess its signature). On standalone Claude Code or Hermes, use the host's background subagent tool (reading `interrogate reviewers` from `~/.claude/rules/rstack-models.md` when present). If no sub-agent facility exists, run the workers one after another yourself and say the run was sequential. Every worker brief stands alone: goal, scope, exact slice, how to verify, what to report, and its own output path.

## Fan out
Spawn all adversaries in one step (one per `interrogate reviewers` entry on T3, or one per angle on non-T3 hosts), covering distinct angles (for research: statistics and assumptions, confounds and design, data provenance and leakage, citations and claims, reproducibility). Each gets the scope, the intent, and this brief:

> Break this. Prove each finding with a run against the real artifact: a failing test, a script that reproduces the wrong number, a recomputation from raw data, or a citation that does not say what is claimed. Report each finding with a title, the exact command or check, the output it produced, and the output the intent requires. Leave out anything you did not run, including style, wording, and risks that matter only after a future change. No findings is a valid result.

## Verify
Rerun each finding's command yourself. Keep a finding when the output shows the failure and the failure breaks the intent; drop the rest; merge findings with one root cause. Adversaries find different failures, so keep every verified finding rather than choosing one adversary's list.

## Output
- **Intent**: the restatement.
- **Findings**: per verified finding, the command, its output, how it breaks the intent, which adversaries found it. Say "no verified findings" when none survive.
- **Dropped**: per adversary, the count dropped and why.

## Models

Role defaults on T3, stamped from `models.json`. A role line in `~/.config/rstack/models.md` (`$XDG_CONFIG_HOME/rstack/models.md` when set) overrides each one; `/setup-research` writes it. When missing, fall back to `~/.claude/rules/rstack-models.md` (or `$CODEX_HOME/rstack-models.md`). An entry splits at its first `/` into `providerInstanceId`, `model`, and `options` for `delegate_task`'s `target`; `inherit-parent` or `auto` omits `target`.

- interrogate reviewers: `claudeAgent/claude-fable-5-2 effort=high`, `claudeAgent/claude-opus-5-5 effort=high`, `antigravity/gemini-4-neon thought_level=xhigh`

---
Adapted from the pstack plugin (cursor/plugins, MIT License, (c) 2026 Lauren Tan), generalised for any domain and agent harness.
