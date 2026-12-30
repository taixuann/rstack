#!/usr/bin/env python3
"""Checks on what the reader sees: the rendered pages, and where every picture comes from.

  check_pages.py --selftest     prove each check fails on a known bad page
  check_pages.py <deck dir>     reads <dir>/_output/pages/slides.pdf and <dir>/slides.qmd; exit 1 on any FAIL

check_slides.py reads the .pptx; it cannot see where text wraps or how much of a page is empty. Rules are listed
in references/format-rules.md. The limits below were set from measured good and bad pages (2026-12-30).
"""
import importlib.util
import re
import sys
from pathlib import Path

import pymupdf
import yaml

PT = 72
HEAD_GAP = (-0.03, 0.30)     # inches between heading, second line and rule; measured good 0.10-0.17, bad 0.48
CAPTION_GAP = (-0.03, 0.50)  # inches between a figure and the caption under it
SIDE_FILL = (0.85, 0.90)     # a side-page figure fills this share of the page height, or of its width budget
FIG_PY = Path(__file__).resolve().parents[2] / "scientific-illustration" / "scripts" / "fig.py"


def _lines(page):
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(s["text"] for s in line["spans"]).strip()
            if text:
                yield pymupdf.Rect(line["bbox"]), text, max(s["size"] for s in line["spans"]), line["spans"][0]["flags"] & 16


def check_page(n: int, page) -> list[str]:
    bad = []
    lines = list(_lines(page))
    images = [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()]
    frame = page.rect + (-2, -2, 2, 2)

    for box, text, _, _ in lines:
        if not frame.contains(box):
            bad.append(f"slide {n}: text leaves the page: '{text[:40]}'")
    for box in images:
        if not frame.contains(box):
            bad.append(f"slide {n}: a picture leaves the page")
    for k, (a, ta, _, _) in enumerate(lines):
        for b, tb, _, _ in lines[k + 1:]:
            if (a & b).get_area() > 0.2 * min(a.get_area(), b.get_area()):
                bad.append(f"slide {n}: text on text: '{ta[:30]}' and '{tb[:30]}'")
        if not re.fullmatch(r"[A-Z]", ta):                     # panel letters may sit on their panel
            if any((a & i).get_area() > 0.2 * a.get_area() for i in images):
                bad.append(f"slide {n}: text on a picture: '{ta[:40]}'")

    head = [ln for ln in lines if ln[2] >= 20 and ln[0].y0 < 2.5 * PT]
    if not head:
        return bad
    col, bottom = head[0][0].x0, head[-1][0].y1
    side = col > page.rect.width / 2
    rules = [d["rect"] for d in page.get_drawings()
             if d["rect"].height < 4 and d["rect"].width > 150 and abs(d["rect"].x0 - col) < 8
             and bottom - 4 <= d["rect"].y0 < bottom + 3 * PT]
    if rules:
        rule = min(rules, key=lambda r: r.y0)
        second = [ln for ln in lines if ln[3] and 14 <= ln[2] <= 18 and ln[0].y0 >= bottom - 3 and ln[0].y1 <= rule.y0 + 3
                  and ln[0].x0 >= col - 8]
        gaps = ([("heading to second line", second[0][0].y0 - bottom), ("second line to rule", rule.y0 - second[-1][0].y1)]
                if second else [("heading to rule", rule.y0 - bottom)])
        for name, gap in gaps:
            if not HEAD_GAP[0] <= gap / PT <= HEAD_GAP[1]:
                bad.append(f"slide {n}: {name} gap is {gap / PT:.2f} in (allowed {HEAD_GAP[0]} to {HEAD_GAP[1]})")

    if not images:
        return bad
    if side:
        main = max(images, key=lambda r: r.get_area())
        budget = col - 0.35 * PT
        if main.height < SIDE_FILL[0] * page.rect.height and main.width < SIDE_FILL[1] * budget:
            bad.append(f"slide {n}: side-page figure leaves the page mostly empty "
                       f"({main.height / page.rect.height:.0%} of the height, {main.width / budget:.0%} of the width)")
    else:
        captions = [ln for ln in lines if ln[1].startswith("Fig. ")]
        if captions:
            gap = (captions[0][0].y0 - max(i.y1 for i in images)) / PT
            if not CAPTION_GAP[0] <= gap <= CAPTION_GAP[1]:
                bad.append(f"slide {n}: caption is {gap:.2f} in from its figure (allowed {CAPTION_GAP[0]} to {CAPTION_GAP[1]})")
    return bad


