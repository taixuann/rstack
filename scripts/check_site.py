#!/usr/bin/env python3
"""Check the built site against the plugin. Run after `npm run build` in site/.

1. Counts: plugin.json, the folders and the built pages agree (playbooks, principles, skills).
2. Two clicks: the landing page links every section, each section index links every page in it.
3. The landing page states the same counts as plugin.json.
4. Every internal link and anchor in dist/ resolves.
5. No built page loads anything from another host.
6. site/ stays small: it ships inside every plugin install.
7. Nothing hardcoded under site/src (the generated, vendor and content/ folders excepted): no raw colour
   (hex, rgb(), hsl()) in any file, no font family outside var(), no literal text in .astro markup, in
   aria-label, title, alt or placeholder attributes, in a CSS content string, or assigned to textContent,
   innerText, innerHTML or aria-label in a script, and no literal length in a width, min-width, max-width
   or grid column declaration (media-query breakpoints cannot use variables and are exempt). Colours,
   fonts, widths and words belong in site/config/theme.json, copy.json or docs.json.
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
SIZE_BUDGET = 600_000  # bytes of tracked site/ source, not counting site/public/video (rendered media, refreshed from video/)
SECTIONS = ("playbooks", "principles", "skills", "guide", "tutorial")
SRC = ROOT / "site/src"
SRC_SKIP = ("styles/generated/", "vendor/", "generated/", "content/")
COLOUR = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])|\b(?:rgba?|hsla?)\(")
FONT = re.compile(r"font-family\s*:(?!\s*(?:var\(|inherit))|\b(?:sans-serif|serif|monospace|system-ui)\b")
# a script that writes words into the page or names a control from a literal
SCRIPT_TEXT = re.compile(r"""\b(?:textContent|innerText)\s*=\s*['"`][^'"`]*[A-Za-z]{2}|\binnerHTML\s*=\s*['"`](?:[^'"`<]*[A-Za-z]{2}|[^'"`]*>[^<>'"`]*[A-Za-z]{2})|setAttribute\(\s*['"]aria-label['"]\s*,\s*['"`][^'"`]*[A-Za-z]{2}""")
CSS_TEXT = re.compile(r"""\bcontent\s*:\s*(['"])[^'"]*[^'"\s][^'"]*\1""")
# a length written into a width declaration; 0 and the 1px hairline are not layout choices
SIZE_DECL = re.compile(r"(?<![\w-])(?:(?:min-|max-)?width|grid-template-columns|grid-auto-columns)\s*:\s*([^;}{]+)")
LITERAL_LENGTH = re.compile(r"(?<![\w.#-])(?!1px\b)\d*\.?\d+(?:px|rem|em|ch|vw)\b")
TEXT_ATTR = re.compile(r'\b(?:aria-label|title|alt|placeholder)="([^"]*[A-Za-z]{2}[^"]*)"')
sys.path.insert(0, str(Path(__file__).parent))
from check_plugin import WORKFLOW  # noqa: E402


def expected():
    bundled = [p.name for p in (ROOT / "skills").iterdir() if p.is_dir()]
    return {
        "playbooks": sorted(p.stem for p in (MODE / "playbooks").glob("*.md")),
        "principles": sorted(p.stem for p in (MODE / "principles").glob("*.md")),
        "skills": sorted(bundled),
        "guide": sorted(p.stem for p in (ROOT / "docs/guide").glob("*.md") if p.stem != "README"),
        "tutorial": sorted(p.stem for p in (ROOT / "docs/tutorial").glob("*.md") if p.stem != "README"),
        "domain": sorted(d for d in bundled if d not in WORKFLOW),
    }


def built(section):
    return sorted(p.parent.name for p in (DIST / section).glob("*/index.html"))


def text(path):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", path.read_text()))


def hrefs(path):
    return re.findall(r'href="([^"#?]*)', path.read_text())


def hardcoded(src=SRC):
    errs = []
    for f in sorted(src.rglob("*")):
        rel = f.relative_to(src).as_posix()
        if not f.is_file() or f.suffix not in (".astro", ".css", ".mjs", ".js", ".ts") or rel.startswith(SRC_SKIP):
            continue
        body = f.read_text()
        for n, line in enumerate(body.splitlines(), 1):
            for pat, what in ((COLOUR, "raw colour"), (FONT, "font family")):
                if pat.search(line):
                    errs.append(f"site/src/{rel}:{n} has a {what}: {line.strip()[:80]}")
            if f.suffix in (".js", ".mjs", ".ts") and SCRIPT_TEXT.search(line):
                errs.append(f"site/src/{rel}:{n} writes literal text: {line.strip()[:80]}")
            if f.suffix in (".css", ".astro"):
                css = re.sub(r"@(?:media|container)[^{]*", "", line)  # a breakpoint cannot be a variable
                if CSS_TEXT.search(css):
                    errs.append(f"site/src/{rel}:{n} has literal text in a CSS content: {line.strip()[:80]}")
                for decl in SIZE_DECL.findall(css):
                    if LITERAL_LENGTH.search(decl):
                        errs.append(f"site/src/{rel}:{n} has a literal width ({decl.strip()[:40]}): move it to a token in site/config/theme.json")
        if f.suffix == ".astro":
            markup = re.sub(r"^---\n.*?\n---\n|<script\b.*?</script>|<style\b.*?</style>", "", body, flags=re.S)
            for seg in re.findall(r">([^<>]*)<", markup) + TEXT_ATTR.findall(markup):
                while re.search(r"\{[^{}]*\}", seg):
                    seg = re.sub(r"\{[^{}]*\}", "", seg)
                seg = re.sub(r"\{[^}]*$", "", re.sub(r"^[^{]*\}", "", seg))  # an expression that spans tags
                if re.search(r"[A-Za-z]{2}", seg):
                    errs.append(f"site/src/{rel} has literal text {seg.strip()[:60]!r}: move it to site/config/")
    return errs


def problems():
    if not (DIST / "index.html").exists():
        return [f"{DIST.relative_to(ROOT)}/index.html is missing: run `npm run build` in site/"] + hardcoded()
    errs, want = hardcoded(), expected()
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
    size = sum((ROOT / f).stat().st_size for f in files if (ROOT / f).is_file() and not f.startswith("site/public/video/"))
    if size > SIZE_BUDGET:
        errs.append(f"site/ source is {size} bytes, budget {SIZE_BUDGET}")
    return errs


if __name__ == "__main__":
    out = problems()
    print("\n".join(out) or "site consistent")
    sys.exit(1 if out else 0)
