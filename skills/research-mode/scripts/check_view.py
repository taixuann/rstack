#!/usr/bin/env python3
"""Check one custom dashboard view against the dashboard style.

Usage: check_view.py dashboard/views/<name>.html | --selftest
A view must work from a static file viewer: no network, a title, a viewport, theme tokens with a dark
variant, a prefers-reduced-motion rule, text colour from the tokens, and no emoji (icons are monochrome SVG). Exit 1 and list what fails.
"""
import re
import sys
from pathlib import Path

EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⬆✅❌]")


def problems(text):
    errs = []
    if not re.search(r"<title>[^<]+</title>", text):
        errs.append("no <title>")
    if 'name="viewport"' not in text:
        errs.append('no <meta name="viewport">')
    if re.search(r"""<(?:script|link|img|iframe)\b[^>]*\b(?:src|href)=["']?(?:https?:)?//""", text, re.I) or "@import" in text:
        errs.append("loads something from the network; inline it or copy it beside the view")
    if ":root" not in text or "--ink" not in text:
        errs.append("no :root tokens (--ink, --bg, ...): copy templates/custom-view.html")
    if "prefers-color-scheme" not in text:
        errs.append("no dark-mode variant (prefers-color-scheme)")
    if "prefers-reduced-motion" not in text:
        errs.append("no prefers-reduced-motion rule; motion must stop for people who ask")
    if re.search(r"(?<![-\w])color\s*:\s*(?:#9|#a|#b|#c|#d|#e|gr[ae]y\b)", text, re.I):
        errs.append("text is set to a light grey; use var(--ink) or var(--ink2)")
    m = EMOJI.search(text)
    if m:
        errs.append(f"emoji {m.group()!r}; use a monochrome SVG icon")
    return errs


def selftest():
    for name in ("custom-view.html", "provenance.html", "dashboard.html"):  # the pages the plugin itself ships
        text = (Path(__file__).resolve().parent.parent / "templates" / name).read_text()
        assert not problems(text), (name, problems(text))
    bad = '<title>x</title><script src="https://cdn.example/x.js"></script><p style="color:#bbb">ok ✅</p>'
    got = " ".join(problems(bad))
    for must in ("network", "viewport", ":root", "dark-mode", "reduced-motion", "light grey", "emoji"):
        assert must in got, (must, got)
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 2:
        out = problems(Path(sys.argv[1]).read_text())
        print("\n".join(out) or "view ok")
        sys.exit(1 if out else 0)
    else:
        sys.exit(__doc__)
