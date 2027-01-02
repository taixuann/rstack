#!/usr/bin/env python3
"""Decision frames: check the markdown, and build the dashboard canvas from it.

Usage: frames.py check PROJECT | build PROJECT | lock PROJECT F<NN> --approved-by-user | --selftest
The markdown under <project>/decision-frames/ is the only source. build writes
<project>/dashboard/views/decision-frames.html, which the dashboard lists by itself.
lock checks tasks.md and the frame, ticks Lock, sets status: active, commits only
that frame and decision-frames/log.md, creates frame/F<NN>-setup/v<N>, and rebuilds
the dashboard. Nothing is pushed.
"""
import base64
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPL = HERE.parent / "templates" / "frames-view.html"
FRAME_TASKS_TPL = HERE.parent / "templates" / "frame" / "tasks.md"
Q_COLS = ("ID", "Level · PSPP", "Question", "Hypothesis", "Rival", "Wrong if")
PLAN_COLS = ("Quantity", "Model or equation", "Verification", "Internal comparison", "External comparison", "Statistics")
STEPS = ("Pre step", "Main step", "Post step")
FLOW = {"Raw", "Processing", "Number", "Compare", "Verify"}  # one table per characterization
LOG_HEAD = re.compile(r"## \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} · F\d+ · (experiment|analysis|meeting|literature|decision|problem|change)$")
TASK_RE = re.compile(r"^(\s*(?:[-*+]|\d+\.)\s*\[)([ xX])(\]\s+)(.+)$")
LIT = "docs/literature-review/README.md"
QUESTIONS = "docs/understanding/questions"  # one file per question
IMG = {".svg": "image/svg+xml", ".png": "image/png"}


class Refused(Exception):
    pass


def git(cwd, *args):
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    if r.returncode:
        raise Refused(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()}")
    return r.stdout.rstrip("\n")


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


SAMPLE_LEVELS = ("material", "device", "circuit")
DEVICE_CONFIGS = ("crossbar", "single")
SAMPLE_FIELDS = ("level", "structure", "area", "made")


def _check_samples(root, fid, frame_text):
    """Check each id in the frame.md samples table against decision-frames/samples.yaml. An empty table reports nothing."""
    ids = [r.get("Sample", "").strip() for head, rows in tables(frame_text) if head and head[0] == "Sample" for r in rows if r.get("Sample", "").strip()]
    if not ids:
        return []
    try:
        import yaml  # only this check needs it; the rest of frames.py runs without
    except ImportError:
        return [f"{fid}: samples.yaml cannot be checked: this Python has no PyYAML"]
    path = root / "samples.yaml"
    if not path.is_file():
        return [f"{fid}: no decision-frames/samples.yaml (needed for sample(s): {', '.join(ids)})"]
    try:
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, OSError, UnicodeDecodeError) as e:
        return [f"{fid}: decision-frames/samples.yaml is not readable yaml ({e})"]
    devices = doc.get("devices") if isinstance(doc, dict) else None
    if not isinstance(devices, dict):
        return [f"{fid}: decision-frames/samples.yaml has no 'devices:' mapping"]
    by_id = {str(k): v for k, v in devices.items()}
    pos_int = lambda v: isinstance(v, int) and not isinstance(v, bool) and v > 0
    bad = []
    for sid in ids:
        if sid not in by_id:
            bad.append(f"{fid}: sample '{sid}' not in decision-frames/samples.yaml")
            continue
        entry = by_id[sid]
        if not isinstance(entry, dict):
            bad.append(f"{fid}: samples.yaml '{sid}' must be a mapping")
            continue
        for field in SAMPLE_FIELDS:
            val = entry.get(field)
            if field not in entry or val in (None, "", [], {}):
                bad.append(f"{fid}: samples.yaml '{sid}' is missing '{field}'")
        level = entry.get("level")
        if level is not None and level != "" and level not in SAMPLE_LEVELS:
            bad.append(f"{fid}: samples.yaml '{sid}' has bad level '{level}' (use {', '.join(SAMPLE_LEVELS)})")
        if level == "device":
            conf = entry.get("configuration")
            if conf not in DEVICE_CONFIGS:
                bad.append(f"{fid}: samples.yaml '{sid}' has bad configuration '{conf}' (use {', '.join(DEVICE_CONFIGS)})")
            elif conf == "crossbar":
                cb = entry.get("crossbar")
                if not (isinstance(cb, dict) and pos_int(cb.get("rows")) and pos_int(cb.get("cols"))):
                    bad.append(f"{fid}: samples.yaml '{sid}' crossbar needs positive integer rows and cols")
    return bad


