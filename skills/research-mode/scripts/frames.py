#!/usr/bin/env python3
"""Decision frames: check the markdown, and build the dashboard canvas from it.

Usage: frames.py check PROJECT | build PROJECT | --selftest
The markdown under <project>/decision-frames/ is the only source. build writes
<project>/dashboard/views/decision-frames.html, which the dashboard lists by itself.
"""
import base64
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent / "templates" / "frames-view.html"
Q_COLS = ("ID", "Level · PSPP", "Question", "Hypothesis", "Rival", "Wrong if")
PLAN_COLS = ("Quantity", "Model or equation", "Verification", "Internal comparison", "External comparison", "Statistics")
STEPS = ("Pre step", "Main step", "Post step")
LOG_HEAD = re.compile(r"## \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} · F\d+ · (experiment|analysis|meeting|literature|decision|problem|change)$")
LIT = "docs/literature-review/README.md"
QUESTIONS = "docs/understanding/questions"  # one file per question
IMG = {".svg": "image/svg+xml", ".png": "image/png"}


def front_matter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return dict((k.strip(), v.strip()) for k, v in (l.split(":", 1) for l in m.group(1).splitlines() if ":" in l)) if m else {}


def tables(text):
    """Every markdown table as a list of {header: cell} rows."""
    out, lines, i = [], text.splitlines(), 0
    cells = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            head, rows, i = cells(lines[i]), [], i + 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(dict(zip(head, cells(lines[i]))))
                i += 1
            out.append((head, rows))
        else:
            i += 1
    return out


def read(path):
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def load(project):
    frames, questions = [], []
    root = project / "decision-frames"
    # Frame 0 is the project itself: decision-frames/frame.md, no folder of its own
    for d in [root, *sorted(root.glob("F*"))]:
        text = read(d / "frame.md")
        if not text:
            continue
        fm = front_matter(text)
        title = re.search(r"^# (.+)$", text, re.M)
        fid = fm.get("frame", "F00" if d == root else d.name.split("-")[0])
        frames.append({"id": fid, "dir": "" if d == root else d.name, "title": title.group(1) if title else d.name, **{k: v for k, v in fm.items() if k not in ("title", "frame")}})
        if fid == "F00":
            for head, rows in tables(text):
                if head[:2] == ["ID", "Level · PSPP"]:
                    for r in rows:
                        level, _, pspp = r.get("Level · PSPP", "").partition("·")
                        questions.append({**r, "level": level.strip(), "pspp": pspp.strip()})
    return frames, questions


def bullets(note, heading):
    """The bullets (or lines) under '## heading'. '(yours)' counts as empty."""
    if heading == "I can explain" and f"## {heading}\n" not in note:
        heading = "What I know now"  # question files written before the two lists
    body = note.partition(f"## {heading}\n")[2].partition("\n## ")[0]
    items = [l.strip().removeprefix("- ").rstrip(".") for l in body.splitlines()]
    return [i for i in items if i and i != "(yours)"]


def lines(note, heading):
    return "; ".join(bullets(note, heading))


def said(note):
    """True when a list holds at least one of the user's own lines, not only lines marked *(source)*."""
    return any(not re.search(r"\*\([^)]*\)\*$", x) for h in ("I can explain", "Open") for x in bullets(note, h))


def understanding(project):
    """One row per question file: layer and its two lists."""
    rows = []
    for p in sorted((project / QUESTIONS).glob("*.md")):
        text = read(p)
        rows.append({"Layer": front_matter(text).get("layer", ""), "explain": lines(text, "I can explain"), "open": lines(text, "Open"), "said": said(text)})
    return rows


def update_contents(project):
    """Rewrite the question tables in docs/understanding/README.md from the question files."""
    path, start, end = project / "docs/understanding/README.md", "<!-- questions:start -->", "<!-- questions:end -->"
    text = read(path)
    if start not in text or end not in text:
        return
    topics = {}
    for p in sorted((project / QUESTIONS).glob("*.md")):
        note = read(p)
        fm = front_matter(note)
        title = re.search(r"^# (?:[ABU]\d+\. )?(.+)$", note, re.M)
        cells = [f"[{fm.get('id', p.stem)}](questions/{p.name})", fm.get("layer", ""), title.group(1) if title else p.stem,
                 lines(note, "I can explain"), lines(note, "Open")]
        topics.setdefault(fm.get("pspp", "Other"), []).append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
    head = "| ID | Layer | Question | I can explain | Open |\n|---|---|---|---|---|\n"
    block = "".join(f"\n## {i}. {t}\n\n{head}" + "\n".join(rows) + "\n" for i, (t, rows) in enumerate(topics.items(), 1))
    path.write_text(text[:text.index(start)] + start + "\n" + block + "\n" + text[text.index(end):], encoding="utf-8")


