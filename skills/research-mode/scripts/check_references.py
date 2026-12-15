#!/usr/bin/env python3
"""Check docs/literature-review/references.yaml against the files on disk.

Usage: check_references.py REFERENCES_YAML   |   check_references.py --selftest
Paths are relative to the project root (two levels above docs/rstack/).
Exit 1 and print each problem when a check fails.
"""
import datetime
import re
import shutil
import subprocess, sys, tempfile
from pathlib import Path
import yaml

STATUS = {"unread", "snapshotted", "read"}
REVIEW = {"needs_review", "pass", "repair", "blocked", "no_review"}
KINDS = {"understanding", "learning", "supervisor", "result-thought", "interview", "inquiry", "brainstorm"}
SOURCES = {"chat", "interview", "supervisor-message", "assistant"}  # assistant: the inquiry and brainstorm notes it wrote
CONFIRMED = {"user", "supervisor", "no"}  # no: assistant-written, not yet confirmed
INPUT_FIELDS = {"created", "kind", "voice", "source", "topic", "report", "confirmed"}  # the body is never edited; only this front matter grows
DATED = r"\d{4}-\d{2}-\d{2}"
USED_IN = {"01_context", "02_aims-and-milestones"}
SUBMISSION_STATUS = {
    "preparing", "drafting", "critique", "submitted", "under-review",
    "major-revision", "minor-revision", "accepted", "rejected", "withdrawn", "published",
}


def check_raw(root):
    """Raw inputs and reports are dated; inputs carry a known kind. Files starting with . or README are skipped."""
    errs = []
    for f in sorted((root / "docs/inputs").glob("*")):
        if f.name.startswith(".") or f.name.startswith("README"):
            continue
        m = re.fullmatch(DATED + r"_([a-z-]+)_[a-z0-9-]+\.md", f.name)
        if not m or m.group(1) not in KINDS:
            errs.append(f"inputs/{f.name}: name must be <date>_<kind>_<slug>.md, kind in {sorted(KINDS)}")
            continue
        fm = front(f.read_text())
        miss = sorted(INPUT_FIELDS - set(fm))
        if miss:
            errs.append(f"inputs/{f.name}: front matter missing {miss}")
            continue
        if fm["kind"] != m.group(1):
            errs.append(f"inputs/{f.name}: kind '{fm['kind']}' differs from the kind in its name '{m.group(1)}'")
        if fm["source"] not in SOURCES:
            errs.append(f"inputs/{f.name}: source '{fm['source']}' must be one of {sorted(SOURCES)}")
        if fm["confirmed"] not in CONFIRMED:
            errs.append(f"inputs/{f.name}: confirmed '{fm['confirmed']}' must be one of {sorted(CONFIRMED)}")
        if fm["report"] != "none" and not (root / "docs/reports" / fm["report"]).is_dir():
            errs.append(f"inputs/{f.name}: report '{fm['report']}' is not a folder in docs/reports/ (use none if it feeds no report)")
    for f in sorted((root / "docs/literature-review/hyperresearch-reports").glob("*")):
        if f.name.startswith("."):
            continue
        if not re.fullmatch(DATED + r"_[a-z0-9-]+_[a-z0-9-]+\.md", f.name):
            errs.append(f"hyperresearch-reports/{f.name}: name must be <date>_<tool>_<slug>.md")
            continue
        link = front(f.read_text()).get("inquiry", "")
        if not link:
            errs.append(f"hyperresearch-reports/{f.name}: front matter needs inquiry: <file in docs/rstack/d-inquiry/>, or none, or TODO: unknown")
        elif link not in ("none", "TODO: unknown") and not (root / "docs/rstack/d-inquiry" / link).is_file():
            errs.append(f"hyperresearch-reports/{f.name}: inquiry '{link}' is not a file in docs/rstack/d-inquiry/")
    return errs


def front(text):
    """Front matter keys and values as a dict; empty when there is none."""
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return dict(re.findall(r"^(\w+):[ \t]*(.*)$", m.group(1), re.M)) if m else {}


