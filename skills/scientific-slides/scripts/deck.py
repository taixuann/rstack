#!/usr/bin/env python3
"""Create, update and build a slides folder.

  deck.py new <dir>                 a new deck from the template
  deck.py frame <dir>               a new frame-setup deck: Goal and Overview (edit its YAML) and Samples
  deck.py method <dir> <technique>  draw a method figure from example data (afm, dc-iv) into <dir>/media/
  deck.py update <dir>              refresh the layout and checker of an existing deck; slides.qmd is not touched
  deck.py build <dir>               render, check, and write one PNG per page to <dir>/_output/pages/
  deck.py --selftest                check method configuration and provenance updates
"""
import hashlib
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

SKILL = Path(__file__).resolve().parent.parent
RSTACK = SKILL.parent.parent
TEMPLATE = SKILL / "assets" / "quarto-slides"
ENGINE = {
    "postprocess.py": TEMPLATE,
    "theme.py": TEMPLATE,
    "_quarto.yml": TEMPLATE,
    "pdf-to-png.lua": TEMPLATE,
    "check_slides.py": SKILL / "scripts",
}
METHOD_DEPS = ("figrecipe", "numpy", "matplotlib", "pymupdf", "pillow", "pyyaml")
METHOD_IMPORTS = "import figrecipe, numpy, matplotlib, pymupdf, PIL, yaml"
METHODS = {
    "afm": {
        "script": SKILL.parent / "device-analysis" / "structure" / "afm" / "afm.py",
        "example_dir": SKILL.parent / "device-analysis" / "structure" / "afm" / "example",
        "files": lambda ex: [ex / "thickness-step-scan.ibw", ex / "roughness-scan.ibw"],
        "args": lambda ex, out: [
            "--step", str(ex / "thickness-step-scan.ibw"),
            "--rough", str(ex / "roughness-scan.ibw"),
            "--out", str(out),
        ],
    },
    "dc-iv": {
        "script": SKILL.parent / "device-analysis" / "properties" / "electrical" / "dc-iv" / "analysis" / "dc_iv.py",
        "example_dir": SKILL.parent / "device-analysis" / "properties" / "electrical" / "dc-iv" / "pre-analysis" / "example",
        "files": lambda ex: [*sorted(ex.glob("*.txt")), ex / "device.yaml", ex / "profile.yaml"],
        "args": lambda ex, out: [
            *[str(p) for p in sorted(ex.glob("*.txt"))],
            "--steady", "1",
            "--config", str(ex / "device.yaml"),
            "--out", str(out),
        ],
    },
}


def ensure_gitignore(deck: Path) -> None:
    """Keep the generated _raster/ folder untracked without overwriting user entries."""
    gi = deck / ".gitignore"
    if not gi.exists():
        shutil.copy(TEMPLATE / ".gitignore", gi)
        return
    lines = {ln.strip() for ln in gi.read_text(encoding="utf-8").splitlines()}
    if "_raster/" not in lines and "_raster" not in lines and "/_raster/" not in lines:
        sep = "" if gi.read_text(encoding="utf-8").endswith("\n") else "\n"
        with gi.open("a", encoding="utf-8") as f:
            f.write(f"{sep}_raster/\n")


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
    ensure_gitignore(deck)
    themes(deck)
    (deck / "illustration").mkdir(exist_ok=True)
    print(f"new deck in {deck}; edit slides.qmd, then: deck.py build {deck}")


def frame(deck: Path) -> None:
    new(deck)
    setup = SKILL / "assets" / "frame-setup"
    shutil.copy(setup / "slides.qmd", deck / "slides.qmd")
    figures = SKILL.parent / "scientific-illustration" / "scripts" / "fig.py"
    overview = deck / "illustration" / "overview"
    subprocess.run([sys.executable, str(figures), "new", str(setup / "overview_diagram.py"), str(overview)], check=True)
    subprocess.run([sys.executable, "overview_diagram.py", "renders"], cwd=overview, check=True)
    print(f"frame deck in {deck}: fill {overview / 'overview_diagram.yaml'} and slides.qmd, then: deck.py build {deck}")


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
    ensure_gitignore(deck)
    themes(deck)


