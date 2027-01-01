#!/usr/bin/env python3
"""Decision frames: check the markdown, and build the dashboard canvas from it.

Usage: frames.py check PROJECT | build PROJECT | --selftest
The markdown under <project>/decision-frames/ is the only source. build writes
<project>/dashboard/views/decision-frames.html, which the dashboard lists by itself.
"""
import base64
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent / "templates" / "frames-view.html"
Q_COLS = ("ID", "Level · PSPP", "Question", "Hypothesis", "Rival", "Wrong if")
PLAN_COLS = ("Quantity", "Model or equation", "Verification", "Internal comparison", "External comparison", "Statistics")
STEPS = ("Pre step", "Main step", "Post step")
FLOW = {"Raw", "Processing", "Number", "Compare", "Verify"}  # one table per characterization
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


def has_plan(text):
    """One Raw -> Processing -> Number -> Compare -> Verify table per characterization, or the older single plan table."""
    return any(all(c in head for c in PLAN_COLS) and rows if head[0] != "Step" else FLOW <= {r.get("Step", "") for r in rows}
               for head, rows in tables(text) if head)


TOKENS = ("<characterization>", "<PSPP layer>", "<value>", "<date>",  # every placeholder of frame-analysis-template.md, sections 1 and 2 (the selftest reads the file)
          "<what is measured, samples, data/raw/<date>>", "<how raw data becomes the value>", "<value, unit, error>",
          "<which samples; statistics: n, spread; literature>", "<check -> accepted range>")
WHOLE = re.compile(r"<(?!/?(?:sub|sup|br|i|b|em|strong|u|code|span)\b)[A-Za-z].*>", re.S)  # a field that is one `<placeholder>`, as every template cell is
STEP_ORDER = ("Raw", "Processing", "Number", "Compare", "Verify")


def placeholder(field):
    """True for what the template left: a template token anywhere, `TODO`, or a field that is one `<...>`. Not `Vg<Vth and Id>1 uA` or `R<sub>q</sub>`."""
    f = field.strip("` ")
    return bool(re.search(r"\bTODO\b", f) or any(t in f for t in TOKENS) or WHOLE.fullmatch(f))


def unfilled(text):
    """What is still the template in the analysis plan: each `###` heading of sections 1 and 2 of analysis.md needs a two-column
    `| Step | Plan |` table with the five rows filled (the prose and the later sections are filled by the analysis)."""
    plan = re.split(r"^## [3-9]\.", text, flags=re.M)[0]
    out = []
    for block in re.split(r"^(?=### )", plan, flags=re.M)[1:]:
        block = re.split(r"^## ", block, flags=re.M)[0]
        heading = block.splitlines()[0][4:].strip()
        rows = next((rs for head, rs in tables(block) if head == ["Step", "Plan"]), None)
        if rows is None:
            out.append(f"'{heading}' has no two-column `| Step | Plan |` table")
        said = {r["Step"]: r["Plan"] for r in rows or []}
        left = (["heading"] if placeholder(heading) else []) + [s for s in STEP_ORDER if rows is not None and (not said.get(s, "").strip("` ") or placeholder(said[s]))]
        if left:
            out.append(f"'{heading}' has placeholders or empty rows: {', '.join(left)}")
    return out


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
        d, fid = root / f["dir"], f["id"]
        if f["id"] == "F00" or f.get("status") == "planned" and not (d / "analysis.md").is_file():  # a planned frame with an analysis.md is set up
            continue
        if not any("Wrong if" in h for h, _ in tables(read(d / "frame.md"))):
            bad.append(f"{fid}: hypotheses have no 'Wrong if'")
        proc = "".join(read(x) for x in sorted((d / "procedure").glob("*.md")))
        bad += [f"{fid}: procedure/ has no '{s}'" for s in STEPS if f"## {s}" not in proc]
        if not has_plan(read(d / "analysis.md")):
            bad.append(f"{fid}: analysis.md has no full analysis plan table")
        bad += [f"{fid}: analysis.md {u}" for u in unfilled(read(d / "analysis.md"))]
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


