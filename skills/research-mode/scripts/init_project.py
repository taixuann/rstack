#!/usr/bin/env python3
"""Create the rstack project layout and its three front docs. Never overwrites.

Usage: init_project.py PROJECT_DIR [--title TITLE] [--frames]
       init_project.py PROJECT_DIR --check [--frames]
       init_project.py --selftest
Creates the standard folders (with .gitkeep), then README.md, AGENTS.md, CLAUDE.md from
../references/*.template.*, then docs/rstack/tasks.md, syncs the README task block, and builds dashboard/rstack.html (the project dashboard;
dashboard/views/ is for custom views). Requires qmd on PATH when scaffolding (install: npm install -g @tobilu/qmd).
Anything that already exists is skipped and reported, so it also adds rstack to an existing project.
"""
import argparse, json, os, re, shlex, shutil, subprocess, sys, tempfile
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
FRONT_DOCS = ("README.md", "AGENTS.md", "CLAUDE.md", "docs/rstack/README.md", "docs/rstack/tasks.md")
FRAME_DOCS = ("decision-frames/frame.md", "decision-frames/slides/outline.md", "decision-frames/log.md",
              "docs/literature-review/README.md", "decision-frames/resources.md", "decision-frames/samples.md",
              "docs/understanding/README.md", "dashboard/views/decision-frames.html")
QMD_INSTALL = "npm install -g @tobilu/qmd"
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _run(cmd, env=None):
    return subprocess.run(cmd, capture_output=True, text=True, env=env)


def _first_line(proc):
    return ((proc.stderr or proc.stdout).strip().splitlines() or [f"exit {proc.returncode}"])[0]


def parse_qmd_collections(output):
    """Parse `qmd collection list` (qmd 2.9.0) into {name: [ignore_patterns]}."""
    cols, current = {}, None
    for raw in ANSI_RE.sub("", output).splitlines():
        m = re.match(r"^(\S.*?)\s+\(qmd://[^)]+\)(?:\s+\[excluded\])?\s*$", raw)
        if m:
            current = m.group(1)
            cols[current] = []
        elif current:
            im = re.match(r"^\s+Ignore:\s*(.+)$", raw)
            if im:
                cols[current] = [x.strip() for x in im.group(1).split(",") if x.strip()]
    return cols


def parse_qmd_show_path(output):
    """Parse Path from `qmd collection show <name>` (qmd 2.9.0)."""
    for raw in ANSI_RE.sub("", output).splitlines():
        m = re.match(r"^\s+Path:\s*(.+)$", raw)
        if m:
            return m.group(1).strip()
    return None


def _matching_data_ignore(patterns):
    for raw in patterns:
        pat = raw.strip().strip("'\"").replace("\\", "/")
        while pat.startswith("./"):
            pat = pat[2:]
        if re.fullmatch(r"(?:\*\*/)?data(?:/\*\*(?:/\*)?)?", pat):  # a single * leaves data/raw/<date>/ indexed
            return raw.strip()
    return None


def _search_term(project_path):
    """Pick a word from README.md (or AGENTS.md) body for a smoke search in qmd."""
    for name in ("README.md", "AGENTS.md"):
        f = project_path / name
        if not f.is_file():
            continue
        text = f.read_text(errors="ignore")
        if text.startswith("---\n"):
            parts = text.split("\n---\n", 1)
            text = parts[1] if len(parts) == 2 else text
        words = re.findall(r"[A-Za-z]{4,}", text)
        if words:
            return words[0].lower()
    return "rstack"


