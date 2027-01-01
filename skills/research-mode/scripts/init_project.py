#!/usr/bin/env python3
"""Create the rstack project layout and its three front docs. Never overwrites.

Usage: init_project.py PROJECT_DIR [--title TITLE]   |   init_project.py --selftest
Creates the standard folders (with .gitkeep), then README.md, AGENTS.md, CLAUDE.md from
../references/*.template.*, then docs/rstack/tasks.md, syncs the README task block, and builds dashboard/rstack.html (the project dashboard;
dashboard/views/ is for custom views).
Anything that already exists is skipped and reported, so it also adds rstack to an existing project.
"""
import re
import argparse, re, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent / "templates/project"
FOLDERS = ["data/raw", "docs/rstack", "docs/reports", "docs/literature-review/papers",
           "docs/literature-review/hyperresearch-reports", "docs/writing", "docs/figures",
           "docs/inputs", "docs/understanding", "analysis", "dashboard/views"]
EXPLORE_TASKS = """# Tasks

Phase > Goal > Task. Only the Project admin playbook edits this file.

## Phase: explore

### Goal: Proposal intake
- [ ] Run the project interview
- [ ] Fill Aim and Active Reports in `README.md`
- [ ] Confirm the open points with the supervisor

### Goal: Scope
- [ ] Run `interrogate` on the proposal: aims, what the user knows, the gaps
- [ ] Quick scoping search: register a few papers in Zotero, check what already exists
- [ ] Scope check: the question is narrow, a gap is named, feasibility is judged

### Goal: Deepen
- [ ] Ingest and review the key papers; run the inquiry

### Goal: Report init
- [ ] Open each question's report folder (`docs/reports/<question>/README.md`)
- [ ] Fill Intention, scope (`procedure/`, `analysis/`, `results/` or `N/A`), and candidate hypotheses
- [ ] Assemble the proposal chain and run `interrogate` on it
"""


GENERATED = ["dashboard/rstack.html", "dashboard/rstack-assets/", "dashboard/views/decision-frames.html", "dashboard/views/.cache/"]  # keep equal to draft.py GENERATED


def split_questions(text):
    """The seed tables -> {file name: question note}. One row is one file."""
    notes = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) == 4 and re.fullmatch(r"[ABU]\d+", cells[0]):
            qid, layer, pspp, question = cells
            slug = re.sub(r"[^a-z0-9]+", "-", pspp.lower()).strip("-") or "topic"
            name = f"{qid[0]}{int(qid[1:]):02d}-{layer.split()[0]}-{slug}.md"
            notes[name] = (f"---\nid: {qid}\nlayer: {layer}\npspp: {pspp}\n---\n"
                           f"# {qid}. {question}\n\n## I can explain\n\n## Open\n\n## Notes\n")
    return notes


def readme(title):
    t = (TPL / "README.md").read_text()
    t = t.replace("YYYY-MM-DD", date.today().isoformat()).replace("<Project title>", title)
    t = t.replace("<Two to three sentences stating the scientific aim, scope, and key context.>", "Pending project interview (run `/rstack:init`).")
    return t


FRAME_FILES = {"frame0.md": "decision-frames/frame.md", "literature.md": "docs/literature-review/README.md", "slides.md": "decision-frames/slides/outline.md"}
MARKERS = "<!-- frames:start -->\n<!-- frames:end -->\n"


def lay_frames(p, title, put):
    """Frame 0 templates, the question file to fill, and the block in README.md that says what to finish."""
    today = date.today().isoformat()
    for src, dst in FRAME_FILES.items():
        text = (HERE.parent / "templates/frame" / src).read_text().replace("YYYY-MM-DD", today)
        put(dst, text.replace("<question>", title or p.name))
    put("decision-frames/log.md", "# Log\n\nHeading: `## YYYY-MM-DD HH:MM:SS · frame · type`. Newest at the bottom; never rewrite old entries.\n")
    put(f"docs/inputs/{today}_interview_frame0-questions.md", (HERE.parent / "templates/frame/questions.md").read_text().replace("YYYY-MM-DD", today))
    put("decision-frames/resources.md", (HERE.parent / "templates/frame/resources.md").read_text())
    put("decision-frames/samples.md", (HERE.parent / "templates/frame/samples.md").read_text())
    notes = split_questions((HERE.parent / "templates/frame/understanding.md").read_text())
    put("docs/understanding/README.md", (HERE.parent / "templates/frame/understanding-readme.md").read_text())
    for name, body in notes.items():
        put(f"docs/understanding/questions/{name}", body)
    readme_path = p / "README.md"
    text = readme_path.read_text()
    if "<!-- frames:start -->" not in text:
        head, sep, rest = text.partition("\n## ")
        readme_path.write_text(head + "\n\n" + MARKERS + (sep + rest if sep else ""))


