"""Turn a journal's own Word manuscript into a pandoc reference-doc: keep page setup, headers, footers
and the journal's styles; drop the text; base the styles pandoc uses on the journal's styles.
Usage: make_reference_docx.py <journal.docx> <out.docx> [--section N] [--table-style-from si.docx]
Edit MAP for another publisher. Check the result in Word."""
import argparse
import copy
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

# pandoc style -> journal style it inherits from (ACS Word template names)
MAP = {
    "Body Text": "TA_Main_Text", "First Paragraph": "TA_Main_Text",
    "Heading 1": "Section_Title", "Heading 2": "Section_Title", "Heading 3": "Section_Title",
    "Bibliography": "TF_References_Section", "Compact": "TC_Table_Body",
    "Image Caption": "VA_Figure_Caption", "Table Caption": "VD_Table_Title",
}

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("out")
ap.add_argument("--section", type=int, default=0, help="which section's page setup to keep (0 = first)")
ap.add_argument("--table-style-from", help="docx whose 'Table' style is copied in")
a = ap.parse_args()

d = Document(a.src)
body = d.element.body
sects = list(body.iter(qn("w:sectPr")))
keep = copy.deepcopy(sects[a.section])
for t in keep.findall(qn("w:type")):
    keep.remove(t)  # a continuous break would be wrong for the only section
for c in list(body):
    body.remove(c)
body.append(keep)
# the text is gone, so its pictures are orphans: drop them (otherwise the file keeps tens of MB)
part = d.part
for rid, rel in list(part.rels.items()):
    if rel.reltype.endswith("/image"):
        del part.rels[rid]

for name, base in MAP.items():
    try:
        st = d.styles[name]
    except KeyError:
        st = d.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    st.base_style = d.styles[base]
for name in ("Compact", "Image Caption"):
    pf = d.styles[name].paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.line_spacing = 1.0

if a.table_style_from:
    src = Document(a.table_style_from).styles.element
    dst = d.styles.element
    for s in src.findall(qn("w:style")):
        if s.get(qn("w:styleId")) == "Table" and not any(x.get(qn("w:styleId")) == "Table" for x in dst):
            dst.append(copy.deepcopy(s))
d.save(a.out)
print("wrote", a.out)