def check_readmes(root):
    """Every paper folder has a README.md, and the project README links it."""
    errs = []
    top = root / "README.md"
    rstack_top = root / "docs/rstack/README.md"
    top_text = (top.read_text() if top.exists() else "") + "\n" + (rstack_top.read_text() if rstack_top.exists() else "")
    has_readme = top.exists() or rstack_top.exists()
    for d in sorted((root / "docs/literature-review/papers").glob("*")):
        if not d.is_dir():
            continue
        rel = f"docs/literature-review/papers/{d.name}/README.md"
        short = f"../literature-review/papers/{d.name}/README.md"
        if not (d / "README.md").exists():
            errs.append(f"papers/{d.name}: README.md missing; write it from templates/literature/paper-readme.md")
        elif has_readme and rel not in top_text and short not in top_text:
            errs.append(f"README.md: Contents does not link {rel}")
    return errs


def check_notes(root):
    """Notes the user reads in Obsidian: front matter, mermaid blocks parse, embeds resolve, comments balanced."""
    errs = []
    base = root / "docs"
    files = [f for d in ("literature-review", "inputs", "learning") for f in sorted((base / d).rglob("*.md"))]
    for f in files:
        if f.name == "annotations.md":
            continue
        rel = f.relative_to(root)
        text = f.read_text()
        m = re.match(r"---\n(.*?)\n---\n", text, re.S)
        keys = set(re.findall(r"^(\w+):", m.group(1), re.M)) if m else set()
        need = {"created", "updated", "kind", "voice"}
        if "hyperresearch-reports" in f.parts:
            need = {"created", "kind", "tool", "source", "status"}  # raw leads, never edited, so no updated or voice
        if "inputs" in f.parts:
            need = {"created", "kind", "voice"}  # inputs are never edited, so no updated; check_raw checks the rest
        if "papers" in f.parts:
            need.add("paper")
        if need - keys:
            errs.append(f"{rel}: front matter missing {sorted(need - keys)}")
        if "```mermaid" in text and shutil.which("node"):
            r = subprocess.run(["node", str(Path(__file__).with_name("render_diagram.mjs")), str(f)], capture_output=True, text=True)
            errs += [f"{ln.replace(str(f), str(rel), 1)} (fix the Mermaid syntax)" for ln in r.stderr.splitlines() if ln.strip()] if r.returncode else []
        for e in re.findall(r"!\[\[([^\]|]+)", text):
            if not (f.parent / e).exists():
                errs.append(f"{rel}: embed not found: {e}")
        ids = lambda pat: set(re.findall(pat, text))
        opened, closed, threads = ids(r"<!--c:(\w+)-->"), ids(r"<!--/c:(\w+)-->"), ids(r"<!--co:(\w+)")
        if not (opened == closed == threads):
            errs.append(f"{rel}: unbalanced comment markers {sorted(opened ^ closed | opened ^ threads)}; restore them, never delete half a comment")
    return errs


LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")
DOCPATH = re.compile(r"`(docs/[A-Za-z0-9_./-]+\.(?:md|tsv|yaml|csv|html))`")


def check_links(root):
    """A relative markdown link, or a backticked docs/ path, in a project document must exist. Catches renames done by hand."""
    errs = []
    for f in sorted((root / "docs").rglob("*.md")):
        rel = f.relative_to(root)
        if rel.parts[1] == "inputs" or "hyperresearch-reports" in rel.parts:
            continue  # raw: what came in is never edited, so its links are not ours to fix
        text = f.read_text()
        for m in LINK.findall(text):
            if re.match(r"[a-z]+:", m) or m.startswith("/"):
                continue
            if not (f.parent / m).exists():
                errs.append(f"{rel}: link not found: {m}")
        for m in DOCPATH.findall(text):
            if not (root / m).exists():
                errs.append(f"{rel}: path not found: {m}")
    return errs


RES_STATUS = {"active", "external_collab", "unavailable", "planned"}
RES_LISTS = ("instruments", "materials", "chemicals", "substrates")
PROC_STATUS = {"planned", "frozen", "run"}  # run: already executed, so history may name gear the lab no longer has