def _pdf_preview_data(pdf_path, cache_dir):
    """Render page 1 of a PDF into cache_dir (never beside the PDF) and return a PNG data URI, or None."""
    if not shutil.which("pdftoppm") or not cache_dir:
        return None
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    (cache_dir / ".gitignore").write_text("*\n")  # a draft must not see the cache as new files
    digest = hashlib.sha256(str(pdf_path.resolve()).encode("utf-8")).hexdigest()[:16]
    out_png = cache_dir / f"{digest}.png"
    if not out_png.is_file() or out_png.stat().st_mtime < pdf_path.stat().st_mtime:
        r = subprocess.run(["pdftoppm", "-png", "-r", "150", "-singlefile", str(pdf_path), str(out_png.with_suffix(""))], capture_output=True)
        if r.returncode != 0 or not out_png.is_file():
            return None
    return f"data:image/png;base64,{base64.b64encode(out_png.read_bytes()).decode()}"


def files(root, cache_dir=None):
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if not p.is_file():
            continue
        if p.suffix in (".md", ".yaml"):
            out[rel] = read(p)
        elif p.suffix in IMG and not (p.suffix == ".png" and p.with_suffix(".svg").is_file()):
            out[rel] = f"data:{IMG[p.suffix]};base64,{base64.b64encode(p.read_bytes()).decode()}"
        elif p.suffix == ".pdf" and not p.with_suffix(".svg").is_file() and not p.with_suffix(".png").is_file():
            uri = _pdf_preview_data(p, cache_dir)
            if uri:
                out[rel] = uri
    return out


def build(project):
    update_contents(project)
    update_readme(project)
    frames, questions = load(project)
    out = project / "dashboard/views/decision-frames.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    fs = files(project / "decision-frames", cache_dir=out.parent / ".cache")
    fs.update({p.relative_to(project).as_posix(): read(p) for p in sorted((project / "docs/understanding").rglob("*.md"))})
    if (project / LIT).is_file():
        fs[LIT] = read(project / LIT)
    data = json.dumps({"frames": frames, "questions": questions, "files": fs, "missing": check(project)}, ensure_ascii=False)
    out.write_text(TPL.read_text(encoding="utf-8").replace("__DATA__", data.replace("</", "<\\/")), encoding="utf-8")
    return out