def build(deck: Path) -> None:
    if not (deck / "check_slides.py").exists():
        sys.exit(f"{deck} has no check_slides.py: run `deck.py update {deck}` first")
    conf = deck / "_quarto.yml"
    if not (deck / "pdf-to-png.lua").exists() or not (conf.exists() and "pdf-to-png.lua" in conf.read_text(encoding="utf-8")):
        sys.exit(f"{deck} cannot turn PDF figures into pictures: run `deck.py update {deck}` first")
    sources = subprocess.run([sys.executable, str(SKILL / "scripts" / "check_pages.py"), "--sources", str(deck)], capture_output=True, text=True)
    print(sources.stdout, end="")
    warnings = [ln for ln in sources.stdout.splitlines() if ln.startswith("WARN")]  # repeated at the end, where a reader stops
    if sources.returncode:
        sys.exit("picture source check failed: fix the FAIL lines above")
    if subprocess.run(["quarto", "render", "slides.qmd"], cwd=deck).returncode:
        sys.exit("render or check failed: fix the FAIL lines above")
    out = deck / "_output"
    soffice = shutil.which("soffice") or "/Applications/LibreOffice.app/Contents/MacOS/soffice"
    if not (Path(soffice).exists() and shutil.which("pdftoppm")):
        print("WARNING: rendered-page checks NOT run (LibreOffice or pdftoppm missing): open the .pptx and look at every page")
        print("\n".join(warnings))
        return
    pages = out / "pages"
    shutil.rmtree(pages, ignore_errors=True)
    pages.mkdir()
    subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(pages), str(out / "slides.pptx")],
                   check=True, capture_output=True)
    subprocess.run(["pdftoppm", "-png", "-r", "60", str(pages / "slides.pdf"), str(pages / "page")], check=True)
    if subprocess.run([sys.executable, str(SKILL / "scripts" / "check_pages.py"), "--pages", str(deck)]).returncode:
        sys.exit("rendered-page check failed: fix the FAIL lines above")
    print("\n".join(warnings))
    print(f"checked; now look at every page in {pages}")


def _method_python() -> list[str]:
    """Return the Python command that can run device-analysis method scripts."""
    probe = subprocess.run([sys.executable, "-c", METHOD_IMPORTS], capture_output=True)
    if probe.returncode == 0:
        return [sys.executable]
    uv = shutil.which("uv")
    if uv:
        with_args = [arg for pkg in METHOD_DEPS for arg in ("--with", pkg)]
        return [uv, "run", *with_args, "python"]
    sys.exit(f"missing method dependencies ({', '.join(METHOD_DEPS)}) and `uv` is not installed")