def fm_yaml(f):
    """(front matter as a dict or None when there is none, error text or '')."""
    m = re.match(r"---\n(.*?)\n---\n", f.read_text(), re.S)
    if not m:
        return None, ""
    try:
        d = yaml.safe_load(m.group(1))
    except yaml.YAMLError as e:
        return None, f"front matter is not valid YAML ({str(e).splitlines()[0]})"
    return (d if isinstance(d, dict) else None), ""


def load_resources(root):
    """(errors, {id: (section, status)}) for docs/reports/resources.yaml; ids is None when the file is absent."""
    f = root / "docs/reports/resources.yaml"
    if not f.is_file():
        return [], None
    try:
        data = yaml.safe_load(f.read_text()) or {}
    except yaml.YAMLError as e:
        return [f"resources.yaml: not valid YAML ({str(e).splitlines()[0]})"], None
    errs, ids = [], {}
    for sect in RES_LISTS:
        for it in data.get(sect) or []:
            i = it.get("id") if isinstance(it, dict) else None
            if not i:
                errs.append(f"resources.yaml {sect}: an entry has no id")
                continue
            if i in ids:
                errs.append(f"resources.yaml: duplicate id {i}")
            ids[i] = (sect, it.get("status"))
            if it.get("status") not in RES_STATUS:
                errs.append(f"resources.yaml {i}: status must be one of {sorted(RES_STATUS)}")
            if not re.fullmatch(DATED, str(it.get("checked", ""))):
                errs.append(f"resources.yaml {i}: checked must be a date YYYY-MM-DD (when it was last confirmed true)")
            if sect == "instruments" and not it.get("location"):
                errs.append(f"resources.yaml {i}: an instrument needs a location")
    return errs, ids


def check_reports(root):
    """Procedure and log front matter links to resources.yaml, samples.yaml, procedures and data/raw.
    A file with no front matter, or another kind, is legacy and skipped."""
    errs, res = load_resources(root)
    sf = root / "docs/reports/samples.yaml"
    devs = set((yaml.safe_load(sf.read_text()) or {}).get("devices") or {}) if sf.is_file() else None
    seen = {}
    for rep in sorted(p for p in (root / "docs/reports").glob("*") if p.is_dir()):
        procs = set()
        for f in sorted(rep.glob("procedure/*.md")) + [rep / "log.md"]:
            if not f.is_file():
                continue
            kind = "procedure" if f.parent.name == "procedure" else "log"
            rel = f.relative_to(root / "docs/reports")
            fm, bad = fm_yaml(f)
            if bad:
                errs.append(f"{rel}: {bad}")
            if not fm or fm.get("kind") != kind:
                continue
            if fm.get("report") != rep.name:
                errs.append(f"{rel}: report '{fm.get('report')}' must be the folder name '{rep.name}'")
            if kind == "procedure":
                pid = fm.get("procedure_id")
                if pid != f.stem:
                    errs.append(f"{rel}: procedure_id '{pid}' must equal the file name '{f.stem}'")
                elif pid in seen:
                    errs.append(f"{rel}: procedure_id '{pid}' is already used by {seen[pid]}")
                seen.setdefault(pid, str(rel))
                procs.add(pid)
                if fm.get("status") not in PROC_STATUS:
                    errs.append(f"{rel}: status must be one of {sorted(PROC_STATUS)}")
            for key, known, home in (("instrument_ids", res, "resources.yaml"), ("chemical_ids", res, "resources.yaml"),
                                     ("device_ids", devs, "docs/reports/samples.yaml devices"),
                                     ("procedure_ids", procs, "this report's procedure/ files")):
                vals = fm.get(key) or []
                if not isinstance(vals, list):
                    errs.append(f"{rel}: {key} must be a list")
                    continue
                for v in vals:
                    if known is None:
                        errs.append(f"{rel}: {key} names '{v}' but {home} does not exist")
                    elif v not in known:
                        errs.append(f"{rel}: {key} '{v}' is not in {home}")
                    elif key in ("instrument_ids", "chemical_ids") and (known[v][0] == "instruments") != (key == "instrument_ids"):
                        errs.append(f"{rel}: {key} '{v}' is in the {known[v][0]} list of resources.yaml, which {key} cannot name")
                    elif key == "instrument_ids" and kind == "procedure" and fm.get("status") in ("planned", "frozen") and res[v][1] == "unavailable":
                        errs.append(f"{rel}: instrument '{v}' is unavailable in resources.yaml (set status: run if this procedure already ran, else change the design)")
            for rf in fm.get("raw_folders") or []:
                if not str(rf).startswith("data/raw/") or not (root / str(rf)).is_dir():
                    errs.append(f"{rel}: raw_folders '{rf}' must be an existing folder under data/raw/")
    return errs