def _check_frame(root, f, require_analysis=False):
    d, fid = root / f["dir"], f["id"]
    bad = []
    frame_text = read(d / "frame.md")
    htables = [(h, rows) for h, rows in tables(frame_text) if "Wrong if" in h]
    if not htables:
        bad.append(f"{fid}: hypotheses have no 'Wrong if'")
    for head, rows in htables:
        if "Rival" not in head:
            bad.append(f"{fid}: hypotheses have no 'Rival' column")
        if not rows:
            bad.append(f"{fid}: hypotheses table has no rows")
        for r in rows:
            rid = r.get("ID") or "?"
            for col in ("Hypothesis", "Rival", "Wrong if"):
                if col in head and r.get(col, "").strip() in ("", "(yours)"):
                    bad.append(f"{fid} {rid}: '{col}' is empty")
    bad += _check_samples(root, fid, frame_text)
    proc = "".join(read(x) for x in sorted((d / "procedure").glob("*.md")))
    bad += [f"{fid}: procedure/ has no '{s}'" for s in STEPS if f"## {s}" not in proc]
    if require_analysis and not (d / "analysis.md").is_file():
        bad.append(f"{fid}: no analysis.md")
    else:
        if not has_plan(read(d / "analysis.md")):
            bad.append(f"{fid}: analysis.md has no full analysis plan table")
        bad += [f"{fid}: analysis.md {u}" for u in unfilled(read(d / "analysis.md"))]
    return bad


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
        d = root / f["dir"]
        if f["id"] == "F00" or f.get("status") == "planned" and not (d / "analysis.md").is_file():  # a planned frame with an analysis.md is set up
            continue
        bad += _check_frame(root, f)
    heads = [l for l in read(root / "log.md").splitlines() if l.startswith("## ")]
    bad += [f"log.md: bad heading '{l}'" for l in heads if not LOG_HEAD.match(l)]
    return bad