def check(project, frames=False):
    """Verify an initialized project without creating or modifying anything.

    Returns a list of (passed, label, detail) tuples.
    """
    p = Path(project).resolve()
    q = shlex.quote
    init_cmd = f"init_project.py {q(str(p))}" + (" --frames" if frames else "")
    results = []

    missing_dirs = [d for d in FOLDERS if not (p / d).is_dir()]
    if missing_dirs:
        results.append((False, "folders", f"missing {', '.join(missing_dirs)} — run {init_cmd}"))
    else:
        results.append((True, "folders", f"all {len(FOLDERS)} standard folders exist"))

    missing_docs = [f for f in FRONT_DOCS if not (p / f).is_file()]
    if frames:
        missing_docs += [f for f in FRAME_DOCS if not (p / f).is_file()]
        if not list((p / "docs/inputs").glob("*_interview_frame0-questions.md")):
            missing_docs.append("docs/inputs/<date>_interview_frame0-questions.md")
    if missing_docs:
        results.append((False, "front docs", f"missing {', '.join(missing_docs)} — run {init_cmd}"))
    else:
        results.append((True, "front docs", "all front docs and Frame 0 docs exist" if frames else "all front docs exist"))

    if (p / "dashboard/rstack.html").is_file():
        results.append((True, "dashboard", "dashboard/rstack.html exists"))
    else:
        results.append((False, "dashboard", f"dashboard/rstack.html is missing — run rstack_dashboard.py {q(str(p))}"))

    qmd_bin = shutil.which("qmd")
    if not qmd_bin:
        results.append((False, "qmd installed", f"qmd not found on PATH — run {QMD_INSTALL}"))
        results.append((False, "qmd collection", f"cannot check until qmd is installed — run {QMD_INSTALL}"))
        results.append((False, "qmd ignore", f"cannot check until qmd is installed — run {QMD_INSTALL}"))
        results.append((False, "qmd search", f"cannot check until qmd is installed — run {QMD_INSTALL}"))
    else:
        results.append((True, "qmd installed", "qmd found on PATH"))
        qenv = {**os.environ, "NO_COLOR": "1"}
        lst = _run([qmd_bin, "collection", "list"], env=qenv)
        if lst.returncode != 0:
            err = _first_line(lst)
            results.append((False, "qmd collection", f"qmd collection list failed ({err}) — fix qmd and rerun"))
            results.append((False, "qmd ignore", "cannot check until qmd collection list succeeds"))
            results.append((False, "qmd search", "cannot check until qmd collection list succeeds"))
        else:
            cols = parse_qmd_collections(lst.stdout)
            matches = []
            for name, ignores in cols.items():
                show = _run([qmd_bin, "collection", "show", name], env=qenv)
                if show.returncode != 0:
                    continue
                raw_path = parse_qmd_show_path(show.stdout)
                if raw_path and Path(raw_path).expanduser().resolve() == p:
                    matches.append((name, ignores))
            if not matches:
                results.append((False, "qmd collection", f"no collection points at {p} — run qmd collection add {q(str(p))} --name {q(p.name)}"))
                results.append((False, "qmd ignore", f"no collection for {p} — register it first, then add ignore: [\"**/data/**\"] in ~/.config/qmd/index.yml"))
                results.append((False, "qmd search", f"no collection for {p} — register it, then run qmd update && qmd embed -c {q(p.name)}"))
            else:
                # Prefer a matching collection that already ignores data/.
                name, ignores = next(((n, ig) for n, ig in matches if _matching_data_ignore(ig)), matches[0])
                results.append((True, "qmd collection", f"collection '{name}' points at {p}"))
                matched_ig = _matching_data_ignore(ignores)
                if matched_ig:
                    results.append((True, "qmd ignore", f"collection '{name}' ignores data/ ({matched_ig})"))
                else:
                    results.append((False, "qmd ignore", f"collection '{name}' does not ignore data/ — add ignore: [\"**/data/**\"] under '{name}' in ~/.config/qmd/index.yml, then run qmd update && qmd embed -c {q(name)}"))
                term = _search_term(p)
                srch = _run([qmd_bin, "search", term, "-c", name, "-n", "1", "--format", "json"], env=qenv)
                if srch.returncode != 0:
                    results.append((False, "qmd search", f"qmd search failed ({_first_line(srch)}) — run qmd update && qmd embed -c {q(name)}"))
                else:
                    try:
                        hits = json.loads(ANSI_RE.sub("", srch.stdout))
                    except json.JSONDecodeError:
                        hits = None
                    if not isinstance(hits, list):
                        results.append((False, "qmd search", f"unexpected qmd search output — run qmd update && qmd embed -c {q(name)}"))
                    elif not hits:
                        results.append((False, "qmd search", f"collection '{name}' returned 0 results for '{term}' — run qmd update && qmd embed -c {q(name)}"))
                    else:
                        results.append((True, "qmd search", f"collection '{name}' returned {len(hits)} result(s) for '{term}'"))

    git_bin = shutil.which("git")
    if not git_bin:
        results.append((False, "git", f"git not found on PATH — install git, run git -C {q(str(p))} init, and ask the user before the first commit"))
    else:
        top = _run([git_bin, "-C", str(p), "rev-parse", "--show-toplevel"])
        if top.returncode != 0 or Path(top.stdout.strip()).resolve() != p:
            results.append((False, "git", f"not a git repo at {p} — run git -C {q(str(p))} init, then make the first commit only when the user agrees"))
        else:
            head = _run([git_bin, "-C", str(p), "rev-parse", "--short", "HEAD"])
            if head.returncode != 0 or _run([git_bin, "-C", str(p), "cat-file", "-e", "HEAD:./README.md"]).returncode != 0:
                results.append((False, "git", "README.md is in no commit yet — ask the user before committing the initial files"))
            else:
                results.append((True, "git", f"git repo with commit {head.stdout.strip()}"))

    return results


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