def check_writing(root):
    """Validate docs/writing/<piece>/submissions.yaml when present; skip folders without it."""
    errs = []
    writing = root / "docs/writing"
    if not writing.is_dir():
        return errs
    for d in sorted(p for p in writing.iterdir() if p.is_dir()):
        sf = d / "submissions.yaml"
        if not sf.is_file():
            continue
        rel = f"docs/writing/{d.name}/submissions.yaml"
        try:
            data = yaml.safe_load(sf.read_text())
        except yaml.YAMLError as e:
            errs.append(f"{rel}: not valid YAML ({str(e).splitlines()[0]})")
            continue
        if not isinstance(data, dict):
            errs.append(f"{rel}: must be a YAML mapping")
            continue
        if data.get("status") not in SUBMISSION_STATUS:
            errs.append(f"{rel}: status '{data.get('status')}' must be one of {sorted(SUBMISSION_STATUS)}")
        venue = data.get("current_venue")
        if not isinstance(venue, str) or not venue.strip():
            errs.append(f"{rel}: current_venue must be a non-empty string")
        rounds = data.get("rounds")
        if not isinstance(rounds, list):
            errs.append(f"{rel}: rounds must be a list")
        else:
            for i, r in enumerate(rounds, 1):
                if not isinstance(r, dict):
                    errs.append(f"{rel}: rounds[{i}] must be a mapping")
                    continue
                rv = r.get("venue")
                if not isinstance(rv, str) or not rv.strip():
                    errs.append(f"{rel}: rounds[{i}].venue must be a non-empty string")
                for dk in ("submitted", "decision_date"):
                    dv = r.get(dk)
                    if dv is not None and not isinstance(dv, (datetime.date, str)):
                        errs.append(f"{rel}: rounds[{i}].{dk} must be a date or string")
    return errs


def check(ref_file):
    ref_file = Path(ref_file)
    root = ref_file.resolve().parents[2]
    data = yaml.safe_load(ref_file.read_text()) or {}
    errs, seen = [], set()
    if not (data.get("zotero") or {}).get("collection_key"):
        errs.append("zotero.collection_key missing")
    for p in data.get("papers") or []:
        k = p.get("key", "?")
        if k in seen:
            errs.append(f"{k}: duplicate key")
        seen.add(k)
        for f in ("key", "cite", "status"):
            if not p.get(f):
                errs.append(f"{k}: {f} missing")
        if p.get("status") not in STATUS:
            errs.append(f"{k}: status must be one of {sorted(STATUS)}")
        for f in ("snapshot", "analysis"):
            if p.get(f) and not (root / p[f]).exists():
                errs.append(f"{k}: {f} path not found: {p[f]}")
        if p.get("review") and p["review"] not in REVIEW:
            errs.append(f"{k}: review must be one of {sorted(REVIEW)}")
        if p.get("status") == "read" and p.get("review") in ("needs_review", "repair", "blocked"):
            errs.append(f"{k}: status read but review is {p['review']}")
        if p.get("status") in ("snapshotted", "read") and not p.get("snapshot"):
            errs.append(f"{k}: status {p['status']} needs a snapshot")
        if p.get("status") == "read" and not p.get("analysis"):
            errs.append(f"{k}: status read needs an analysis path")
        for u in p.get("used_in") or []:
            if u not in USED_IN:
                errs.append(f"{k}: unknown used_in {u}")
    return errs + check_raw(root) + check_readmes(root) + check_notes(root) + check_links(root) + check_reports(root) + check_writing(root)


