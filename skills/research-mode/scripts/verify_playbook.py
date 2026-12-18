#!/usr/bin/env python3
"""Check that a playbook run left what its `## Done when` list asks for.

  verify_playbook.py start PLAYBOOK [--project DIR] [key=value ...]   write the marker
  verify_playbook.py check [--project DIR]                           report; clears the marker on pass
  verify_playbook.py hook                                            Stop hook (reads the hook JSON on stdin)
  verify_playbook.py --selftest

Done-when lines in playbooks/<name>.md:  `- file GLOB [| GLOB ...]` (at least one match among them), `- cmd COMMAND` (exit 0),
`- newfile GLOB [| GLOB ...]` (a match changed since start: a note written in this run), `- decision` (decisions.tsv has a new row since start). {key} fills from start's key=value; {scripts} is this folder.
"""
import contextlib, glob, io, json, os, re, shlex, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAYBOOKS = HERE.parent / "playbooks"
MARK = ".rstack/active-playbook.json"


def rows(project):
    f = Path(project) / "docs/rstack/decisions.tsv"
    return len(f.read_text().splitlines()) if f.is_file() else 0


def done_when(name):
    text = (PLAYBOOKS / f"{name}.md").read_text()
    m = re.search(r"^## Done when\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    if not m:
        sys.exit(f"{name}: no '## Done when' section")
    return [l[2:].strip() for l in m.group(1).splitlines() if l.startswith("- ")]


def start(name, project, args):
    done_when(name)
    p = Path(project) / MARK
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"playbook": name, "started": time.time(), "decisions": rows(project), "args": args}))
    print(f"marker written: {p}")


def check(project):
    p = Path(project) / MARK
    mk = json.loads(p.read_text())
    fill = dict(mk["args"], scripts=str(HERE))
    miss = []
    for item in done_when(mk["playbook"]):
        kind, _, rest = item.partition(" ")
        try:
            rest = rest.format(**fill)
        except KeyError as e:
            miss.append(f"missing {e.args[0]}=... argument for '{item}' (pass {e.args[0]}=... to start)")
            continue
        if kind == "file" and not any(g.strip() and glob.glob(str(Path(project) / g.strip())) for g in rest.split("|")):
            miss.append(f"missing file: {rest}")
        elif kind == "cmd":
            r = subprocess.run(rest, shell=True, cwd=project, capture_output=True, text=True)
            if r.returncode:
                miss.append(f"command failed ({rest}): {(r.stdout + r.stderr).strip()[-300:]}")
        elif kind == "newfile" and not any(os.path.getmtime(x) >= mk["started"] for g in rest.split("|") if g.strip() for x in glob.glob(str(Path(project) / g.strip()))):
            miss.append(f"no new file since start: {rest}")
        elif kind == "decision" and rows(project) <= mk["decisions"]:
            miss.append("no new row in docs/rstack/decisions.tsv")
        elif kind not in ("file", "cmd", "decision", "newfile"):
            miss.append(f"unknown Done-when item: {item}")
    if not miss:
        p.unlink()
    return mk["playbook"], miss


def find_marker(cwd):
    cwd = Path(cwd)
    for d in [cwd, *cwd.parents]:
        if (d / MARK).is_file():
            return d
    hits = list(cwd.glob("projects/*/" + MARK))
    return hits[0].parents[1] if hits else None


def hook():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    proj = find_marker(data.get("cwd") or os.getcwd())
    if not proj:
        return 0
    name, miss = check(proj)
    if not miss:
        return 0
    msg = f"Playbook '{name}' is not done:\n- " + "\n- ".join(miss)
    if data.get("stop_hook_active"):
        print(msg + "\n(reported once already; stopping)", file=sys.stderr)
        return 0
    print(msg + "\nFinish these, or tell the user what is left and why.", file=sys.stderr)
    return 2


def selftest():
    """Each case: fresh project, `start`, one new decisions row, the given files, then `check`. Returns the misses."""
    def case(playbook, files, args=None, old=(), body="x\n## 2026-01-01 E1\n"):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            (Path(d) / "docs/rstack").mkdir(parents=True)
            start(playbook, d, args or {})
            (Path(d) / "docs/rstack/decisions.tsv").write_text("row\n")
            for rel in files:
                f = Path(d) / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(body)
                if rel in old:
                    os.utime(f, (0, 0))
            miss = check(d)[1]
            assert bool(miss) == (Path(d) / MARK).exists(), "marker cleared on pass only"
            return miss

    assert hook.__name__
    note = "docs/inputs/2026-12-10_inquiry_x.md"
    sop = ["docs/reports/resources.yaml", "docs/reports/q/procedure/s.md", note]
    setup = ["docs/reports/resources.yaml", "docs/reports/q/method/design.md", note]
    assert not case("experimental-design", sop), "procedure shape must pass"
    assert not case("experimental-design", setup), "setup branch must pass"
    assert case("experimental-design", sop[1:]) == ["missing file: docs/reports/resources.yaml"], "shared resources.yaml must be named"
    assert case("experimental-design", ["docs/reports/resources.md", *sop[1:]]) == ["missing file: docs/reports/resources.yaml"], "legacy resources.md must not satisfy"
    assert case("experimental-design", sop[:1] + [note]) == ["missing file: docs/reports/*/procedure/*.md | docs/reports/*/method/design.md"], "procedure must be named"
    assert "missing file: docs/reports/resources.yaml" in case("experimental-design", ["docs/reports/q/method/resources.yaml", *sop[1:]]), "a per-report resources.yaml is not the shared one"
    assert case("experimental-design", sop, old=(note,)) == ["no new file since start: docs/inputs/*_inquiry_*.md"], "an old inquiry note is not this run's context pull"
    assert case("experimental-design", sop[:2]) == ["no new file since start: docs/inputs/*_inquiry_*.md"], "the context pull note must be named"
    assert not case("report-init", ["docs/reports/q/README.md", note], {"question": "q"}), "report-init with a context note must pass"
    assert case("report-init", ["docs/reports/q/README.md"], {"question": "q"}) == ["no new file since start: docs/inputs/*_inquiry_*.md"], "report-init needs the context pull note"
    assert not case("experiment-log", ["docs/reports/q/log.md"], {"question": "q"}), "root log.md must pass"
    assert case("experiment-log", [], {"question": "q"})[:1] == ["missing file: docs/reports/q/log.md"], "root log.md must be named"
    assert case("experiment-log", ["docs/reports/q/method/log.md"], {"question": "q"})[:1] == ["missing file: docs/reports/q/log.md"], "legacy method/log.md must not satisfy"
    assert "command failed" in case("experiment-log", ["docs/reports/q/log.md"], {"question": "q"}, body="x")[0], "log without a dated section must fail"
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        selftest()
    elif a[:1] == ["hook"]:
        sys.exit(hook())
    elif a[:1] in (["start"], ["check"]):
        proj = a[a.index("--project") + 1] if "--project" in a else os.getcwd()
        rest = [x for i, x in enumerate(a) if x != "--project" and (i == 0 or a[i - 1] != "--project")]
        if a[0] == "start":
            start(rest[1], proj, dict(x.split("=", 1) for x in rest[2:]))
        else:
            name, miss = check(proj)
            print("\n".join(miss) or f"{name}: done")
            sys.exit(1 if miss else 0)
    else:
        sys.exit(__doc__)
