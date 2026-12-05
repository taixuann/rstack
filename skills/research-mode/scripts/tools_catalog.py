#!/usr/bin/env python3
"""Read references/tools.yaml: print the tool table or check what is installed.

Usage: tools_catalog.py table | check WORKSPACE [--all] | --selftest
check lists tools with status active; --all adds candidates.
"""
import argparse
import glob
import shutil
import sys
from pathlib import Path

import yaml

YAML = Path(__file__).resolve().parent.parent / "references/tools.yaml"
GROUPS = ["search", "read", "plot", "analyze", "write", "present", "build"]
KINDS = {"service", "workspace", "desktop", "plugin"}
STATUS = {"active", "candidate"}
FIELDS = ["name", "kind", "group", "status", "url", "license", "check", "install", "used_for"]


def load():
    tools = yaml.safe_load(YAML.read_text())["tools"]
    for t in tools:
        t["group"] = [t["group"]] if isinstance(t["group"], str) else t["group"]
    return tools


def problems():
    errs = []
    for t in load():
        for f in FIELDS:
            if not t.get(f):
                errs.append(f"tools.yaml: {t.get('name', '?')} lacks {f}")
        if t.get("kind") not in KINDS:
            errs.append(f"tools.yaml: {t.get('name')} kind must be one of {sorted(KINDS)}")
        if t.get("status") not in STATUS:
            errs.append(f"tools.yaml: {t.get('name')} status must be one of {sorted(STATUS)}")
        for g in t["group"]:
            if g not in GROUPS:
                errs.append(f"tools.yaml: {t.get('name')} group {g} is not in {GROUPS}")
    return errs


def table():
    rows = ["| Tool | Group | Status | Used for | Install | Licence |", "|---|---|---|---|---|---|"]
    for t in sorted(load(), key=lambda t: (GROUPS.index(t["group"][0]), t["name"])):
        rows.append(f"| [`{t['name']}`]({t['url']}) | {', '.join(t['group'])} | {t['status']} | {t['used_for']} | `{t['install']}` | {t['license']} |")
    return "\n".join(rows)


def check(workspace, all_tools=False):
    ws = Path(workspace).resolve()
    out = []
    for t in load():
        if t["status"] != "active" and not all_tools:
            continue
        c = t["check"]
        if t["kind"] == "plugin":  # a Claude Code plugin or skill folder, not a command
            home = Path.home()
            hits = glob.glob(str(home / ".claude/plugins/cache/*" / c)) + glob.glob(str(home / ".claude/plugins/synced/*/*/skills" / c)) + glob.glob(str(home / ".claude/skills" / c)) + glob.glob(str(home / ".gemini/config/plugins" / c))
            found = hits[0] if hits else None
        else:
            found = str(ws / c) if "/" in c and (ws / c).exists() else (shutil.which(c) if "/" not in c else None)
        out.append((t["name"], bool(found), found or f"missing, install: {t['install']}"))
    return out


def selftest():
    assert not problems(), problems()
    assert table().count("\n") == len(load()) + 1
    names = {n for n, _, _ in check(".", all_tools=True)}
    assert {"hyperresearch", "qmd", "zotero-cli", "raw-viewer", "figrecipe", "gwyddion", "quarto"} <= names
    print("selftest ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", nargs="?", choices=["table", "check"])
    ap.add_argument("workspace", nargs="?", default=".")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    elif a.cmd == "table":
        print(table())
    elif a.cmd == "check":
        for name, ok, detail in check(a.workspace, a.all):
            print(f"[{'OK' if ok else 'MISSING'}] {name}: {detail}")
    else:
        ap.print_help(sys.stderr)