def selftest():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "docs/rstack").mkdir(parents=True)
        (root / "docs/literature-review/papers").mkdir(parents=True)
        (root / "docs/literature-review/papers/a.md").write_text("---\ncreated: x\nupdated: x\nkind: k\nvoice: v\npaper: a\n---\n")
        good = {"zotero": {"collection_key": "C"}, "papers": [
            {"key": "A", "cite": "X 2020", "status": "snapshotted", "snapshot": "docs/literature-review/papers/a.md", "used_in": ["01_context"], "review": "needs_review"}]}
        f = root / "docs/literature-review/references.yaml"
        f.write_text(yaml.safe_dump(good))
        assert check(f) == [], check(f)
        good["papers"][0].update(status="read", snapshot="docs/literature-review/papers/missing.md", used_in=["nope"])
        f.write_text(yaml.safe_dump(good))
        e = " ".join(check(f))
        assert "not found" in e and "unknown used_in" in e and "needs an analysis" in e and "review is needs_review" in e, e
        (root / "docs/inputs").mkdir()
        (root / "docs/inputs/2026-11-02_learning_ecg.md").write_text("---\ncreated: x\nkind: learning\nvoice: user\nsource: chat\ntopic: t\nreport: none\nconfirmed: user\n---\n")
        (root / "docs/inputs/notes.md").write_text("x")
        e = " ".join(check(f))
        assert "inputs/notes.md" in e and "2026-11-02_learning" not in e, e
        (root / "docs/inputs/2026-11-03_learning_bad.md").write_text("---\ncreated: x\nkind: learning\nvoice: user\nsource: chat\ntopic: t\nreport: nope\n---\n")
        e = " ".join(check(f))
        assert "2026-11-03_learning_bad.md: front matter missing ['confirmed']" in e, e
        (root / "docs/inputs/2026-11-03_learning_bad.md").write_text("---\ncreated: x\nkind: learning\nvoice: user\nsource: chat\ntopic: t\nreport: nope\nconfirmed: user\n---\n")
        assert "report 'nope' is not a folder" in " ".join(check(f))
        (root / "docs/inputs/2026-11-03_learning_bad.md").unlink()
        (root / "docs/literature-review/papers/b").mkdir()
        (root / "README.md").write_text("no links")
        e = " ".join(check(f))
        assert "papers/b: README.md missing" in e, e
        (root / "docs/literature-review/papers/b/README.md").write_text("x")
        (root / "docs/rstack/n.md").write_text("see `docs/inputs/brainstorm-old.md` and [x](gone.md)")
        e = " ".join(check(f))
        assert "path not found: docs/inputs/brainstorm-old.md" in e and "link not found: gone.md" in e, e
        (root / "docs/rstack/n.md").unlink()
        e = " ".join(check(f))
        assert "Contents does not link docs/literature-review/papers/b/README.md" in e, e
        (root / "README.md").write_text("docs/literature-review/papers/b/README.md")
        e = " ".join(check(f))
        assert "papers/b/README.md: front matter missing" in e, e
        b = root / "docs/literature-review/papers/b"
        fm = "---\ncreated: x\nupdated: x\nkind: k\nvoice: v\npaper: b\n---\n"
        (b / "README.md").write_text(fm + "![[figures/f.svg]]\n<!--c:q1-->t<!--/c:q1-->\n")
        e = " ".join(check(f))
        assert "embed not found: figures/f.svg" in e and "unbalanced comment markers ['q1']" in e, e
        (b / "figures").mkdir()
        if shutil.which("node"):
            (b / "README.md").write_text(fm + "```mermaid\nflowchart LR\n  A --> \n```\n")
            assert "papers/b/README.md:" in " ".join(check(f)) and "Mermaid syntax" in " ".join(check(f)), check(f)
        (b / "figures/f.svg").write_text("<svg/>")
        (b / "README.md").write_text(fm + "![[figures/f.svg]]\n<!--c:q1-->t<!--/c:q1-->\n<!--co:q1 by:me status:open\nme (x): hi\n-->\n")
        assert "papers/b" not in " ".join(check(f)), check(f)
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        rp = root / "docs/literature-review/hyperresearch-reports"
        rp.mkdir(parents=True)
        (rp / "summary.md").write_text("x")
        e = " ".join(check_raw(root))
        assert "hyperresearch-reports/summary.md" in e, e
        (rp / "summary.md").unlink()
        r = rp / "2026-11-24_hyperresearch_roadmap.md"
        r.write_text("---\ncreated: x\n---\nx")
        e = " ".join(check_raw(root))
        assert "roadmap.md: front matter needs inquiry" in e, e
        r.write_text("---\ninquiry: 2026-11-05_brief.md\n---\nx")
        e = " ".join(check_raw(root))
        assert "inquiry '2026-11-05_brief.md' is not a file" in e, e
        (root / "docs/rstack/d-inquiry").mkdir(parents=True)
        (root / "docs/rstack/d-inquiry/2026-11-05_brief.md").write_text("x")
        assert "hyperresearch-reports" not in " ".join(check_raw(root))
        for ok in ("none", "TODO: unknown"):
            r.write_text(f"---\ninquiry: {ok}\n---\nx")
            assert "hyperresearch-reports" not in " ".join(check_raw(root))
    selftest_reports()
    selftest_writing()
    print("selftest ok")


