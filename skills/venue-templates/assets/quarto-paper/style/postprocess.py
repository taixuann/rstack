"""Post-render touch-up of rendered docx files: what pandoc cannot express.
  - running text gets Justify on the paragraph itself (Word ignores it when only the style has it);
    headings, titles, the contents list and the author line stay as styled
  - every table: full text width, centred; numeric cells centred, text cells justified
  - a figure stays on the page with its caption (below), a table with its caption (above)
Quarto passes the rendered files in QUARTO_PROJECT_OUTPUT_FILES; argv works for manual runs.
Anything specific to one paper (a table rule, one cell's alignment) belongs in that project's copy, not here."""
import os
import re
import sys
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

KEEP = ("Heading", "SI Title", "SI Paper Title", "SI Contents", "SI Authors", "BA_", "BB_")  # style-name prefixes left alone
NUMERIC = re.compile(r"^[-+−–]?\d[\d.,]*(\s*[±(]\s*[\d.,]+\)?)?\s*%?$")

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
        for r in t.rows:
            for c in r.cells:
                for para in c.paragraphs:
                    para.alignment = 1 if NUMERIC.match(para.text.strip()) else 3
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