def check(project):
    """Return the list of what is missing. Empty means complete."""
    frames, _ = load(project)
    bad = []
    root = project / "decision-frames"
    f0 = next((f for f in frames if f["id"] == "F00"), None)
    if not f0:
        return ["no decision-frames/frame.md"]
    text = read(root / "frame.md")
    if not f0.get("main_layer"):
        bad.append("F00: front matter has no main_layer")
    if not (project / LIT).is_file():
        bad.append(f"no {LIT}")
    res = read(root / "resources.md")
    if not any(rows for _, rows in tables(res)):
        bad.append("no decision-frames/resources.md with entries")
    elif n := sum(v == "?" or "TODO: unknown" in v for _, rows in tables(res) for r in rows for v in r.values()):
        bad.append(f"resources.md: {n} unknown values")
    aim = [rows for head, rows in tables(text) if head[:2] == ["Item", "Answer"]]
    if not aim:
        bad.append("F00: no 'A. Aim' table")
    bad += [f"F00: '{r['Item']}' is not answered" for rows in aim for r in rows if not r.get("Answer") or "(yours)" in r["Answer"]]
    under = understanding(project)
    if not under:
        bad.append("no question files in docs/understanding/questions/")
    else:
        if n := sum(not r["said"] for r in under):
            bad.append(f"understanding: {n} questions are not answered yet")
    lit = read(project / LIT).partition("## Beyond my understanding")[2].partition("\n## ")[0]
    if not any(rows for _, rows in tables(lit)):
        bad.append(f"{LIT} has nothing under 'Beyond my understanding'")
    qtables = [t for t in tables(text) if t[0][:2] == ["ID", "Level · PSPP"]]
    if not any(rows for _, rows in qtables):
        bad.append("F00: no question in a question table")
    for head, rows in qtables:
        bad += [f"F00: question table has no '{c}' column" for c in Q_COLS if c not in head]
        for r in rows:
            bad += [f"F00 {r.get('ID')}: '{c}' is empty" for c in ("Hypothesis", "Rival", "Wrong if") if c in head and r.get(c, "") in ("", "(yours)")]
    for f in frames:
        if f["id"] == "F00" or f.get("status") == "planned":
            continue
        d, fid = root / f["dir"], f["id"]
        if not any("Wrong if" in h for h, _ in tables(read(d / "frame.md"))):
            bad.append(f"{fid}: hypotheses have no 'Wrong if'")
        proc = "".join(read(x) for x in sorted((d / "procedure").glob("*.md")))
        bad += [f"{fid}: procedure/ has no '{s}'" for s in STEPS if f"## {s}" not in proc]
        plan = [h for h, rows in tables(read(d / "analysis.md")) if rows and "Quantity" in h]
        if not any(all(c in h for c in PLAN_COLS) for h in plan):
            bad.append(f"{fid}: analysis.md has no full analysis plan table")
    heads = [l for l in read(root / "log.md").splitlines() if l.startswith("## ")]
    bad += [f"log.md: bad heading '{l}'" for l in heads if not LOG_HEAD.match(l)]
    return bad


STAGES = [
    ("Aim and resources", "answer section A in decision-frames/frame.md and list what you have in decision-frames/resources.md"),
    ("First understanding", "answer the questions in docs/understanding/ one at a time; \"I don't know\" goes under Open"),
    ("Literature review", "review the literature (literature-review), fill 'compare against' and 'new and important', then add a log entry 'F00 · literature'"),
    ("Hypotheses", "fill hypothesis, rival and 'wrong if'"),
    ("Choose a frame", "add a log entry 'F01 · decision' with the hypothesis and actions"),
]
LATER = ("Compare against", "New and important?")  # after the literature review


def stages_done(project):
    """One bool per stage in STAGES."""
    root = project / "decision-frames"
    if not (root / "frame.md").is_file():
        return [False] * len(STAGES)
    tabs = tables(read(root / "frame.md"))
    items = [r for h, rows in tabs if h[:2] == ["Item", "Answer"] for r in rows]
    filled = lambda v: bool(v) and "(yours)" not in v
    under = understanding(project)
    qs = [r for h, rows in tabs if h[:2] == ["ID", "Level · PSPP"] for r in rows]
    log = [l for l in read(root / "log.md").splitlines() if LOG_HEAD.match(l)]
    lit = read(project / LIT).partition("## Beyond my understanding")[2].partition("\n## ")[0]
    answer = {r["Item"]: r.get("Answer", "") for r in items}
    aim = [v for k, v in answer.items() if k not in LATER and k != "First frame" and "with your supervisor" not in k]
    return [
        bool(aim) and all(map(filled, aim)) and any(rows for _, rows in tables(read(root / "resources.md"))),
        bool(under) and all(r["said"] for r in under),
        any(rows for _, rows in tables(lit)) and any(" · F00 · literature" in l for l in log)
        and all(filled(answer.get(k, "")) for k in LATER),
        bool(qs) and all(filled(r.get(c, "")) for r in qs for c in ("Hypothesis", "Rival", "Wrong if")),
        any(re.search(r" · F(?!00)\d+ · decision$", l) for l in log),
    ]

