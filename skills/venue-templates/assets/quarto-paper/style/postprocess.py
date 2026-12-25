"""Post-render touch-up of rendered docx files: what pandoc cannot express.
  - running text gets Justify on the paragraph itself (Word ignores it when only the style has it);
    headings, titles, the contents list and the author line stay as styled
  - every table: journal style. Full text width; rules only under the header, between row groups (a blank
    first cell continues the group) and at the bottom; no fills; bold header and group names; numeric
    columns right-aligned, text left
  - a figure stays on the page with its caption (below), a table with its caption (above)
Quarto passes the rendered files in QUARTO_PROJECT_OUTPUT_FILES; argv works for manual runs.
Anything specific to one paper (a spanner header, one cell's alignment) belongs in that project's copy, not here."""
import os
import re
import sys
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

KEEP = ("Heading", "SI Title", "SI Paper Title", "SI Contents", "SI Authors", "BA_", "BB_")  # style-name prefixes left alone
NUMERIC = re.compile(r"^[-+−–]?\d[\d.,]*(\s*[±(]\s*[\d.,]+\)?)?\s*%?$")

def rule(tag, on):
    el = OxmlElement(f"w:{tag}")
    el.set(qn("w:val"), "single" if on else "nil")
    if on:
        el.set(qn("w:sz"), "8"); el.set(qn("w:color"), "000000")
    return el


def journal_table(t):
    pr = t._tbl.tblPr
    for tag in ("w:tblBorders", "w:shd", "w:tblLook"):
        for old in pr.findall(qn(tag)):
            pr.remove(old)
    borders = OxmlElement("w:tblBorders")  # direct formatting beats the reference doc's Table style
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        borders.append(rule(side, side == "bottom"))
    pr.append(borders)
    rows = t.rows
    text = [[c.text.strip() for c in r.cells] for r in rows]
    grouped = any(not r[0] for r in text[1:])
    numeric = [all(NUMERIC.match(r[j]) or not r[j] for r in text[1:]) and any(r[j] for r in text[1:])
               for j in range(len(text[0]))]
    for i, row in enumerate(rows):
        under = i == 0 or (grouped and i + 1 < len(text) and bool(text[i + 1][0]))
        for j, cell in enumerate(row.cells):
            tcPr = cell._tc.get_or_add_tcPr()
            for tag in ("w:tcBorders", "w:shd"):
                for old in tcPr.findall(qn(tag)):
                    tcPr.remove(old)
            b = OxmlElement("w:tcBorders")
            for side in ("left", "bottom", "right"):
                b.append(rule(side, side == "bottom" and (under or i + 1 == len(text))))
            tcPr.append(b)
            for para in cell.paragraphs:
                para.alignment = 2 if numeric[j] else 0
                if i == 0 or (grouped and j == 0):
                    for run in para.runs:
                        run.bold = True


files = os.environ.get("QUARTO_PROJECT_OUTPUT_FILES", "\n".join(sys.argv[1:])).split()
for path in (f for f in files if f.endswith(".docx")):
    d = Document(path)
    for para in d.paragraphs:
        has_pic = next(para._p.iter(qn("w:drawing")), None) is not None
        if para.text.strip() and para.alignment is None and not para.style.name.startswith(KEEP) and not has_pic:
            para.alignment = 3
    for t in d.tables:
        pr = t._tbl.tblPr
        for tag in ("w:tblW", "w:jc"):
            for old in pr.findall(qn(tag)):
                pr.remove(old)
        w = OxmlElement("w:tblW"); w.set(qn("w:type"), "pct"); w.set(qn("w:w"), "5000"); pr.append(w)
        j = OxmlElement("w:jc"); j.set(qn("w:val"), "center"); pr.append(j)
        journal_table(t)
    body = d.element.body
    kids = list(body)
    for i, el in enumerate(kids):
        if el.tag != qn("w:p"):
            continue
        has_pic = next(el.iter(qn("w:drawing")), None) is not None
        before_tbl = i + 1 < len(kids) and kids[i + 1].tag == qn("w:tbl")
        if has_pic or before_tbl:
            pPr = el.get_or_add_pPr()
            if pPr.find(qn("w:keepNext")) is None:
                pPr.insert(0, OxmlElement("w:keepNext"))
    d.save(path)
