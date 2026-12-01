"""Freeze the manuscript and SI at a submission: build, copy the outputs, hash them, commit, tag.

    python3 scripts/freeze.py <round> [--dry-run] [--allow-dirty]
    e.g.  python3 scripts/freeze.py 2026-12-01_r1

Refuses unless: the git tree is clean (so the tag pins exactly the source that was built), and every figure
source still matches media/sources.lock.yaml. Writes publication/submitted/<round>/ with the docx and pdf
of every document, the figure lock, references.bib and SHA256SUMS. Then commits that folder and tags
`<piece>/<round>`. Never pushes. A submitted folder is never overwritten."""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIECE = ROOT.name


def run(*cmd, check=True, cwd=ROOT, capture=False):
    r = subprocess.run(cmd, cwd=cwd, check=False, text=True, capture_output=capture)
    if check and r.returncode:
        sys.exit(f"failed: {' '.join(cmd)}\n{r.stderr or ''}")
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round", help="name of this submission round, e.g. 2026-12-01_r1")
    ap.add_argument("--dry-run", action="store_true", help="check and list, change nothing")
    ap.add_argument("--allow-dirty", action="store_true", help="skip the clean-tree check (the tag will not pin the source)")
    a = ap.parse_args()
    dest = ROOT / "publication" / "submitted" / a.round
    if dest.exists():
        sys.exit(f"{dest.relative_to(ROOT)} exists: a submitted folder is never overwritten")
    dirty = run("git", "status", "--porcelain", capture=True).stdout.strip()
    if dirty and not a.allow_dirty:
        sys.exit("git tree is not clean: commit your edits first so the tag pins the source\n" + dirty)
    run(sys.executable, "style/compose_panels.py", "--check")
    if a.dry_run:
        print(f"dry run ok: would build, copy to {dest.relative_to(ROOT)}, commit and tag {PIECE}/{a.round}")
        return
    run("quarto", "render")
    out = ROOT / "_output" / "publication"
    files = sorted(p for p in out.rglob("*") if p.suffix in (".docx", ".pdf"))
    if not files:
        sys.exit("no docx or pdf in _output/publication: render produced nothing")
    for p in files:
        t = dest / p.relative_to(out)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, t)
    shutil.copy2(ROOT / "media" / "sources.lock.yaml", dest / "sources.lock.yaml")
    shutil.copy2(ROOT / "references.bib", dest / "references.bib")
    sums = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(dest)}" for p in sorted(dest.rglob("*")) if p.is_file()]
    (dest / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    run("git", "add", str(dest))
    run("git", "commit", "-m", f"freeze({PIECE}): {a.round}", "--", str(dest))
    run("git", "tag", f"{PIECE}/{a.round}")
    print(f"frozen {dest.relative_to(ROOT)} and tagged {PIECE}/{a.round}. Not pushed.")


if __name__ == "__main__":
    main()