def selftest_reports():
    """Known-answer cases: each break must name its file; the good tree must be silent."""
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        rep = root / "docs/reports"
        (rep / "q/procedure").mkdir(parents=True)
        (root / "data/raw/2026-11-26").mkdir(parents=True)
        res = {"instruments": [{"id": "scope-1", "status": "active", "location": "lab B", "checked": "2026-12-10"},
                               {"id": "wgfmu", "status": "unavailable", "location": "old lab", "checked": "2026-12-10"}], "chemicals": [{"id": "kcl", "status": "active", "checked": "2026-12-10"}]}
        (rep / "resources.yaml").write_text(yaml.safe_dump(res))
        (rep / "samples.yaml").write_text(yaml.safe_dump({"devices": {"gce-pda": {}, "pda.q15-ito.2": {}}}))
        proc, log = rep / "q/procedure/s1.md", rep / "q/log.md"

        def put(f, **kw):
            fm = dict(kw)
            f.write_text("---\n" + yaml.safe_dump(fm) + "---\nbody")
            return " | ".join(check_reports(root))

        good_p = dict(kind="procedure", report="q", procedure_id="s1", status="planned", instrument_ids=["scope-1"], device_ids=["pda.q15-ito.2"])
        good_l = dict(kind="log", report="q", procedure_ids=["s1"], device_ids=["gce-pda"], instrument_ids=["wgfmu"], raw_folders=["data/raw/2026-11-26"])
        put(proc, **good_p)
        assert put(log, **good_l) == "", "a good tree must be silent (a log may name gear that is now unavailable)"
        (rep / "q/log.md").write_text("no front matter, legacy")
        assert not check_reports(root), "legacy file without front matter is skipped"
        put(log, **good_l)
        e = put(proc, **dict(good_p, instrument_ids=["nope"])); assert "instrument_ids 'nope' is not in resources.yaml" in e, e
        e = put(proc, **dict(good_p, device_ids=["ghost"])); assert "device_ids 'ghost' is not in docs/reports/samples.yaml" in e, e
        e = put(proc, **dict(good_p, instrument_ids=["wgfmu"])); assert "instrument 'wgfmu' is unavailable" in e, e
        assert "unavailable" not in put(proc, **dict(good_p, instrument_ids=["wgfmu"], status="run")), "an executed procedure may name old gear"
        e = put(proc, **dict(good_p, instrument_ids=["kcl"])); assert "instrument_ids 'kcl' is in the chemicals list" in e, e
        e = put(proc, **dict(good_p, chemical_ids=["scope-1"])); assert "chemical_ids 'scope-1' is in the instruments list" in e, e
        assert put(proc, **dict(good_p, chemical_ids=["kcl"])) == "", "a chemical may be named in chemical_ids"
        e = put(proc, **dict(good_p, status="done")); assert "status must be one of" in e, e
        e = put(proc, **dict(good_p, procedure_id="other")); assert "must equal the file name 's1'" in e, e
        e = put(proc, **dict(good_p, report="z")); assert "must be the folder name 'q'" in e, e
        put(proc, **good_p)
        (rep / "q2/procedure").mkdir(parents=True)
        put(rep / "q2/procedure/s1.md", **dict(good_p, report="q2"))
        assert "already used by" in " | ".join(check_reports(root)), "procedure_id must be unique in the project"
        (rep / "q2/procedure/s1.md").unlink()
        e = put(log, **dict(good_l, raw_folders=["data/raw/1999-01-01"])); assert "raw_folders" in e, e
        e = put(log, **dict(good_l, procedure_ids=["s9"])); assert "procedure_ids 's9'" in e, e
        e = put(log, **dict(good_l, instrument_ids="scope-1")); assert "instrument_ids must be a list" in e, e
        put(log, **good_l)
        res["instruments"][0]["status"] = "gone"
        del res["instruments"][1]["checked"]
        (rep / "resources.yaml").write_text(yaml.safe_dump(res))
        e = " | ".join(check_reports(root)); assert "scope-1: status must be one of" in e and "wgfmu: checked must be a date" in e, e
        (rep / "resources.yaml").write_text(yaml.safe_dump(res).replace("scope-1", "wgfmu"))
        assert "duplicate id wgfmu" in " | ".join(check_reports(root))
        (rep / "resources.yaml").unlink()
        assert "does not exist" in " | ".join(check_reports(root)), "ids with no resources.yaml must fail, not pass silently"


