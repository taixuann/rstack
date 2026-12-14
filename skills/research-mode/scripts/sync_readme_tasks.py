#!/usr/bin/env python3
"""Mirror docs/rstack/tasks.md and the computed input/approval inbox into docs/rstack/README.md.

Usage: sync_readme_tasks.py PROJECT_DIR   |   sync_readme_tasks.py --selftest
Reads `state:` from PROJECT_DIR/README.md front matter and the checkbox lines under
`## Phase: <state>` in PROJECT_DIR/docs/rstack/tasks.md (Phase > `### Goal:` > task), then rewrites
the text between <!-- tasks:start --> and <!-- tasks:end --> and (when present)
<!-- inbox:start --> and <!-- inbox:end -->. Source files stay the source of truth.
"""
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import inbox_collector  # noqa: E402

START, END, SHOW = "<!-- tasks:start -->", "<!-- tasks:end -->", 5
INBOX_START, INBOX_END = "<!-- inbox:start -->", "<!-- inbox:end -->"
OLD = {"analysis": "progressing", "write": "ready-for-publish"}  # names used before 0.34.0


def phase(state, tasks_text):
    names = "|".join(re.escape(n) for n in (state, OLD.get(state, state)))
    m = re.search(rf"^## Phase: (?:{names})\s*$(.*?)(?=^## Phase:|\Z)", tasks_text, re.M | re.S)
    return m.group(1) if m else ""


def block(state, tasks_text, tasks_link="tasks.md"):
    tasks_text = phase(state, tasks_text)
    items = re.findall(r"^\s*- \[([ xX])\] (.+)$", tasks_text, re.M)
    done = sum(1 for m, _ in items if m != " ")
    openq = [t for m, t in items if m == " "][:SHOW]
    lines = [START, f"**Tasks ({state}): {done}/{len(items)} done.** Full list: [{tasks_link}]({tasks_link})", ""]
    lines += [f"- [ ] {t}" for t in openq] or ["All tasks done. Review the exit check."]
    lines.append(END)
    return "\n".join(lines)


def inbox_block(project, state=None):
    p = Path(project)
    ib = inbox_collector.collect_inbox(p, state=state)
    total = ib["total"]
    if total == 0:
        return "\n".join([INBOX_START, "**Needs your input / approval: clear.** Nothing waiting.", INBOX_END])

    noun = "item" if total == 1 else "items"
    lines = [
        INBOX_START,
        f"**Needs your input / approval: {total} {noun}.** (Computed from source files; do not edit by hand.)",
        "",
    ]

    for x in ib["unconfirmed_inputs"]:
        kind = x["kind"] or "input"
        report = x["report"] or "none"
        lines.append(f"- Unconfirmed input: [{x['title']}](../inputs/{x['name']}) ({kind}, report: {report})")

    for r in ib["unticked_runs"]:
        stage = r["stage"] or "run"
        cited_lbl = ", cited" if r.get("cited") else ""
        lines.append(
            f"- Verified run awaiting approval: {r['analysis_rel']} / {r['figure']} ({stage}{cited_lbl}, run {r['run_id']})"
        )

    for f in ib["open_todos"]:
        rel = f["rel"]
        rel_link = f"../{rel[len('docs/'):]}" if rel.startswith("docs/") else rel
        ex_parts = [f"L{e['line']}: {e['text']}" for e in f["excerpts"][:3]]
        if len(f["excerpts"]) > 3:
            ex_parts.append(f"+{len(f['excerpts']) - 3} more")
        lines.append(
            f"- `{f['label']}` ({f['count']} `TODO: unknown`): [file]({rel_link}) — " + "; ".join(ex_parts)
        )

    for d in ib["pending_decisions"]:
        dec = str(d.get("decision") or "").strip()
        res = str(d.get("result") or "open").strip() or "open"
        lines.append(f"- Pending decision: {dec} — {res} ([decisions.tsv](decisions.tsv))")

    for g in ib["open_exit_gate"]:
        lines.append(f"- Exit gate unchecked: {g['text']}")

    if ib["open_tasks"]:
        cur_open = sum(1 for t in ib["open_tasks"] if t["is_current_phase"])
        total_open = len(ib["open_tasks"])
        lines.append(
            f"- Open tasks ({ib['state']}): {cur_open} in {ib['state']}, {total_open} total — see [tasks.md](tasks.md)"
        )

    lines.append(INBOX_END)
    return "\n".join(lines)


