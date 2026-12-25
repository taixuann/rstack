#!/usr/bin/env python3
"""Load a deck theme: themes/default.yaml plus the chosen theme's differences.
A deck picks one with `slide-theme: <name>` in slides.qmd.

  theme.py     list the themes and check them"""
import re
from pathlib import Path

import yaml

HERE = Path(__file__).parent


def front_matter(qmd: Path) -> dict:
    if not qmd.exists():
        return {}
    m = re.match(r"^---\s*\n(.*?)\n---", qmd.read_text(encoding="utf-8"), re.DOTALL)
    return (yaml.safe_load(m.group(1)) or {}) if m else {}


def _merge(base: dict, over: dict, where: str) -> dict:
    out = dict(base)
    for key, value in over.items():
        if key not in base:
            raise SystemExit(f"theme: unknown setting `{where}{key}` (not in themes/default.yaml)")
        if isinstance(base[key], dict):
            if not isinstance(value, dict):
                raise SystemExit(f"theme: `{where}{key}` needs a block of settings")
            value = _merge(base[key], value, f"{where}{key}.")
        out[key] = value
    return out


def load_theme(deck: Path, name: str = "default") -> dict:
    """The deck's own themes/ wins; otherwise the themes beside this file."""
    folder = deck / "themes" if (deck / "themes").is_dir() else HERE / "themes"
    read = lambda n: yaml.safe_load((folder / f"{n}.yaml").read_text(encoding="utf-8"))
    theme = read("default")
    if name != "default":
        if not (folder / f"{name}.yaml").exists():
            raise SystemExit(f"theme: no `{name}.yaml` in {folder}")
        over = read(name)
        over.pop("extends", None)
        theme = _merge(theme, over, "")
    return theme


def color(theme: dict, value: str) -> str:
    """A palette name or a six-digit hex."""
    return theme["colors"].get(value, value)


if __name__ == "__main__":  # self-check
    base = load_theme(HERE)["description"]
    for name in sorted(p.stem for p in (HERE / "themes").glob("*.yaml")):  # the folder is the registry
        note = load_theme(HERE, name)["description"]
        assert name == "default" or note != base, f"theme {name} needs its own `description:`"
        print(f"{name:12} {note}")
    try:
        _merge({"header": {"h1": {"size": 1}}}, {"header": {"h1": {"sise": 2}}}, "")
    except SystemExit as e:
        assert "header.h1.sise" in str(e)
    else:
        raise AssertionError("a misspelt setting was accepted")
    print("themes ok")