def progress(project):
    """Understanding questions counted by layer."""
    cols = ("answered", "with open points", "not asked")
    count = {}
    for r in understanding(project):
        row = count.setdefault(r["Layer"] or "?", dict.fromkeys(cols, 0))
        row["answered" if r["said"] else "not asked"] += 1
        row["with open points"] += bool(r["open"])
    if not count:
        return ""
    head = f"| Layer | {' | '.join(cols)} | total |\n|{'---|' * (len(cols) + 2)}\n"
    rows = "".join(f"| {layer} | {' | '.join(str(n[c]) for c in cols)} | {n['answered'] + n['not asked']} |\n" for layer, n in sorted(count.items()))
    return f"\n**Understanding** ([questions](docs/understanding/README.md))\n\n{head}{rows}"


def update_readme(project):
    """Rewrite the block between the frames markers in the root README, if it has one."""
    path, start, end = project / "README.md", "<!-- frames:start -->", "<!-- frames:end -->"
    text = read(path)
    if start not in text or end not in text:
        return
    done = stages_done(project)
    n = next((i for i, ok in enumerate(done) if not ok), None)
    head = "## Frame 0 is finished" if n is None else (
        f"## Where the project is\n\nStage {n + 1} of {len(STAGES)}, **{STAGES[n][0]}**: {STAGES[n][1]}.")
    rows = "".join(f"| {i + 1}. {name} | {'yes' if ok else 'no'} |\n" for i, ((name, _), ok) in enumerate(zip(STAGES, done)))
    block = f"{start}\n{head}\n\n[Frame 0](decision-frames/frame.md)\n\n| Stage | Done |\n|---|---|\n{rows}{progress(project)}{end}"
    path.write_text(text[:text.index(start)] + block + text[text.index(end) + len(end):], encoding="utf-8")


def files(root):
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if not p.is_file():
            continue
        if p.suffix in (".md", ".yaml"):
            out[rel] = read(p)
        elif p.suffix in IMG and not (p.suffix == ".png" and p.with_suffix(".svg").is_file()):
            out[rel] = f"data:{IMG[p.suffix]};base64,{base64.b64encode(p.read_bytes()).decode()}"
    return out