def sync(project):
    p = Path(project)
    root_readme = p / "README.md"
    m_state = re.search(r"^state:\s*(\S+)", root_readme.read_text(), re.M)
    if not m_state:
        sys.exit(f"missing state: in {root_readme}")
    state = inbox_collector.normalize_phase(m_state.group(1))
    tasks = p / "docs/rstack/tasks.md"
    if not tasks.exists():
        sys.exit(f"missing {tasks}")
    rstack_readme = p / "docs/rstack/README.md"
    if rstack_readme.exists() and START in rstack_readme.read_text() and END in rstack_readme.read_text():
        target, link = rstack_readme, "tasks.md"
    elif START in root_readme.read_text() and END in root_readme.read_text():
        target, link = root_readme, "docs/rstack/tasks.md"
    else:
        sys.exit("README has no task markers")
    text = target.read_text()
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block(state, tasks.read_text(), link), text, flags=re.S)
    if INBOX_START in new and INBOX_END in new:
        new = re.sub(
            re.escape(INBOX_START) + r".*?" + re.escape(INBOX_END),
            lambda _: inbox_block(p, state=state),
            new,
            flags=re.S,
        )
    target.write_text(new)
    print(f"synced {target} from {tasks}")


def selftest():
    t = "## Phase: explore\n### Goal: G\n- [x] a\n- [ ] b\n- [ ] c\n## Phase: design\n### Goal: H\n- [x] z\n"
    b = block("explore", t)
    assert "1/3 done" in b and "- [ ] b" in b and "- [ ] a" not in b and "z" not in b and b.startswith(START) and b.endswith(END)
    assert "All tasks done" in block("design", t) and "0/0" in block("closed", t)

    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        (p / "docs/rstack").mkdir(parents=True)
        (p / "docs/inputs").mkdir(parents=True)
        (p / "docs/reports/q1/procedure").mkdir(parents=True)
        (p / "analysis/a1/docs/results").mkdir(parents=True)
        (p / ".rstack/provenance/a1_chk1/r0").mkdir(parents=True)
        (p / ".rstack/provenance/a1_fig1/r1").mkdir(parents=True)

        (p / "README.md").write_text("---\nstate: analysis\n---\n# Demo\n")
        (p / "docs/rstack/README.md").write_text(
            "# State\n\n- [x] Scope locked\n\n"
            f"## Needs your input / approval\n\n{INBOX_START}\n{INBOX_END}\n\n"
            f"## Tasks\n\n{START}\n{END}\n"
        )
        (p / "docs/rstack/tasks.md").write_text("## Phase: analysis\n### Goal: Run\n- [ ] Fit curve\n")
        (p / "docs/rstack/decisions.tsv").write_text(
            "ts\tphase\tdecision\twhy\tevidence\tresult\n"
            "2026-12-01\tanalysis\tRoutine check\tDiagnostic\tanalysis/a1/scripts/check/chk1.py\topen\n"
            "2026-12-01\tanalysis\tD1\tPhase gate\tdocs/rstack/reviews/analysis.md\topen\n"
        )
        (p / "docs/inputs/2026-12-01_brainstorm_ext.md").write_text(
            "---\ncreated: 2026-12-01\nkind: brainstorm\ntopic: t\nreport: q1\nconfirmed: no\n---\n# Ext Idea\n\nDetails\n"
        )
        (p / "docs/reports/resources.yaml").write_text(
            "instruments:\n  - id: k1\n    software: \"TODO: unknown\"\n"
            "  - id: k2\n    software: \"TODO: unknown\"\n"
            "  - id: k3\n    software: \"TODO: unknown\"\n"
            "  - id: k4\n    software: \"TODO: unknown\"\n"
        )
        (p / "docs/reports/samples.yaml").write_text("devices:\n  dev-1:\n    thickness: \"TODO: unknown\"\n")
        (p / "docs/reports/q1/README.md").write_text("---\nstate: analysis\n---\n# Q1\n\nOwner: TODO: unknown\n")
        (p / "docs/reports/q1/samples.yaml").write_text("remarks:\n  sweep:\n    note: \"TODO: unknown\"\n")
        (p / "docs/reports/q1/procedure/p1.md").write_text("# P1\n\n- Gas: TODO: unknown\n")
        (p / "docs/reports/q1/log.md").write_text("# Log\n\n- Batch: TODO: unknown\n")
        (p / ".rstack/provenance/a1_chk1/r0/run.yaml").write_text(
            "run_id: r0\nanalysis: a1\nanalysis_rel: a1\nfigure: chk1\nstage: check\nstatus: verified\nstarted: '2026-12-01T09:00:00'\napproved_by_user: null\n"
        )
        (p / ".rstack/provenance/a1_fig1/r1/run.yaml").write_text(
            "run_id: r1\nanalysis: a1\nanalysis_rel: a1\nfigure: fig1\nstage: main\nstatus: verified\nstarted: '2026-12-01T10:00:00'\napproved_by_user: null\n"
        )
        (p / "analysis/a1/docs/results/fig1.md").write_text("---\nfigure: fig1\nrun: r1\ncited: true\n---\n\nClaim.\n")

        sync(p)
        rr = (p / "docs/rstack/README.md").read_text()
        ib_slice = rr.split(INBOX_START, 1)[1].split(INBOX_END, 1)[0]
        for expected in (
            "Needs your input / approval: 13 items.",
            "[Ext Idea](../inputs/2026-12-01_brainstorm_ext.md)",
            "Verified run awaiting approval: a1 / fig1 (main, cited, run r1)",
            "`resources.yaml` (4 `TODO: unknown`): [file](../reports/resources.yaml)",
            "+1 more",
            "`samples.yaml` (1 `TODO: unknown`): [file](../reports/samples.yaml)",
            "`q1/README.md` (1 `TODO: unknown`): [file](../reports/q1/README.md)",
            "`q1/samples.yaml` (1 `TODO: unknown`): [file](../reports/q1/samples.yaml)",
            "`q1/procedure/p1.md` (1 `TODO: unknown`): [file](../reports/q1/procedure/p1.md)",
            "`q1/log.md` (1 `TODO: unknown`): [file](../reports/q1/log.md)",
            "Pending decision: D1 — open ([decisions.tsv](decisions.tsv))",
            "Open tasks (analysis): 1 in analysis, 1 total — see [tasks.md](tasks.md)",
        ):
            assert expected in ib_slice, (expected, ib_slice)

        # Resolve everything and verify inbox clears cleanly
        (p / "docs/inputs/2026-12-01_brainstorm_ext.md").write_text(
            "---\ncreated: 2026-12-01\nkind: brainstorm\ntopic: t\nreport: q1\nconfirmed: user\n---\n# Ext Idea\n\nDetails\n"
        )
        (p / "docs/reports/resources.yaml").write_text("instruments:\n  - id: k1\n    software: LabVIEW\n")
        (p / "docs/reports/samples.yaml").write_text("devices:\n  dev-1:\n    thickness: 10 nm\n")
        (p / "docs/reports/q1/README.md").write_text("---\nstate: analysis\n---\n# Q1\n\nOwner: Tai\n")
        (p / "docs/reports/q1/samples.yaml").write_text("remarks:\n  sweep:\n    note: ok\n")
        (p / "docs/reports/q1/procedure/p1.md").write_text("# P1\n\n- Gas: N2\n")
        (p / "docs/reports/q1/log.md").write_text("# Log\n\n- Batch: B1\n")
        (p / ".rstack/provenance/a1_fig1/r1/run.yaml").write_text(
            "run_id: r1\nanalysis: a1\nanalysis_rel: a1\nfigure: fig1\nstage: main\nstatus: verified\nstarted: '2026-12-01T10:00:00'\napproved_by_user: '2026-12-06T12:00:00'\n"
        )
        (p / "docs/rstack/decisions.tsv").write_text("ts\tphase\tdecision\twhy\tevidence\tresult\n2026-12-01\tanalysis\tD1\tW\tE\tapproved\n")
        (p / "docs/rstack/tasks.md").write_text("## Phase: analysis\n### Goal: Run\n- [x] Fit curve\n")

        sync(p)
        rr2 = (p / "docs/rstack/README.md").read_text()
        ib_slice2 = rr2.split(INBOX_START, 1)[1].split(INBOX_END, 1)[0]
        assert "Needs your input / approval: clear." in ib_slice2, ib_slice2
        for gone in ("TODO: unknown", "Ext Idea", "fig1", "Pending decision", "Open tasks"):
            assert gone not in ib_slice2, (gone, ib_slice2)

        # Older project without inbox markers still syncs tasks cleanly
        (p / "docs/rstack/README.md").write_text(f"# State\n\n{START}\n{END}\n")
        sync(p)
        assert "All tasks done." in (p / "docs/rstack/README.md").read_text()

    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 2:
        sync(sys.argv[1])
    else:
        sys.exit(__doc__)