def selftest_writing():
    """Validate docs/writing/<piece>/submissions.yaml checks and graceful skips."""
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "docs/rstack").mkdir(parents=True)
        (root / "docs/literature-review").mkdir(parents=True)
        rf = root / "docs/literature-review/references.yaml"
        rf.write_text(yaml.safe_dump({"zotero": {"collection_key": "C"}, "papers": []}))
        (root / "docs/writing/no-sub-yet").mkdir(parents=True)
        piece = root / "docs/writing/volatile-pda-comm"
        piece.mkdir(parents=True)
        assert check(rf) == [], f"folder without submissions.yaml must not fail: {check(rf)}"
        sf = piece / "submissions.yaml"
        sf.write_text(
            'schema_version: "1.0"\n'
            'piece: "volatile-pda-comm"\n'
            'status: "under-review"\n'
            'current_venue: "JACS"\n'
            'rounds:\n'
            '  - venue: "JACS"\n'
            '    submitted: 2026-06-01\n'
            '    decision_date: "2026-07-15"\n'
        )
        assert check(rf) == [], f"valid submissions.yaml failed: {check(rf)}"
        sf.write_text('status: "bogus"\ncurrent_venue: "JACS"\nrounds: []\n')
        assert any("status 'bogus'" in e for e in check_writing(root)), check_writing(root)
        sf.write_text('status: "preparing"\nrounds: []\n')
        assert any("current_venue" in e for e in check_writing(root)), check_writing(root)
        sf.write_text('status: "preparing"\ncurrent_venue: "  "\nrounds: []\n')
        assert any("current_venue" in e for e in check_writing(root)), check_writing(root)
        sf.write_text('status: "preparing"\ncurrent_venue: "JACS"\nrounds: "not-a-list"\n')
        assert any("rounds must be a list" in e for e in check_writing(root)), check_writing(root)
        sf.write_text('status: "preparing"\ncurrent_venue: "JACS"\nrounds:\n  - "bad-entry"\n')
        assert any("rounds[1] must be a mapping" in e for e in check_writing(root)), check_writing(root)
        sf.write_text('status: "preparing"\ncurrent_venue: "JACS"\nrounds:\n  - manuscript_id: "x"\n')
        assert any("rounds[1].venue" in e for e in check_writing(root)), check_writing(root)
        sf.write_text('status: [unclosed\n')
        assert any("not valid YAML" in e for e in check_writing(root)), check_writing(root)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 2:
        problems = check(sys.argv[1])
        print("\n".join(problems) or "references ok")
        sys.exit(1 if problems else 0)
    else:
        sys.exit(__doc__)
