#!/usr/bin/env python3
"""Offline check of the shape of tasks.md. Usage: check_map.py PROJECT_DIR | --selftest

Rules (see references/admin/tasks.md): open checkboxes sit directly under a `### Goal:` heading
(no nesting), a task starting Learn, Ask, Build, Get, Agree, Finish, Write or Stress-test has a
`Detail: Done when ...` line, titles have 7 words or more, and no After line repeats.
Checks the current phase. Exit 1 and name each problem.
"""
import re, sys
from pathlib import Path

OLD = {"analysis": "progressing", "write": "ready-for-publish"}  # names used before 0.34.0


def phase_text(tasks_text, state):
    names = "|".join(re.escape(n) for n in (state, OLD.get(state, state)))
    m = re.search(rf"^## Phase: (?:{names})\s*$(.*?)(?=^## Phase:|\Z)", tasks_text, re.M | re.S)
    return m.group(1) if m else None


PREFIX = re.compile(r"^(?:Basic|Core|Advanced): ")
GATING = re.compile(r"^(?:(?:Basic|Core|Advanced): )?(?:Learn|Ask|Build|Get|Agree|Finish|Write|Stress-test)\b")


def parse_tasks(text):
    """Return (errors, {goal: [open task text]}). A gating task (Learn, Ask, Build, Get, Agree, Finish, Write, Stress-test) needs a 'Detail: Done when ...' line."""
    errs, goals, cur, pend, afters = [], {}, None, None, {}

    def close():
        if pend and len(PREFIX.sub("", pend[0]).split()) < 7:
            errs.append(f"phase line {pend[1]}: title '{pend[0][:50]}' is too short to read alone; name the action, the thing and what it is about (7 words or more)")
        if pend and GATING.match(pend[0]) and not pend[2]:
            errs.append(f"phase line {pend[1]}: task '{pend[0][:50]}' has no 'Detail: Done when ...' line (name its output and what it changes)")

    for n, line in enumerate(text.splitlines(), 1):
        g = re.match(r"^### Goal:\s*(.+?)\s*$", line)
        if g:
            close(); pend = None
            cur = g.group(1)
            goals.setdefault(cur, [])
            continue
        a = re.match(r"^\s+Detail:\s*(After.*)$", line)
        if a:
            afters.setdefault(a.group(1), []).append(n)
        d = re.match(r"^\s+Detail:\s*Done when", line)
        if d and pend:
            pend[2] = True
            continue
        m = re.match(r"^(\s*)- \[([ xX])\] (.+)$", line)
        if m:
            close(); pend = None
            indent, mark, item = m.groups()
            if indent:
                errs.append(f"phase line {n}: nested checkbox '{item[:40]}'; Todoist has two levels, so use an indented 'Detail:' line")
            elif cur is None:
                errs.append(f"phase line {n}: checkbox before any '### Goal:' heading")
            elif mark == " ":
                goals[cur].append(item.strip())
                pend = [item.strip(), n, False]
    close()
    for text, lines in afters.items():
        if len(lines) > 1:
            errs.append(f"phase lines {lines}: the same 'After' line is repeated; write it once, on the last task of the group")
    return errs, goals


def check(phase_body):
    return parse_tasks(phase_body)[0]


def selftest():
    def fx(*titles):
        return "### Goal: G\n" + "".join(f"- [ ] {x}\n" for x in titles)

    A = "Read the first paper on the signal chain"
    assert check(fx(A)) == []
    assert check(fx(A) + "  - [ ] sub\n"), "nested checkbox must fail"
    G = "Ask the supervisor for a meeting about the project plan"
    assert check(fx(G)), "gating task without Done when must fail"
    assert check(fx("Core: " + G.replace("Ask", "Learn"))), "Learn without Done when must fail"
    assert check(fx(G) + "  Detail: Done when: a meeting day is fixed\n") == []
    assert check(fx("Finish the context document and give each unknown an owner")), "Finish without Done when must fail"
    assert check(fx("Get answers from the supervisor") + "  Detail: Done when: x\n"), "short title must fail"
    two = "### Goal: G\n" + "".join(f"- [ ] Learn how the {x} thing in the study works\n  Detail: Done when: a\n  Detail: After: same\n" for x in ("first", "second"))
    assert check(two), "repeated After must fail"
    assert phase_text("## Phase: explore\nX\n## Phase: design\nY\n", "explore").strip() == "X"
    assert phase_text("## Phase: progressing\nZ\n", "analysis").strip() == "Z"


if __name__ == "__main__":
    selftest()
    if sys.argv[1:] == ["--selftest"]:
        print("selftest ok"); sys.exit(0)
    p = Path(sys.argv[1])
    state = re.search(r"^state:\s*(\S+)", (p / "README.md").read_text(), re.M).group(1)
    body = phase_text((p / "docs/rstack/tasks.md").read_text(), state)
    if body is None:
        sys.exit(f"no '## Phase: {state}' section in docs/rstack/tasks.md")
    out = check(body)
    print("\n".join(out) or "tasks.md shape ok")
    sys.exit(1 if out else 0)
