#!/usr/bin/env python3
"""Check the built site against the plugin. Run after `npm run build` in site/.

1. Counts: plugin.json, the folders and the built pages agree (playbooks, principles, skills).
2. Two clicks: the landing page links every section, each section index links every page in it.
3. The landing page states the same counts as plugin.json.
4. Every internal link and anchor in dist/ resolves.
5. No built page loads anything from another host.
6. site/ stays small: it ships inside every plugin install.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "site/dist"
MODE = ROOT / "skills/research-mode"
SIZE_BUDGET = 600_000  # bytes of tracked site/ source
SECTIONS = ("playbooks", "principles", "skills", "guide")
sys.path.insert(0, str(Path(__file__).parent))
from check_plugin import WORKFLOW  # noqa: E402


def expected():
    bundled = [p.name for p in (ROOT / "skills").iterdir() if p.is_dir()]
    return {
        "playbooks": sorted(p.stem for p in (MODE / "playbooks").glob("*.md")),
        "principles": sorted(p.stem for p in (MODE / "principles").glob("*.md")),
        "skills": sorted(bundled),
        "guide": sorted(p.stem for p in (ROOT / "docs/guide").glob("*.md") if p.stem != "README"),
        "domain": sorted(d for d in bundled if d not in WORKFLOW),
    }


def built(section):
    return sorted(p.parent.name for p in (DIST / section).glob("*/index.html"))


def text(path):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", path.read_text()))


def hrefs(path):
    return re.findall(r'href="([^"#?]*)', path.read_text())


def problems():
    if not (DIST / "index.html").exists():
        return [f"{DIST.relative_to(ROOT)}/index.html is missing: run `npm run build` in site/"]
    errs, want = [], expected()
    plugin = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["description"]
    stated = {k: int(re.search(rf"(\d+) {pat}", plugin).group(1))
              for k, pat in (("playbooks", "playbooks"), ("principles", "principles"), ("domain", "bundled domain skills"))}
    for k, n in stated.items():
        if len(want[k]) != n:
            errs.append(f"plugin.json says {n} {k}, folders hold {len(want[k])}")

    for section in SECTIONS:
        got = built(section)
        if got != want[section]:
            errs.append(f"{section}: built {len(got)} pages, expected {len(want[section])}; "
                        f"missing {sorted(set(want[section]) - set(got))[:5]}, extra {sorted(set(got) - set(want[section]))[:5]}")
        index = DIST / section / "index.html"
        if not index.exists():
            errs.append(f"{section}/index.html is missing")
            continue
        linked = {h.rstrip("/").split("/")[-1] for h in hrefs(index) if f"/{section}/" in h}
        errs += [f"{section}/ index does not link {s}" for s in want[section] if s not in linked]

    landing = DIST / "index.html"
    links = hrefs(landing)
    errs += [f"landing page does not link /{s}/" for s in SECTIONS if not any(h.rstrip("/").endswith(f"/{s}") for h in links)]
    words = text(landing)
    for k, label in (("playbooks", "playbooks"), ("principles", "principles"), ("domain", "domain skills")):
        if not re.search(rf"\b{stated[k]}\s+(?:bundled\s+)?{label}", words):
            errs.append(f"landing page does not state {stated[k]} {label}")

    net = re.compile(r'<(?:script|link|img|source|iframe|video|audio)\b[^>]*>', re.I)
    ext = re.compile(r'\b(?:src|href)="(?:https?:)?//', re.I)
    meta_rel = re.compile(r'rel="(?:canonical|alternate|sitemap)"', re.I)  # pointers for crawlers, not loads
    for f in DIST.rglob("*"):
        if f.suffix in (".html", ".css") and f.is_file():
            body = f.read_text(errors="ignore")
            loads = any(ext.search(t) and not meta_rel.search(t) for t in net.findall(body))
            if loads or re.search(r"url\(\s*['\"]?(?:https?:)?//|@import\s+['\"]?https?:", body):
                errs.append(f"{f.relative_to(ROOT)} loads from another host")

    out = subprocess.run(["node", str(ROOT / "site/scripts/links.mjs"), str(DIST), "--base", os.environ.get("SITE_BASE", "")], capture_output=True, text=True)
    if out.returncode:
        errs += out.stdout.strip().splitlines()[1:11] or [out.stderr.strip()[:300]]

    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "site"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    size = sum((ROOT / f).stat().st_size for f in files if (ROOT / f).is_file())
    if size > SIZE_BUDGET:
        errs.append(f"site/ source is {size} bytes, budget {SIZE_BUDGET}")
    return errs


if __name__ == "__main__":
    out = problems()
    print("\n".join(out) or "site consistent")
    sys.exit(1 if out else 0)
