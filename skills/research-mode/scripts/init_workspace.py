#!/usr/bin/env python3
"""Create the generic research-space workspace layout and front docs. Never overwrites.

Usage: init_workspace.py WORKSPACE_DIR [--check]   |   init_workspace.py --selftest
Creates projects/, literature-knowledge/, tools/ (with .gitkeep if empty), plus AGENTS.md, CLAUDE.md,
README.md, tools/README.md, pyproject.toml, and .gitignore from ../templates/workspace/.
Anything that already exists is skipped and reported.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import tools_catalog

HERE = Path(__file__).resolve().parent
TPL = HERE.parent / "templates/workspace"
PRESETS = HERE.parents[1] / "figures/presets"
FOLDERS = ["projects", "literature-knowledge", "tools"]
FILES = [
    ("AGENTS.md", "AGENTS.md"),
    ("CLAUDE.md", "CLAUDE.md"),
    ("README.md", "README.md"),
    ("tools/README.md", "tools-README.md"),
    ("pyproject.toml", "pyproject.toml"),
    (".gitignore", "gitignore"),
]


def init(workspace):
    p = Path(workspace).resolve()
    p.mkdir(parents=True, exist_ok=True)
    made, skipped = [], []

    def put(rel, tpl_name):
        f = p / rel
        if f.exists():
            skipped.append(rel)
            return
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text((TPL / tpl_name).read_text().replace("{{TOOLS_TABLE}}", tools_catalog.table()))
        made.append(rel)

    for d in FOLDERS:
        (p / d).mkdir(parents=True, exist_ok=True)

    for rel, tpl_name in FILES:
        put(rel, tpl_name)

    for d in FOLDERS:
        if not any((p / d).iterdir()):
            (p / d / ".gitkeep").touch()

    return made, skipped


def check_env(workspace):
    ws = Path(workspace).resolve()
    rows = []

    def add(name, ok, detail):
        rows.append((name, ok, detail))

    add("python3", sys.version_info >= (3, 10), sys.version.split()[0])
    uv = shutil.which("uv")
    add("uv", bool(uv), uv or "install: curl -LsSf https://astral.sh/uv/install.sh | sh")

    fig_py = ws / "tools/figrecipe/.venv/bin/python"
    if fig_py.is_file():
        r = subprocess.run([str(fig_py), "-c", "import figrecipe, matplotlib, pandas, scipy, statsmodels, pyDOE3, pint, uncertainties, pptx, docx"], capture_output=True, text=True)
        add("figrecipe", r.returncode == 0, str(fig_py) if r.returncode == 0 else "venv missing packages: uv pip install -r pyproject.toml --python tools/figrecipe/.venv/bin/python")
    else:
        add("figrecipe", False, "uv venv tools/figrecipe/.venv && uv pip install -r pyproject.toml --python tools/figrecipe/.venv/bin/python")

    preset_count = len(list(PRESETS.glob("*.yaml"))) if PRESETS.is_dir() else 0
    add("figrecipe presets", preset_count > 0, f"{preset_count} bundled in rstack" if preset_count else "missing skills/figures/presets/")

    for name, ok, detail in tools_catalog.check(ws):
        if name != "figrecipe":  # figrecipe has the deeper import check above
            add(name, ok, detail)

    return rows


def selftest():
    with tempfile.TemporaryDirectory() as d:
        ws = Path(d) / "my-research-space"
        made, skipped = init(ws)
        expected = {"AGENTS.md", "CLAUDE.md", "README.md", "tools/README.md", "pyproject.toml", ".gitignore"}
        assert set(made) == expected, (made, expected)
        assert not skipped, skipped
        for folder in FOLDERS:
            assert (ws / folder).is_dir(), folder
        assert (ws / "projects/.gitkeep").exists()
        assert (ws / "literature-knowledge/.gitkeep").exists()
        assert not (ws / "tools/.gitkeep").exists()  # tools/ has README.md
        for rel in expected:
            text = (ws / rel).read_text()
            for forbidden in ("/Users/", "res_<name>", "hyperresearch", "HyperResearch"):
                if rel == "tools/README.md" and forbidden.lower() == "hyperresearch":
                    continue  # the tool catalog lists it
                assert forbidden not in text, (rel, forbidden)

        # Idempotency & never-overwrite check
        (ws / "README.md").write_text("custom readme")
        made2, skipped2 = init(ws)
        assert (ws / "README.md").read_text() == "custom readme"
        assert not made2, made2
        assert set(skipped2) == expected, skipped2

        rows = check_env(ws)
        names = {n for n, _, _ in rows}
        assert {"python3", "uv", "figrecipe", "figrecipe presets", "qmd", "zotero-cli", "raw-viewer"} <= names, names
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        ap = argparse.ArgumentParser(
            description="Create the generic research-space layout and front docs. Never overwrites."
        )
        ap.add_argument("dir", nargs="?", default=".", help="Target workspace root directory (default: .)")
        ap.add_argument("--check", action="store_true", help="Check external tools & figrecipe environment and exit")
        args = ap.parse_args()
        if args.check:
            for name, ok, detail in check_env(args.dir):
                print(f"[{'OK' if ok else 'MISSING'}] {name}: {detail}")
        else:
            made, skipped = init(args.dir)
            print("created:", ", ".join(made) or "nothing")
            print("skipped:", ", ".join(skipped) or "nothing")
