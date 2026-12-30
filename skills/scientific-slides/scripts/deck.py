#!/usr/bin/env python3
"""Create, update and build a slides folder.

  deck.py new <dir>      a new deck from the template
  deck.py update <dir>   refresh the layout and checker of an existing deck; slides.qmd is not touched
  deck.py build <dir>    render, check, and write one PNG per page to <dir>/_output/pages/
"""
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL / "assets" / "quarto-slides"
ENGINE = {"postprocess.py": TEMPLATE, "theme.py": TEMPLATE, "_quarto.yml": TEMPLATE, "check_slides.py": SKILL / "scripts"}


def themes(deck: Path) -> None:
    """Add themes the deck lacks; never overwrite one the user may have edited."""
    (deck / "themes").mkdir(exist_ok=True)
    for src in (TEMPLATE / "themes").glob("*.yaml"):
        dst = deck / "themes" / src.name
        if not dst.exists():
            shutil.copy(src, dst)
        elif dst.read_bytes() != src.read_bytes():
            print(f"kept your themes/{src.name} (differs from the template)")


def new(deck: Path) -> None:
    if (deck / "slides.qmd").exists():
        sys.exit(f"{deck}/slides.qmd exists: use `update`")
    deck.mkdir(parents=True, exist_ok=True)
    shutil.copytree(TEMPLATE, deck, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "themes"))
    shutil.copy(SKILL / "scripts" / "check_slides.py", deck)
    themes(deck)
    (deck / "illustration").mkdir(exist_ok=True)
    print(f"new deck in {deck}; edit slides.qmd, then: deck.py build {deck}")


def update(deck: Path) -> None:
    if not (deck / "slides.qmd").exists():
        sys.exit(f"no slides.qmd in {deck}: use `new`")
    for name, folder in ENGINE.items():
        dst = deck / name
        if dst.exists() and dst.read_bytes() != (folder / name).read_bytes():
            (deck / ".old").mkdir(exist_ok=True)
            shutil.copy(dst, deck / ".old" / name)
            print(f"replaced {name} (previous copy in .old/)")
        shutil.copy(folder / name, dst)
    themes(deck)


def build(deck: Path) -> None:
    if not (deck / "check_slides.py").exists():
        sys.exit(f"{deck} has no check_slides.py: run `deck.py update {deck}` first")
    if subprocess.run(["quarto", "render", "slides.qmd"], cwd=deck).returncode:
        sys.exit("render or check failed: fix the FAIL lines above")
    out = deck / "_output"
    soffice = shutil.which("soffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    if not (Path(soffice).exists() and shutil.which("pdftoppm")):
        print("WARNING: rendered-page checks NOT run (LibreOffice or pdftoppm missing): open the .pptx and look at every page")
        return
    pages = out / "pages"
    shutil.rmtree(pages, ignore_errors=True)
    pages.mkdir()
    subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(pages), str(out / "slides.pptx")],
                   check=True, capture_output=True)
    subprocess.run(["pdftoppm", "-png", "-r", "60", str(pages / "slides.pdf"), str(pages / "page")], check=True)
    if subprocess.run([sys.executable, str(SKILL / "scripts" / "check_pages.py"), str(deck)]).returncode:
        sys.exit("rendered-page check failed: fix the FAIL lines above")
    print(f"checked; now look at every page in {pages}")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("new", "update", "build"):
        sys.exit(__doc__)
    {"new": new, "update": update, "build": build}[sys.argv[1]](Path(sys.argv[2]).resolve())