def selftest():
    step = "| Step | Plan |\n|---|---|\n" + "".join(f"| {s} | x |\n" for s in ("Raw", "Processing", "Number", "Compare"))
    assert has_plan(step + "| Verify | x |\n") and not has_plan(step), "a characterization table needs all five steps"
    assert has_plan("| " + " | ".join(PLAN_COLS) + " |\n" + "|---" * len(PLAN_COLS) + "|\n" + "| x " * len(PLAN_COLS) + "|\n")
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
        # a set-up frame: the template's analysis.md is not complete, a filled one is; a planned frame without one is skipped
        f1 = d / "F01-x"
        (f1 / "procedure").mkdir(parents=True)
        (f1 / "procedure" / "procedure.md").write_text("## Pre step\n## Main step\n## Post step\n")
        (f1 / "frame.md").write_text("---\nframe: F01\nstatus: planned\n---\n# F01 · q\n| ID | Hypothesis | Wrong if |\n|---|---|---|\n")
        assert check(p) == [], check(p)
        row = lambda cell: "".join(f"| {s} | {cell} |\n" for s in ("Raw", "Processing", "Number", "Compare", "Verify"))
        plan = lambda head, cell: f"### {head}\n\n| Step | Plan |\n|---|---|\n{row(cell)}\n"
        (f1 / "analysis.md").write_text("# F<NN> analysis\n\n## 1. Analysis\n\n" + plan("<characterization> (<PSPP layer>)", "`<what is measured>`") + "## 2. Relations\n\n" + plan("<value> against <value>", "`<x>`")
                                        + "## 4. Result index\n\n| a | b |\n|---|---|\n| x | `TODO: run` |\n")
        assert check(p) == [f"F01: analysis.md '{h}' has placeholders or empty rows: heading, Raw, Processing, Number, Compare, Verify"
                            for h in ("<characterization> (<PSPP layer>)", "<value> against <value>")], check(p)
        (f1 / "analysis.md").write_text("## 1. Analysis\n\n" + plan("AFM (Structure)", "roughness, 3 maps") + "## 2. Relations\n\n" + plan("Rq against thickness", "(yours)").replace("(yours)", "") + "## 4. Result index\n\n`TODO: run`\n")
        assert check(p) == ["F01: analysis.md 'Rq against thickness' has placeholders or empty rows: Raw, Processing, Number, Compare, Verify"], check(p)
        (f1 / "analysis.md").write_text("## 1. Analysis\n\n" + plan("AFM (Structure)", "R<sub>q</sub> of 3 maps<br>n < 5, a > b") + "## 2. Relations\n\n" + plan("Rq against thickness", "(yours)") + "## 4. Result index\n\n`TODO: run`\n")
        assert check(p) == [], check(p)
        (f1 / "analysis.md").write_text("## 1. Analysis\n\n" + plan("AFM (Structure)", "TODO"))
        assert "F01: analysis.md 'AFM (Structure)' has placeholders or empty rows: Raw, Processing, Number, Compare, Verify" in check(p), check(p)
        fill = "## 1. Analysis\n\n"
        (f1 / "analysis.md").write_text(fill + plan("Transistor (Performance)", "Vg<Vth and Id>1 uA, n < 5, a > b"))
        assert check(p) == [], "an inequality written in a cell is not a placeholder"
        (f1 / "analysis.md").write_text(fill + plan("Transistor (Performance)", "<to be decided>"))
        assert "Raw, Processing, Number, Compare, Verify" in check(p)[0], "a cell that is one <...> is unfilled"
        (f1 / "analysis.md").write_text(fill + plan("<to be decided>", "x"))
        assert check(p) == ["F01: analysis.md '<to be decided>' has placeholders or empty rows: heading"], check(p)
        (f1 / "analysis.md").write_text(fill + plan("AFM (<PSPP layer>)", "x"))
        assert "heading" in check(p)[0], "a half-filled heading is unfilled"
        (f1 / "analysis.md").write_text(fill + plan("AFM", "roughness on data/raw/<date>"))
        assert "Raw" in check(p)[0], "a half-filled cell is unfilled"
        cells3 = "| Step | Plan | Note |\n|---|---|---|\n" + "".join(f"| {s} | x | y |\n" for s in STEP_ORDER)
        (f1 / "analysis.md").write_text(fill + "### AFM\n\n" + cells3)
        assert check(p) == ["F01: analysis.md 'AFM' has no two-column `| Step | Plan |` table"], check(p)
        (f1 / "analysis.md").write_text(fill + "### AFM\n\nthe plan is in the log\n\n## 2. Relations\n\n" + plan("Rq against thickness", "x"))
        assert check(p) == ["F01: analysis.md 'AFM' has no two-column `| Step | Plan |` table"], check(p)
        (f1 / "analysis.md").write_text(fill + "### AFM\n\n| Step | Plan |\n|---|---|\n| Raw | x |\n| Verify | y |\n")
        assert check(p)[-1] == "F01: analysis.md 'AFM' has placeholders or empty rows: Processing, Number, Compare", check(p)
        template = (HERE.parents[1] / "analysis-control/assets/frame-analysis-template.md").read_text(encoding="utf-8")
        plan_text = re.split(r"^## [3-9]\.", template, flags=re.M)[0]
        found = re.findall(r"^### (.*)$", plan_text, flags=re.M) + [c.strip("` ") for c in re.findall(r"^\| (?:Raw|Processing|Number|Compare|Verify) \| (.*) \|$", plan_text, flags=re.M)]
        assert found and all(any(t in f for t in TOKENS) for f in found), "a placeholder of the template is not in TOKENS"
        (f1 / "analysis.md").write_text(fill + plan("AFM", "Rq in nm, `<value, unit, error>`"))
        assert "Raw" in check(p)[0], "a cell half filled with a template placeholder is unfilled"
        assert unfilled(template) == [f"'{h}' has placeholders or empty rows: heading, Raw, Processing, Number, Compare, Verify"
                                      for h in ("<characterization> (<PSPP layer>)", "<value> against <value>")], unfilled(template)
        shutil.rmtree(f1)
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