def _write_fake_qmd(bin_dir, collections, hits):
    """Write a fake qmd executable matching qmd 2.9.0 CLI output formats."""
    state = bin_dir / "qmd_state.json"
    state.write_text(json.dumps({"collections": collections, "hits": hits}))
    script = bin_dir / "qmd"
    script.write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        f"data = json.loads(open({str(state)!r}).read())\n"
        "args = sys.argv[1:]\n"
        "if args[:2] == ['collection', 'list']:\n"
        "    cols = data['collections']\n"
        "    if not cols:\n"
        "        print(\"No collections found. Run 'qmd collection add .' to create one.\")\n"
        "        sys.exit(0)\n"
        "    print(f'Collections ({len(cols)}):\\n')\n"
        "    for c in cols:\n"
        "        tag = ' [excluded]' if c.get('excluded') else ''\n"
        "        print(f\"{c['name']} (qmd://{c['name']}/){tag}\")\n"
        "        print('  Pattern:  **/*.md')\n"
        "        if c.get('ignore'):\n"
        "            print('  Ignore:   ' + ', '.join(c['ignore']))\n"
        "        print(f\"  Files:    {c.get('files', 1)}\")\n"
        "        print('  Updated:  just now\\n')\n"
        "elif args[:2] == ['collection', 'show'] and len(args) >= 3:\n"
        "    for c in data['collections']:\n"
        "        if c['name'] == args[2]:\n"
        "            print(f\"Collection: {c['name']}\")\n"
        "            print(f\"  Path:     {c['path']}\")\n"
        "            print('  Pattern:  **/*.md')\n"
        "            print('  Include:  yes (default)')\n"
        "            print('  Metadata: none')\n"
        "            sys.exit(0)\n"
        "    print(f'Collection not found: {args[2]}')\n"
        "    sys.exit(1)\n"
        "elif args[:1] == ['search']:\n"
        "    print(json.dumps(data['hits']))\n"
        "else:\n"
        "    sys.exit(2)\n"
    )
    script.chmod(0o755)


def _snapshot(root):
    return sorted((p.relative_to(root).as_posix(), p.stat().st_size, p.stat().st_mtime_ns)
                  for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)


