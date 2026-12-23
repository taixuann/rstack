#!/usr/bin/env python3
"""Flag project folders that references/layout.md does not list.

Usage: check_layout.py PROJECT_DIR      Exit 1 when an unknown folder is found.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

LAYOUT = Path(__file__).resolve().parents[1] / "references/layout.md"
PHASES = ("explore", "design", "analysis", "write", "closed")
OLD_NAMES = {"brainstorm": "docs/inputs/ (dated <date>_brainstorm_<slug>.md)", "d-brainstorm": "docs/inputs/ (dated <date>_brainstorm_<slug>.md)", "inquiry": "docs/rstack/d-inquiry/", **{x: "docs/rstack/ itself (flat; put phase: in the front matter)" for x in PHASES}, **{"p-" + x: "docs/rstack/ itself (flat; put phase: in the front matter)" for x in PHASES}}  # names before the flat layout and the short-lived p- folders
OLD_DOCS = {"presentation": "docs/reports/<question>/presentation/<piece>/"}  # docs/ folders that moved
OK_DIRS = ("d-inquiry", "reviews", "writing")
LEGACY_JOURNAL_PREFIXES = ("jacs-", "nature-", "nat-", "acs-", "science-", "cell-", "pnas-", "angew-", "adv-", "rsc-", "small-")
ROOT_OK = {"data", "docs", "analysis", "dashboard", "decision-frames", ".raw-viewer", ".rstack", ".git", ".gitignore", "README.md", "AGENTS.md", "CLAUDE.md", ".claude", ".obsidian", ".DS_Store"}


def is_legacy_writing_name(name):
    """Return True for legacy journal-prefixed piece names (underscores or known journal hyphen prefixes)."""
    n = name.lower()
    return "_" in n or n.startswith(LEGACY_JOURNAL_PREFIXES)


def known_docs():
    """Second-level folders under docs/ named in the layout table."""
    return set(re.findall(r"`docs/([a-z-]+)/", LAYOUT.read_text())) | set(re.findall(r"`docs/([a-z-]+)\.", LAYOUT.read_text()))


def state_lag(p):
    """README state must not be behind the work: later-phase decisions or figure runs mean the gate was skipped."""
    rd = p / "README.md"
    m = re.search(r"^state:\s*(\w+)", rd.read_text(), re.M) if rd.is_file() else None
    if not m or m.group(1) not in PHASES:
        return []
    cur, seen, why = PHASES.index(m.group(1)), 0, ""
    dec = p / "docs/rstack/decisions.tsv"
    for line in (dec.read_text().splitlines()[1:] if dec.is_file() else []):
        f = line.split("\t")
        if len(f) > 1 and f[1] in PHASES:  # the latest row counts: moving backwards is allowed
            seen, why = PHASES.index(f[1]), f"the latest decisions.tsv row is {f[1]}"
    if seen < 2 and any((p / ".rstack/provenance").glob("*/*")):
        seen, why = 2, ".rstack/provenance has figure runs"
    if seen > cur:
        return [f"STATE README.md says {PHASES[cur]} but {why}: advance the state at a gate (exit review, State history row), or log why not"]
    return []


def check(project):
    p, out = Path(project), []
    for d in sorted(p.iterdir()):
        if d.name not in ROOT_OK:
            out.append(f"UNKNOWN {d.name}: not in references/layout.md (move it, or add a row there first)")
    docs = p / "docs"
    if docs.is_dir():
        ok = known_docs()
        for d in sorted(x for x in docs.iterdir() if x.is_dir()):
            if d.name in OLD_DOCS:
                out.append(f"RENAME docs/{d.name}: use {OLD_DOCS[d.name]}")
            elif d.name not in ok:
                out.append(f"UNKNOWN docs/{d.name}: not in references/layout.md")
    st = p / "docs/rstack"
    if st.is_dir():
        for d in sorted(x for x in st.iterdir() if x.is_dir()):
            n = d.name
            if n in OLD_NAMES:
                out.append(f"RENAME docs/rstack/{n}: use {OLD_NAMES[n]}")
            elif n not in OK_DIRS:
                out.append(f"UNKNOWN docs/rstack/{n}: allowed folders are {', '.join(OK_DIRS)}; project documents sit flat in docs/rstack/")
        for f in sorted(st.glob("*.md")):
            home = "docs/inputs/ as <date>_brainstorm_<slug>.md" if f.name.startswith("brainstorm") else "docs/inputs/ as <date>_inquiry_<slug>.md" if f.name.startswith("inquiry") else "docs/literature-review/" if f.name.startswith("claims") else None
            if home:
                out.append(f"STRAY docs/rstack/{f.name}: move it to {home}")
    for label, wdir in (("docs/writing", docs / "writing"), ("docs/rstack/writing", st / "writing")):
        if wdir.is_dir():
            for d in sorted(x for x in wdir.iterdir() if x.is_dir() and not x.name.startswith(".")):
                if is_legacy_writing_name(d.name):
                    out.append(f"WARN {label}/{d.name}: legacy journal-prefixed folder name; name <piece> after the piece (e.g. volatile-pda-comm), not the venue, and track venues in submissions.yaml")
    for s in sorted(docs.glob("writing/*/slides")):
        for f in sorted(x for x in s.rglob("*") if x.is_file() and re.match(r"\d{4}-\d{2}-\d{2}_", x.name)):
            if f.parent.name != f.name[:10] or f.parent.parent != s:
                out.append(f"MISPLACED {f.relative_to(p)}: a <date>_<name> file goes in slides/{f.name[:10]}/")
    reports = docs / "reports"
    if reports.is_dir():
        for pres in sorted(reports.glob("*/presentation")):
            for f in sorted(x for x in pres.rglob("*") if x.is_file() and re.match(r"\d{4}-\d{2}-\d{2}_", x.name)):
                if not f.parent.name.startswith(f.name[:10]) or f.parent.parent != pres:
                    out.append(f"MISPLACED {f.relative_to(p)}: a <date>_<name> file goes in presentation/{f.name[:10]}_<slug>/")
        for fig_dir in sorted(reports.glob("*/results/figures")):
            if fig_dir.is_dir():
                for f in sorted(fig_dir.iterdir()):
                    if f.is_symlink() and not f.exists():
                        out.append(f"BROKEN SYMLINK {f.relative_to(p)}: target missing (re-run analysis or fix symlink)")
        for d in sorted(reports.glob("*/fundamental")):
            if d.is_dir():
                out.append(f"WARN {d.relative_to(p)}: legacy per-report understanding folder; move notes to docs/understanding/ (learn-mode) and link from the report README")
    return out + state_lag(p)


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        for d in ("data/raw", "docs/rstack", "docs/reports", "docs/writing", "manuscripts", "docs/notes"):
            (p / d).mkdir(parents=True)
        r = check(p)
        assert any("manuscripts" in l for l in r) and any("docs/notes" in l for l in r) and len(r) == 2, r
        for n in ("brainstorm-x.md", "inquiry.md", "claims.md", "01_context.md"):
            (p / "docs/rstack" / n).write_text("x")
        s = [l for l in check(p) if l.startswith("STRAY")]
        assert len(s) == 3 and "<date>_brainstorm_" in s[0] and "docs/literature-review/" in s[1] and "<date>_inquiry_" in s[2], s
        (p / "docs/rstack/p-explore").mkdir()
        (p / "docs/rstack/brainstorm").mkdir()
        (p / "docs/rstack/notes").mkdir()
        (p / "docs/rstack/reviews").mkdir()
        r = check(p)
        assert any(l.startswith("RENAME docs/rstack/p-explore") and "flat" in l for l in r), r
        assert any(l.startswith("RENAME docs/rstack/brainstorm") and "<date>_brainstorm_" in l for l in r), r
        assert any(l.startswith("UNKNOWN docs/rstack/notes") for l in r), r
        assert not any(l.startswith(("UNKNOWN docs/rstack/reviews", "RENAME docs/rstack/reviews")) for l in r), r
        (p / "docs/writing/x/slides/2026-01-02").mkdir(parents=True)
        (p / "docs/writing/x/slides/2026-01-02/2026-01-02_deck.pptx").write_text("x")
        assert not any("MISPLACED" in l for l in check(p)), "dated file in its date folder flagged"
        (p / "docs/writing/x/slides/2026-01-03_deck.key").write_text("x")
        assert any(l.startswith("MISPLACED") and "slides/2026-01-03/" in l for l in check(p)), "stray dated file not flagged"
        (p / "docs/writing/x/slides/2026-01-03_deck.key").unlink()
        (p / "docs/presentation").mkdir()
        assert any(l.startswith("RENAME docs/presentation") and "reports/<question>/presentation" in l for l in check(p)), "old presentation folder not flagged"
        (p / "docs/presentation").rmdir()
        (p / "docs/reports/demo/presentation/talk").mkdir(parents=True)
        assert not any("presentation" in l for l in check(p)), "report presentation folder flagged"
        (p / "docs/reports/demo/presentation/2026-01-04_deck.pptx").write_text("x")
        assert any(l.startswith("MISPLACED") and "presentation/2026-01-04_<slug>/" in l for l in check(p)), "stray dated file in presentation not flagged"
        (p / "docs/reports/demo/presentation/2026-01-04_deck.pptx").unlink()
        rfig = p / "docs/reports/demo/results/figures"
        rfig.mkdir(parents=True)
        (rfig / "broken.png").symlink_to("../../../analysis/missing.png")
        assert any(l.startswith("BROKEN SYMLINK") and "broken.png" in l for l in check(p)), "broken symlink not caught"
        (p / "README.md").write_text("---\nstate: explore\n---\n")
        (p / "docs/rstack/decisions.tsv").write_text("ts\tphase\tdecision\n2026-01-01\tanalysis\tx\n")
        assert any(l.startswith("STATE") and "latest decisions.tsv row is analysis" in l for l in check(p)), "state behind decisions not flagged"
        (p / "README.md").write_text("---\nstate: analysis\n---\n")
        assert not any(l.startswith("STATE") for l in check(p)), "matching state flagged"
        (p / "docs/rstack/decisions.tsv").write_text("ts\tphase\tdecision\n2026-01-01\twrite\tx\n2026-01-02\tanalysis\ty\n")
        assert not any(l.startswith("STATE") for l in check(p)), "an older later-phase row flagged"
        (p / "docs/rstack/decisions.tsv").unlink()
        (p / "README.md").write_text("---\nstate: explore\n---\n")
        (p / ".rstack/provenance/a/run1").mkdir(parents=True)
        assert any(l.startswith("STATE") and "figure runs" in l for l in check(p)), "state behind runs not flagged"
        (p / "README.md").unlink()
        shutil.rmtree(p / ".rstack")
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        for d in ("docs/writing/volatile-pda-comm", "docs/writing/volatile-pda-full", "docs/rstack/writing/volatile-pda-comm"):
            (p / d).mkdir(parents=True)
        assert check(p) == [], f"venue-agnostic piece names should not warn: {check(p)}"
        assert not is_legacy_writing_name("volatile-pda-comm") and not is_legacy_writing_name("volatile-pda-full")
        assert is_legacy_writing_name("jacs_volatile-pda") and is_legacy_writing_name("nature-volatile-pda")
        (p / "docs/writing/jacs_volatile-pda").mkdir()
        (p / "docs/rstack/writing/nat-mater-pda").mkdir()
        warns = check(p)
        assert any(l.startswith("WARN docs/writing/jacs_volatile-pda:") for l in warns), warns
        assert any(l.startswith("WARN docs/rstack/writing/nat-mater-pda:") for l in warns), warns
        assert all(l.startswith("WARN ") for l in warns), warns
        cli = subprocess.run([sys.executable, __file__, str(p)], capture_output=True, text=True)
        assert cli.returncode == 0 and "WARN docs/writing/jacs_volatile-pda:" in cli.stdout, (cli.returncode, cli.stdout, cli.stderr)
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        (p / "docs/reports/demo").mkdir(parents=True)
        assert check(p) == [], check(p)
        (p / "docs/reports/demo/fundamental").mkdir()
        warns = check(p)
        assert len(warns) == 1 and warns[0].startswith("WARN docs/reports/demo/fundamental:"), warns
        cli = subprocess.run([sys.executable, __file__, str(p)], capture_output=True, text=True)
        assert cli.returncode == 0 and "WARN docs/reports/demo/fundamental:" in cli.stdout, (cli.returncode, cli.stdout, cli.stderr)
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 2:
        r = check(sys.argv[1])
        print("\n".join(r) or "layout ok")
        sys.exit(1 if any(not l.startswith("WARN ") for l in r) else 0)
    else:
        sys.exit(__doc__)