def check_sources(deck: Path) -> tuple[list[str], list[str]]:
    """Every picture comes from an analysis/ export, a built diagram under illustration/, or media/sources.yaml."""
    bad, warn = [], []
    listed_file = deck / "media" / "sources.yaml"
    listed = (yaml.safe_load(listed_file.read_text(encoding="utf-8")) or {}) if listed_file.exists() else {}
    fig = None
    if FIG_PY.exists():
        spec = importlib.util.spec_from_file_location("_fig", FIG_PY)
        fig = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fig)
    qmd = (deck / "slides.qmd").read_text(encoding="utf-8")
    for link in re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", qmd):
        path = (deck / link).resolve()
        if not path.exists():
            bad.append(f"picture not found: {link}")
            continue
        parts = path.parts
        if "analysis" in parts:
            continue
        if "illustration" in parts:
            root = Path(*parts[: parts.index("illustration") + 1])
            svg = path.with_suffix(".svg")
            if not any(root.rglob("*.py")):
                bad.append(f"diagram without a builder script under illustration/: {link}")
            elif svg.exists() and fig is not None:
                bad += [f"diagram {link}: {e}" for e in fig.check(svg, 290, 6)]
            continue
        entry = listed.get(path.name) or {}
        if entry.get("waiver"):
            warn.append(f"picture kept under a waiver: {link} - {entry['waiver']}")
        elif not entry.get("source") or not (deck / entry["source"]).resolve().exists():
            bad.append(f"picture of unknown origin: {link}. Read it from analysis/ or illustration/, "
                       "or list it in media/sources.yaml with `source:` (or `waiver:` with a reason and date)")
    return bad, warn


def check_deck(deck: Path) -> tuple[list[str], list[str]]:
    bad, warn = check_sources(deck)
    pdf = deck / "_output" / "pages" / "slides.pdf"
    if not pdf.exists():
        return bad + [f"no rendered pages at {pdf}: build the deck first"], warn
    with pymupdf.open(pdf) as doc:
        for n, page in enumerate(doc, 1):
            if n > 1:                                          # the title page has its own layout
                bad += check_page(n, page)
    return bad, warn


def selftest() -> None:
    """Known answers: a clean page passes; each broken page or picture link is reported."""
    import tempfile
    w, h = 960, 540

    def page(gap=8, cap_y=422, extra=None, picture=(60, 130, 900, 400)):
        doc = pymupdf.open()
        pg = doc.new_page(width=w, height=h)
        pg.insert_text((64, 50), "Heading", fontsize=24, fontname="hebo")          # baseline 50, box ends about 57
        top = 57 + gap
        pg.insert_text((64, top + 17), "Second line", fontsize=16, fontname="hebo")
        pg.draw_rect(pymupdf.Rect(64, top + 30, 896, top + 32), fill=(0, 0, 0))
        pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 20), False)
        pix.clear_with(128)
        pg.insert_image(pymupdf.Rect(*picture), pixmap=pix, keep_proportion=False)
        pg.insert_text((300, cap_y), "Fig. 1. A caption.", fontsize=14)
        if extra:
            extra(pg)
        return check_page(2, pg)

    assert page() == [], page()
    cases = {
        "gap": page(gap=40),
        "caption is": page(cap_y=520),
        "text on text": page(extra=lambda pg: pg.insert_text((66, 52), "Overlap", fontsize=24)),
        "leaves the page": page(extra=lambda pg: pg.insert_text((940, 300), "Off the page", fontsize=14)),
        "text on a picture": page(extra=lambda pg: pg.insert_text((300, 250), "On top of it", fontsize=14)),
    }
    for expected, found in cases.items():
        assert any(expected in f for f in found), (expected, found)
    with tempfile.TemporaryDirectory() as tmp:
        deck = Path(tmp)
        (deck / "media").mkdir()
        (deck / "media" / "stray.png").write_bytes(b"x")
        (deck / "slides.qmd").write_text("![](media/stray.png)\n![](media/missing.png)\n", encoding="utf-8")
        found = check_sources(deck)[0]
        assert any("unknown origin" in f for f in found) and any("not found" in f for f in found), found
        (deck / "media" / "sources.yaml").write_text("stray.png: {waiver: test}\n", encoding="utf-8")
        assert not any("unknown origin" in f for f in check_sources(deck)[0])
    print("check_pages selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        sys.exit(0)
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    failures, warnings = check_deck(Path(sys.argv[1]).resolve())
    for w in warnings:
        print("WARN", w)
    for f in failures:
        print("FAIL", f)
    print(f"rendered pages and picture sources: {len(failures)} FAIL, {len(warnings)} WARN")
    sys.exit(1 if failures else 0)
