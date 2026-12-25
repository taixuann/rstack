#!/usr/bin/env python3
"""Check a built manuscript or SI (docx/pdf) against output requirements. Decks: scientific-slides/scripts/check_slides.py.
Exit 1 on any failure; each failure names what to change.

  check_output.py <file.docx|file.pdf> --publisher acs|nature [--widths 9,14]

A value the publisher does not state is printed as `not specified` and not checked."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

# page (inches) and margin (cm), as the publisher states them; None = not specified in references/specs/
PUBLISHERS = {"acs": {"page": (8.5, 11.0), "margin_cm": 2.54}, "nature": {"page": None, "margin_cm": None}}
RUNNING = ("Body Text", "First Paragraph", "SI Caption", "Bibliography", "VA_Figure_Caption", "VD_Table_Title", "Normal")
def check_docx(path, req, widths):
    from docx import Document
    from docx.oxml.ns import qn
    d, bad = Document(path), []
    s = d.sections[0]
    if req["page"] and (round(s.page_width.inches, 2), round(s.page_height.inches, 2)) != req["page"]:
        bad.append(f"page size {round(s.page_width.inches, 2)} x {round(s.page_height.inches, 2)} in, expected {req['page']}: set it in the reference docx")
    if req["margin_cm"]:
        m = [round(x.cm, 2) for x in (s.top_margin, s.bottom_margin, s.left_margin, s.right_margin)]
        if any(abs(v - req["margin_cm"]) > 0.02 for v in m):
            bad.append(f"margins (top, bottom, left, right) {m} cm, expected all {req['margin_cm']}: fix the reference docx and the pdf geometry")
    run = [p for p in d.paragraphs if p.text.strip() and p.style.name in RUNNING and next(p._p.iter(qn("w:drawing")), None) is None]
    loose = [p for p in run if p.alignment != 3]
    if loose:
        bad.append(f"{len(loose)} running-text paragraphs are not justified, first: '{loose[0].text[:40]}': style/postprocess.py sets it")
    for i, t in enumerate(d.tables, 1):
        w = t._tbl.tblPr.find(qn("w:tblW"))
        if w is None or w.get(qn("w:type")) != "pct" or w.get(qn("w:w")) != "5000":
            bad.append(f"table {i} is not full text width: style/postprocess.py sets it")
    for i, t in enumerate(d.tables, 1):
        b = t._tbl.tblPr.find(qn("w:tblBorders"))
        if b is None or any(b.find(qn(f"w:{s}")) is None or b.find(qn(f"w:{s}")).get(qn("w:val")) != "nil" for s in ("top", "insideH", "insideV")):
            bad.append(f"table {i} is not journal style: style/postprocess.py sets it")
    if widths:
        got = sorted({round(sh.width.cm, 1) for sh in d.inline_shapes})
        off = [g for g in got if g not in widths]
        if off:
            bad.append(f"figure widths {off} cm are not one of {widths}: set width in media/figures.yml, not in the qmd")
    return bad


def check_pdf(path, req):
    out = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, check=True).stdout
    m = re.search(r"Page size:\s+([\d.]+) x ([\d.]+) pts", out)
    got = (round(float(m.group(1)) / 72, 1), round(float(m.group(2)) / 72, 1))
    if req["page"] and got != tuple(round(x, 1) for x in req["page"]):
        return [f"page size {got} in, expected {req['page']}: set papersize in _quarto.yml"]
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--publisher", choices=PUBLISHERS)
    ap.add_argument("--widths", help="allowed figure widths in cm, e.g. 9,14")
    a = ap.parse_args()
    f = Path(a.file)
    if f.suffix == ".pptx":
        ap.error("decks are checked by scientific-slides/scripts/check_slides.py")
    else:
        if not a.publisher:
            ap.error("--publisher is required for .docx and .pdf files")
        req = PUBLISHERS[a.publisher]
        if not req["page"]:
            print(f"{a.publisher}: page size and margins not specified in references/specs/, not checked")
        widths = [float(x) for x in a.widths.split(",")] if a.widths else None
        bad = check_docx(f, req, widths) if f.suffix == ".docx" else check_pdf(f, req)
    for b in bad:
        print("FAIL", b)
    print("ok" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