def build(project):
    update_contents(project)
    update_readme(project)
    frames, questions = load(project)
    fs = files(project / "decision-frames")
    fs.update({p.relative_to(project).as_posix(): read(p) for p in sorted((project / "docs/understanding").rglob("*.md"))})
    if (project / LIT).is_file():
        fs[LIT] = read(project / LIT)
    data = json.dumps({"frames": frames, "questions": questions, "files": fs, "missing": check(project)}, ensure_ascii=False)
    out = project / "dashboard/views/decision-frames.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(TPL.read_text(encoding="utf-8").replace("__DATA__", data.replace("</", "<\\/")), encoding="utf-8")
    return out


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        d = p / "decision-frames"
        d.mkdir(parents=True)
        (p / QUESTIONS).mkdir(parents=True)
        (p / LIT).parent.mkdir(parents=True)
        (d / "resources.md").write_text("| id | name |\n|---|---|\n| afm | AFM |\n")
        u = p / QUESTIONS / "U01.md"
        good_u = "---\nlayer: L2\n---\n## I can explain\n- s\n\n## Open\n"
        u.write_text(good_u)
        (p / LIT).write_text("## Beyond my understanding\n| Family | Applies |\n|---|---|\n| x | unknown |\n")
        head = "---\nframe: F00\nmain_layer: L2\n---\n# F00 · q\n| Item | Answer |\n|---|---|\n| Question | q |\n\n| ID | Level · PSPP | Question | Hypothesis | Rival | Wrong if |\n|---|---|---|---|---|---|\n"
        (d / "frame.md").write_text(head + "| Q1 | L2 · Processing | can we? | yes | no |  |\n")
        assert check(p) == ["F00 Q1: 'Wrong if' is empty"], check(p)
        (d / "frame.md").write_text(head + "| Q1 | L2 · Processing | can we? | yes | no | no change |\n")
        assert check(p) == [], check(p)
        with (d / "frame.md").open("a") as fh:
            fh.write("\n### Route decisions\n| Route | Decision | Starts when |\n|---|---|---|\n| later | idea | asked |\n")
        assert [f["id"] for f in load(p)[0]] == ["F00"] and len(load(p)[1]) == 1 and check(p) == [], "a route is not a frame or a question"
        full = (d / "frame.md").read_text()
        (d / "frame.md").write_text(head)
        assert check(p) == ["F00: no question in a question table"], check(p)
        (d / "frame.md").write_text(full.replace("| Question | q |", "| Question | q. Why it matters: (yours) |"))
        assert check(p) == ["F00: 'Question' is not answered"] and not stages_done(p)[0], check(p)
        (d / "frame.md").write_text(full)
        u.write_text("---\nlayer: L2\n---\n## I can explain\n- from a paper; second half *(draft)*\n## Open\n- why *(my question)*\n")
        assert check(p) == ["understanding: 1 questions are not answered yet"], check(p)
        u.write_text("---\nlayer: L2\n---\n## I can explain\n(yours)\n## Open\n")
        assert check(p) == ["understanding: 1 questions are not answered yet"] and not stages_done(p)[1], check(p)
        u.write_text("---\nlayer: L2\n---\n## I can explain\n\n## Open\n- I do not know\n")
        assert check(p) == [] and "| L2 | 1 | 1 | 0 | 1 |" in progress(p), (check(p), progress(p))
        u.write_text("---\nlayer: L2\n---\n## What I know now\n\nan older answer\n\n## My answer\n")
        assert check(p) == [] and understanding(p)[0]["explain"] == "an older answer", check(p)
        u.write_text(good_u)
        (d / "log.md").write_text("## 2026-01-01 · F00 · meeting\n")
        assert "bad heading" in check(p)[0], check(p)
        (d / "log.md").write_text("## 2026-01-01 10:00:00 · F00 · meeting\n")
        q = load(p)[1][0]
        assert (q["level"], q["pspp"]) == ("L2", "Processing")
        assert stages_done(p)[:2] == [True, True] and not stages_done(p)[2], stages_done(p)
        (p / LIT).write_text("## Beyond my understanding\n| Family | Applies |\n|---|---|\n| x | unknown |\n")
        (d / "log.md").write_text("## 2026-01-01 10:00:00 · F00 · literature\n")
        assert not stages_done(p)[2], stages_done(p)
        (d / "frame.md").write_text(full + "\n| Item | Answer |\n|---|---|\n| Compare against | x |\n| New and important? | y |\n")
        assert stages_done(p)[2], stages_done(p)
        (d / "frame.md").write_text(full)
        (d / "log.md").write_text("## 2026-01-01 10:00:00 · F00 · meeting\n")
        u.write_text("---\nid: U1\nlayer: L2\npspp: Basics\n---\n# U1. why?\n## I can explain\n- a | b\n- c\n## Open\n- d\n")
        (u.parent.parent / "README.md").write_text("<!-- questions:start -->\nold\n<!-- questions:end -->\nkeep\n")
        update_contents(p)
        c = (u.parent.parent / "README.md").read_text()
        assert "## 1. Basics" in c and "| [U1](questions/U01.md) | L2 | why? | a \\| b; c | d |" in c and "old" not in c and c.endswith("keep\n"), c
        a = p / QUESTIONS / "A01.md"
        a.write_text("---\nid: A1\nlayer: L2 device\npspp: Processing\n---\n# A1. route?\n## I can explain\n- dry\n## Open\n")
        update_contents(p)
        ca = (u.parent.parent / "README.md").read_text()
        assert "| [A1](questions/A01.md) | L2 device | route? | dry |  |" in ca, ca
        a.unlink()
        u.write_text(good_u)
        (p / "README.md").write_text("# t\n<!-- frames:start -->\n<!-- frames:end -->\nkeep\n")
        update_readme(p)
        r = (p / "README.md").read_text()
        assert "Stage 3 of 5" in r and "| L2 | 1 | 0 | 0 | 1 |" in r and r.endswith("keep\n"), r
        html = build(p).read_text(encoding="utf-8")
        assert "__DATA__" not in html and "can we?" in html
    print("ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        selftest()
    elif len(args) == 2 and args[0] in ("check", "build"):
        project = Path(args[1]).resolve()
        if args[0] == "build":
            print(build(project))
        else:
            missing = check(project)
            print("\n".join(missing) or "complete")
            sys.exit(1 if missing else 0)
    else:
        print(__doc__)
        sys.exit(2)