def _rel_display(arg: str, tmp: Path) -> str:
    if arg == str(tmp):
        return "<tmp>"
    p = Path(arg)
    try:
        return str(p.resolve().relative_to(RSTACK))
    except ValueError:
        return arg


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_provenance(path: Path, technique: str, cmd_display: list[str], example_files: list[Path]) -> None:
    lines = [
        "Source: example data (committed with the device-analysis skill, not this study's samples)",
        f"Technique: {technique}",
        f"Command: {shlex.join(cmd_display)}",
        "Example files (sha256):",
        *[f"  {_sha256(f)}  {f.name}" for f in example_files],
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _update_sources_yaml(sources_yaml: Path, pdf_name: str, source_txt_name: str) -> None:
    if sources_yaml.exists():
        loaded = yaml.safe_load(sources_yaml.read_text(encoding="utf-8"))
        if loaded is None:
            entries = {}
        elif isinstance(loaded, dict):
            entries = loaded
        else:
            sys.exit(f"{sources_yaml} must be a YAML mapping, got {type(loaded).__name__}")
    else:
        entries = {}
    entries[pdf_name] = {"source": f"media/{source_txt_name}"}
    sources_yaml.write_text(yaml.safe_dump(entries, sort_keys=False, allow_unicode=True), encoding="utf-8")


def method(deck: Path, technique: str) -> None:
    if technique not in METHODS:
        sys.exit(f"unknown technique {technique!r}; choose from: {', '.join(METHODS)}")
    spec = METHODS[technique]
    script, example_dir = spec["script"], spec["example_dir"]
    example_files = spec["files"](example_dir)
    missing = [str(p) for p in (script, *example_files) if not p.is_file()]
    if missing:
        sys.exit(f"missing files for method {technique!r}: {', '.join(missing)}")

    if not (deck / "slides.qmd").is_file():
        sys.exit(f"{deck} is not a deck (no slides.qmd): run `deck.py frame {deck}` first")
    media = deck / "media"
    media.mkdir(exist_ok=True)
    pdf_name = f"method-{technique}.pdf"
    source_txt_name = f"method-{technique}.source.txt"
    runner = _method_python()
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        raw_args = [str(script), *spec["args"](example_dir, tmp_path)]
        cmd = [*runner, *raw_args]
        res = subprocess.run(cmd, env=env, capture_output=True, text=True)
        if res.returncode != 0:
            detail = (res.stderr or res.stdout).strip()
            sys.exit(f"method {technique!r} failed (exit {res.returncode}): {shlex.join(cmd)}\n{detail}")
        pdfs = sorted((tmp_path / "figures").glob("*-method.pdf"))
        if len(pdfs) != 1:
            sys.exit(f"method {technique!r}: expected one *-method.pdf in figures/, found {[p.name for p in pdfs]}")
        shutil.copy2(pdfs[0], media / pdf_name)
        cmd_display = ["python3", *(_rel_display(a, tmp_path) for a in raw_args)]
        _write_provenance(media / source_txt_name, technique, cmd_display, example_files)

    _update_sources_yaml(media / "sources.yaml", pdf_name, source_txt_name)
    print(f"wrote {media / pdf_name}, {media / source_txt_name}, updated {media / 'sources.yaml'}")


def selftest() -> None:
    """Check method definitions, unknown technique exit, provenance text, and sources.yaml updates."""
    for name, spec in METHODS.items():
        assert spec["script"].is_file(), (name, spec["script"])
        for f in spec["files"](spec["example_dir"]):
            assert f.is_file(), (name, f)
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "deck"
        media = d / "media"
        media.mkdir(parents=True)
        try:
            method(d, "unknown-tech")
        except SystemExit as exc:
            assert "unknown technique" in str(exc), exc
        else:
            raise AssertionError("unknown technique should exit non-zero")
        try:
            method(Path(tmp) / "typo", "afm")
        except SystemExit as exc:
            assert "not a deck" in str(exc) and not (Path(tmp) / "typo").exists(), exc
        else:
            raise AssertionError("a folder without slides.qmd should exit non-zero")
        sample = Path(tmp) / "ex.txt"
        sample.write_text("hello", encoding="utf-8")
        src_txt = media / "method-afm.source.txt"
        _write_provenance(src_txt, "afm", ["python3", "x.py", "--out", "<tmp>"], [sample])
        text = src_txt.read_text(encoding="utf-8")
        assert "example data" in text and "ex.txt" in text and _sha256(sample) in text and "x.py" in text, text
        sy = media / "sources.yaml"
        sy.write_text("other.png:\n  source: media/other.txt\n", encoding="utf-8")
        _update_sources_yaml(sy, "method-afm.pdf", "method-afm.source.txt")
        _update_sources_yaml(sy, "method-afm.pdf", "method-afm.source.txt")
        data = yaml.safe_load(sy.read_text(encoding="utf-8"))
        assert data == {
            "other.png": {"source": "media/other.txt"},
            "method-afm.pdf": {"source": "media/method-afm.source.txt"},
        }, data
    print("deck selftest ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        selftest()
    elif len(args) == 3 and args[0] == "method":
        method(Path(args[1]).resolve(), args[2])
    elif len(args) == 2 and args[0] in ("new", "frame", "update", "build"):
        {"new": new, "frame": frame, "update": update, "build": build}[args[0]](Path(args[1]).resolve())
    else:
        sys.exit(__doc__)
