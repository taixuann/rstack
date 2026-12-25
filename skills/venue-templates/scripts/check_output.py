#!/usr/bin/env python3
"""Check a built manuscript, SI (docx/pdf), or presentation (pptx) against output requirements.
Exit 1 on any failure; each failure names what to change.

  check_output.py <file.docx|file.pdf> --publisher acs|nature [--widths 9,14]
  check_output.py <file.pptx> [--font Arial,Helvetica]

A value the publisher does not state is printed as `not specified` and not checked."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

# page (inches) and margin (cm), as the publisher states them; None = not specified in references/specs/
PUBLISHERS = {"acs": {"page": (8.5, 11.0), "margin_cm": 2.54}, "nature": {"page": None, "margin_cm": None}}
RUNNING = ("Body Text", "First Paragraph", "SI Caption", "Bibliography", "VA_Figure_Caption", "VD_Table_Title", "Normal")
# a warning, not a failure: some are real science (Raman D1 band, vitamin B1)
INTERNAL_ID = re.compile(r"\b(?:(?i:frame) ?\d+|F\d\d|[ABDL][1-5]|U\d\d?|PSPP)\b")
OUTLINE_TITLES = {"outline", "table of contents", "contents", "agenda"}
BARE_CLOSING_TITLES = {"thank you", "thank you!", "thanks", "thanks!", "questions", "questions?", "q&a", "q & a"}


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


def _check_pptx_runs(runs, slide_num, allowed_fonts, min_spec_pt, label, bad):
    for r in runs:
        if not r.text.strip():
            continue
        snippet = r.text.strip()[:30]
        fname = r.font.name
        if fname is None or fname not in allowed_fonts:
            bad.append(f"slide {slide_num}: disallowed font {fname!r} on '{snippet}' (allowed: {allowed_fonts}): set font in slides.qmd / postprocess.py")
        if r.font.size is None:
            bad.append(f"slide {slide_num}: missing explicit font size on '{snippet}': postprocess.py must set Pt()")
        else:
            pt = r.font.size.pt
            if pt < 10.5:
                bad.append(f"slide {slide_num}: font size {pt:.1f} pt < 10.5 pt minimum floor on '{snippet}': split content instead of shrinking font")
            elif pt < min_spec_pt:
                bad.append(f"slide {slide_num}: {label} font size {pt:.1f} pt < {min_spec_pt:.1f} pt spec on '{snippet}'")


def _has_shadow_effect(shape) -> bool:
    """Return True if shape has a non-zero effectRef idx, non-empty effectLst, or effectDag."""
    from pptx.oxml.ns import qn
    el = shape._element
    style_el = el.find(qn("p:style"))
    if style_el is not None:
        eff_ref = style_el.find(qn("a:effectRef"))
        if eff_ref is not None and eff_ref.get("idx", "0") != "0":
            return True
    spPr = el.find(qn("p:spPr"))
    if spPr is not None:
        if spPr.find(qn("a:effectDag")) is not None:
            return True
        eff_lst = spPr.find(qn("a:effectLst"))
        if eff_lst is not None and len(eff_lst) > 0:
            return True
    return False


def check_pptx(path, allowed_fonts):
    from pptx import Presentation
    from pptx.enum.text import PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Emu

    prs = Presentation(path)
    bad = []
    w_in, h_in = prs.slide_width.inches, prs.slide_height.inches
    if abs(w_in - 13.333) > 0.05 or abs(h_in - 7.5) > 0.05:
        bad.append(f"slide dimensions {w_in:.3f} x {h_in:.3f} in, expected 13.333 x 7.500 in (+/- 0.05 in): run postprocess.py")

    total = len(prs.slides)
    if not total:
        bad.append("presentation has 0 slides")
        return bad

    tol = Emu(9144)  # 0.01 in rounding tolerance
    slide1_is_title = False
    last_title = ""
    numbers = {}  # "Fig." / "Scheme" -> last caption number
    appendix_from = None

    for n, slide in enumerate(prs.slides, 1):
        pics = [sh for sh in slide.shapes if sh.shape_type == 13]
        tables = [sh for sh in slide.shapes if sh.has_table]
        max_pt = 0.0
        has_title = False
        has_slide_num = False
        visible_texts = []
        slide_title_txt = ""

        for sh in slide.shapes:
            if (
                sh.left < -tol
                or sh.top < -tol
                or sh.left + sh.width > prs.slide_width + tol
                or sh.top + sh.height > prs.slide_height + tol
            ):
                bad.append(
                    f"slide {n}: shape overflows slide bounds "
                    f"(x={sh.left.inches:.2f}..{Emu(sh.left + sh.width).inches:.2f}, "
                    f"y={sh.top.inches:.2f}..{Emu(sh.top + sh.height).inches:.2f} in)"
                )

            if _has_shadow_effect(sh):
                bad.append(f"slide {n}: shape has shadow/effectRef (run strip_shadow in postprocess.py)")

            if sh.has_table:
                for row in sh.table.rows:
                    for cell in row.cells:
                        txt = cell.text_frame.text.strip()
                        if txt:
                            visible_texts.append(txt)
                        for p in cell.text_frame.paragraphs:
                            _check_pptx_runs(p.runs, n, allowed_fonts, 13.5, "table", bad)
            elif sh.has_text_frame:
                txt = sh.text_frame.text.strip()
                if not txt:
                    continue
                visible_texts.append(txt)
                is_footer = sh.top.inches >= 6.8
                is_band_kicker = (not is_footer) and (sh.top.inches >= 6.0) and (sh.left.inches < 2.1) and (txt.upper() in {"SUMMARY", "KEY POINTS", "QUESTION"})
                is_col_kicker = (not is_footer) and (1.5 <= sh.top.inches <= 1.8) and txt.isupper() and (len(txt) <= 45)
                is_h1 = (not is_footer) and (sh.top.inches < 0.7)
                is_caption = (not is_footer) and (not is_band_kicker) and bool(re.match(r"^(Fig\.|Scheme)\s*\d+", txt))
                is_h2_or_body = (not is_footer) and (not is_band_kicker) and (not is_col_kicker) and (not is_h1) and (not is_caption) and (sh.top.inches >= 0.8) and (not (len(txt) == 1 and txt in "ABC"))

                if is_caption:
                    kind, num = re.match(r"(Fig\.|Scheme)\s*(\d+)", txt).groups()
                    if int(num) != numbers.get(kind, 0) + 1:
                        bad.append(f"slide {n}: {kind} {num} out of sequence (expected {numbers.get(kind, 0) + 1}): renumber the captions")
                    numbers[kind] = int(num)
                    for p in sh.text_frame.paragraphs:
                        if p.text.strip() and p.alignment != PP_ALIGN.CENTER:
                            bad.append(f"slide {n}: figure caption '{p.text.strip()[:30]}' is not center-aligned (PP_ALIGN.CENTER)")

                if is_footer or is_band_kicker or is_col_kicker:
                    min_spec, label = 11.0, "footer/kicker"
                elif is_h1:
                    min_spec, label = 22.0, "H1"
                elif is_caption:
                    min_spec, label = 13.5, "caption"
                elif is_h2_or_body:
                    min_spec, label = 15.5, "H2/body"
                else:
                    min_spec, label = 11.0, "text"

                sh_max_pt = 0.0
                for p in sh.text_frame.paragraphs:
                    _check_pptx_runs(p.runs, n, allowed_fonts, min_spec, label, bad)
                    for r in p.runs:
                        if r.text.strip() and r.font.size is not None:
                            sh_max_pt = max(sh_max_pt, r.font.size.pt)
                max_pt = max(max_pt, sh_max_pt)

                if sh.top.inches < 0.8 and sh_max_pt >= 22.0:
                    has_title = True
                    if not slide_title_txt:
                        slide_title_txt = txt
                if is_footer and sh.left.inches >= w_in * 0.5 and re.fullmatch(r"\d+(\s*/\s*\d+)?", txt):
                    has_slide_num = True

        joined_visible = "\n".join(visible_texts)
        banned = [s for s in ("·", "…", "...") if s in joined_visible]
        if banned:
            bad.append(f"slide {n}: visible text contains {' '.join(banned)} (use ' - ' as separator; finish the sentence instead of an ellipsis)")
        # python-pptx cannot see these blocks, so postprocess.py and the checks above skip them
        if any(el.tag.endswith("}AlternateContent") for el in slide.shapes._spTree):
            bad.append(f"slide {n}: a `$...$` equation hides its whole text block from layout and checks: write *R*~s~, cm^2^ and Unicode symbols instead")
        if re.search(r"(Source:\s*data/|data/raw/|analysis/)", joined_visible):
            bad.append(f"slide {n}: internal repo/file path found on visible slide (keep provenance in YAML/speaker notes only)")

        bands = [t for t in visible_texts if t in {"SUMMARY", "KEY POINTS"}]  # QUESTION bands for the supervisor stay
        if bands:
            print(f"WARN slide {n}: takeaway band {bands[0]}: bands are opt-in, keep it only if the user asked")

        if appendix_from and slide_title_txt.strip().lower() == "proposed":
            bad.append(f"slide {n}: 'Proposed' comes after the appendix (slide {appendix_from}): move it before")

        if slide_title_txt.lower().startswith("appendix"):
            appendix_from = appendix_from or n
            bullets = sum(1 for sh in slide.shapes if sh.has_text_frame for p in sh.text_frame.paragraphs
                          if p._p.pPr is not None and p._p.pPr.find(qn("a:buChar")) is not None)
            if bullets > 3 and not tables:
                bad.append(f"slide {n}: appendix is a bullet wall ({bullets} bullets): use a compact table")

        if tables and not any(re.match(r"Table\s+\d+\.", t) for t in visible_texts):
            bad.append(f"slide {n}: table without a 'Table N.' caption above it: add a 'Table:' line in the notes")
        for t in visible_texts:
            m = re.match(r"Table\s+(\d+)\.", t)
            if m:
                if int(m.group(1)) != numbers.get("Table", 0) + 1:
                    bad.append(f"slide {n}: Table {m.group(1)} out of sequence")
                numbers["Table"] = int(m.group(1))
        for t in tables:
            if t.width.inches < 11.5 or sum(col.width for col in t.table.columns) < t.width - Emu(91440):
                bad.append(f"slide {n}: table does not span the content width: run postprocess.py")
            cells = [cell._tc.tcPr for row in t.table.rows for cell in row.cells]
            vertical = any(p is None or any(p.find(qn(f"a:{side}")) is None or p.find(qn(f"a:{side}")).find(qn("a:noFill")) is None
                                            for side in ("lnL", "lnR")) for p in cells)
            filled = any(p is not None and (p.find(qn("a:solidFill")) is not None) for p in cells)
            if vertical or filled:
                bad.append(f"slide {n}: table is not journal style (vertical lines or fills): run postprocess.py")

        ids = sorted(set(INTERNAL_ID.findall(joined_visible)))
        if ids:
            print(f"WARN slide {n}: internal labels {ids} on visible slide? use plain words (keep IDs in YAML/speaker notes)")

        if pics and slide_title_txt.strip().lower() not in OUTLINE_TITLES and not re.search(r"(Fig\.|Scheme)", joined_visible):
            bad.append(f"slide {n}: slide contains picture(s) without 'Fig.' or 'Scheme' numbering in visible text")

        is_title_slide = (slide.slide_layout.name == "Title Slide") or (max_pt >= 36.0 and not pics and not tables)
        if n == 1:
            slide1_is_title = is_title_slide
        if n == total:
            last_title = slide_title_txt

        if not is_title_slide:
            if not has_title:
                bad.append(f"slide {n}: missing non-empty H1 title (>= 22 pt at top)")
            if not has_slide_num:
                bad.append(f"slide {n}: missing slide number ('n / total') in right footer")

    if total >= 2:
        if not slide1_is_title:
            bad.append("slide 1: multi-slide deck must start with a Title slide")
        if last_title.strip().lower() in BARE_CLOSING_TITLES:
            bad.append(f"slide {total}: last slide title {last_title!r} is a bare closing slide; end on Conclusions/Summary instead")

    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--publisher", choices=PUBLISHERS)
    ap.add_argument("--widths", help="allowed figure widths in cm, e.g. 9,14")
    ap.add_argument("--font", default="Arial,Helvetica", help="comma-separated allowed fonts for .pptx (default: Arial,Helvetica)")
    a = ap.parse_args()
    f = Path(a.file)
    if f.suffix == ".pptx":
        allowed_fonts = [x.strip() for x in a.font.split(",") if x.strip()]
        bad = check_pptx(f, allowed_fonts)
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