def _is_main_branch(project, branch):
    if not branch or branch.startswith("draft/"):
        return False
    r = subprocess.run(["git", "-C", str(project), "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
                       capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip():
        return branch == r.stdout.strip().split("/", 1)[-1]
    r = subprocess.run(["git", "-C", str(project), "config", "--get", "init.defaultBranch"], capture_output=True, text=True)
    return branch in ("main", "master", r.stdout.strip())


def next_version_tag(project, prefix):
    out = git(project, "tag", "--list", f"{prefix}/v*")
    pat = re.compile(rf"^{re.escape(prefix)}/v(\d+)$")
    nums = [int(m.group(1)) for t in out.splitlines() if (m := pat.match(t.strip()))]
    return f"{prefix}/v{max(nums, default=0) + 1}"


def set_status_active(text):
    m = re.match(r"^(---\n)(.*?)(\n---\n)", text, re.S)
    if not m:
        raise Refused("frame.md has no YAML front matter")
    head, body, tail = m.groups()
    lines = body.splitlines()
    for i, line in enumerate(lines):
        if re.match(r"^\s*status\s*:", line):
            lines[i] = "status: active"
            break
    else:
        lines.append("status: active")
    return head + "\n".join(lines) + tail + text[m.end():]


def _task_parts(body):
    """(label, evidence) of one task line."""
    ev = re.search(r"(?:\|\s*|\s—\s|\s-\s|\s)?\bEvidence:\s*(.*)$", body, re.I)
    label = body[:ev.start()] if ev else body
    label = re.sub(r"\(\s*user\s*\)\s*$", "", label.strip().rstrip("|").strip(), flags=re.I).strip(" *")
    return label, ev.group(1).strip().strip("`| ") if ev else ""


def _default_labels():
    return [_task_parts(m.group(4).strip())[0] for line in FRAME_TASKS_TPL.read_text(encoding="utf-8").splitlines()
            if (m := TASK_RE.match(line))]


def _in_analysis(lines):
    """Per line: is it under a "## Analysis ..." heading? Those tasks belong to an analysis lock, not to the setup lock."""
    inside, fenced, flags = False, False, []
    for line in lines:
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and re.match(r"#{1,2} ", line):
            inside = bool(re.match(r"## Analysis\s*:", line, re.I))  # "## Analysis: <layer>/<method>", nothing looser
        flags.append(inside)
    return flags


def check_frame_tasks(tasks_path):
    """Return (problems, lock_line_index, lines_with_endings) for a frame's tasks.md. Every default task of the template
    must be there and ticked, each but Lock with evidence; tasks the user added must be ticked with evidence too."""
    if not tasks_path.is_file():
        return [f"no {tasks_path.name} (create from skills/research-mode/templates/frame/tasks.md)"], None, []
    raw_lines = tasks_path.read_bytes().decode("utf-8").splitlines(keepends=True)
    problems, lock_idx, seen = [], None, set()
    for idx, (raw, skip) in enumerate(zip(raw_lines, _in_analysis(raw_lines))):
        m = TASK_RE.match(raw.rstrip("\r\n"))
        if skip or not m:
            continue
        label, ev = _task_parts(m.group(4).strip())
        seen.add(label.lower())
        if label.lower() == "lock":
            if lock_idx is not None:
                problems.append("multiple 'lock' tasks in tasks.md")
            lock_idx = idx
        elif m.group(2).lower() != "x":
            problems.append(f"unticked task in tasks.md: {label}")
        elif (len(re.sub(r"\W", "", ev)) < 4 or placeholder(ev) or "(yours)" in ev.lower()
              or ev.lower().strip(". ") in ("done", "yes", "okay", "checked", "none", "n/a", "tbd")):
            problems.append(f"task has no evidence in tasks.md: {label}")
    problems += [f"tasks.md is missing the default task: {d}" for d in _default_labels() if d.lower() not in seen]
    if lock_idx is None:
        problems.append("tasks.md has no 'lock' task")
    return problems, lock_idx, raw_lines


def reset_tasks(text, tag):
    """After a lock: untick every box and drop its evidence, so a later lock needs each one again, the user's reading too.
    The ticked list stays in the tagged commit."""
    out, lines = [], text.splitlines(keepends=True)
    for raw, skip in zip(lines, _in_analysis(lines)):
        body = raw.rstrip("\r\n")
        end = raw[len(body):]
        if body.startswith("Locked as "):
            continue
        if not skip and TASK_RE.match(body):
            body = TASK_RE.sub(lambda m: f"{m.group(1)} {m.group(3)}{m.group(4)}", body)
            body = re.sub(r"(\bEvidence:).*$", r"\1", body)
        out.append(body + end)
        if body.startswith("# "):
            out.append(f"\nLocked as `{tag}`. The boxes below are for the next change; `git show {tag}` has what was ticked.\n")
    return "".join(out)


def _tick_line(raw):
    end = "\r\n" if raw.endswith("\r\n") else "\n" if raw.endswith("\n") else ""
    body = raw[:-len(end)] if end else raw
    return TASK_RE.sub(lambda m: f"{m.group(1)}x{m.group(3)}{m.group(4)}", body, count=1) + end


def rebuild_dashboard(project):
    """Rebuild both dashboard views after a lock. Warns on stderr without failing the lock."""
    try:
        build(project)
    except Exception as e:
        print(f"WARN locked, but frames dashboard was not rebuilt: {e}", file=sys.stderr)
    dash = HERE / "rstack_dashboard.py"
    if dash.is_file():
        r = subprocess.run([sys.executable, str(dash), str(project)], capture_output=True, text=True)
        if r.returncode != 0:
            err = (r.stderr or r.stdout).strip().splitlines()
            print(f"WARN locked, but dashboard/rstack.html was not rebuilt: {err[-1] if err else r.returncode}", file=sys.stderr)


def lock(project, frame_id, *, approved=False):
    """Gate and lock a frame setup: check flag, branch, staged files, tasks.md and frame checks;
    then atomically tick Lock, set status: active, commit only that frame and decision-frames/log.md,
    create annotated tag frame/F<NN>-setup/v<N>, and rebuild the dashboard. Nothing is pushed."""
    project = Path(project).resolve()
    if not approved:
        raise Refused("lock needs --approved-by-user: run it only when the user says lock")
    fid = frame_id.strip()
    if not re.fullmatch(r"F\d+", fid) or fid == "F00":
        raise Refused(f"{frame_id}: give a frame ID like F01 (not F00)")
    root = project / "decision-frames"
    matches = sorted(d for d in root.glob(f"{fid}-*") if d.is_dir())
    if len(matches) != 1:
        raise Refused(f"expected one decision-frames/{fid}-* folder, found {len(matches)}")
    frame_path_dir = matches[0]
    frame_dir = frame_path_dir.name
    frame_rel = f"decision-frames/{frame_dir}"
    frame_md = frame_path_dir / "frame.md"
    tasks_md = frame_path_dir / "tasks.md"
    log_md = root / "log.md"
    if not frame_md.is_file():
        raise Refused(f"no {frame_rel}/frame.md")

    branch = git(project, "branch", "--show-current")
    if not _is_main_branch(project, branch):
        raise Refused(f"must be on the main branch (currently on {branch or 'detached HEAD'})")
    head_before = git(project, "rev-parse", "HEAD")
    for state in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"):
        if (project / git(project, "rev-parse", "--git-path", state)).exists():
            raise Refused(f"finish or abort the {state} in progress first")

    prefix = git(project, "rev-parse", "--show-prefix")  # the project may sit inside a larger repository

    def mine(f):
        return f in (f"{prefix}decision-frames/log.md", f"{prefix}decision-frames/samples.yaml") or f.startswith(f"{prefix}{frame_rel}/")

    staged = [f for f in git(project, "diff", "--cached", "--name-only", "-z").split("\0") if f]
    unrelated = [f for f in staged if not mine(f)]
    if unrelated:
        raise Refused("unrelated staged changes would be swept up:\n" + "\n".join(unrelated))

    task_problems, lock_idx, task_lines = check_frame_tasks(tasks_md)
    if task_problems:
        raise Refused("\n".join(f"{fid}: {p}" for p in task_problems))

    frame_meta = {"id": fid, "dir": frame_dir, **front_matter(read(frame_md))}
    frame_problems = _check_frame(root, frame_meta, require_analysis=True)
    heads = [l for l in read(log_md).splitlines() if l.startswith("## ")]
    frame_problems += [f"log.md: bad heading '{l}'" for l in heads if not LOG_HEAD.match(l) and f" {fid} " in l]
    if frame_problems:
        raise Refused("frames.py check failed for this frame:\n" + "\n".join(frame_problems))

    tag = next_version_tag(project, f"frame/{fid}-setup")
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"## {ts} · {fid} · decision\n\nLocked {fid} setup as `{tag}`.\n"

    tasks_before = tasks_md.read_bytes()
    frame_before = frame_md.read_bytes()
    log_old = log_md.read_bytes() if log_md.is_file() else None
    log_before = None if log_old is None else log_old.decode("utf-8")
    new_frame = set_status_active(frame_before.decode("utf-8").replace("\r\n", "\n"))
    if b"\r\n" in frame_before:
        new_frame = new_frame.replace("\n", "\r\n")
    task_lines[lock_idx] = _tick_line(task_lines[lock_idx])
    new_tasks = "".join(task_lines)
    sep = "" if (not log_before or log_before.endswith("\n\n")) else ("\n" if log_before.endswith("\n") else "\n\n")
    new_log = (log_before or "") + sep + entry

    raw_idx = Path(git(project, "rev-parse", "--git-path", "index"))
    index_path = raw_idx if raw_idx.is_absolute() else (project / raw_idx)
    index_before = index_path.read_bytes() if index_path.is_file() else None

    try:
        tasks_md.write_bytes(new_tasks.encode("utf-8"))
        frame_md.write_bytes(new_frame.encode("utf-8"))
        log_md.write_bytes(new_log.encode("utf-8"))
        git(project, "add", "-A", "--", frame_rel)
        git(project, "reset", "-q", "--", f"{frame_rel}/review")
        log_ignored = subprocess.run(["git", "-C", str(project), "check-ignore", "-q", "--", "decision-frames/log.md"]).returncode == 0
        if not log_ignored:  # a project may keep log.md out of git
            git(project, "add", "--", "decision-frames/log.md")
        if (root / "samples.yaml").is_file():
            samples_ignored = subprocess.run(["git", "-C", str(project), "check-ignore", "-q", "--", "decision-frames/samples.yaml"]).returncode == 0
            if not samples_ignored:
                git(project, "add", "--", "decision-frames/samples.yaml")
        git(project, "commit", "-q", "-m", f"lock: {fid} setup ({tag})")
        commit_sha = git(project, "rev-parse", "HEAD")
        swept = [f for f in git(project, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z", commit_sha).split("\0") if f and not mine(f)]
        if swept:
            raise Refused("a commit hook added files outside this frame to the lock:\n" + "\n".join(swept))
        git(project, "tag", "-a", tag, "-m", f"Lock {fid} setup ({tag})", commit_sha)
    except BaseException:
        if subprocess.run(["git", "-C", str(project), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() != head_before:
            subprocess.run(["git", "-C", str(project), "reset", "-q", "--soft", head_before], capture_output=True)
        if index_before is not None:
            index_path.write_bytes(index_before)
        else:
            index_path.unlink(missing_ok=True)
        tasks_md.write_bytes(tasks_before)
        frame_md.write_bytes(frame_before)
        if log_old is not None:
            log_md.write_bytes(log_old)
        else:
            log_md.unlink(missing_ok=True)
        raise

    readme = project / "README.md"
    readme_clean = readme.is_file() and not git(project, "status", "--porcelain", "--", "README.md")
    rebuild_dashboard(project)
    try:  # the lock is done; reopening the checklist is a second commit that must not undo it
        tasks_md.write_bytes(reset_tasks(new_tasks, tag).encode("utf-8"))
        after = [f"{frame_rel}/tasks.md"] + (["README.md"] if readme_clean else [])
        git(project, "add", "--", *after)
        git(project, "commit", "-q", "--only", "-m", f"lock: {fid} reopen tasks after {tag}", "--", *after)
    except Refused as e:
        print(f"WARN locked as {tag}, but the task list was not reopened: {e}", file=sys.stderr)
    return tag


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
        (f1 / "frame.md").write_text("---\nframe: F01\nstatus: planned\n---\n# F01 · q\n| ID | Hypothesis | Rival | Wrong if | Shown by |\n|---|---|---|---|---|\n| H1 | a | r | b | not planned yet |\n")
        assert check(p) == [], check(p)
        row = lambda cell: "".join(f"| {s} | {cell} |\n" for s in ("Raw", "Processing", "Number", "Compare", "Verify"))
        plan = lambda head, cell: f"### {head}\n\n| Step | Plan |\n|---|---|\n{row(cell)}\n"
        # hypotheses table checks for F01+
        h_base = "---\nframe: F01\nstatus: planned\n---\n# F01 · q\n"
        (f1 / "analysis.md").write_text("## 1. Analysis\n\n" + plan("AFM (Structure)", "roughness"))
        (f1 / "frame.md").write_text(h_base + "| ID | Hypothesis | Wrong if |\n|---|---|---|\n| H1 | a | b |\n")
        assert _check_frame(d, {"id": "F01", "dir": "F01-x"}) == ["F01: hypotheses have no 'Rival' column"]
        (f1 / "frame.md").write_text(h_base + "| ID | Hypothesis | Rival | Wrong if | Shown by |\n|---|---|---|---|---|\n")
        assert _check_frame(d, {"id": "F01", "dir": "F01-x"}) == ["F01: hypotheses table has no rows"]
        (f1 / "frame.md").write_text(h_base + "| ID | Hypothesis | Rival | Wrong if | Shown by |\n|---|---|---|---|---|\n| H1 |  | (yours) |  |  |\n")
        assert _check_frame(d, {"id": "F01", "dir": "F01-x"}) == ["F01 H1: 'Hypothesis' is empty", "F01 H1: 'Rival' is empty", "F01 H1: 'Wrong if' is empty"]
        (f1 / "frame.md").write_text(h_base + "| ID | Hypothesis | Rival | Wrong if | Shown by |\n|---|---|---|---|---|\n| H1 | none (exploratory): first sweep | none (exploratory): first sweep | none (exploratory): first sweep |  |\n")
        assert _check_frame(d, {"id": "F01", "dir": "F01-x"}) == []
        (f1 / "frame.md").write_text(h_base + "| ID | Hypothesis | Rival | Wrong if | Shown by |\n|---|---|---|---|---|\n| H1 | a | r | b | not planned yet |\n")
        assert _check_frame(d, {"id": "F01", "dir": "F01-x"}) == []
        (f1 / "analysis.md").unlink()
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
        # samples.yaml checks against frame.md samples table
        (f1 / "analysis.md").write_text(fill + plan("AFM (Structure)", "roughness"))
        base_f1 = (f1 / "frame.md").read_text()
        samples_table = "\n## Samples\n\n| Sample | Date |\n|---|---|\n| ex1 | (yours) |\n"
        (f1 / "frame.md").write_text(base_f1 + "\n## Samples\n\n| Sample | Date |\n|---|---|\n")
        assert _check_frame(d, {"id": "F01", "dir": "F01-x"}) == [], "empty samples table reports nothing"
        (f1 / "frame.md").write_text(base_f1 + samples_table)
        assert any("no decision-frames/samples.yaml" in b for b in _check_frame(d, {"id": "F01", "dir": "F01-x"}))
        (d / "samples.yaml").write_text("devices: {}\n")
        assert any("sample 'ex1' not in" in b for b in _check_frame(d, {"id": "F01", "dir": "F01-x"}))
        (d / "samples.yaml").write_text("devices:\n  ex1:\n    level: widget\n    structure: []\n")
        s_bad = _check_frame(d, {"id": "F01", "dir": "F01-x"})
        assert any("missing 'structure'" in b for b in s_bad) and any("missing 'area'" in b for b in s_bad) and any("missing 'made'" in b for b in s_bad) and any("bad level" in b for b in s_bad), s_bad
        (d / "samples.yaml").write_text("devices:\n  ex1:\n    level: device\n    structure: [a, b]\n    area: (yours)\n    made: {date: (yours), differs: (yours)}\n    configuration: bad\n")
        assert any("bad configuration" in b for b in _check_frame(d, {"id": "F01", "dir": "F01-x"}))
        (d / "samples.yaml").write_text("devices:\n  ex1:\n    level: device\n    structure: [a, b]\n    area: (yours)\n    made: {date: (yours), differs: (yours)}\n    configuration: crossbar\n    crossbar: {rows: 0, cols: 6}\n")
        assert any("positive integer rows and cols" in b for b in _check_frame(d, {"id": "F01", "dir": "F01-x"}))
        (d / "samples.yaml").write_text("devices:\n  ex1:\n    level: device\n    structure: [a, b]\n    area: (yours)\n    made: {date: (yours), differs: (yours)}\n    configuration: crossbar\n    crossbar: {rows: 6, cols: 6}\n")
        assert _check_frame(d, {"id": "F01", "dir": "F01-x"}) == [], _check_frame(d, {"id": "F01", "dir": "F01-x"})
        (d / "samples.yaml").unlink()
        shutil.rmtree(f1)
        html = build(p).read_text(encoding="utf-8")
        assert "__DATA__" not in html and "can we?" in html
    selftest_lock()
    print("ok")


def selftest_lock():
    """Test frames.py lock refusals, v1 then v2 tagging, atomicity, and dashboard rebuild."""
    def refused(why, fn):
        try:
            fn()
        except Refused as e:
            assert why in str(e), (why, str(e))
        else:
            raise AssertionError(f"lock was not refused: {why}")

    def ticked_tasks(tpl_text):
        out = []
        for ln in tpl_text.splitlines():
            m = TASK_RE.match(ln)
            if not m:
                out.append(ln)
            elif "lock (user)" in ln.lower():
                out.append(ln)
            else:
                out.append(TASK_RE.sub(lambda x: f"{x.group(1)}x{x.group(3)}{x.group(4)} docs/inputs/r1.md", ln))
        return "\n".join(out) + "\n"

    assert FRAME_TASKS_TPL.is_file(), "missing templates/frame/tasks.md"
    tpl_text = FRAME_TASKS_TPL.read_text(encoding="utf-8")
    assert "·" not in tpl_text, "no middle dot in tasks.md template"
    probs, lock_i, _ = check_frame_tasks(FRAME_TASKS_TPL)
    assert lock_i is not None and len(probs) == 15, (lock_i, probs)

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp).resolve() / "proj"
        f1 = p / "decision-frames/F01-test"
        (f1 / "procedure").mkdir(parents=True)
        (p / ".gitignore").write_text("dashboard/rstack.html\ndashboard/rstack-assets/\ndashboard/views/decision-frames.html\ndashboard/views/.cache/\n")
        (p / "decision-frames/frame.md").write_text("---\nframe: F00\nmain_layer:\n---\n# F00\n")  # incomplete F00 must not block F01 lock
        good_frame = "---\nframe: F01\ntitle: test\nparent: F00\nstatus: planned\nlayer: L2\n---\n# F01 test\n\n## Hypotheses\n\n| ID | Hypothesis | Rival | Wrong if | Shown by |\n|---|---|---|---|---|\n| H1 | a | r | b | fig-1 |\n"
        good_analysis = "## 1. Analysis\n\n### AFM (Structure)\n\n| Step | Plan |\n|---|---|\n" + "".join(f"| {s} | filled |\n" for s in STEP_ORDER)
        (f1 / "frame.md").write_text(good_frame)
        (f1 / "procedure/procedure.md").write_text("## Pre step\nnone\n## Main step\nrun\n## Post step\nnone\n")
        (f1 / "analysis.md").write_text(good_analysis)
        (p / "other.txt").write_text("base\n")
        git(p.parent, "init", "-q", "-b", "main", str(p))
        git(p, "config", "user.email", "selftest@example.invalid")
        git(p, "config", "user.name", "selftest")
        git(p, "add", "-A")
        git(p, "commit", "-q", "-m", "base")

        # refusals
        refused("--approved-by-user", lambda: lock(p, "F01", approved=False))
        refused("not F00", lambda: lock(p, "F00", approved=True))
        refused("no tasks.md", lambda: lock(p, "F01", approved=True))
        (f1 / "tasks.md").write_text(tpl_text.replace("F<NN>", "F01"))
        refused("unticked task", lambda: lock(p, "F01", approved=True))
        good_tasks = ticked_tasks(tpl_text.replace("F<NN>", "F01"))
        no_ev = good_tasks.replace("docs/inputs/r1.md", "", 1)
        (f1 / "tasks.md").write_text(no_ev)
        refused("no evidence", lambda: lock(p, "F01", approved=True))
        todo_ev = good_tasks.replace("docs/inputs/r1.md", "TODO", 1)
        (f1 / "tasks.md").write_text(todo_ev)
        refused("no evidence", lambda: lock(p, "F01", approved=True))
        (f1 / "tasks.md").write_text(good_tasks)

        # check failure for this frame (including missing analysis.md on a planned frame)
        (f1 / "analysis.md").unlink()
        refused("no analysis.md", lambda: lock(p, "F01", approved=True))
        (f1 / "analysis.md").write_text(good_analysis.replace("filled", "<placeholder>"))
        refused("frames.py check failed", lambda: lock(p, "F01", approved=True))
        (f1 / "analysis.md").write_text(good_analysis)

        # not on main branch (feature branch and detached HEAD)
        git(p, "checkout", "-q", "-b", "topic")
        refused("main branch", lambda: lock(p, "F01", approved=True))
        git(p, "checkout", "-q", "--detach")
        refused("main branch", lambda: lock(p, "F01", approved=True))
        git(p, "checkout", "-q", "main")

        # unrelated staged changes
        (p / "other.txt").write_text("edited\n")
        git(p, "add", "--", "other.txt")
        refused("unrelated staged", lambda: lock(p, "F01", approved=True))
        git(p, "reset", "-q", "HEAD", "--", "other.txt")
        # leave other.txt unstaged to confirm lock never sweeps it up

        # failure during commit leaves nothing half done
        hook = p / ".git/hooks/pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        head0 = git(p, "rev-parse", "HEAD")
        refused("git commit", lambda: lock(p, "F01", approved=True))
        assert git(p, "rev-parse", "HEAD") == head0
        assert (f1 / "tasks.md").read_text(encoding="utf-8") == good_tasks
        assert (f1 / "frame.md").read_text(encoding="utf-8") == good_frame
        assert not (p / "decision-frames/log.md").exists()
        assert not git(p, "diff", "--cached", "--name-only")
        hook.unlink()

        # failure during tag leaves nothing half done (commit undone, files and index restored)
        tags_blocker = p / ".git/refs/tags/frame"
        tags_blocker.write_text("block tag creation")
        refused("git tag", lambda: lock(p, "F01", approved=True))
        assert git(p, "rev-parse", "HEAD") == head0
        assert (f1 / "tasks.md").read_text(encoding="utf-8") == good_tasks
        assert (f1 / "frame.md").read_text(encoding="utf-8") == good_frame
        assert not (p / "decision-frames/log.md").exists()
        assert not git(p, "diff", "--cached", "--name-only")
        tags_blocker.unlink()

        # a task list with default tasks removed, or written with other bullets, is refused
        (f1 / "tasks.md").write_text("- [ ] Lock (user)\n")
        refused("missing the default task", lambda: lock(p, "F01", approved=True))
        (f1 / "tasks.md").write_text(good_tasks + "* [ ] extra check | Evidence:\n")
        refused("unticked task", lambda: lock(p, "F01", approved=True))
        (f1 / "tasks.md").write_text(good_tasks.replace("docs/inputs/r1.md", "done", 1))
        refused("no evidence", lambda: lock(p, "F01", approved=True))
        (f1 / "tasks.md").write_text(good_tasks)

        # an unfinished merge is refused and survives
        (p / ".git/MERGE_HEAD").write_text(head0 + "\n")
        refused("MERGE_HEAD", lambda: lock(p, "F01", approved=True))
        assert (p / ".git/MERGE_HEAD").is_file()
        (p / ".git/MERGE_HEAD").unlink()

        # a hook that adds another file to the commit is undone
        hook.write_text("#!/bin/sh\ngit add other.txt\n")
        hook.chmod(0o755)
        refused("outside this frame", lambda: lock(p, "F01", approved=True))
        assert git(p, "rev-parse", "HEAD") == head0 and not git(p, "diff", "--cached", "--name-only")
        hook.unlink()

        # success v1: the tagged commit holds the ticks, the working list is reopened
        tag1 = lock(p, "F01", approved=True)
        assert tag1 == "frame/F01-setup/v1", tag1
        sha1 = git(p, "rev-list", "-n", "1", tag1)
        assert sha1 == git(p, "rev-parse", "HEAD~1")
        assert git(p, "cat-file", "-t", tag1) == "tag"  # annotated tag
        assert "status: active" in (f1 / "frame.md").read_text(encoding="utf-8")
        assert "- [x] Lock (user)" in git(p, "show", f"{tag1}:decision-frames/F01-test/tasks.md")
        reopened = (f1 / "tasks.md").read_text(encoding="utf-8")
        assert "[x]" not in reopened and "docs/inputs/r1.md" not in reopened and f"Locked as `{tag1}`" in reopened, reopened
        assert "Locked F01 setup as `frame/F01-setup/v1`." in (p / "decision-frames/log.md").read_text(encoding="utf-8")
        committed = set(git(p, "show", "--name-only", "--format=", sha1).splitlines())
        assert "other.txt" not in committed and "decision-frames/log.md" in committed
        assert (p / "other.txt").read_text(encoding="utf-8") == "edited\n"
        assert (p / "dashboard/views/decision-frames.html").is_file()
        assert (p / "dashboard/rstack.html").is_file()

        # a change cannot be locked on the old ticks; v2 after ticking again, v1 never moves
        (f1 / "analysis.md").write_text(good_analysis + "\nNote: refined.\n")
        refused("unticked task", lambda: lock(p, "F01", approved=True))
        (f1 / "tasks.md").write_text(ticked_tasks(reopened))
        tag2 = lock(p, "F01", approved=True)
        assert tag2 == "frame/F01-setup/v2", tag2
        assert git(p, "rev-list", "-n", "1", tag1) == sha1
        assert git(p, "rev-list", "-n", "1", tag2) == git(p, "rev-parse", "HEAD~1") != sha1
        assert (f1 / "tasks.md").read_text(encoding="utf-8").count("Locked as ") == 1

        # only a real "## Analysis:" heading hides tasks from the setup gate
        ticked = ticked_tasks((f1 / "tasks.md").read_text(encoding="utf-8"))
        for heading in ("## Analysis plan", "```\n## Analysis: x\n```", "## Analysis: x\n# Extra"):
            (f1 / "tasks.md").write_text(ticked + f"\n{heading}\n\n- [ ] hidden task | Evidence:\n")
            refused("unticked task", lambda: lock(p, "F01", approved=True))
        (f1 / "tasks.md").write_text(ticked)

        # analysis tasks under their own heading neither block a setup lock nor get reopened by it
        section = "\n## Analysis: properties/dc-iv\n\n- [x] Run in a draft | Evidence: dc-run-1\n- [ ] Lock (user)\n"
        (f1 / "tasks.md").write_text(ticked_tasks((f1 / "tasks.md").read_text(encoding="utf-8")) + section)
        tag3 = lock(p, "F01", approved=True)
        assert tag3 == "frame/F01-setup/v3", tag3
        assert (f1 / "tasks.md").read_text(encoding="utf-8").endswith(section)

        # a project that keeps log.md out of git still locks
        (p / ".gitignore").write_text((p / ".gitignore").read_text() + "decision-frames/log.md\n")
        git(p, "rm", "-q", "--cached", "decision-frames/log.md")
        git(p, "commit", "-q", "-m", "ignore the frame log", "--", ".gitignore", "decision-frames/log.md")
        (f1 / "tasks.md").write_text(ticked_tasks((f1 / "tasks.md").read_text(encoding="utf-8")))
        assert lock(p, "F01", approved=True) == "frame/F01-setup/v4"

        # lock commits decision-frames/samples.yaml when staged or modified
        (f1 / "frame.md").write_text(good_frame + "\n## Samples\n\n| Sample | Date |\n|---|---|\n| ex1 | (yours) |\n")
        (p / "decision-frames/samples.yaml").write_text(
            "devices:\n  ex1:\n    level: device\n    structure: [be, film, te]\n    configuration: single\n"
            "    area: (yours)\n    made: {date: (yours), differs: (yours)}\n"
        )
        git(p, "add", "--", "decision-frames/samples.yaml")
        (f1 / "tasks.md").write_text(ticked_tasks((f1 / "tasks.md").read_text(encoding="utf-8")))
        tag5 = lock(p, "F01", approved=True)
        assert tag5 == "frame/F01-setup/v5", tag5
        sha5 = git(p, "rev-list", "-n", "1", tag5)
        committed5 = set(git(p, "show", "--name-only", "--format=", sha5).splitlines())
        assert "decision-frames/samples.yaml" in committed5, committed5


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
    elif len(args) in (3, 4) and args[0] == "lock" and (len(args) == 3 or args[3] == "--approved-by-user"):
        project = Path(args[1]).resolve()
        try:
            tag = lock(project, args[2], approved="--approved-by-user" in args[3:])
            print(f"locked {args[2]} as {tag}")
        except Refused as e:
            sys.exit(f"refused: {e}")
    else:
        print(__doc__)
        sys.exit(2)
