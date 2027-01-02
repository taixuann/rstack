#!/usr/bin/env python3
"""Draft -> review -> lock for one analysis folder. Main checkout = locked, a git worktree = draft.

  draft.py open    PROJECT analysis/<...> --frame F<NN>-<slug>
  draft.py approve PROJECT analysis/<...> --figure <pdf> [--figure ...] --approved-by-user [--note TEXT]
  draft.py lock    PROJECT analysis/<...> --approved-by-user --check "<command>" (--review FILE | --waiver "<reason>")
                   [--run-id ID] [--note TEXT] [--raw-waiver "<reason>"] [--accept-failed]
  draft.py discard PROJECT analysis/<...> --rejected-by-user --reason "<why>" [--frame F<NN>-<slug>]
  draft.py link    PROJECT decision-frames/<frame>/results/<card> analysis/<...>   one relative link per figure PDF, in the card's figures/
  draft.py record  PROJECT analysis/<...> --run-id ID [--note TEXT]   (lock does this; run it by hand only when lock said it could not)
  draft.py check   PROJECT          locked analyses whose files, raw inputs or cards changed since the lock, or that lack their records
  draft.py --selftest               prove each gate refuses

`open` makes branch draft/<slug> and the worktree <PROJECT>.drafts/<slug>. `approve` runs when the user approves one or more
figures: it merges the main branch into the draft, checks the draft gates, declared figures, raw inputs and committed scripts,
merges into the main checkout (--no-ff), writes no lock.yaml, keeps the draft open, and creates one annotated git tag
`frame/F<NN>-analysis/<unit-slug>/<figure-key>/v<N>` per figure with the figure SHA-256, raw input hashes and note.
It refuses while the draft holds a new or changed figure that is not named, and once figures are
approved this way `lock` refuses one too. `discard` does not undo what `approve` already merged.
`lock` runs only on the user's word:
it merges the main branch into the draft, runs the gates, writes <analysis>/lock.yaml, copies the figures to
.rstack/provenance/<analysis>/<run_id>/, merges into the main checkout, records the rows, creates an annotated git tag
`frame/F<NN>-analysis/<unit-slug>/v<N>` on the commit holding the lock and its records, removes the worktree and branch,
and rebuilds the dashboard. `discard` removes a draft the user rejected: it commits anything
uncommitted to the draft branch, appends one dated line with the unit, reason and commit sha to the frame's log.md on the
main branch (committing only that file if tracked), moves what no commit keeps (ignored files, the review deck) to
<PROJECT>.drafts/discarded/, then removes the worktree and branch. Nothing is pushed.

A draft changes only its own analysis folder and its result cards, so two drafts never touch the same file. What is shared
(the result index row in analysis.md, the row in docs/rstack/decisions.tsv) is written on the main branch after each lock, one at a time.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import importlib.util
import os
import platform
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path, PurePosixPath

import yaml

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("rstack_card", HERE / "card.py")  # by path: check_pages.py loads this file without its folder on sys.path
card = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(card)

LOCKED_DIRS = {"figures", "tables", "scripts"}  # what lock.yaml hashes, plus DECLARED and analysis/lib
DECLARED = {"inputs.yaml", "figures.yaml", "judgements.yaml", "device.yaml"}  # what the user and the run config decided
PICTURES = {".pdf", ".png", ".svg", ".jpg", ".jpeg", ".tif", ".tiff", ".eps"}
RUN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")  # it names a folder and sits in a card's `locked (<run_id>)`


class Refused(Exception):
    pass


def git(cwd: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
    if r.returncode:
        raise Refused(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()}")
    return r.stdout.rstrip("\n")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_yaml(path: Path | str, shown: str = "") -> object:
    """A yaml file as Python. Refused, never a traceback, when it is not readable yaml."""
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8") if isinstance(path, Path) else path)
    except (yaml.YAMLError, OSError, UnicodeDecodeError) as e:
        raise Refused(f"{shown or path}: not readable yaml ({str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__})")


def plain(p: object, *tops: str) -> bool:
    """`p` is a project-relative path written plainly (no `..`, no leading `/`), inside one of the folders `tops`. Lexical:
    in a draft `data/raw/` holds links into the main folder, so a resolved path would look outside."""
    return isinstance(p, str) and bool(p) and posixpath.normpath(p) == p and p.startswith(tops)


def part_of(path: str, folder: str, depth: int) -> bool:
    """`decision-frames/<frame>/<folder>/...` with at least `depth` parts. A file of a result card is `results`, 5. (fnmatch's `*` spans `/`.)"""
    parts = PurePosixPath(path).parts
    return len(parts) >= depth and parts[0] == "decision-frames" and parts[2] == folder


def names(project: Path, unit: str) -> tuple[str, str, Path]:
    """(unit relative to the project, branch, worktree)."""
    path = (project / unit).resolve()
    if not path.is_relative_to(project / "analysis") or path == project / "analysis":
        raise Refused(f"{unit}: give one analysis folder under analysis/")
    rel = path.relative_to(project)
    slug = "-".join(rel.parts[1:])
    return rel.as_posix(), f"draft/{slug}", project.parent / f"{project.name}.drafts" / slug


GENERATED = ("dashboard/rstack.html", "dashboard/rstack-assets/", "dashboard/views/decision-frames.html", "dashboard/views/.cache/")  # what init_project.py ignores


def generated(path: str) -> bool:
    """Built files a draft may leave unclean: the generated dashboard, and a review deck in decision-frames/<frame>/review/. Custom views are not."""
    return path.startswith(GENERATED) or part_of(path, "review", 4)


def drop_bytecode(wt: Path) -> None:
    """Python bytecode that a script or a check left in the draft: never part of a lock, and it would stop `git worktree remove`."""
    for f in git(wt, "ls-files", "-z", "-o").split("\0"):  # untracked, ignored ones too
        if f and ("__pycache__" in Path(f).parts or f.endswith(".pyc")):
            (wt / f).unlink(missing_ok=True)
            if (wt / f).parent.name == "__pycache__":
                try:
                    (wt / f).parent.rmdir()
                except OSError:
                    pass  # another file is still in it


def link_raw(src: Path, dst: Path) -> None:
    """A worktree holds only tracked files: link the raw files git does not have, never copy them."""
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.symlink_to(src)
    elif src.is_dir() and not dst.is_symlink():
        for child in src.iterdir():
            link_raw(child, dst / child.name)


def strip_draft_extras(project: Path, wt: Path) -> None:
    """Drop bytecode, raw symlinks and generated builds that never belong in a draft commit or block worktree removal."""
    drop_bytecode(wt)
    for raw_link in sorted((wt / "data").rglob("*") if (wt / "data").is_dir() else [], reverse=True):
        if raw_link.is_symlink() and raw_link.resolve().is_relative_to(project / "data/raw"):
            raw_link.unlink()
    for f in git(wt, "ls-files", "-m", "--", "dashboard").splitlines():  # a dashboard file that is tracked, and rebuilt in the draft
        if generated(f):
            git(wt, "checkout", "-q", "--", f)
    git(wt, "clean", "-fdxq", "--", *GENERATED, ":(glob)decision-frames/*/review/**")  # untracked builds would stop the worktree from being removed


def open_draft(project: Path, unit: str, frame: str) -> Path:
    rel, branch, wt = names(project, unit)
    if git(project, "branch", "--list", branch):
        raise Refused(f"{branch} is already open in {wt}: lock it or remove it first")
    frame_dir = f"decision-frames/{frame}"
    if not (project / frame_dir).is_dir():
        raise Refused(f"no {frame_dir}")
    dirty = git(project, "status", "--porcelain", "--untracked-files=all", "--", rel, frame_dir, "analysis/lib", "decision-frames/samples.yaml")
    if dirty:
        raise Refused(f"commit these first, the draft would not see them:\n{dirty}")
    git(project, "worktree", "add", "-q", "-b", branch, str(wt))
    git(project, "config", f"branch.{branch}.rstack-frame", frame)
    git(project, "config", f"branch.{branch}.rstack-unit", rel)
    if (project / "data/raw").is_dir():
        link_raw(project / "data/raw", wt / "data/raw")
    return wt


def branch_note(project: Path, branch: str, key: str) -> str:
    """What open_draft stored on the branch, or "" for a draft opened before it did."""
    return subprocess.run(["git", "-C", str(project), "config", "--get", f"branch.{branch}.{key}"],
                          capture_output=True, text=True).stdout.strip()


def leftovers(project: Path, wt: Path) -> list[str]:
    """What a draft holds that no commit of it keeps (ignored files, the review deck), less what can be rebuilt or is a raw link."""
    found = []
    for f in git(wt, "ls-files", "-z", "-o").split("\0"):
        p = wt / f
        if not f or f.startswith(GENERATED) or "__pycache__" in Path(f).parts or f.endswith((".pyc", ".DS_Store")):
            continue
        if p.is_symlink() and p.resolve().is_relative_to(project / "data/raw"):
            continue
        found.append(f)
    return found


def frame_of(project: Path, wt: Path, rel: str, branch: str, frame: str | None = None) -> str:
    """The frame that owns this draft: explicit, stored on the branch by open_draft, from inputs.yaml, or from a linked card."""
    found = frame or branch_note(project, branch, "rstack-frame")
    if not found:
        frames = set()
        for f in sorted((wt / rel).rglob("inputs.yaml")):
            try:
                doc = load_yaml(f)
            except Refused:
                continue
            if isinstance(doc, dict) and isinstance(doc.get("frame"), str) and doc["frame"].strip():
                frames.add(doc["frame"].strip())
        if len(frames) == 1:
            found = next(iter(frames))
    if not found:
        for root in (wt, project):
            frames = {c.parents[2].name for c in card.cards_of(root, rel)}
            if len(frames) == 1:
                found = next(iter(frames))
                break
    if not found:
        raise Refused(f"cannot tell which frame owns {rel}: pass --frame F<NN>-<slug>")
    if not (project / "decision-frames" / found).is_dir():
        raise Refused(f"no decision-frames/{found}")
    return found


def discard(project: Path, unit: str, *, rejected: bool, reason: str, frame: str | None = None) -> str:
    """Remove a draft the user rejected without losing anything in it: commit its work to the draft branch, record one dated
    line with the unit, reason and commit sha in the frame's log.md on the main branch, set aside what no commit keeps in
    <project>.drafts/discarded/, and only then drop the worktree and the branch."""
    if not rejected:
        raise Refused("discard needs --rejected-by-user: run it only when the user rejects the draft")
    clean_reason = " ".join((reason or "").split())
    if not clean_reason:
        raise Refused("discard needs --reason with the user's reason")
    project = project.resolve()
    rel, branch, wt = names(project, unit)
    if not wt.is_dir():
        raise Refused(f"no open draft for {rel}")
    opened = branch_note(project, branch, "rstack-unit")
    if opened and opened != rel:
        raise Refused(f"the draft at {wt} is for {opened}, not {rel}")
    if git(wt, "branch", "--show-current") != branch:
        raise Refused(f"{wt} is not on {branch}: check that branch out there first, or its commits would be lost")
    base = git(project, "branch", "--show-current")
    if not base or base.startswith("draft/"):
        raise Refused("the main folder must be on its main branch")
    owner = frame_of(project, wt, rel, branch, frame)
    log_rel = f"decision-frames/{owner}/log.md"
    log_path = project / log_rel
    tracked = subprocess.run(["git", "-C", str(project), "ls-files", "--error-unmatch", "--", log_rel],
                             capture_output=True).returncode == 0
    if tracked and git(project, "status", "--porcelain", "--", log_rel):
        raise Refused(f"commit {log_rel} first, discard appends to it and commits only that file")

    git(wt, "add", "-A")
    git(wt, "reset", "-q", "--", "data/raw", ":(glob)decision-frames/*/review/**", *GENERATED)
    if git(wt, "diff", "--cached", "--name-only"):
        git(wt, "commit", "-q", "--no-verify", "-m", f"discard: {rel} ({clean_reason})")  # a snapshot of rejected work
    sha = git(wt, "rev-parse", "HEAD")
    rest = leftovers(project, wt)
    aside = wt.parent / "discarded" / f"{wt.name}-{sha[:8]}-{datetime.now():%H%M%S}"
    where = f", other files in `../{wt.parent.name}/discarded/{aside.name}`" if rest else ""

    before = log_path.read_text(encoding="utf-8") if log_path.is_file() else None
    sep = "" if (not before or before.endswith("\n")) else "\n"
    log_path.write_text((before or "") + f"{sep}- {datetime.now():%Y-%m-%d}: discarded `{rel}` (`{sha}`{where}): {clean_reason}\n",
                        encoding="utf-8")
    if tracked:
        try:
            git(project, "commit", "-q", "--only", "-m", f"discard: {rel}", "--", log_rel)
        except Refused as e:
            log_path.write_text(before, encoding="utf-8")
            raise Refused(f"nothing was removed: could not commit {log_rel} on the main branch: {e}")

    for f in rest:
        (aside / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(wt / f, aside / f)
    strip_draft_extras(project, wt)
    git(project, "worktree", "remove", "--force", str(wt))  # everything worth keeping is committed or set aside
    git(project, "branch", "-q", "-D", branch)
    return sha


def unit_files(root: Path, rel: str) -> list[str]:
    tracked = git(root, "ls-files", "-z", "--", rel, "analysis/lib").split("\0")
    return sorted(f for f in tracked if f and (
        f.startswith("analysis/lib/") or Path(f).name in DECLARED or LOCKED_DIRS & set(Path(f).relative_to(rel).parts[:-1])))


def registry_problems(root: Path, rel: str, files: list[str]) -> list[str]:
    """<unit>/figures.yaml names every figure, says what it shows, and lists any format besides PDF."""
    path = root / rel / "figures.yaml"
    entries = load_yaml(path, f"{rel}/figures.yaml") or [] if path.is_file() else []
    if not isinstance(entries, list) or not all(isinstance(e, dict) and e.get("name") for e in entries):
        return [f"{rel}/figures.yaml: a list of `- name: <file stem>` with `shows:`"]
    bad, used = [], set()
    for f in files:
        parts = Path(f).relative_to(rel).parts[:-1] if f.startswith(f"{rel}/") else ()
        kind = Path(f).suffix.lower()
        if "figures" not in parts or kind not in PICTURES or any(p.endswith("_data") for p in parts):
            continue
        hits = [i for i, e in enumerate(entries) if fnmatch.fnmatchcase(Path(f).stem, str(e["name"]))]
        if not hits:
            bad.append(f"{f}: not in figures.yaml")
        elif kind == ".pdf":
            used.update(hits)
        elif kind[1:] not in {x for i in hits for x in entries[i].get("also") or []}:
            bad.append(f"{f}: PDF only, unless the user asked and the entry says `also: [{kind[1:]}]`")
    for i, e in enumerate(entries):
        shows = str(e.get("shows") or "").strip()
        if i not in used:
            bad.append(f"figures.yaml: {e['name']}: no such PDF")
        if not shows or any(mark in shows for mark in ("(yours)", "(fill)", "TODO")):
            bad.append(f"figures.yaml: {e['name']}: say what it shows")
    return bad


def input_paths(f: Path, shown: str) -> list[str]:
    """The paths one inputs.yaml lists: `raw_files`, and `path` of each `inputs` and `sources` entry. Refused when it is malformed,
    or a path is not plain and under data/raw/ or analysis/."""
    doc = load_yaml(f, shown)
    if doc is None:
        return []
    if not isinstance(doc, dict):
        raise Refused(f"{shown}: a mapping with `raw_files:` is expected")
    out = doc.get("raw_files") or []
    if not isinstance(out, list):
        raise Refused(f"{shown}: `raw_files:` is a list of paths under data/raw/")
    for key in ("inputs", "sources"):
        entries = doc.get(key) or []
        if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
            raise Refused(f"{shown}: `{key}:` is a list of `- path: ...`")
        out = out + [e.get("path") for e in entries]
    if bad := [p for p in out if not plain(p, "data/raw/", "analysis/")]:
        raise Refused(f"{shown}: {bad!r}: an input is a relative path under data/raw/ or analysis/, written plainly (no `..`, no leading `/`)")
    return out


def figure_holders(root: Path, rel: str) -> set[str]:
    """The folders that hold a figure and so name their raw inputs: each `samples/<id>/` with a figure, else the analysis folder itself."""
    holders = set()
    for f in (root / rel).rglob("*"):
        parts = f.relative_to(root / rel).parts[:-1]
        if f.suffix.lower() in PICTURES and "figures" in parts and not any(p.endswith("_data") for p in parts) and f.is_file():
            holders.add("/".join((rel, *parts[:parts.index("samples") + 2])) if "samples" in parts[:-1] else rel)
    return holders or {rel}


def raw_inputs(root: Path, rel: str, need: bool = True) -> dict[str, str]:
    """SHA-256 of every file the analysis reads: raw files (`raw_files`, `inputs`), and for a cross-analysis the atomic tables (`sources`).
    With `need`, every folder that holds a figure (each samples/<id>/, or the analysis folder without samples/) lists at least one."""
    out, named = {}, {}
    for f in sorted((root / rel).rglob("inputs.yaml")):
        shown = f.relative_to(root).as_posix()
        paths = input_paths(f, shown)
        named[f.parent.relative_to(root).as_posix()] = len(paths)
        for p in paths:
            if not (root / p).is_file():
                raise Refused(f"input not found: {p} (listed in {shown})")
            out[p] = sha256(root / p)
    if need:
        for holder in sorted(figure_holders(root, rel)):
            if not named.get(holder):
                raise Refused(f"no raw input is named for {holder}: write {holder}/inputs.yaml with `raw_files:` (paths under data/raw/), "
                              "or, at lock only, give --raw-waiver with the user's reason")
    return dict(sorted(out.items()))


def lock_of(path: Path, project: Path) -> Path | None:
    for parent in path.parents:
        if parent == project / "analysis" or not parent.is_relative_to(project / "analysis"):
            return None
        if (parent / "lock.yaml").is_file():
            return parent / "lock.yaml"
    return None


def locked_problem(figure: Path, project: Path) -> str | None:
    """Why `figure` (a path under analysis/, links followed) is not the locked file; None when it is."""
    figure, project = figure.resolve(), project.resolve()
    lock = lock_of(figure, project)
    if not lock:
        return "its analysis is not locked (no lock.yaml)"
    try:
        doc = load_yaml(lock, lock.relative_to(project).as_posix())
    except Refused:
        return "its lock.yaml is not readable"
    digest = ((doc.get("files") if isinstance(doc, dict) else None) or {}).get(figure.relative_to(project).as_posix()) if isinstance(doc, dict) and isinstance(doc.get("files"), dict) else None
    if not digest:
        return "not part of the lock (made after it)"
    return None if digest == sha256(figure) else "changed since the lock"


def link_problem(target: Path, root: Path, own: tuple[str, set[str]] | None = None) -> str | None:
    """Why a card may not show `target` (where its link leads); None when it is a locked file. `own` is the analysis being locked
    now, (its folder, the files this lock will hold): its lock.yaml does not exist yet, or is the older run's."""
    try:
        rel = target.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return "outside the project"
    if not rel.startswith("analysis/"):
        return "not in analysis/"
    if not target.resolve().is_file():
        return "not a file"
    if own and rel.startswith(own[0] + "/"):
        return None if rel in own[1] else "not part of this lock"
    return locked_problem(target, root)


def copies_in(root: Path, md: Path) -> list[str]:
    """Files of a result card that are not links: a card never holds a copy of a figure."""
    figures = md.parent / "figures"
    found = [p for p in figures.rglob("*") if p.is_file() and not p.is_symlink()] if figures.is_dir() and not figures.is_symlink() else []
    found += [p for p in md.parent.iterdir() if p.is_file() and not p.is_symlink() and p.suffix.lower() in PICTURES]
    return sorted({p.relative_to(root).as_posix() for p in found})


def card_problems(root: Path, md: Path, own: tuple[str, set[str]] | None = None) -> list[str]:
    """What a result card shows that was never locked: a link to a folder, a copy, a link into an analysis that is not locked (or not
    with this file), and a card that says locked but links nothing."""
    shown = md.relative_to(root).as_posix()
    bad = [f"{c}: a copy, link the analysis figure (draft.py link)" for c in copies_in(root, md)]
    if (md.parent / "figures").is_symlink():
        bad.append(f"{shown}: figures/ is one link to a folder, link one file at a time (draft.py link)")
    targets = card.links_of(md)
    if not targets and (prov := card.provenance(md.read_text(encoding="utf-8"))) and prov[0] == "locked":
        bad.append(f"{shown}: says locked, and links no figure")
    for t in targets:
        if why := link_problem(t, root, own):
            bad.append(f"{shown}: links {t.name}: {why}")
    return bad


def index_table(text: str) -> tuple[list[str], list[str], int, int]:
    """(lines, header cells, header line, last line) of the result index table of analysis.md; Refused when it has none."""
    lines = text.splitlines(keepends=True)
    head = next((i for i, ln in enumerate(lines) if ln.startswith("|") and "Provenance" in ln and "Status" in ln), None)
    if head is None:
        raise Refused("no result index table with Provenance and Status columns")
    last = head + 1
    while last + 1 < len(lines) and lines[last + 1].startswith("|"):
        last += 1
    return lines, cut(lines[head]), head, last


def cut(line: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def index_problem(text: str, card_md: Path, run_id: str, *, has_failed: bool = False) -> str | None:
    """Why the card has no `locked (<run_id>)` row in the result index, or None."""
    try:
        lines, cols, head, last = index_table(text)
    except Refused as e:
        return str(e)
    link = f"results/{card_md.parent.name}/"
    row = next((ln for ln in lines[head + 2:last + 1] if link in ln), None)
    cells = cut(row) if row else []
    if len(cells) != len(cols):
        return f"no row for {link}" if not row else f"the row of {link} has {len(cells)} cells, the header {len(cols)}"
    want_status = "locked (failed check)" if has_failed else "locked"
    got = (cells[cols.index("Provenance")], cells[cols.index("Status")])
    return None if got == (f"locked ({run_id})", want_status) else f"the row of {link} says {got[0]} / {got[1]}, the lock says locked ({run_id}) / {want_status}"


def lock_problems(project: Path, lock: Path, doc: dict, rows: list[list[str]]) -> list[str]:
    """What differs from one lock.yaml (`doc`), and which of its records (`rows` of decisions.tsv, the result index) are missing."""
    unit, shown, bad = lock.parent, lock.relative_to(project).as_posix(), []
    unit_rel = unit.relative_to(project).as_posix()
    for key, tops in (("files", ("analysis/",)), ("inputs", ("data/raw/", "analysis/")), ("card_hashes", ("decision-frames/",))):
        held = doc.get(key) or {}
        if not isinstance(held, dict):
            bad.append(f"{shown}: `{key}` is not a table of path: SHA-256")
            continue
        for f, want in held.items():
            if not plain(f, *tops):
                bad.append(f"{shown}: `{f}` in {key} is not a plain path under {' or '.join(tops)}")
            elif not (project / f).is_file():
                bad.append(f"{f}: is gone, {shown} holds it")
            elif (card.digest((project / f).read_text(encoding="utf-8")) if key == "card_hashes" else sha256(project / f)) != want:
                bad.append(f"{f}: differs from {shown}" + (" (a result card is locked as written; only `Your reading` is yours to add)" if key == "card_hashes" else ""))
    cards = doc.get("cards") or []
    bad += [f"{shown}: {c} is not hashed in card_hashes: lock it again through a draft" for c in cards if c not in (doc.get("card_hashes") or {})]
    bad += [f"{p.relative_to(project).as_posix()}: not in {shown}" for p in sorted(unit.rglob("*"))
            if p.suffix.lower() in PICTURES and "figures" in p.relative_to(unit).parts and p.is_file() and p.relative_to(project).as_posix() not in doc["files"]]
    bad += [f"{f}: not in {shown}" for f in unit_files(project, unit_rel)  # a judgement or config added after the lock
            if Path(f).name in DECLARED and f not in doc["files"]]
    bad += [f"{shown}: check `{c}` holds an absolute path" for c in doc.get("checks") or [] if ABSOLUTE.search(str(c))]
    run = doc.get("run_id")
    has_failed = bool(doc.get("failed_checks"))
    matched = [r for r in rows if r[2:3] == [f"locked {unit_rel} as {run}"]]
    if not matched:
        bad.append(f"{unit_rel}: {shown} has no `locked {unit_rel} as {run}` row in docs/rstack/decisions.tsv: draft.py record {project.name} {unit_rel} --run-id {run}")
    elif has_failed and not any(r[5:6] == ["locked (failed check)"] for r in matched):
        bad.append(f"{unit_rel}: {shown} has failed_checks, but its docs/rstack/decisions.tsv row is not marked `locked (failed check)`")
    for c in cards:
        index = project / PurePosixPath(c).parents[2] / "analysis.md"
        if why := index_problem(index.read_text(encoding="utf-8") if index.is_file() else "", project / c, str(run), has_failed=has_failed):
            bad.append(f"{index.relative_to(project).as_posix()}: {why}: draft.py record {project.name} {unit_rel} --run-id {run}")
    return bad


def check(project: Path) -> list[str]:
    """What differs from the locks: a file, a raw input or a result card changed or gone; a figure made after the lock; a card that shows
    what was never locked; a lock with no row in decisions.tsv or the result index."""
    project = project.resolve()
    bad, docs = [], {}
    log = project / "docs/rstack/decisions.tsv"
    rows = [ln.split("\t") for ln in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
    for lock in sorted((project / "analysis").rglob("lock.yaml")):
        shown = lock.relative_to(project).as_posix()
        try:
            doc = docs[lock] = load_yaml(lock, shown)
            if not isinstance(doc, dict) or not isinstance(doc.get("files"), dict):
                raise Refused(f"{shown}: not a lock record (no `files:`)")
            bad += lock_problems(project, lock, doc, rows)
        except Refused as e:
            bad.append(str(e))
        except (TypeError, AttributeError, ValueError, IndexError, KeyError) as e:
            bad.append(f"{shown}: not a lock record ({type(e).__name__}: {e})")
    for md in sorted(project.glob("decision-frames/*/results/*/README.md")):  # a card that says locked cites the run the lock holds, inside its ranges
        text, shown = md.read_text(encoding="utf-8"), md.relative_to(project).as_posix()
        prov = card.provenance(text)
        if not prov or prov[0] != "locked":
            continue
        bad += [f"{shown}: {p}" for p in card.problems(text)] + card_problems(project, md)
        for lk in sorted({lock_of(t, project) for t in card.links_of(md)} - {None}):
            doc = docs.get(lk)
            if isinstance(doc, dict) and doc.get("run_id") != prov[1]:
                bad.append(f"{shown}: cites run {prov[1]}, {lk.relative_to(project)} says {doc.get('run_id')}")
            if isinstance(doc, dict) and shown not in (doc.get("cards") or []):
                bad.append(f"{shown}: says locked, but {lk.relative_to(project)} does not list it (it was made or linked after the lock)")
    return bad


def bad_links(root: Path) -> list[str]:
    bad = []
    for link in sorted(root.glob("decision-frames/*/results/**/*")):
        if link.is_symlink() and (Path(link.readlink()).is_absolute() or not link.resolve().is_relative_to(root.resolve() / "analysis")
                                  or not link.exists()):
            bad.append(f"{link.relative_to(root)} -> {link.readlink()}: a result link must be relative and point into analysis/")
    return bad


def review_gate(wt: Path, rel: str, review: str | None, waiver: str | None) -> dict:
    if waiver is not None:
        if not waiver.strip():
            raise Refused("a waiver needs the user's reason")
        return {"waiver": waiver.strip()}
    path = wt / review if review else None
    if not path or not path.is_file():
        raise Refused("no critic review: give --review FILE, or --waiver with the user's reason")
    text = path.read_text(encoding="utf-8")
    front = (load_yaml(text.split("---", 2)[1], review) or {}) if text.startswith("---") else {}
    if not isinstance(front, dict) or type(front.get("blocking")) is not int or front["blocking"] != 0:
        raise Refused(f"{review}: front matter must say `blocking: 0` (open blocking findings are fixed or waived)")
    seen = git(wt, "log", "-1", "--format=%H", "--", review)
    since = git(wt, "log", "--format=%h", f"{seen}..HEAD", "--", *(f":(glob){rel}/**/{d}/**" for d in LOCKED_DIRS),
                f":(glob){rel}/**/inputs.yaml", "analysis/lib") if seen else "never"  # a result card is not here: the user's reading changes it
    if since:
        raise Refused(f"{review} is older than the figures, tables or scripts: review again")
    return {"file": review}


ABSOLUTE = re.compile(r"(^|[\s=\"'(])/[\w.~-]+/")
ABS_TOKEN = re.compile(r"(?<![^\s=\"'(])(/[^\s\"'()=;|&<>]*)")


def portable(cmd: str, *paths: tuple[Path, str]) -> str:
    """The check command as recorded: an absolute path inside this machine's project or draft folder becomes relative, one inside the
    plugin folder `<rstack>/...`. Each path is resolved first, so a plugin reached through a link (or /tmp for /private/tmp) counts."""
    bases = [(Path(os.path.realpath(p)), name) for p, name in (*paths, (HERE.parents[2], "<rstack>"))]

    def swap(m: re.Match) -> str:
        real = Path(os.path.realpath(m[1]))
        for base, name in bases:
            if real == base or base in real.parents:
                rest = real.relative_to(base).as_posix()
                return name if rest == "." else rest if name == "." else f"{name}/{rest}"
        return m[0]

    return ABS_TOKEN.sub(swap, cmd)


def locked_units(root: Path, *refs: str) -> set[str]:
    """The analysis folders that hold a lock.yaml in any of `refs` (committed states, not the files on disk)."""
    return {f.rsplit("/", 1)[0] for ref in refs for f in git(root, "ls-tree", "-r", "--name-only", "-z", ref, "--", "analysis").split("\0")
            if f.endswith("/lock.yaml")}


def next_version_tag(project: Path, prefix: str) -> str:
    out = git(project, "tag", "--list", f"{prefix}/v*")
    pat = re.compile(rf"^{re.escape(prefix)}/v(\d+)$")
    nums = [int(m.group(1)) for t in out.splitlines() if (m := pat.match(t.strip()))]
    return f"{prefix}/v{max(nums, default=0) + 1}"


def _analysis_tag_prefix(rel: str, owner: str) -> str:
    slug = "-".join(Path(rel).parts[1:])
    fid = owner.split("-", 1)[0]
    return f"frame/{fid}-analysis/{slug}"


def _tag_analysis_lock(project: Path, rel: str, owner: str | None, run_id: str) -> str | None:
    """Create annotated tag frame/F<NN>-analysis/<unit-slug>/v<N> on HEAD. Never moves an old tag and never undoes a lock."""
    slug = "-".join(Path(rel).parts[1:])
    fid = owner.split("-", 1)[0] if owner else "<FNN>"
    prefix = f"frame/{fid}-analysis/{slug}"
    tag = f"{prefix}/v<N>"
    head = "HEAD"
    msg = f"Lock {rel} as {run_id}"
    try:
        head = git(project, "rev-parse", "HEAD")
        if not owner:
            raise Refused(f"cannot tell which frame owns {rel}")
        prefix = _analysis_tag_prefix(rel, owner)
        tag = next_version_tag(project, prefix)
        msg = f"Lock {rel} as {run_id} ({tag})"
        git(project, "tag", "-a", tag, "-m", msg, head)
        return tag
    except Exception as e:
        print(
            f"WARN locked and recorded, but tag failed: {e}\n"
            f'tag by hand with: git -C {project} tag -a {tag} -m "{msg}" {head}',
            file=sys.stderr,
        )
        return None


def _rebuild_dashboard(project: Path) -> None:
    """Rebuild dashboard/views/decision-frames.html and dashboard/rstack.html. Warns on stderr without failing the lock."""
    scripts = HERE.parents[1] / "research-mode/scripts"
    for label, cmd in (
        ("dashboard/views/decision-frames.html", [sys.executable, str(scripts / "frames.py"), "build", str(project)]),
        ("dashboard/rstack.html", [sys.executable, str(scripts / "rstack_dashboard.py"), str(project)]),
    ):
        script = Path(cmd[1])
        if not script.is_file():
            continue
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            err = (r.stderr or r.stdout).strip().splitlines()
            print(f"WARN locked, but {label} was not rebuilt: {err[-1] if err else r.returncode}", file=sys.stderr)


def _open_draft_context(project: Path, unit: str) -> tuple[str, str, Path, str]:
    """Return (unit_rel, branch, worktree, base_branch) after verifying the draft is open and main is on its base branch."""
    rel, branch, wt = names(project, unit)
    if not wt.is_dir():
        raise Refused(f"no open draft for {rel}")
    base = git(project, "branch", "--show-current")
    if not base or base.startswith("draft/"):
        raise Refused("the main folder must be on its main branch")
    gitdir = Path(git(project, "rev-parse", "--absolute-git-dir"))
    for state in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"):
        if (gitdir / state).exists():
            raise Refused(f"the main folder has an unfinished git operation ({state}): finish or abort it first")
    return rel, branch, wt, base


def _changed_figures(wt: Path, base: str, rel: str, *filters: str) -> list[str]:
    """Figure PDFs the draft adds, changes or removes against the main branch (paths from the project root)."""
    out = git(wt, "diff", "--name-only", "--no-renames", "-z", *filters, f"{base}...HEAD", "--", rel).split("\0")
    return [f for f in out if f and figure_link_name(PurePosixPath(f[len(rel) + 1:]))]


def _decides(f: str, rel: str) -> bool:
    """A file that changes what a figure would show: lib code, or this analysis's tables, scripts or YAML (not a figure's recipe)."""
    p = PurePosixPath(f)
    return f.startswith("analysis/lib/") or f.startswith(f"{rel}/") and "figures" not in p.parts and bool(
        {"tables", "scripts"} & set(p.parts) or p.suffix in (".yaml", ".yml"))


def _require_clean_draft(wt: Path, when: str) -> None:
    drop_bytecode(wt)
    left = [ln for ln in git(wt, "status", "--porcelain", "-z", "--untracked-files=all").split("\0") if ln
            and not generated(ln[3:])  # built by frames.py or deck.py, never part of a lock
            and not (ln.startswith("?? data/raw") and (wt / ln[3:]).is_symlink())]
    if left:
        raise Refused(f"commit the draft first ({when}):\n" + "\n".join(left))


def _merge_base_into_draft(wt: Path, base: str, action: str) -> None:
    try:
        git(wt, "merge", "-q", "--no-edit", base)
    except Refused as e:
        subprocess.run(["git", "-C", str(wt), "merge", "--abort"], capture_output=True)
        raise Refused(f"merge {base} into the draft by hand, commit, then {action} again\n{e}")


def _check_draft_scope(wt: Path, base: str, rel: str) -> tuple[list[str], dict[str, list[str]]]:
    """Refuse changes to data/raw/, other locked analyses (or their locked cards), or shared files outside this unit,
    analysis/lib/, and result cards. Returns (touched, stale_lib_map)."""
    if changed := git(wt, "diff", "--name-only", f"{base}...HEAD", "--", "data/raw"):
        raise Refused(f"the draft changes data/raw/, raw intake belongs on {base} (a raw link committed by "
                      f"`git add -A`: `git rm -r --cached data/raw`, then commit):\n{changed}")
    touched = [f for f in git(wt, "diff", "--name-only", "--no-renames", "-z", f"{base}...HEAD").split("\0") if f]  # --no-renames: a rename names its source too
    others = locked_units(wt, base, "HEAD") - {rel}
    held_by = {}  # another analysis -> (the files its lock on the base branch holds, the result card folders it lists)
    for u in sorted(others):
        try:
            doc = load_yaml(git(wt, "show", f"{base}:{u}/lock.yaml")) or {}
            held_by[u] = (doc.get("files") or {}, {str(PurePosixPath(c).parent) for c in doc.get("cards") or []})
        except (Refused, AttributeError):
            held_by[u] = ({}, set())
    if other := [f for f in touched if (f.startswith("analysis/") and any(f.startswith(f"{u}/") for u in others))
                 or any(f.startswith(f"{d}/") for _, cards in held_by.values() for d in cards)]:  # a locked card is hashed: it is that analysis's
        raise Refused("the draft changes another locked analysis (or a result card it locked), open a draft for it:\n" + "\n".join(other))
    if shared := [f for f in touched if not (f.startswith((f"{rel}/", "analysis/lib/")) or part_of(f, "results", 5))]:
        raise Refused("a draft changes only its own analysis folder and its result cards. The result index row, the decisions row and the "
                      "deck page are written on the main branch after the lock:\n" + "\n".join(shared))
    stale = {}  # a lib file that another locked analysis hashes: its lock says it differs from now on
    for u, (held, _) in held_by.items():
        for f in touched:
            if f.startswith("analysis/lib/") and f in held:
                stale.setdefault(f, []).append(u)
    return touched, stale


def _stale_lib_note(stale: dict[str, list[str]], note: str) -> str:
    if not stale:
        return note
    named = "; ".join(f"{f} is hashed by {', '.join(us)}" for f, us in stale.items())
    said = f"lib changed, so draft.py check reports those locks until each is locked again: {named}"
    print(f"WARN {said}", file=sys.stderr)
    return f"{note}; {said}" if note else said


def _check_draft_outputs(wt: Path, rel: str, touched: list[str]) -> list[str]:
    """Check result links, figures.yaml, and no copied files in touched result folders. Returns unit_files(wt, rel)."""
    if links := bad_links(wt):
        raise Refused("\n".join(links))
    files = unit_files(wt, rel)
    if problems := registry_problems(wt, rel, files):
        raise Refused("\n".join(problems))
    if copies := [f for f in touched if part_of(f, "results", 5) and (wt / f).is_file() and not (wt / f).is_symlink()
                  and (wt / f).resolve().is_relative_to((wt / Path(*Path(f).parts[:4])).resolve())  # a file reached through a folder link lives in analysis/
                  and (Path(f).suffix.lower() in PICTURES or "figures" in Path(f).parts[4:-1])]:
        raise Refused("a result folder holds a copy, link the analysis figure:\n" + "\n".join(copies))
    return files


def _check_no_ignored(wt: Path, rel: str) -> None:
    if loose := [f for f in git(wt, "ls-files", "-z", "-o", "-i", "--exclude-standard", "--", rel, "analysis/lib").split("\0")
                 if f and not ("__pycache__" in f or f.endswith((".pyc", ".DS_Store")))]:
        raise Refused("ignored files are not in git and would be deleted with the draft:\n" + "\n".join(loose))


def figure_link_name(fig_in_unit: Path | PurePosixPath) -> str | None:
    """Link filename for a PDF relative to its analysis folder (`<sample>__<name>.pdf` or `<name>.pdf`),
    or None if it is not a PDF in a figures/ folder outside *_data/."""
    parts = fig_in_unit.parts[:-1]
    if fig_in_unit.suffix.lower() != ".pdf" or "figures" not in parts or any(p.endswith("_data") for p in parts):
        return None
    prefix = "__".join(p for p in parts[:parts.index("figures")] if p != "samples")
    return f"{prefix}__{fig_in_unit.name}" if prefix else fig_in_unit.name


def approve(project: Path, unit: str, *, figures: list[str], approved: bool, note: str = "") -> list[str]:
    """Merge approved figures from an open draft into the main checkout (--no-ff), keep the draft open, write no lock.yaml,
    and create one annotated tag frame/F<NN>-analysis/<unit-slug>/<figure-key>/v<N> per figure."""
    if not approved:
        raise Refused("approve needs --approved-by-user: run it only when the user approves the figure")
    if not figures:
        raise Refused("approve needs at least one --figure <pdf path relative to the analysis folder>")
    rel, branch, wt, base = _open_draft_context(project, unit)
    _require_clean_draft(wt, "before approve")
    _merge_base_into_draft(wt, base, "approve")
    touched, stale = _check_draft_scope(wt, base, rel)
    inputs = raw_inputs(wt, rel, need=True)
    files = _check_draft_outputs(wt, rel, touched)
    _check_no_ignored(wt, rel)
    if not any(f.startswith(f"{rel}/scripts/") for f in files):
        raise Refused(f"{rel}/scripts/ holds no committed file")

    file_set = set(files)
    requested: list[tuple[str, str]] = []
    seen_args: set[str] = set()
    seen_keys: dict[str, str] = {}
    for fig_arg in figures:
        norm = posixpath.normpath(fig_arg)
        if not fig_arg or fig_arg.startswith("/") or norm != fig_arg or norm == ".." or norm.startswith("../"):
            raise Refused(f"{fig_arg}: give a figure PDF path relative to {rel} (no `..`, no leading `/`)")
        if fig_arg in seen_args:
            continue
        seen_args.add(fig_arg)
        link_name = figure_link_name(PurePosixPath(fig_arg))
        if not link_name:
            raise Refused(f"{fig_arg}: give a PDF path inside figures/ (not *_data/) relative to {rel}")
        fig_key = PurePosixPath(link_name).stem
        if fig_key in seen_keys:
            raise Refused(f"{fig_arg} and {seen_keys[fig_key]} would both have figure key `{fig_key}`")
        seen_keys[fig_key] = fig_arg
        full_rel = f"{rel}/{fig_arg}"
        if not (wt / full_rel).is_file():
            raise Refused(f"{full_rel}: figure missing")
        if full_rel not in file_set:
            raise Refused(f"{full_rel}: figure not committed")
        requested.append((fig_arg, fig_key))

    named = {f"{rel}/{fig_arg}" for fig_arg, _ in requested}
    changed = _changed_figures(wt, base, rel, "--diff-filter=d")  # a renamed or removed figure keeps its tag
    if unapproved := [f for f in changed if f not in named]:
        raise Refused("the merge would put figures the user has not approved on the main branch. Name them with --figure if the user "
                      "approved them, else take them out of the draft and make them after this approve:\n" + "\n".join(unapproved))
    if not named & set(changed):
        if moved := [f for f in touched if _decides(f, rel)]:
            raise Refused("no named figure changed, but these did, and the user has seen no figure of them. Rerun the figure; if it "
                          "comes out the same, leave the change in the draft for the next figure or the lock:\n" + "\n".join(moved))
    if claimed := [f for f in touched if part_of(f, "results", 5) and f.endswith("/README.md") and (wt / f).is_file()
                   and (card.provenance((wt / f).read_text(encoding="utf-8")) or ("",))[0] == "locked"]:
        raise Refused("a changed result card says `locked`, and only `lock` can say that. Set Provenance to `draft`:\n" + "\n".join(claimed))
    owner = frame_of(project, wt, rel, branch)
    for _, fig_key in requested:
        try:
            git(project, "check-ref-format", f"refs/tags/{_analysis_tag_prefix(rel, owner)}/{fig_key}/v1")
        except Refused:
            raise Refused(f"`{fig_key}` cannot be a git tag name: rename the figure (no spaces or ~^:?*[)")
    full_note = _stale_lib_note(stale, (note or "").strip())
    fig_shas = {fig_arg: sha256(wt / rel / fig_arg) for fig_arg, _ in requested}
    keys = [key for _, key in requested]
    try:
        git(project, "merge", "-q", "--no-ff", "-m", f"approve: {rel} ({', '.join(keys)})", branch)
    except Refused as e:
        subprocess.run(["git", "-C", str(project), "merge", "--abort"], capture_output=True)
        raise Refused(f"merge {branch} into {base} failed: {e}")

    if also := [f for f in touched if _decides(f, rel) and "scripts" not in PurePosixPath(f).parts]:
        print("also on the main branch now, tell the user:\n" + "\n".join(also), file=sys.stderr)
    head = git(project, "rev-parse", "HEAD")
    prefix = _analysis_tag_prefix(rel, owner)
    tags = []
    for fig_arg, fig_key in requested:
        tag = next_version_tag(project, f"{prefix}/{fig_key}")
        last = f"{prefix}/{fig_key}/v{int(tag.rsplit('/v', 1)[1]) - 1}"
        if git(project, "tag", "--list", last) and fig_shas[fig_arg] in git(project, "tag", "-l", "--format=%(contents)", last):
            tags.append(last)  # the same bytes: v2 means the figure changed
            continue
        lines = [
            f"Approve {rel}/{fig_arg} ({tag})",
            f"figure_sha256: {fig_shas[fig_arg]}",
            "inputs:",
            *(f"  {path}: {digest}" for path, digest in inputs.items()),
        ]
        if full_note:
            lines.append(f"note: {full_note}")
        git(project, "tag", "-a", tag, "-m", "\n".join(lines), head)
        tags.append(tag)
    return tags


TASK_RE = re.compile(r"^(\s*(?:[-*+]|\d+\.)\s*\[)([ xX])(\]\s+)(.+)$")
BOX_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s*\[[^\]]?\](?!\()")  # any checkbox, readable or not
FIXED_TASKS = (
    "what you see",
    "internal comparison",
    "external comparison",
    "checks run",
    "independent review",
    "you have read the results",
)


def check_analysis_tasks(project: Path, owner: str, rel: str) -> bool:
    """If the owning frame has tasks.md, require '## Analysis: <unit without analysis/>' with every task except Lock ticked.
    Returns True when tasks.md exists and was checked."""
    tasks_path = project / "decision-frames" / owner / "tasks.md"
    if not tasks_path.is_file():
        return False
    section = rel.removeprefix("analysis/")
    head_re = re.compile(rf"## Analysis\s*:\s*{re.escape(section)}\s*$", re.I)
    found, inside, fenced, unticked, ticked = False, False, False, [], []
    for raw in tasks_path.read_text(encoding="utf-8").splitlines():
        if raw.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if not fenced and re.match(r"#{1,2} ", raw):
            inside = bool(head_re.match(raw))
            found = found or inside
            continue
        if not inside or fenced:
            continue
        m = TASK_RE.match(raw)
        if not m:
            if BOX_RE.match(raw):
                unticked.append(raw.strip())
            continue
        body = m.group(4).strip()
        ev = re.search(r"(?:\|\s*|\s—\s|\s-\s|\s)?\bEvidence:\s*.*$", body, re.I)
        label = body[:ev.start()] if ev else body
        label = re.sub(r"\(\s*user\s*\)\s*$", "", label.strip().rstrip("|").strip(), flags=re.I).strip(" *")
        if label.lower() != "lock":
            (ticked if m.group(2).lower() == "x" else unticked).append(label)
    if not found:
        raise Refused(f"decision-frames/{owner}/tasks.md has no section '## Analysis: {section}'")
    if unticked:
        raise Refused(f"decision-frames/{owner}/tasks.md '## Analysis: {section}' has unticked task(s):\n" + "\n".join(unticked))
    missing = [t for t in FIXED_TASKS if not any(x.lower().startswith(t) for x in ticked)]
    if not any("approved" in x.lower() for x in ticked):
        missing.insert(0, "<figure-key> approved")
    if missing:
        raise Refused(f"decision-frames/{owner}/tasks.md '## Analysis: {section}' lacks the task(s):\n" + "\n".join(missing))
    return True


def lock(project: Path, unit: str, *, approved: bool, checks: list[str], review: str | None = None,
         waiver: str | None = None, run_id: str | None = None, note: str = "", raw_waiver: str | None = None,
         accept_failed: bool = False) -> str:
    if not approved:
        raise Refused("lock needs --approved-by-user: run it only when the user says lock")
    if not checks:
        raise Refused("no checks: give --check with the command that verifies this analysis")
    rel, branch, wt, base = _open_draft_context(project, unit)
    run_id = run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
    if not RUN_ID.fullmatch(run_id):
        raise Refused(f"run id `{run_id}`: letters, digits, `.`, `_`, `-` only (it names a folder)")

    _require_clean_draft(wt, "before lock")
    _merge_base_into_draft(wt, base, "lock")
    snap = wt / ".rstack/provenance" / "-".join(Path(rel).parts[1:]) / run_id  # the figures as locked, kept for good
    if (snap / "lock.yaml").exists():
        raise Refused(f"run_id {run_id} is already used: {snap.relative_to(wt)}")
    touched, stale = _check_draft_scope(wt, base, rel)
    has_tasks = check_analysis_tasks(project, frame_of(project, wt, rel, branch), rel)
    note = _stale_lib_note(stale, note)
    if git(project, "tag", "--list", f"frame/*-analysis/{'-'.join(Path(rel).parts[1:])}/*/v*") and (
            unapproved := _changed_figures(wt, base, rel, "--diff-filter=d")):
        raise Refused("figures of this analysis are approved one by one, and these are new or changed since. Approve each "
                      "(draft.py approve) or take it out of the draft:\n" + "\n".join(unapproved))
    reviewed = review_gate(wt, rel, review, waiver)
    cards = card.cards_of(wt, rel)
    if not cards:
        raise Refused(f"no result card links a figure of {rel}: draft.py link {project} decision-frames/<frame>/results/<card> {rel}")
    failed_checks: list[dict[str, str]] = []
    for md in cards:
        text, shown = md.read_text(encoding="utf-8"), md.relative_to(wt).as_posix()
        if card.provenance(text) != ("locked", run_id):
            raise Refused(f"{shown}: Provenance must say `locked ({run_id})`, the run of this lock (it says {card.provenance(text)})")
        if wrong := card.problems(text):
            raise Refused(f"{shown}: a value is outside its range, or a range is not readable:\n" + "\n".join(wrong))
        if has_tasks and (todo := card.comparisons_problems(text)):
            raise Refused(f"{shown}: fill `## 4. Comparisons` before locking:\n" + "\n".join(todo))
        failed_checks.extend({**row, "card": shown} for row in card.failed(text))
    inputs = raw_inputs(wt, rel, need=not (raw_waiver or "").strip())
    for source in sorted({lk for p in inputs if p.startswith("analysis/") and (lk := lock_of(wt / p, wt)) and lk.parent != wt / rel}):
        held = load_yaml(source, source.relative_to(wt).as_posix())
        failed_checks.extend({**row, "source": source.parent.relative_to(wt).as_posix()}
                             for row in (held.get("failed_checks") or [] if isinstance(held, dict) else []))
    if failed_checks and not accept_failed:
        listed = "\n".join(f"  {r['metric']}: {r['measured']} vs {r['accepted']} (fail: {r['reason']})" for r in failed_checks)
        raise Refused(f"acknowledged failed check(s) need --accept-failed (only on the user's word):\n{listed}")
    record(project, rel, run_id, note, cards=[c.relative_to(wt).as_posix() for c in cards], dry=True, failed_checks=failed_checks)  # the records are written after the merge: refuse now if they cannot be
    if absolute := [c for c in checks if ABSOLUTE.search(portable(c, (wt, "."), (project, ".")))]:
        raise Refused("a check holds an absolute path outside the project and the plugin, and lock.yaml records it as written. "
                      "Use a command on PATH (`python3`) and paths relative to the project:\n" + "\n".join(absolute))
    for cmd in checks:
        if subprocess.run(cmd, shell=True, cwd=wt).returncode:
            raise Refused(f"check failed: {cmd}")
    _require_clean_draft(wt, "a check wrote files")
    files = _check_draft_outputs(wt, rel, touched)
    touched_cards = [wt / f for f in touched if part_of(f, "results", 5) and len(PurePosixPath(f).parts) == 5 and f.endswith("/README.md") and (wt / f).is_file()]
    if shown := [p for md in dict.fromkeys(cards + touched_cards) for p in card_problems(wt, md, (rel, set(files)))]:
        raise Refused("a result card shows what this lock does not hold:\n" + "\n".join(shown))
    _check_no_ignored(wt, rel)
    try:
        old = (load_yaml(git(project, "show", f"{base}:{rel}/lock.yaml")) or {}).get("run_id")
    except Refused:
        old = None
    body = {"run_id": run_id, "supersedes": old, "branch": branch, "approved_by_user": True, "review": reviewed,
            "cards": [c.relative_to(wt).as_posix() for c in cards],
            "card_hashes": {c.relative_to(wt).as_posix(): card.digest(c.read_text(encoding="utf-8")) for c in cards},
            "checks": [portable(c, (wt, "."), (project, ".")) for c in checks], "note": note, "env": {"python": platform.python_version(), "platform": platform.platform()},
            "inputs": inputs, **({"inputs_waiver": raw_waiver.strip()} if (raw_waiver or "").strip() else {}),
            **({"failed_checks": failed_checks} if failed_checks else {}),
            "files": {f: sha256(wt / f) for f in files}}
    try:  # nothing below may refuse: a failure here puts the draft back as it was
        (wt / rel / "lock.yaml").write_text(yaml.safe_dump(body, sort_keys=False, allow_unicode=True), encoding="utf-8")
        for f in ["lock.yaml"] + [f"{Path(f).relative_to(rel)}" for f in files if f.startswith(f"{rel}/") and ("figures" in Path(f).parts or Path(f).name == "figures.yaml")]:
            dst = snap / ("outputs" if f != "lock.yaml" else "") / f
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(wt / rel / f, dst)
        git(wt, "add", "-f", f"{rel}/lock.yaml", str(snap))
        git(wt, "commit", "-q", "-m", f"lock: {rel} {run_id}")
    except BaseException:
        subprocess.run(["git", "-C", str(wt), "reset", "-q", "--hard"], capture_output=True)
        if subprocess.run(["git", "-C", str(wt), "ls-files", "--error-unmatch", f"{rel}/lock.yaml"], capture_output=True).returncode:
            (wt / rel / "lock.yaml").unlink(missing_ok=True)  # a first lock: reset leaves an untracked file
        shutil.rmtree(snap, ignore_errors=True)
        raise
    try:
        git(project, "merge", "-q", "--no-ff", "-m", f"lock: {rel} {run_id}", branch)
    except Refused:
        git(wt, "reset", "-q", "--hard", "HEAD~1")  # drop the lock commit; the worktree was clean
        raise

    try:
        owner = frame_of(project, wt, rel, branch)
    except Refused:
        owner = None
    unrecorded = None
    try:
        record(project, rel, run_id, note, failed_checks=failed_checks)
    except Exception as e:  # the lock is done and must still remove its draft
        unrecorded = e
    if not unrecorded:
        _tag_analysis_lock(project, rel, owner, run_id)
    strip_draft_extras(project, wt)
    try:
        git(project, "worktree", "remove", str(wt))
        git(project, "branch", "-q", "-d", branch)
    except Refused as e:
        print(f"WARN locked, but the draft was not removed: {e}", file=sys.stderr)
    _rebuild_dashboard(project)
    if unrecorded:
        raise Refused(f"{rel} is locked as {run_id}, but not recorded: {unrecorded}\nrecord it with: draft.py record {project} {rel} --run-id {run_id} (then tag frame/<FNN>-analysis/{'-'.join(Path(rel).parts[1:])}/v<N>)")
    if failed_checks:
        print("locked with failed check(s):")
        for r in failed_checks:
            print(f"  {r['metric']}: {r['measured']} vs {r['accepted']} (fail: {r['reason']})")
    return run_id


def link(project: Path, card_dir: str, unit: str) -> list[str]:
    """Link every figure PDF of the analysis into <card>/figures/ as a relative symlink. A figure of a sample is `<sample>__<name>.pdf`."""
    rel = names(project, unit)[0]
    dest = (project / card_dir).resolve()
    shape = dest.relative_to(project).parts if dest.is_relative_to(project) else ()
    if not (len(shape) == 4 and shape[0] == "decision-frames" and shape[2] == "results"):
        raise Refused(f"{card_dir}: give a result card folder, decision-frames/<frame>/results/<card>")
    if (dest / "figures").is_symlink():
        raise Refused(f"{card_dir}/figures is one link to a folder: remove it, a card links one file at a time")
    links = {}
    for fig in sorted((project / rel).rglob("*")):
        if not fig.is_file():
            continue
        name = figure_link_name(fig.relative_to(project / rel))
        if not name:
            continue
        if name in links:
            raise Refused(f"{fig.relative_to(project)} and {links[name].relative_to(project)} would both be {card_dir}/figures/{name}")
        links[name] = fig
    if not links:
        raise Refused(f"{rel} has no PDF in a figures/ folder")
    (dest / "figures").mkdir(parents=True, exist_ok=True)
    for old in (dest / "figures").iterdir():  # a renamed or removed figure leaves a dead link, which approve refuses
        if old.is_symlink() and not old.exists() and old.resolve().is_relative_to((project / rel).resolve()):
            old.unlink()
    for name, fig in links.items():
        dst = dest / "figures" / name
        if dst.exists() and not dst.is_symlink():
            raise Refused(f"{dst.relative_to(project)} is a file, not a link: a card never holds a copy")
        dst.unlink(missing_ok=True)
        dst.symlink_to(os.path.relpath(fig, dst.parent))
    return sorted(links)


def index_row(text: str, card_md: Path, run_id: str, *, has_failed: bool = False) -> str:
    """The result index of analysis.md with the card's row set to locked, or added; Refused when the table cannot be read safely."""
    lines, cols, head, last = index_table(text)
    link = f"results/{card_md.parent.name}/"
    row = next((i for i in range(head + 2, last + 1) if link in lines[i]), None)
    cells = cut(lines[row]) if row is not None else [f"[{link}]({link}README.md)"] + ["see card"] * (len(cols) - 1)
    if len(cells) != len(cols):
        raise Refused(f"the row of {link} has {len(cells)} cells, the header {len(cols)} (a `|` inside a cell must be written `\\|`)")
    cells[cols.index("Provenance")] = f"locked ({run_id})"
    cells[cols.index("Status")] = "locked (failed check)" if has_failed else "locked"
    new = "| " + " | ".join(cells) + " |\n"
    if row is None:
        lines[last] = lines[last].rstrip("\n") + "\n"
        lines.insert(last + 1, new)
    else:
        lines[row] = new
    return "".join(lines)


def record(project: Path, unit: str, run_id: str, note: str = "", *, cards: list[str] | None = None, dry: bool = False,
           failed_checks: list[dict[str, str]] | None = None) -> None:
    """On the main branch, after a lock: one row in docs/rstack/decisions.tsv and the index row of each card that links the analysis.
    Everything is read and checked before anything is written, so a refusal leaves no half record. `dry` only checks (lock does this
    before it merges, with the draft's `cards`, paths relative to the project)."""
    rel = names(project, unit)[0]
    lp = project / rel / "lock.yaml"
    held = load_yaml(lp, f"{rel}/lock.yaml") if not dry and lp.is_file() else None
    if failed_checks is None and isinstance(held, dict):
        failed_checks = held.get("failed_checks") or []
    has_failed = bool(failed_checks)
    log = project / "docs/rstack/decisions.tsv"
    found = [project / c for c in cards] if cards is not None else card.cards_of(project, rel)
    indexes = {c.parents[2] / "analysis.md": None for c in found}
    paths = [log, *indexes]
    if dirty := git(project, "diff", "--name-only", "HEAD", "--", *[p.relative_to(project).as_posix() for p in paths]):
        raise Refused(f"commit these first, the lock records into them:\n{dirty}")
    for c in found:
        index = c.parents[2] / "analysis.md"
        try:
            indexes[index] = index_row(indexes[index] if indexes[index] is not None else index.read_text(encoding="utf-8"), c, run_id, has_failed=has_failed)
        except (Refused, OSError) as e:
            raise Refused(f"{index.relative_to(project)}: {e}")
    if dry:
        return
    if not isinstance(held, dict) or str(held.get("run_id")) != run_id:
        raise Refused(f"{rel} has no lock of run {run_id}: record only follows draft.py lock")
    why = note or "the user said lock"
    if has_failed:
        metrics = ", ".join(str(r.get("metric", "?")) for r in failed_checks)
        why = f"{why}; failed check(s): {metrics}"
    status = "locked (failed check)" if has_failed else "locked"
    before = {p: p.read_text(encoding="utf-8") if p.is_file() else None for p in paths}
    try:
        for index, text in indexes.items():
            index.write_text(text, encoding="utf-8")
        subprocess.run([sys.executable, str(HERE.parent.parent / "show-me-your-work/scripts/log.py"), str(log), "lock",
                        f"locked {rel} as {run_id}", why, f"{rel}/lock.yaml", status], check=True)
        git(project, "add", "--", *[p.relative_to(project).as_posix() for p in paths])
        git(project, "commit", "-q", "-m", f"record: {rel} {run_id}")
    except BaseException:  # no half record: put the files back
        subprocess.run(["git", "-C", str(project), "reset", "-q", "--", *[p.relative_to(project).as_posix() for p in paths]], capture_output=True)
        for p, text in before.items():
            p.write_text(text, encoding="utf-8") if text is not None else p.unlink(missing_ok=True)
        raise


_T_GATE = "\n## 2. Verification gate\n\n| Metric | Measured | Accepted range | Pass? |\n|---|---|---|---|\n| rms | 0.5 nm | [0, 1] | pass |\n"
_T_CARD = "decision-frames/F01-x/results/{}"
_T_INDEX = "decision-frames/F01-x/analysis.md"


def _t_save(root: Path, msg: str, *extra: str) -> None:
    git(root, "add", "-A", "--", "analysis", "decision-frames", "docs", ".gitignore", *extra)
    git(root, "commit", "-q", "--allow-empty", "-m", msg)


def _t_project(tmp: str, *slugs: str) -> Path:
    """A committed project with one analysis per slug (analysis/structure/<slug>): a figure, its inputs, a raw file, a result card that says
    `locked (r-<slug>)` and links the figure. `_t_lock` locks it."""
    project = Path(tmp).resolve() / "p"
    files = {"docs/rstack/README.md": "project", ".gitignore": "*.ignored.pdf\n.rstack/\n", "analysis/lib/helper.py": "X = 1\n",
             _T_INDEX: "## Result index\n\n| Result card | Provenance | Status |\n|---|---|---|\n"}
    for s in slugs:
        u = f"analysis/structure/{s}"
        files |= {f"{u}/figures/fig-{s}.pdf": f"{s} v1", f"{u}/figures.yaml": f"- name: fig-{s}\n  shows: figure {s}\n", f"{u}/scripts/helper.py": "Y = 1\n",
                  f"{u}/inputs.yaml": f"raw_files: [data/raw/{s}.txt]\n", f"data/raw/{s}.txt": f"raw {s}",
                  _T_CARD.format(s) + "/README.md": f"- **Provenance:** locked (r-{s})\n" + _T_GATE + "\n## 6. Reading\n\n- **Your reading:** `(yours)`\n"}
    for name, text in files.items():
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        (project / name).write_text(text)
    git(project.parent, "init", "-q", "-b", "main", str(project))
    git(project, "config", "user.email", "selftest@example.invalid")
    git(project, "config", "user.name", "selftest")
    for s in slugs:
        link(project, _T_CARD.format(s), f"analysis/structure/{s}")
    _t_save(project, "base", "data")
    return project


def _t_open(project: Path, s: str) -> Path:
    return open_draft(project, f"analysis/structure/{s}", "F01-x")


def _t_lock(project: Path, s: str, **kw) -> str:
    return lock(project, f"analysis/structure/{s}", **({"approved": True, "checks": ["true"], "waiver": "selftest", "run_id": f"r-{s}"} | kw))


def _t_refused(why: str, fn) -> None:
    try:
        fn()
    except Refused as e:
        assert why in str(e), (why, str(e))
    else:
        raise AssertionError(f"not refused: {why}")


def _t_has(bad: list[str], *parts: str) -> None:
    assert any(all(p in b for p in parts) for b in bad), (parts, bad)


def s_inputs(tmp: str) -> None:
    """Raw inputs: a path outside data/raw/ and analysis/, a malformed file, a sample with a figure and no inputs of its own; a changed input."""
    project, u = _t_project(tmp, "m"), "analysis/structure/m"
    wt = _t_open(project, "m")
    inputs = wt / u / "inputs.yaml"
    for text, why in (("raw_files: [/etc/hosts]\n", "relative path under data/raw/"), ("raw_files: [data/raw/../../x]\n", "written plainly"),
                      ("raw_files: [docs/rstack/README.md]\n", "under data/raw/ or analysis/"), ("raw_files: data/raw/m.txt\n", "is a list"),
                      ("raw_files: [\n", "not readable yaml"), ("inputs: [1]\n", "is a list of"), ("- a\n- list\n", "a mapping"),
                      ("raw_files: [data/raw/nope.txt]\n", "input not found"), ("raw_files: []\n", "no raw input is named for analysis/structure/m")):
        inputs.write_text(text)
        _t_save(wt, "inputs")
        _t_refused(why, lambda: _t_lock(project, "m"))
    inputs.write_text("raw_files: [data/raw/m.txt]\n")
    (wt / u / "samples/s1/figures").mkdir(parents=True)
    (wt / u / "samples/s1/figures/h.pdf").write_text("h")
    (wt / u / "figures.yaml").write_text("- name: fig-m\n  shows: a\n- name: h\n  shows: b\n")
    _t_save(wt, "a sample with a figure")
    _t_refused("no raw input is named for analysis/structure/m/samples/s1", lambda: _t_lock(project, "m"))  # the analysis's own inputs.yaml is not the sample's
    (wt / u / "samples/s1/inputs.yaml").write_text("raw_files: []\n")
    _t_save(wt, "empty inputs")
    _t_refused("no raw input is named for analysis/structure/m/samples/s1", lambda: _t_lock(project, "m"))
    (wt / u / "samples/s1/inputs.yaml").write_text("raw_files: [data/raw/m.txt]\n")
    _t_save(wt, "sample inputs")
    assert _t_lock(project, "m") == "r-m" and check(project) == [], check(project)
    raw = project / "data/raw/m.txt"
    raw.write_text("changed")
    _t_has(check(project), "data/raw/m.txt: differs from analysis/structure/m/lock.yaml")
    raw.unlink()
    _t_has(check(project), "data/raw/m.txt: is gone")
    git(project, "checkout", "-q", "--", "data/raw/m.txt")
    assert check(project) == []
    card_md = project / _T_CARD.format("m") / "README.md"
    text = card_md.read_text()
    card_md.write_text(text.replace("0.5 nm", "0.7 nm"))  # still inside its range, but not the card that was locked
    _t_has(check(project), "decision-frames/F01-x/results/m/README.md: differs from analysis/structure/m/lock.yaml")
    card_md.write_text(text.replace("`(yours)`", "the tip was worn, so this is smooth\n\nsecond paragraph\n"))  # the user's reading, after the lock
    assert check(project) == [], check(project)
    card_md.write_text(text)
    lock_yaml, held = project / u / "lock.yaml", (project / u / "lock.yaml").read_text()
    for broken, why in (("files: [\n", "not readable yaml"), ("files: [1]\n", "not a lock record")):
        lock_yaml.write_text(broken)
        _t_has(check(project), why)  # reported, not a traceback
    lock_yaml.write_text(held)
    (project / _T_CARD.format("extra")).mkdir()
    (project / _T_CARD.format("extra") / "README.md").write_text(text)
    link(project, _T_CARD.format("extra"), u)
    _t_has(check(project), "results/extra/README.md: says locked, but analysis/structure/m/lock.yaml does not list it")


def s_waiver(tmp: str) -> None:
    """--raw-waiver covers a sample with no inputs, and lock.yaml says so even when another sample names its raw file."""
    project, u = _t_project(tmp, "m"), "analysis/structure/m"
    wt = _t_open(project, "m")
    for sample in ("s1", "s2"):
        (wt / u / f"samples/{sample}/figures").mkdir(parents=True)
        (wt / u / f"samples/{sample}/figures/{sample}.pdf").write_text(sample)
    (wt / u / "samples/s1/inputs.yaml").write_text("raw_files: [data/raw/m.txt]\n")
    (wt / u / "figures.yaml").write_text("- name: fig-m\n  shows: a\n- name: s*\n  shows: b\n")
    _t_save(wt, "s1 names its raw file, s2 does not")
    _t_refused("no raw input is named for analysis/structure/m/samples/s2", lambda: _t_lock(project, "m"))
    assert _t_lock(project, "m", raw_waiver=" s2 is a blank, no raw file ") == "r-m"
    held = yaml.safe_load((project / u / "lock.yaml").read_text())
    assert held["inputs_waiver"] == "s2 is a blank, no raw file" and list(held["inputs"]) == ["data/raw/m.txt"], held


def s_atomic(tmp: str) -> None:
    """A failure while lock.yaml is written leaves the draft as it was, a first lock's untracked file included."""
    project, u = _t_project(tmp, "m"), "analysis/structure/m"
    wt = _t_open(project, "m")
    (wt / ".rstack/provenance").mkdir(parents=True)
    (wt / ".rstack/provenance/structure-m").write_text("a file where the snapshot folder goes")  # ignored by git, so the lock gets that far
    head = git(wt, "rev-parse", "HEAD")
    try:
        _t_lock(project, "m")
    except OSError:
        pass
    else:
        raise AssertionError("the snapshot could not be written, and the lock went on")
    assert not (wt / u / "lock.yaml").exists() and not git(wt, "status", "--porcelain") and git(wt, "rev-parse", "HEAD") == head


def s_review_card(tmp: str) -> None:
    """A result card is not hashed into the review: the user's reading and the card's own edits after the review do not make it stale."""
    project, u = _t_project(tmp, "m"), "analysis/structure/m"
    wt = _t_open(project, "m")
    (wt / u / "review.md").write_text("---\nblocking: 0\n---\n")
    _t_save(wt, "review")
    card_md = wt / _T_CARD.format("m") / "README.md"
    card_md.write_text(card_md.read_text().replace("0.5 nm", "0.6 nm"))
    _t_save(wt, "the card, after the review")
    assert _t_lock(project, "m", waiver=None, review=f"{u}/review.md") == "r-m" and check(project) == []


def s_foreign(tmp: str) -> None:
    """A draft cannot alter another locked analysis: a rename names its source; a lib file another lock hashes is named in the decisions note."""
    project = _t_project(tmp, "m", "n")
    wt_m, wt_n = _t_open(project, "m"), _t_open(project, "n")
    _t_lock(project, "n")
    git(wt_m, "merge", "-q", "--no-edit", "main")
    n_card = wt_m / _T_CARD.format("n") / "README.md"
    n_card.write_text(n_card.read_text().replace("0.5 nm", "0.9 nm"))  # a number n's lock hashed
    _t_save(wt_m, "a card that n locked, edited")
    _t_refused("a result card it locked", lambda: _t_lock(project, "m"))
    git(wt_m, "reset", "-q", "--hard", "HEAD~1")
    git(wt_m, "rm", "-q", "-r", f"{_T_CARD.format('n')}/figures")  # and its links removed
    _t_save(wt_m, "n's card unlinked")
    _t_refused(f"{_T_CARD.format('n')}/figures/fig-n.pdf", lambda: _t_lock(project, "m"))
    git(wt_m, "reset", "-q", "--hard", "HEAD~1")
    git(wt_m, "mv", "analysis/structure/n/figures/fig-n.pdf", "analysis/structure/m/figures/moved.pdf")
    _t_save(wt_m, "a locked analysis's figure, renamed into this one")
    _t_refused("analysis/structure/n/figures/fig-n.pdf", lambda: _t_lock(project, "m"))
    git(wt_m, "reset", "-q", "--hard", "HEAD~1")
    (wt_m / "analysis/lib/helper.py").write_text("X = 2\n")
    _t_save(wt_m, "lib changed")
    assert _t_lock(project, "m") == "r-m"
    assert "analysis/lib/helper.py is hashed by analysis/structure/n" in (project / "docs/rstack/decisions.tsv").read_text()
    _t_has(check(project), "analysis/lib/helper.py: differs from analysis/structure/n/lock.yaml")


def s_cards_shown(tmp: str) -> None:
    """A card shows only what a lock holds: no link into an analysis that is not locked, no copy (any case), no folder link, no locked card without links."""
    project, u, card_dir = _t_project(tmp, "m", "n"), "analysis/structure/m", _T_CARD.format("m")
    n_card = project / _T_CARD.format("n") / "README.md"
    n_card.write_text(n_card.read_text().replace("locked (r-n)", "`draft`"))  # n is not locked
    _t_save(project, "n is a draft")
    wt = _t_open(project, "m")
    good = git(wt, "rev-parse", "HEAD")
    link(wt, card_dir, "analysis/structure/n")
    _t_save(wt, "a link into n, which is not locked")
    _t_refused("links fig-n.pdf: its analysis is not locked", lambda: _t_lock(project, "m"))
    git(wt, "reset", "-q", "--hard", good)
    (wt / card_dir / "figures/copy.PDF").write_text("a copy")
    _t_save(wt, "an upper-case copy")
    _t_refused("holds a copy", lambda: _t_lock(project, "m"))
    git(wt, "reset", "-q", "--hard", good)
    (wt / card_dir / "figures/data.csv").write_text("a, b")
    _t_save(wt, "a file that is not a link")
    _t_refused("holds a copy", lambda: _t_lock(project, "m"))
    git(wt, "reset", "-q", "--hard", good)
    git(wt, "rm", "-q", "-r", f"{card_dir}/figures")
    (wt / card_dir / "figures").symlink_to("../../../../analysis/structure/m/figures")
    _t_save(wt, "figures/ is one link to a folder")
    _t_refused("one link to a folder", lambda: _t_lock(project, "m"))
    git(wt, "reset", "-q", "--hard", good)
    assert _t_lock(project, "m") == "r-m" and check(project) == []
    fig = project / card_dir / "figures"
    link(project, _T_CARD.format("m"), "analysis/structure/n")
    _t_has(check(project), "links fig-n.pdf: its analysis is not locked")
    (fig / "fig-n.pdf").unlink()
    (project / u / "figures/late.PDF").write_text("made after the lock")
    _t_has(check(project), "late.PDF: not in analysis/structure/m/lock.yaml")
    (project / u / "figures/late.PDF").unlink()
    (fig / "copy.PDF").write_text("a copy")
    _t_has(check(project), "copy.PDF: a copy")
    (fig / "copy.PDF").unlink()
    for f in fig.iterdir():
        f.unlink()
    _t_has(check(project), "says locked, and links no figure")
    git(project, "checkout", "-q", "--", card_dir)
    assert check(project) == [], check(project)


def s_records(tmp: str) -> None:
    """A lock leaves nothing half done: a reused run id, a dirty index, a check that writes bytecode; check() finds a missing record."""
    with tempfile.TemporaryDirectory() as tmp2:
        project, u = _t_project(tmp2, "m"), "analysis/structure/m"
        _t_open(project, "m")
        assert _t_lock(project, "m") == "r-m"
        wt = _t_open(project, "m")
        (wt / u / "figures/fig-m.pdf").write_text("m v2")
        _t_save(wt, "rerun")
        head = git(wt, "rev-parse", "HEAD")
        _t_refused("run_id r-m is already used", lambda: _t_lock(project, "m"))
        assert not git(wt, "status", "--porcelain") and git(wt, "rev-parse", "HEAD") == head, "a refused lock wrote into the draft"
        git(project, "worktree", "remove", "--force", str(wt))
        git(project, "branch", "-q", "-D", "draft/structure-m")
    project, u = _t_project(tmp, "m"), "analysis/structure/m"
    wt = _t_open(project, "m")
    (project / _T_INDEX).write_text((project / _T_INDEX).read_text() + "\n")  # an uncommitted edit of what the lock records into
    _t_refused("commit these first, the lock records into them", lambda: _t_lock(project, "m"))
    assert not (project / u / "lock.yaml").exists() and not (wt / u / "lock.yaml").exists() and not git(wt, "status", "--porcelain")
    assert not git(wt, "log", "-1", "--format=%s").startswith("lock:")
    git(project, "checkout", "-q", "--", _T_INDEX)
    (wt / u / "scripts/helper.py").write_text("Y = 2\n")
    _t_save(wt, "script")
    cache = "analysis/structure/m/scripts/__pycache__"  # the check makes bytecode itself, and proves it did, whatever this machine's python does
    bytecode = (f"env -u PYTHONDONTWRITEBYTECODE python3 -c \"import sys; sys.path.insert(0, 'analysis/structure/m/scripts'); import helper\""
                f" && mkdir -p {cache} && touch {cache}/x.pyc && test -f {cache}/x.pyc")
    assert _t_lock(project, "m", checks=[bytecode]) == "r-m" and not wt.exists() and check(project) == []
    log = project / "docs/rstack/decisions.tsv"
    kept = log.read_text()
    log.write_text(kept.splitlines()[0] + "\n")
    _t_has(check(project), "no `locked analysis/structure/m as r-m` row in docs/rstack/decisions.tsv")
    log.write_text(kept)
    index = project / _T_INDEX
    shown = index.read_text()
    index.write_text(shown.replace("locked (r-m) | locked", "`draft` | pending"))
    _t_has(check(project), "analysis.md: the row of results/m/ says")
    index.write_text(shown)
    assert check(project) == [], check(project)


def s_plugin_link(tmp: str) -> None:
    """A check that reaches the plugin or the project through a link is relative, not absolute."""
    root, wt = Path(tmp).resolve(), Path(tmp).resolve() / "wt"
    wt.mkdir()
    (root / "plug").symlink_to(HERE.parents[2])
    (root / "alias").symlink_to(wt)
    cmd = portable(f"python3 {root}/plug/skills/analysis-control/scripts/check_analysis_inputs.py {root}/alias/x.yaml --out={root}/alias/o", (wt, "."))
    assert cmd == "python3 <rstack>/skills/analysis-control/scripts/check_analysis_inputs.py x.yaml --out=o", cmd
    assert not ABSOLUTE.search(cmd) and ABSOLUTE.search(portable("sh /abs/dir/check.sh", (wt, ".")))


def s_paths(tmp: str) -> None:
    """`*` does not span `/`: a file deeper than a result card, or a review folder that is not the frame's, is not allowed or generated."""
    assert part_of("decision-frames/F/results/c/README.md", "results", 5) and not part_of("decision-frames/F/notes/results/c/x.md", "results", 5)
    assert generated("decision-frames/F/review/x.qmd") and not generated("decision-frames/F/slides/review/x.qmd")
    project, card_dir = _t_project(tmp, "m"), _T_CARD.format("m")
    for dest in (card_dir + "/figures", "decision-frames/F01-x"):
        _t_refused("result card folder", lambda: link(project, dest, "analysis/structure/m"))
    wt = _t_open(project, "m")
    (wt / "decision-frames/F01-x/notes/results/c").mkdir(parents=True)
    (wt / "decision-frames/F01-x/notes/results/c/x.md").write_text("a note")
    _t_save(wt, "a note that only looks like a result card")
    _t_refused("changes only its own analysis folder", lambda: _t_lock(project, "m"))
    git(wt, "reset", "-q", "--hard", "HEAD~1")
    (wt / "decision-frames/F01-x/slides/review").mkdir(parents=True)
    (wt / "decision-frames/F01-x/slides/review/x.qmd").write_text("not the frame's review deck")
    _t_refused("commit the draft first", lambda: _t_lock(project, "m"))


def s_discard(tmp: str) -> None:
    """discard refuses without flag/reason, when missing, or when tracked log.md is dirty; commits draft edits, removes only that
    draft, logs one dated line committing only log.md, stays recoverable from sha, and leaves a second open draft ready to lock."""
    project, u = _t_project(tmp, "m", "n"), "analysis/structure/m"
    m_card = project / _T_CARD.format("m") / "README.md"
    m_card.write_text(m_card.read_text().replace("locked (r-m)", "`draft`"))
    log_rel = "decision-frames/F01-x/log.md"
    log_path = project / log_rel
    log_path.write_text("# F01 log\n")
    git(project, "add", "--", log_rel, _T_CARD.format("m") + "/README.md")
    git(project, "commit", "-q", "-m", "add frame log and mark m draft")
    _t_refused("no open draft", lambda: discard(project, u, rejected=True, reason="gone"))
    wt_m, wt_n = _t_open(project, "m"), _t_open(project, "n")
    _t_refused("--rejected-by-user", lambda: discard(project, u, rejected=False, reason="bad fit"))
    _t_refused("--reason", lambda: discard(project, u, rejected=True, reason=""))
    _t_refused("--reason", lambda: discard(project, u, rejected=True, reason="   \n\t "))
    log_path.write_text("# F01 log\n- user edit\n")
    _t_refused(f"commit {log_rel} first", lambda: discard(project, u, rejected=True, reason="bad fit"))
    assert wt_m.is_dir() and git(project, "branch", "--list", "draft/structure-m"), "refused discard touched the draft"
    git(project, "checkout", "-q", "--", log_rel)

    (wt_m / u / "figures/fig-m.pdf").write_text("m uncommitted edit")
    (wt_m / u / "notes").mkdir()
    (wt_m / u / "notes/scratch.txt").write_text("untracked draft note")
    (wt_m / "decision-frames/F01-x/review").mkdir()
    (wt_m / "decision-frames/F01-x/review/slides.qmd").write_text("review build")
    (project / ".git/info/exclude").open("a").write("*.tmp\n")
    (wt_m / u / "notes.tmp").write_text("ignored note")
    (project / "other.txt").write_text("unstaged user edit")
    (project / "staged.txt").write_text("staged user edit")
    git(project, "add", "--", "staged.txt")

    _t_refused("is for analysis/structure/m", lambda: discard(project, "analysis/structure-m", rejected=True, reason="x"))
    git(wt_m, "checkout", "-q", "--detach")
    _t_refused("is not on draft/structure-m", lambda: discard(project, u, rejected=True, reason="x"))
    git(wt_m, "checkout", "-q", "draft/structure-m")
    hook = project / ".git/hooks/pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    _t_refused("nothing was removed", lambda: discard(project, u, rejected=True, reason="bad fit"))
    assert wt_m.is_dir() and (wt_m / u / "notes.tmp").is_file() and not git(project, "status", "--porcelain", "--", log_rel)
    hook.unlink()

    sha = discard(project, u, rejected=True, reason="wrong baseline\nrerun later")
    (aside,) = (wt_m.parent / "discarded").iterdir()
    assert (aside / u / "notes.tmp").read_text() == "ignored note"
    assert (aside / "decision-frames/F01-x/review/slides.qmd").read_text() == "review build"
    assert not wt_m.exists() and not git(project, "branch", "--list", "draft/structure-m")
    today = datetime.now().strftime("%Y-%m-%d")
    lines = log_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and today in lines[1] and u in lines[1] and sha in lines[1] and "wrong baseline rerun later" in lines[1], lines
    assert git(project, "show", "--name-only", "--format=", "HEAD") == log_rel
    assert not git(project, "status", "--porcelain", "--", log_rel)
    assert git(project, "diff", "--cached", "--name-only") == "staged.txt"
    assert (project / "other.txt").read_text() == "unstaged user edit"
    assert (project / u / "figures/fig-m.pdf").read_text() == "m v1"
    assert (project / _T_CARD.format("m") / "figures/fig-m.pdf").read_text() == "m v1"

    git(project, "branch", "recovered-m", sha)
    assert git(project, "show", f"recovered-m:{u}/figures/fig-m.pdf") == "m uncommitted edit"
    assert git(project, "show", f"recovered-m:{u}/notes/scratch.txt") == "untracked draft note"
    assert "decision-frames/F01-x/review/slides.qmd" not in git(project, "ls-tree", "-r", "--name-only", "recovered-m")

    assert wt_n.is_dir() and git(project, "branch", "--list", "draft/structure-n")
    git(project, "reset", "-q", "HEAD", "--", "staged.txt")  # unstage the user's test file so main can merge n
    (project / "staged.txt").unlink()
    (project / "other.txt").unlink()
    (wt_n / "analysis/structure/n/figures/fig-n.pdf").write_text("n v2")
    _t_save(wt_n, "n v2")
    assert _t_lock(project, "n") == "r-n" and check(project) == []

    with tempfile.TemporaryDirectory() as tmp2:
        p2 = _t_project(tmp2, "m")
        u2_wt = _t_open(p2, "m")
        (u2_wt / u / "figures/fig-m.pdf").write_text("draft edit")
        head_before = git(p2, "rev-parse", "HEAD")
        sha2 = discard(p2, u, rejected=True, reason="untracked log case")
        assert not u2_wt.exists() and (p2 / log_rel).is_file() and sha2 in (p2 / log_rel).read_text()
        assert git(p2, "rev-parse", "HEAD") == head_before
        assert git(p2, "status", "--porcelain", "--", log_rel).startswith("?? ")


def s_tag_and_dashboard(tmp: str) -> None:
    """Analysis lock creates annotated tag frame/F01-analysis/<slug>/v1 then v2, never moves v1, rebuilds dashboard, and warns without undoing lock when tag fails."""
    import io
    from contextlib import redirect_stderr

    project, u = _t_project(tmp, "m"), "analysis/structure/m"
    (project / ".gitignore").write_text((project / ".gitignore").read_text() + "\n".join(GENERATED) + "\n")
    (project / "decision-frames/frame.md").write_text("---\nframe: F00\n---\n# F00\n")
    (project / "decision-frames/F01-x/frame.md").write_text("---\nframe: F01\nstatus: active\n---\n# F01\n")
    _t_save(project, "add frame files and ignore generated dashboard")

    _t_open(project, "m")
    assert _t_lock(project, "m", run_id="r-m") == "r-m"
    tag1 = "frame/F01-analysis/structure-m/v1"
    sha1 = git(project, "rev-list", "-n", "1", tag1)
    assert git(project, "cat-file", "-t", tag1) == "tag"
    assert sha1 == git(project, "rev-parse", "HEAD")
    assert git(project, "show", "-s", "--format=%s", sha1) == f"record: {u} r-m"
    assert (project / "dashboard/rstack.html").is_file()
    assert (project / "dashboard/views/decision-frames.html").is_file()
    assert check(project) == [], check(project)

    # second lock (v2): dashboard files do not block lock, v1 never moves
    wt = _t_open(project, "m")
    (wt / u / "figures/fig-m.pdf").write_text("m v2")
    card_md = wt / _T_CARD.format("m") / "README.md"
    card_md.write_text(card_md.read_text().replace("locked (r-m)", "locked (r-m-v2)"))
    _t_save(wt, "rerun m v2")
    assert _t_lock(project, "m", run_id="r-m-v2") == "r-m-v2"
    tag2 = "frame/F01-analysis/structure-m/v2"
    sha2 = git(project, "rev-list", "-n", "1", tag2)
    assert git(project, "cat-file", "-t", tag2) == "tag"
    assert git(project, "rev-list", "-n", "1", tag1) == sha1
    assert sha2 == git(project, "rev-parse", "HEAD") != sha1
    assert check(project) == [], check(project)

    # third lock with tag failure: lock and records stay intact, stderr gives manual tag command
    wt = _t_open(project, "m")
    (wt / u / "figures/fig-m.pdf").write_text("m v3")
    card_md = wt / _T_CARD.format("m") / "README.md"
    card_md.write_text(card_md.read_text().replace("locked (r-m-v2)", "locked (r-m-v3)"))
    _t_save(wt, "rerun m v3")
    packed = project / ".git/packed-refs"
    if packed.is_file():
        packed.unlink()
    for t in (tag1, tag2):
        (project / f".git/refs/tags/{t}").unlink(missing_ok=True)
    shutil.rmtree(project / ".git/refs/tags/frame", ignore_errors=True)
    (project / ".git/refs/tags/frame").write_text("block tag creation")
    buf = io.StringIO()
    with redirect_stderr(buf):
        assert _t_lock(project, "m", run_id="r-m-v3") == "r-m-v3"
    err = buf.getvalue()
    assert "tag failed" in err and "git -C" in err and "tag -a frame/F01-analysis/structure-m/v1" in err, err
    assert not wt.exists() and not git(project, "branch", "--list", "draft/structure-m")
    assert check(project) == [], check(project)
    assert "locked analysis/structure/m as r-m-v3" in (project / "docs/rstack/decisions.tsv").read_text()
    assert "locked (r-m-v3)" in (project / _T_INDEX).read_text()

    (project / u / "judgements.yaml").write_text("r1-c1: {all: Short}\n")  # the user's calls are locked with the result
    (project / u / "samples/s1").mkdir(parents=True)
    (project / u / "samples/s1/device.yaml").write_text("configuration: single\n")
    (project / ".git/refs/tags/frame").unlink()
    _t_save(project, "judgements and config")
    assert {f"{u}/judgements.yaml", f"{u}/samples/s1/device.yaml"} <= set(unit_files(project, u))
    assert check(project), "a judgement added after the lock must be reported"


def s_approve(tmp: str) -> None:
    """approve merges into main (--no-ff), keeps the draft open, writes no lock.yaml, tags <figure-key>/v<N> (with sample prefix),
    allows v2 on change, a second figure at v1, then lock and check are clean; discard after approve keeps approved files and tags;
    every contract refusal is enforced."""
    project, u = _t_project(tmp, "m", "n"), "analysis/structure/m"
    m_card = project / _T_CARD.format("m") / "README.md"
    m_card.write_text(m_card.read_text().replace("locked (r-m)", "`draft`"))
    n_card = project / _T_CARD.format("n") / "README.md"
    n_card.write_text(n_card.read_text().replace("locked (r-n)", "`draft`"))
    log_rel = "decision-frames/F01-x/log.md"
    (project / log_rel).write_text("# F01 log\n")
    (project / f"{u}/figures/fig-b.pdf").write_text("b v1")
    (project / f"{u}/samples/s1/figures").mkdir(parents=True)
    (project / f"{u}/samples/s1/figures/fig-s.pdf").write_text("s v1")
    (project / f"{u}/samples/s1/inputs.yaml").write_text("raw_files: [data/raw/m.txt]\n")
    (project / f"{u}/figures.yaml").write_text("- name: fig-m\n  shows: first\n- name: fig-b\n  shows: second\n- name: fig-s\n  shows: sample\n")
    git(project, "add", "--", log_rel, _T_CARD.format("m") + "/README.md", _T_CARD.format("n") + "/README.md", f"{u}/figures/fig-b.pdf",
        f"{u}/samples/s1/figures/fig-s.pdf", f"{u}/samples/s1/inputs.yaml", f"{u}/figures.yaml")
    git(project, "commit", "-q", "-m", "prepare approve test")

    # Refusal: no open draft
    _t_refused("no open draft", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    wt = _t_open(project, "m")
    raw_sha = sha256(project / "data/raw/m.txt")

    # Refusals before modifying draft
    _t_refused("--approved-by-user", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=False))
    _t_refused("at least one --figure", lambda: approve(project, u, figures=[], approved=True))
    _t_refused("figure missing", lambda: approve(project, u, figures=["figures/nope.pdf"], approved=True))
    _t_refused("no `..`, no leading `/`", lambda: approve(project, u, figures=["../m/figures/fig-m.pdf"], approved=True))
    _t_refused("inside figures/", lambda: approve(project, u, figures=["scripts/helper.py"], approved=True))

    # Refusal: uncommitted draft
    (wt / u / "figures/fig-m.pdf").write_text("uncommitted")
    _t_refused("commit the draft first", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    git(wt, "checkout", "-q", "--", f"{u}/figures/fig-m.pdf")

    # Refusal: draft changes data/raw/
    (wt / "data/raw/bad.txt").write_text("raw")
    git(wt, "add", "-f", "data/raw/bad.txt")
    git(wt, "commit", "-q", "-m", "raw in draft")
    _t_refused("changes data/raw", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Refusal: draft changes another analysis
    (wt / "analysis/structure/n/figures/fig-n.pdf").write_text("touched n")
    _t_save(wt, "touch n")
    _t_refused("changes only its own analysis folder", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Refusal: draft changes shared file (analysis.md)
    (wt / _T_INDEX).write_text((wt / _T_INDEX).read_text() + "| bad | bad | bad |\n")
    _t_save(wt, "touch index")
    _t_refused("changes only its own analysis folder", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Refusal: figure not declared in figures.yaml
    (wt / u / "figures/undeclared.pdf").write_text("u")
    _t_save(wt, "undeclared")
    _t_refused("not in figures.yaml", lambda: approve(project, u, figures=["figures/undeclared.pdf"], approved=True))
    git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Refusal: inputs.yaml names no raw file
    (wt / u / "inputs.yaml").write_text("raw_files: []\n")
    _t_save(wt, "empty inputs")
    _t_refused("no raw input is named", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Refusal: <unit>/scripts/ holds no committed file
    git(wt, "rm", "-q", f"{u}/scripts/helper.py")
    git(wt, "commit", "-q", "-m", "drop script")
    _t_refused("scripts/ holds no committed file", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Refusal: merge conflict (main changes same file)
    (wt / u / "figures/fig-m.pdf").write_text("draft conflict")
    _t_save(wt, "draft edit")
    (project / u / "figures/fig-m.pdf").write_text("main conflict")
    _t_save(project, "main edit")
    _t_refused("merge main into the draft", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    git(project, "reset", "-q", "--hard", "HEAD~1")
    git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Refusal: another changed figure is not named (approving one must not carry the rest onto main)
    (wt / u / "figures/fig-m.pdf").write_text("m draft")
    (wt / u / "figures/fig-b.pdf").write_text("b draft")
    _t_save(wt, "two figures")
    _t_refused("has not approved", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    assert (project / u / "figures/fig-b.pdf").read_text() == "b v1"
    git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Refusal: a changed card claims a lock
    m_wt_card = wt / _T_CARD.format("m") / "README.md"
    m_wt_card.write_text(m_wt_card.read_text().replace("`draft`", "locked (r-x)"))
    _t_save(wt, "card says locked")
    _t_refused("only `lock` can say that", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Refusal: a half-finished merge in the main folder is left alone
    (project / ".git/MERGE_HEAD").write_text(git(project, "rev-parse", "HEAD") + "\n")
    _t_refused("MERGE_HEAD", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
    assert (project / ".git/MERGE_HEAD").is_file()
    (project / ".git/MERGE_HEAD").unlink()

    # Happy path: approve fig-m (v1) + sample figure fig-s (s1__fig-s v1)
    (wt / u / "figures/fig-m.pdf").write_text("m approved v1")
    _t_save(wt, "m v1 ready")
    tags1 = approve(project, u, figures=["figures/fig-m.pdf", "samples/s1/figures/fig-s.pdf"], approved=True, note="looks clean")
    assert tags1 == ["frame/F01-analysis/structure-m/fig-m/v1", "frame/F01-analysis/structure-m/s1__fig-s/v1"], tags1
    assert wt.is_dir() and git(project, "branch", "--list", "draft/structure-m"), "approve must keep draft open"
    assert not (project / u / "lock.yaml").exists() and not (wt / u / "lock.yaml").exists(), "approve must write no lock.yaml"
    assert (project / u / "figures/fig-m.pdf").read_text() == "m approved v1"
    m_sha1 = sha256(project / u / "figures/fig-m.pdf")
    msg1 = git(project, "tag", "-l", "--format=%(contents)", tags1[0])
    assert m_sha1 in msg1 and f"data/raw/m.txt: {raw_sha}" in msg1 and "note: looks clean" in msg1, msg1
    assert git(project, "cat-file", "-t", tags1[0]) == "tag"
    assert check(project) == [], check(project)

    # Approve fig-m again after a change (v2), v1 does not move
    tag1_commit = git(project, "rev-list", "-n", "1", tags1[0])
    (wt / u / "figures/fig-m.pdf").write_text("m approved v2")
    _t_save(wt, "m v2 ready")
    tags2 = approve(project, u, figures=["figures/fig-m.pdf"], approved=True, note="rescaled")
    assert tags2 == ["frame/F01-analysis/structure-m/fig-m/v2"], tags2
    assert git(project, "rev-list", "-n", "1", tags1[0]) == tag1_commit
    m_sha2 = sha256(project / u / "figures/fig-m.pdf")
    msg2 = git(project, "tag", "-l", "--format=%(contents)", tags2[0])
    assert m_sha2 in msg2 and f"data/raw/m.txt: {raw_sha}" in msg2 and "note: rescaled" in msg2, msg2
    assert check(project) == [], check(project)

    # The same bytes again keep their version
    assert approve(project, u, figures=["figures/fig-m.pdf"], approved=True) == tags2

    # Edited judgements, group specs or lib code do not ride along with an unchanged figure
    for edited in (f"{u}/judgements.yaml", f"{u}/groups.yaml", "analysis/lib/helper.py"):
        (wt / edited).parent.mkdir(parents=True, exist_ok=True)
        (wt / edited).write_text("x: 1\n")
        _t_save(wt, "changed, figure not redrawn")
        _t_refused("no named figure changed", lambda: approve(project, u, figures=["figures/fig-m.pdf"], approved=True))
        git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Once figures are approved one by one, lock takes no new one
    (wt / u / "figures/fig-b.pdf").write_text("b unapproved")
    _t_save(wt, "b changed")
    _t_refused("approved one by one", lambda: _t_lock(project, "m"))
    git(wt, "reset", "-q", "--hard", "HEAD~1")

    # Approve a second figure (fig-b -> v1) with no new commit
    tags3 = approve(project, u, figures=["figures/fig-b.pdf"], approved=True)
    assert tags3 == ["frame/F01-analysis/structure-m/fig-b/v1"], tags3
    assert check(project) == [], check(project)

    # A renamed figure is approved under its new name
    link(wt, _T_CARD.format("m"), u)
    _t_save(wt, "link b")
    approve(project, u, figures=["figures/fig-b.pdf"], approved=True)
    git(wt, "mv", f"{u}/figures/fig-b.pdf", f"{u}/figures/fig-b2.pdf")
    (wt / u / "figures.yaml").write_text((wt / u / "figures.yaml").read_text().replace("fig-b", "fig-b2"))
    link(wt, _T_CARD.format("m"), u)
    _t_save(wt, "rename b")
    assert approve(project, u, figures=["figures/fig-b2.pdf"], approved=True) == ["frame/F01-analysis/structure-m/fig-b2/v1"]

    # Lock still succeeds afterwards, gets v1 for the analysis lock, and check is clean
    card_md = wt / _T_CARD.format("m") / "README.md"
    card_md.write_text(card_md.read_text().replace("`draft`", "locked (r-m)"))
    link(wt, _T_CARD.format("m"), u)
    _t_save(wt, "ready to lock")
    assert _t_lock(project, "m") == "r-m" and not wt.exists() and check(project) == [], check(project)
    assert git(project, "tag", "--list", "frame/F01-analysis/structure-m/v1") == "frame/F01-analysis/structure-m/v1"
    assert git(project, "rev-list", "-n", "1", tags1[0]) == tag1_commit

    # Discard after approve keeps approved files and tags and still records the rejection
    with tempfile.TemporaryDirectory() as tmp2:
        p2 = _t_project(tmp2, "m")
        (p2 / log_rel).write_text("# F01 log\n")
        c2 = p2 / _T_CARD.format("m") / "README.md"
        c2.write_text(c2.read_text().replace("locked (r-m)", "`draft`"))
        git(p2, "add", "--", log_rel, _T_CARD.format("m") + "/README.md")
        git(p2, "commit", "-q", "-m", "add log")
        wt2 = _t_open(p2, "m")
        (wt2 / u / "figures/fig-m.pdf").write_text("approved before discard")
        _t_save(wt2, "approve me")
        t_app = approve(p2, u, figures=["figures/fig-m.pdf"], approved=True, note="kept")
        t_commit = git(p2, "rev-list", "-n", "1", t_app[0])
        (wt2 / u / "figures/fig-m.pdf").write_text("rejected v2")
        sha_disc = discard(p2, u, rejected=True, reason="bad rerun")
        assert not wt2.exists() and not git(p2, "branch", "--list", "draft/structure-m")
        assert (p2 / u / "figures/fig-m.pdf").read_text() == "approved before discard"
        assert git(p2, "rev-list", "-n", "1", t_app[0]) == t_commit
        assert sha_disc in (p2 / log_rel).read_text() and "bad rerun" in (p2 / log_rel).read_text()
        assert check(p2) == [], check(p2)


def s_failed_source(tmp: str) -> None:
    """An analysis built on a number locked with a failed check is itself marked, and record needs a lock."""
    project = _t_project(tmp, "a", "b")
    _t_refused("has no lock of run", lambda: record(project, "analysis/structure/a", "r-a"))
    card_a = project / _T_CARD.format("a") / "README.md"
    card_a.write_text(card_a.read_text().replace("| 0.5 nm | [0, 1] | pass |", "| 1.5 nm | [0, 1] | fail: film cracked |"))
    (project / "analysis/structure/b/inputs.yaml").write_text("raw_files: [data/raw/b.txt]\nsources: [{path: analysis/structure/a/figures.yaml}]\n")
    _t_save(project, "a fails, b reads a")
    wt = _t_open(project, "a")
    (wt / "analysis/structure/a/figures/fig-a.pdf").write_text("a v2")
    _t_save(wt, "a v2")
    _t_lock(project, "a", accept_failed=True)
    wt = _t_open(project, "b")
    (wt / "analysis/structure/b/figures/fig-b.pdf").write_text("b v2")
    _t_save(wt, "b v2")
    _t_refused("need --accept-failed", lambda: _t_lock(project, "b"))
    _t_lock(project, "b", accept_failed=True)
    held = load_yaml(project / "analysis/structure/b/lock.yaml", "lock")["failed_checks"]
    assert [r["source"] for r in held] == ["analysis/structure/a"] and check(project) == [], (held, check(project))


def s_analysis_tasks(tmp: str) -> None:
    """When the owning frame has tasks.md, lock refuses a missing '## Analysis: <unit>' section or any unticked task other than Lock."""
    project = _t_project(tmp, "m")
    tasks = project / "decision-frames/F01-x/tasks.md"
    wt = _t_open(project, "m")
    (wt / "analysis/structure/m/figures/fig-m.pdf").write_text("m v2")
    _t_save(wt, "m v2")

    # fenced heading does not count as the section
    tasks.write_text("# F01 tasks\n\n```\n## Analysis: structure/m\n- [x] fake\n```\n")
    _t_refused("has no section '## Analysis: structure/m'", lambda: _t_lock(project, "m"))

    # missing section
    tasks.write_text("# F01 tasks\n\n## Analysis: other/x\n\n- [ ] other task | Evidence:\n")
    _t_refused("has no section '## Analysis: structure/m'", lambda: _t_lock(project, "m"))

    # unticked line (including under a checkpoint subheading)
    tasks.write_text(
        "# F01 tasks\n\n## Analysis: structure/m\n\n"
        "- [x] Observations saved | Evidence: log.md\n"
        "### Checkpoint 1: read check\n"
        "- [ ] `fig-m` approved (user) | Evidence:\n"
        "- [ ] Lock (user)\n"
    )
    _t_refused("unticked task", lambda: _t_lock(project, "m"))

    # a ticked section without the fixed lines, or with a box that cannot be read, is refused
    head = "# F01 tasks\n\n## Analysis: structure/m\n\n"
    comp = "- [x] What you see at checkpoint 1, saved (user) | Evidence: log\n- [x] Internal comparison (user) | Evidence: ex1\n- [x] External comparison (user) | Evidence: none found\n"
    rest = "- [x] Checks run | Evidence: card\n- [x] Independent review | Evidence: r\n- [x] You have read the results (user) | Evidence: ok\n"
    for bad, why in (("", "lacks the task"), ("- [ ] Lock (user)\n", "lacks the task"), (comp + rest, "<figure-key> approved"),
                     ("- [x] `fig-m` approved (user) | Evidence: tag\n" + rest, "what you see"),
                     ("- [x] `fig-m` approved (user) | Evidence: tag\n- [x] What you see at checkpoint 1, saved (user) | Evidence: log\n" + rest, "internal comparison"),
                     ("- [x] `fig-m` approved (user) | Evidence: tag\n- [x] What you see at checkpoint 1, saved (user) | Evidence: log\n- [x] Internal comparison (user) | Evidence: ex1\n" + rest, "external comparison"),
                     ("- [x] `fig-m` approved (user) | Evidence: tag\n" + comp + rest + "- [] `fig-n` approved\n", "unticked task"),
                     ("- [x] `fig-m` approved (user) | Evidence: tag\n" + comp + rest + "- [-] not good\n", "unticked task")):
        tasks.write_text(head + bad)
        _t_refused(why, lambda: _t_lock(project, "m"))

    # verify the exact template block in frame-analysis.md satisfies check_analysis_tasks
    fa_text = (HERE.parents[1] / "frame-mode/playbooks/frame-analysis.md").read_text(encoding="utf-8")
    m_blk = re.search(r"```markdown\n(## Analysis: <layer>/<method>\n.*?)```", fa_text, re.S)
    assert m_blk, "missing ## Analysis template block in frame-analysis.md"
    fa_section = m_blk.group(1).replace("<layer>/<method>", "structure/m")
    fa_ticked = "\n".join(
        ln if "Lock (user)" in ln else TASK_RE.sub(lambda x: f"{x.group(1)}x{x.group(3)}{x.group(4)} ev", ln)
        for ln in fa_section.splitlines()
    ) + "\n"
    tasks.write_text("# F01 tasks\n\n" + fa_ticked)
    assert check_analysis_tasks(project, "F01-x", "analysis/structure/m") is True

    # card with TODO in ## 4. Comparisons is refused when tasks.md exists
    card_md = wt / _T_CARD.format("m") / "README.md"
    orig_card = card_md.read_text()
    card_md.write_text(orig_card + "\n## 4. Comparisons\n\n- **Internal comparison:** `TODO` (A vs B)\n- **External comparison:** none found\n")
    _t_save(wt, "todo comparison")
    _t_refused("Comparisons", lambda: _t_lock(project, "m"))
    card_md.write_text(orig_card + "\n## 4. Comparisons\n\n- **Internal comparison:** ex1 vs ex2\n- **External comparison:** none found (searched qmd)\n")
    _t_save(wt, "filled comparisons")

    # all ticked except Lock (other section's unticked task must not block)
    tasks.write_text(
        "# F01 tasks\n\n## Analysis: structure/m\n\n"
        "- [x] Observations saved | Evidence: log.md\n"
        "### Checkpoint 1: read check\n"
        "- [x] `fig-m` approved (user) | Evidence: tag\n" + comp + rest +
        "- [ ] Lock (user)\n"
        "\n## Analysis: other/x\n\n"
        "- [ ] other task | Evidence:\n"
    )
    assert _t_lock(project, "m") == "r-m" and check(project) == [], check(project)


def s_failed_checks(tmp: str) -> None:
    """Acknowledged failures (`fail: <reason>`) are refused without --accept-failed, recorded in lock.yaml/index/decisions.tsv with it, and pass check()."""
    import io
    from contextlib import redirect_stdout

    project, u = _t_project(tmp, "m"), "analysis/structure/m"
    wt = _t_open(project, "m")
    card_md = wt / _T_CARD.format("m") / "README.md"
    base_card = card_md.read_text()

    # bare fail and inside-range fail are refused even with --accept-failed
    card_md.write_text(base_card.replace("0.5 nm | [0, 1] | pass", "1.5 nm | [0, 1] | fail"))
    _t_save(wt, "bare fail")
    _t_refused("outside [0, 1]", lambda: _t_lock(project, "m", accept_failed=True))
    card_md.write_text(base_card.replace("0.5 nm | [0, 1] | pass", "0.5 nm | [0, 1] | fail: not right"))
    _t_save(wt, "inside range fail")
    _t_refused("Pass? says", lambda: _t_lock(project, "m", accept_failed=True))

    # acknowledged numeric failure + word mismatch: refused without --accept-failed
    card_md.write_text(
        base_card.replace(
            "| rms | 0.5 nm | [0, 1] | pass |",
            "| rms | 1.5 nm | [0, 1] | fail: film cracked |\n| units | mismatch | match | fail: tip drift |",
        )
    )
    _t_save(wt, "ack failed")
    _t_refused("--accept-failed", lambda: _t_lock(project, "m"))

    buf = io.StringIO()
    with redirect_stdout(buf):
        assert _t_lock(project, "m", accept_failed=True) == "r-m"
    out = buf.getvalue()
    assert "rms" in out and "film cracked" in out and "units" in out and "tip drift" in out, out

    held = yaml.safe_load((project / u / "lock.yaml").read_text())
    assert len(held["failed_checks"]) == 2 and held["failed_checks"][0]["reason"] == "film cracked", held
    idx_text = (project / _T_INDEX).read_text()
    assert "locked (r-m) | locked (failed check)" in idx_text, idx_text
    tsv_text = (project / "docs/rstack/decisions.tsv").read_text()
    assert "locked (failed check)" in tsv_text and "rms" in tsv_text, tsv_text
    assert check(project) == [], check(project)

    # dropping the failed-check mark from analysis.md or decisions.tsv is caught by check()
    (project / _T_INDEX).write_text(idx_text.replace("locked (failed check)", "locked"))
    _t_has(check(project), "locked (failed check)")
    (project / _T_INDEX).write_text(idx_text)
    (project / "docs/rstack/decisions.tsv").write_text(tsv_text.replace("locked (failed check)", "locked"))
    _t_has(check(project), "not marked `locked (failed check)`")
    (project / "docs/rstack/decisions.tsv").write_text(tsv_text)
    assert check(project) == [], check(project)


SCENARIOS = (s_inputs, s_waiver, s_atomic, s_review_card, s_foreign, s_cards_shown, s_records, s_plugin_link, s_paths, s_discard, s_tag_and_dashboard, s_approve, s_analysis_tasks, s_failed_checks, s_failed_source)


def selftest_more() -> None:
    for scenario in SCENARIOS:
        with tempfile.TemporaryDirectory() as tmp:
            scenario(tmp)


def selftest() -> None:
    """Known answers: a good draft locks; each broken one is refused; a later edit is reported."""
    import tempfile

    def refused(why: str, **kw) -> None:
        u = kw.pop("unit", unit)
        args = {"approved": True, "checks": ["true"], "waiver": "selftest", "run_id": "r2" if u == unit2 else "r1"} | kw
        try:
            lock(project, u, **args)
        except Refused as e:
            assert why in str(e), (why, str(e))
        else:
            raise AssertionError(f"lock was not refused: {why}")

    def commit(root: Path, msg: str) -> None:
        git(root, "add", "-A", "--", "analysis", "decision-frames", "docs", ".gitignore", ":(exclude,glob)decision-frames/*/review/**")
        git(root, "commit", "-q", "-m", msg)

    spec = importlib.util.spec_from_file_location("rstack_init", HERE.parent.parent / "research-mode/scripts/init_project.py")
    init = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(init)
    assert list(GENERATED) == init.GENERATED, "init_project.py ignores what draft.py lets a draft rebuild"
    with tempfile.TemporaryDirectory() as tmp:  # link: a flat analysis and a per-sample one
        root, card_dir = Path(tmp).resolve(), "decision-frames/F01-x/results/c"
        for f in ("analysis/s/m/figures/f.pdf", "analysis/s/m/samples/a.1/figures/f.pdf", "analysis/s/m/samples/a.1/figures/f_data/x.csv",
                  "analysis/s/m/samples/b.2/figures/g.pdf", "analysis/s/m/samples/b.2/figures/notes.txt"):
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).write_text(f)
        (root / card_dir).mkdir(parents=True)
        assert link(root, card_dir, "analysis/s/m") == ["a.1__f.pdf", "b.2__g.pdf", "f.pdf"]
        assert link(root, card_dir, "analysis/s/m") == ["a.1__f.pdf", "b.2__g.pdf", "f.pdf"], "linking twice must not fail"
        made = root / card_dir / "figures/a.1__f.pdf"
        assert made.is_symlink() and made.readlink().as_posix() == "../../../../../analysis/s/m/samples/a.1/figures/f.pdf", made.readlink()
        assert made.read_text() == "analysis/s/m/samples/a.1/figures/f.pdf" and not bad_links(root)
        (root / card_dir / "figures/f.pdf").unlink()
        (root / card_dir / "figures/f.pdf").write_text("a copy")
        for bad, why in ((lambda: link(root, card_dir, "analysis/s/m"), "not a link"), (lambda: link(root, "analysis/s", "analysis/s/m"), "result card folder"),
                         (lambda: link(root, card_dir, "analysis/s/m/samples/b.2/figures"), "no PDF")):
            try:
                bad()
            except Refused as e:
                assert why in str(e), (why, e)
            else:
                raise AssertionError(f"link was not refused: {why}")
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp).resolve() / "p"
        unit, fig = "analysis/structure/m", "analysis/structure/m/figures/f.pdf"
        unit2, fig2 = "analysis/structure/n", "analysis/structure/n/figures/g.pdf"  # a second analysis, drafted in parallel
        index = "decision-frames/F01-x/analysis.md"
        card_c, card_d = "decision-frames/F01-x/results/c/README.md", "decision-frames/F01-x/results/d/README.md"
        gate = "\n## 2. Verification gate\n\n| Metric | Measured | Accepted range | Pass? |\n|---|---|---|---|\n| rms | 0.5 nm | [0, 1] | pass |\n"
        for name, text in {"docs/rstack/README.md": "project", fig: "v1", card_c: "- **Provenance:** locked (r1)\n" + gate, "data/raw/d/a.txt": "raw",
                           fig2: "w1", card_d: "- **Provenance:** locked (r2)\n" + gate, "data/raw/d/b.txt": "raw b",
                           f"{unit2}/inputs.yaml": "raw_files: [data/raw/d/b.txt]\n", f"{unit2}/figures.yaml": "- name: g\n  shows: second figure\n",
                           "dashboard/rstack.html": "built", index: "## Result index\n\n| Result card | Provenance | Status |\n|---|---|---|\n| [results/c/](results/c/README.md) | `draft` | pending |\n",
                           f"{unit}/inputs.yaml": "raw_files: [data/raw/d/a.txt]\n",
                           f"{unit}/figures.yaml": "- name: f\n  shows: test figure\n", ".gitignore": "*.ignored.pdf\n"}.items():
            (project / name).parent.mkdir(parents=True, exist_ok=True)
            (project / name).write_text(text)
        link(project, "decision-frames/F01-x/results/c", unit)
        link(project, "decision-frames/F01-x/results/d", unit2)
        git(project.parent, "init", "-q", "-b", "main", str(project))
        git(project, "config", "user.email", "selftest@example.invalid")
        git(project, "config", "user.name", "selftest")
        try:
            open_draft(project, unit, "F01-x")
        except Refused as e:
            assert "commit these first" in str(e) or "HEAD" in str(e), e
        else:
            raise AssertionError("open accepted uncommitted files")
        git(project, "add", "dashboard")  # a project that tracked its generated dashboard before init began ignoring it
        (project / "data/raw/old.txt").write_text("tracked raw")
        (project / "data/raw/my run.txt").write_text("untracked, with a space")  # some raw files are in git, some are not
        git(project, "add", "data/raw/old.txt")
        commit(project, "base")
        linked = project / "decision-frames/F01-x/results/c/figures/f.pdf"
        assert "not locked" in locked_problem(linked, project)

        wt = open_draft(project, unit, "F01-x")
        wt2 = open_draft(project, unit2, "F01-x")
        assert (wt / "data/raw/d/a.txt").read_text() == "raw", "raw file not linked"
        (wt / fig).write_text("v2")
        (wt / "dashboard/rstack.html").write_text("rebuilt in the draft")  # a tracked file, modified
        (wt / "dashboard/views").mkdir(parents=True)
        (wt / "dashboard/views/decision-frames.html").write_text("built by frames.py in the draft")  # must not block the lock
        (wt / "decision-frames/F01-x/review").mkdir()
        (wt / "decision-frames/F01-x/review/slides.qmd").write_text("a review deck, never committed")  # nor must this
        assert linked.read_text() == "v1", "the main folder changed during the draft"
        refused("commit the draft first")
        commit(wt, "v2")
        refused("approved-by-user", approved=False)
        refused("no checks", checks=[])
        refused("check failed", checks=["false"])
        refused("absolute path", checks=["/abs/dir/check.sh --flag"])
        refused("no critic review", waiver=None)
        (wt / unit / "review.md").write_text("---\nblocking: 1\n---\n")
        commit(wt, "review")
        refused("blocking: 0", waiver=None, review=f"{unit}/review.md")
        (wt / unit / "review.md").write_text("---\nblocking: 0\n---\n")
        commit(wt, "review ok")
        (wt / unit / "review.md").write_text("---\nblocking: false\n---\n")
        commit(wt, "review bool")
        refused("blocking: 0", waiver=None, review=f"{unit}/review.md")
        (wt / unit / "review.md").write_text("---\nblocking: 0\n---\nagain\n")
        commit(wt, "review ok again")
        (wt / unit / "inputs.yaml").write_text("raw_files: [data/raw/d/a.txt]\n# changed\n")
        commit(wt, "inputs after review")
        refused("older than", waiver=None, review=f"{unit}/review.md")
        (wt / card_c).write_text("- **Provenance:** locked (zzz)\n" + gate)
        commit(wt, "card cites another run")
        refused("Provenance must say `locked (r1)`")
        (wt / card_c).write_text("- **Provenance:** locked (r1)\n" + gate.replace("0.5 nm", "1.5 nm"))
        commit(wt, "card value outside its range")
        refused("outside [0, 1]")
        (wt / card_c).write_text("- **Provenance:** locked (r1)\n" + gate)
        git(wt, "rm", "-q", "-r", "decision-frames/F01-x/results/c/figures")
        commit(wt, "card links nothing")
        refused("no result card links")
        git(wt, "checkout", "-q", "HEAD~1", "--", "decision-frames/F01-x/results/c/figures")
        commit(wt, "card fixed")
        (wt2 / fig2).write_text("w2")
        (wt2 / index).write_text((wt2 / index).read_text() + "| row written in the draft |\n")  # shared: the second lock would conflict with the first
        commit(wt2, "second analysis, and a shared file")
        refused("changes only its own analysis folder", unit=unit2)
        git(wt2, "checkout", "-q", "main", "--", index)
        git(wt2, "rm", "-q", f"{unit2}/inputs.yaml")
        commit(wt2, "shared file restored, and no inputs.yaml")
        refused("no raw input is named", unit=unit2)
        (wt / "analysis/other").mkdir()
        (wt / "analysis/other/lock.yaml").write_text("files: {}\n")
        commit(wt, "another locked analysis")
        refused("another locked analysis")
        git(wt, "rm", "-q", "-r", "analysis/other")
        git(wt, "commit", "-q", "-m", "drop other")
        (wt / "decision-frames/F01-x/results/c/copy.pdf").write_text("copy")
        commit(wt, "copy in results")
        refused("holds a copy")
        git(wt, "rm", "-q", "decision-frames/F01-x/results/c/copy.pdf")
        git(wt, "commit", "-q", "-m", "drop copy")
        (wt / fig).write_text("v3")
        commit(wt, "after review")
        refused("older than", waiver=None, review=f"{unit}/review.md")
        (wt / unit / "figures/x.ignored.pdf").write_text("x")
        refused("not in git")
        (wt / unit / "figures/x.ignored.pdf").unlink()
        (wt / "decision-frames/F01-x/results/c/abs").symlink_to(wt / unit / "figures")
        commit(wt, "absolute link")
        refused("must be relative")
        git(wt, "rm", "-q", "decision-frames/F01-x/results/c/abs")
        git(wt, "commit", "-q", "-m", "drop link")
        (wt / "data/raw/new.txt").write_text("x")
        git(wt, "add", "-f", "data/raw/new.txt")
        git(wt, "commit", "-q", "-m", "raw on a draft")
        refused("changes data/raw")
        git(wt, "rm", "-q", "data/raw/new.txt")
        git(wt, "commit", "-q", "-m", "drop raw")
        registry = wt / unit / "figures.yaml"
        for text, why in (("[]\n", "not in figures.yaml"), ("- name: f\n  shows: (fill)\n", "say what it shows"),
                          ("- name: f\n  shows: t\n- name: g\n  shows: t\n", "no such PDF")):
            registry.write_text(text)
            commit(wt, "bad registry")
            refused(why)
        registry.write_text("- name: f\n  shows: test figure\n")
        (wt / unit / "figures/f.svg").write_text("svg")
        commit(wt, "an svg nobody asked for")
        refused("PDF only")
        registry.write_text("- name: f\n  shows: test figure\n  also: [svg]\n")
        commit(wt, "svg asked for")
        (wt / unit / "review.md").write_text("---\nblocking: 0\n---\nre-read\n")
        commit(wt, "review again")

        (project / fig).write_text("uncommitted edit in main")
        refused("merge")
        assert not (wt / unit / "lock.yaml").exists(), "a refused merge left a lock commit in the draft"
        git(project, "checkout", "-q", "--", fig)
        run = lock(project, unit, approved=True, checks=[f"test -d {wt}"], review=f"{unit}/review.md", run_id="r1")
        held = yaml.safe_load((project / unit / "lock.yaml").read_text())
        assert held["checks"] == ["test -d ."] and held["cards"] == [card_c], held
        assert run == "r1" and held["inputs"] == {"data/raw/d/a.txt": sha256(project / "data/raw/d/a.txt")}
        assert linked.read_text() == "v3" and not wt.exists() and git(project, "branch", "--list", "draft/*").split()[-1] == "draft/structure-n"
        assert (project / "data/raw/d/a.txt").read_text() == "raw"
        assert lock(project, unit2, approved=True, checks=["true"], waiver="selftest", run_id="r2", raw_waiver=" synthetic, no raw files ") == "r2"
        assert (lock2 := yaml.safe_load((project / unit2 / "lock.yaml").read_text()))["inputs"] == {} and lock2["inputs_waiver"] == "synthetic, no raw files"
        assert not wt2.exists() and (project / fig2).read_text() == "w2"
        rows = (project / "docs/rstack/decisions.tsv").read_text().splitlines()
        assert rows[0].split("\t") == ["ts", "phase", "decision", "why", "evidence", "result"] and len(rows) == 3, rows
        assert "locked analysis/structure/m as r1" in rows[1] and "locked analysis/structure/n as r2" in rows[2], rows
        table = (project / index).read_text()
        assert "| [results/c/](results/c/README.md) | locked (r1) | locked |" in table and "results/d/" in table and "locked (r2)" in table, table
        assert not git(project, "status", "--porcelain", "--", "docs", "decision-frames"), "record left main dirty"
        log_before = (project / "docs/rstack/decisions.tsv").read_text()
        for broken, why in (("no index table here\n", "no result index table"), (table.replace("| locked (r1) | locked |", "| `|I|` | locked | x |"), "cells, the header 3"), (None, "analysis.md")):
            text = (project / index).read_text()
            (project / index).unlink() if broken is None else (project / index).write_text(broken)
            git(project, "commit", "-qam", "break the index") if broken is not None else None
            try:
                record(project, unit, "rX")
            except Refused as e:
                assert why in str(e), (why, e)
            else:
                raise AssertionError(f"record accepted: {why}")
            assert (project / "docs/rstack/decisions.tsv").read_text() == log_before, "a refused record left a decisions row"
            (project / index).write_text(text)
            git(project, "commit", "-qam", "restore the index") if broken is not None else None
        assert not git(project, "status", "--porcelain", "--", "docs", "decision-frames")
        snap = project / ".rstack/provenance/structure-m/r1"
        assert (snap / "outputs/figures/f.pdf").read_text() == "v3" and (snap / "lock.yaml").is_file(), "no figure snapshot"
        assert locked_problem(linked, project) is None and check(project) == []
        assert check(project) == [], check(project)
        (project / card_c).write_text("- **Provenance:** locked (other)\n" + gate)
        assert any("cites run other" in b for b in check(project)), check(project)
        (project / card_c).write_text("- **Provenance:** locked (r1)\n" + gate.replace("0.5 nm", "9 nm"))
        assert any("outside [0, 1]" in b for b in check(project)), check(project)
        git(project, "checkout", "-q", "--", card_c)
        lock_yaml = project / unit / "lock.yaml"
        lock_yaml.write_text(lock_yaml.read_text().replace("- test -d .", "- /abs/check.sh"))
        assert any("absolute path" in b for b in check(project)), check(project)
        git(project, "checkout", "-q", "--", f"{unit}/lock.yaml")
        (project / fig).write_text("edited in place")
        assert locked_problem(linked, project) == "changed since the lock" and check(project)
    selftest_more()
    print("draft selftest ok")


def main() -> None:
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("open", "approve", "lock", "discard", "record", "link", "check"):
        p = sub.add_parser(name)
        p.add_argument("project", type=lambda s: Path(s).resolve())
        if name == "link":
            p.add_argument("card")
        if name != "check":
            p.add_argument("unit")
        if name in ("open", "discard"):
            p.add_argument("--frame", required=name == "open")
        if name in ("approve", "lock", "record"):
            p.add_argument("--note", default="")
        if name in ("lock", "record"):
            p.add_argument("--run-id", required=name == "record")
        if name == "approve":
            p.add_argument("--figure", action="append", default=[])
            p.add_argument("--approved-by-user", action="store_true")
        if name == "lock":
            p.add_argument("--approved-by-user", action="store_true")
            p.add_argument("--accept-failed", action="store_true")
            p.add_argument("--check", action="append", default=[])
            p.add_argument("--review")
            p.add_argument("--waiver")
            p.add_argument("--raw-waiver")
        if name == "discard":
            p.add_argument("--rejected-by-user", action="store_true")
            p.add_argument("--reason", default="")
    a = ap.parse_args()
    try:
        if a.cmd == "open":
            print(f"draft open: work, run and commit in {open_draft(a.project, a.unit, a.frame)}")
        elif a.cmd == "approve":
            print("\n".join(approve(a.project, a.unit, figures=a.figure, approved=a.approved_by_user, note=a.note)))
        elif a.cmd == "lock":
            run = lock(a.project, a.unit, approved=a.approved_by_user, checks=a.check, review=a.review,
                       waiver=a.waiver, run_id=a.run_id, note=a.note, raw_waiver=a.raw_waiver,
                       accept_failed=a.accept_failed)
            print(f"locked {a.unit} as {run}")
        elif a.cmd == "discard":
            sha = discard(a.project, a.unit, rejected=a.rejected_by_user, reason=a.reason, frame=a.frame)
            print(f"discarded {a.unit} (recoverable from {sha}: git branch <name> {sha})")
        elif a.cmd == "link":
            print("\n".join(f"{a.card}/figures/{n}" for n in link(a.project, a.card, a.unit)))
        elif a.cmd == "record":
            record(a.project, a.unit, a.run_id, a.note)
            print(f"recorded {a.unit} as {a.run_id}")
        else:
            bad = check(a.project)
            print("\n".join(bad) or "every locked analysis matches its lock")
            sys.exit(1 if bad else 0)
    except Refused as e:
        sys.exit(f"refused: {e}")


if __name__ == "__main__":
    main()