def selftest():
    # Parser unit checks (real qmd 2.9.0 output formats, including ANSI codes and [excluded]).
    sample_list = (
        "\x1b[1mCollections (3):\x1b[0m\n\n"
        "\x1b[36mliterature-knowledge\x1b[0m \x1b[2m(qmd://literature-knowledge/)\x1b[0m\n"
        "  Pattern:  **/*.md\n"
        "  Files:    167\n"
        "  Updated:  46d ago\n\n"
        "demo-proj (qmd://demo-proj/) [excluded]\n"
        "  Pattern:  **/*.md\n"
        "  Ignore:   **/tmp/**, **/data/**\n"
        "  Files:    12\n"
        "  Updated:  1d ago\n"
    )
    parsed = parse_qmd_collections(sample_list)
    assert parsed == {"literature-knowledge": [], "demo-proj": ["**/tmp/**", "**/data/**"]}, parsed
    assert parse_qmd_collections("No collections found. Run 'qmd collection add .' to create one.") == {}
    sample_show = "Collection: demo-proj\n  \x1b[2mPath:\x1b[0m     /tmp/my project\n  Pattern:  **/*.md\n"
    assert parse_qmd_show_path(sample_show) == "/tmp/my project"
    for good in (["**/data/**"], ["data/**"], ["**/data"], ["data"], ["**/data/**/*"], ["other", "data/**"]):
        assert _matching_data_ignore(good), good
    for bad in ([], ["**/data/*"], ["data/*"], ["**/data/raw/**"], ["**/mydata/**"], ["**/metadata/**"]):
        assert not _matching_data_ignore(bad), bad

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

    # --check and required-qmd CLI selftests using a fake qmd on PATH (never touches real qmd).
    real_git = shutil.which("git")
    assert real_git, "git is required to run selftest"
    sample_hit = [{"docid": "#abc123", "score": 0.5, "file": "qmd://demo/README.md", "line": 1, "title": "Demo", "snippet": "..."}]

    def run_cli(args, path_dir):
        env = {**os.environ, "PATH": str(path_dir)}
        return _run([sys.executable, str(Path(__file__).resolve()), *args], env=env)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        no_qmd_bin = root / "no_qmd_bin"
        no_qmd_bin.mkdir()
        (no_qmd_bin / "git").symlink_to(real_git)

        # Scaffolding refuses to run without qmd and creates nothing.
        blocked = root / "blocked-proj"
        proc = run_cli([str(blocked)], no_qmd_bin)
        assert proc.returncode == 1 and QMD_INSTALL in (proc.stderr + proc.stdout), (proc.returncode, proc.stderr, proc.stdout)
        assert not blocked.exists()

        # Prepare a fully valid project with git commit and fake qmd.
        proj = root / "demo-check"
        init(proj, "Demo check")
        git_env = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "t@example.com",
                   "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "t@example.com"}
        _run([real_git, "-C", str(proj), "init"], env=git_env)
        # First verify git-repo-without-commit fails.
        fake_bin = root / "fake_bin"
        fake_bin.mkdir()
        (fake_bin / "git").symlink_to(real_git)
        good_col = [{"name": "demo-check", "path": str(proj.resolve()), "ignore": ["**/data/**"]}]
        _write_fake_qmd(fake_bin, good_col, sample_hit)

        res = run_cli([str(proj), "--check"], fake_bin)
        assert res.returncode == 1 and "FAIL git: README.md is in no commit yet" in res.stdout, (res.stdout, res.stderr)

        # Commit once -> all checks pass, and --check leaves the tree unchanged.
        _run([real_git, "-C", str(proj), "add", "-A"], env=git_env)
        _run([real_git, "-C", str(proj), "commit", "-m", "init"], env=git_env)
        before = _snapshot(proj)
        res = run_cli([str(proj), "--check"], fake_bin)
        assert res.returncode == 0, res.stdout
        assert all(line.startswith("PASS ") for line in res.stdout.strip().splitlines()), res.stdout
        assert _snapshot(proj) == before, "--check must not create or modify files"

        # Missing qmd on PATH.
        res = run_cli([str(proj), "--check"], no_qmd_bin)
        assert res.returncode == 1 and "FAIL qmd installed:" in res.stdout and QMD_INSTALL in res.stdout, res.stdout

        # No collection pointing at project.
        _write_fake_qmd(fake_bin, [{"name": "other", "path": str(root / "elsewhere"), "ignore": ["**/data/**"]}], sample_hit)
        res = run_cli([str(proj), "--check"], fake_bin)
        assert res.returncode == 1 and "FAIL qmd collection:" in res.stdout, res.stdout

        # Collection ignores only data/raw/, not data/.
        _write_fake_qmd(fake_bin, [{"name": "demo-check", "path": str(proj.resolve()), "ignore": ["**/data/raw/**"]}], sample_hit)
        res = run_cli([str(proj), "--check"], fake_bin)
        assert res.returncode == 1 and "FAIL qmd ignore:" in res.stdout and "PASS qmd collection:" in res.stdout, res.stdout

        # Collection has valid ignore, but search returns 0 results.
        _write_fake_qmd(fake_bin, good_col, [])
        res = run_cli([str(proj), "--check"], fake_bin)
        assert res.returncode == 1 and "FAIL qmd search:" in res.stdout and "PASS qmd ignore:" in res.stdout, res.stdout

        # Restore passing qmd and test missing folder, front doc, dashboard, and non-git dir.
        _write_fake_qmd(fake_bin, good_col, sample_hit)
        shutil.rmtree(proj / "analysis")
        res = run_cli([str(proj), "--check"], fake_bin)
        assert res.returncode == 1 and "FAIL folders:" in res.stdout, res.stdout
        (proj / "analysis").mkdir()

        saved_agents = (proj / "AGENTS.md").read_text()
        (proj / "AGENTS.md").unlink()
        res = run_cli([str(proj), "--check"], fake_bin)
        assert res.returncode == 1 and "FAIL front docs:" in res.stdout, res.stdout
        (proj / "AGENTS.md").write_text(saved_agents)

        saved_dash = (proj / "dashboard/rstack.html").read_bytes()
        (proj / "dashboard/rstack.html").unlink()
        res = run_cli([str(proj), "--check"], fake_bin)
        assert res.returncode == 1 and "FAIL dashboard:" in res.stdout, res.stdout
        (proj / "dashboard/rstack.html").write_bytes(saved_dash)

        shutil.rmtree(proj / ".git")
        res = run_cli([str(proj), "--check"], fake_bin)
        assert res.returncode == 1 and "FAIL git:" in res.stdout, res.stdout

        # Frame project --frames --check: pass and missing Frame 0 doc.
        fproj = root / "frame-check"
        init(fproj, "Frame demo", frames=True)
        _run([real_git, "-C", str(fproj), "init"], env=git_env)
        _run([real_git, "-C", str(fproj), "add", "-A"], env=git_env)
        _run([real_git, "-C", str(fproj), "commit", "-m", "init"], env=git_env)
        _write_fake_qmd(fake_bin, [{"name": "frame-check", "path": str(fproj.resolve()), "ignore": ["**/data/**"]}], sample_hit)
        res = run_cli([str(fproj), "--frames", "--check"], fake_bin)
        assert res.returncode == 0, res.stdout
        (fproj / "decision-frames/frame.md").unlink()
        res = run_cli([str(fproj), "--frames", "--check"], fake_bin)
        assert res.returncode == 1 and "FAIL front docs:" in res.stdout and "decision-frames/frame.md" in res.stdout, res.stdout

    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        ap = argparse.ArgumentParser(description="Create the rstack project layout and front docs. Never overwrites.")
        ap.add_argument("project")
        ap.add_argument("--title")
        ap.add_argument("--frames", action="store_true", help="Also lay Frame 0 and require it before other work")
        ap.add_argument("--check", action="store_true", help="Verify layout, dashboard, qmd, and git without modifying anything")
        args = ap.parse_args()
        if args.check:
            results = check(args.project, args.frames)
            for ok, label, detail in results:
                print(f"{'PASS' if ok else 'FAIL'} {label}: {detail}")
            sys.exit(0 if all(ok for ok, _, _ in results) else 1)
        if not shutil.which("qmd"):
            print(f"error: qmd is required and was not found on PATH. Install it with: {QMD_INSTALL}", file=sys.stderr)
            sys.exit(1)
        made, skipped = init(args.project, args.title, args.frames)
        print("created:", ", ".join(made) or "nothing")
        print("skipped (already exist):", ", ".join(skipped) or "nothing")