def init(project, title=None, frames=False):
    p = Path(project).resolve()
    title = title or p.name.replace("res_", "").replace("-", " ").replace("_", " ").capitalize()
    made, skipped = [], []

    def put(rel, text):
        f = p / rel
        if f.exists():
            skipped.append(rel)
            return
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
        made.append(rel)

    for d in FOLDERS:
        (p / d).mkdir(parents=True, exist_ok=True)
        g = p / d / ".gitkeep"
        if not any((p / d).iterdir()):
            g.touch()
    put("README.md", readme(title))
    put("AGENTS.md", (TPL / "AGENTS.md").read_text().replace("<project>", p.name))
    put("CLAUDE.md", (TPL / "CLAUDE.md").read_text())
    put("docs/rstack/README.md", (TPL / "rstack-README.md").read_text().replace("YYYY-MM-DD", date.today().isoformat()))
    put("docs/rstack/tasks.md", EXPLORE_TASKS)
    ignore = p / ".gitignore"  # the generated dashboard (not custom views): a draft that rebuilds it must stay clean
    old = ignore.read_text() if ignore.is_file() else ""
    if missing := [g for g in GENERATED if g not in old.split()]:
        ignore.write_text(old + ("\n" if old and not old.endswith("\n") else "") + "".join(g + "\n" for g in missing))
        made.append(".gitignore")
    # an existing README without the task markers cannot be synced; the caller reports it
    r = subprocess.run([sys.executable, str(HERE / "sync_readme_tasks.py"), str(p)], capture_output=True, text=True)
    if r.returncode:
        skipped.append("README task block not synced: " + (r.stderr or r.stdout).strip().splitlines()[-1])
    if frames:
        lay_frames(p, title, put)
        import frames as frames_mod
        frames_mod.build(p)  # fills the README block and the canvas
    if not (p / "dashboard/rstack.html").exists():  # generated; rebuild any time with rstack_dashboard.py
        r = subprocess.run([sys.executable, str(HERE / "rstack_dashboard.py"), str(p)], capture_output=True, text=True)
        (made if r.returncode == 0 else skipped).append("dashboard/rstack.html" if r.returncode == 0 else "dashboard not built: " + (r.stderr or r.stdout).strip().splitlines()[-1])
    return made, skipped


def selftest():
    with tempfile.TemporaryDirectory() as d:
        proj = Path(d) / "demo-device"
        made, skipped = init(proj)
        assert {"README.md", "AGENTS.md", "CLAUDE.md", "docs/rstack/README.md", "docs/rstack/tasks.md", "dashboard/rstack.html", ".gitignore"} <= set(made), made
        assert (proj / ".gitignore").read_text().split() == GENERATED
        r = (proj / "README.md").read_text()
        rr = (proj / "docs/rstack/README.md").read_text()
        assert "state: explore" in r and "Demo device" in r and "<Project title>" not in r
        assert "## Aim" in r and "## Active Reports" in r and "## Quick Links" in r and "## State History" in r
        assert "docs/rstack/README.md" in r and "dashboard/rstack.html" in r
        assert "- [ ]" not in r and "TODO: unknown" not in r and "## Understanding" not in r
        assert "<!-- inbox:start -->" in rr and "Needs your input / approval:" in rr, rr
        assert "<!-- tasks:start -->" in rr and "Tasks (explore): 0/10 done" in rr, rr
        assert "## Current Phase & Exit Gate" in rr and "- [ ]" in rr, rr
        assert "demo-device" in (proj / "AGENTS.md").read_text()
        for dead in ("00_interview.md", "references.yaml"):
            assert dead not in r, dead
        for f in ("data/raw", "docs/reports", "docs/understanding", "docs/literature-review/hyperresearch-reports", "docs/rstack", "dashboard/views"):
            assert (proj / f).is_dir()
        (proj / "README.md").write_text("mine")
        made2, skipped2 = init(proj)
        assert (proj / "README.md").read_text() == "mine" and "README.md" in skipped2 and not made2, (made2, skipped2)
        assert (proj / ".gitignore").read_text().split() == GENERATED, "a second init must not repeat the ignore lines"
        assert any("not synced" in s for s in skipped2), skipped2
    with tempfile.TemporaryDirectory() as tmp:
        proj = Path(tmp) / "f"
        made, _ = init(proj, "Demo", frames=True)
        assert "decision-frames/frame.md" in made and (proj / "dashboard/views/decision-frames.html").is_file(), made
        qfiles = sorted(p.name for p in (proj / "docs/understanding/questions").glob("*.md"))
        assert qfiles == [
            "A01-L2-processing.md",
            "A02-L2-structure-properties.md",
            "A03-L2-mechanism.md",
            "A04-L2-performance.md",
            "B01-L2-structure.md",
            "B02-L2-properties.md",
            "B03-L2-performance.md",
            "B04-L2-hypotheses.md",
        ], qfiles
        ur = (proj / "docs/understanding/README.md").read_text()
        assert "## Environment (defined upfront)" in ur and "[A1](questions/A01-L2-processing.md)" in ur and "[B4](questions/B04-L2-hypotheses.md)" in ur, ur
        legacy = split_questions("| U1 | L1 material | Basics | Why? |\n")
        assert list(legacy) == ["U01-L1-basics.md"], legacy
        r = (proj / "README.md").read_text()
        assert "Stage 1 of 5" in r and "## Aim" in r, r
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        ap = argparse.ArgumentParser(description="Create the rstack project layout and front docs. Never overwrites.")
        ap.add_argument("project")
        ap.add_argument("--title")
        ap.add_argument("--frames", action="store_true", help="Also lay Frame 0 and require it before other work")
        args = ap.parse_args()
        made, skipped = init(args.project, args.title, args.frames)
        print("created:", ", ".join(made) or "nothing")
        print("skipped (already exist):", ", ".join(skipped) or "nothing")
