#!/usr/bin/env python3
"""Post-process Quarto-generated PPTX into a 16:9 (13.333 x 7.5 in) presentation.

Matches the reference deck layout:
- 0.89 in margins (11.55 in content width), Arial default (Helvetica via YAML `font:`).
- Zero shadow effects on all shapes, pictures, tables, and divider rules.
- Slide 1 Title Slide: 20 pt Bold #1F4E8C uppercase kicker, 44 pt (38 pt if > 40 chars)
  Bold #000000 title, rule, 20 pt Regular author/date, no footer.
- Content Slides: single-line H1 (24 pt Bold #000000) + single-line H2 (16 pt Bold #1F4E8C)
  above divider rule; figure zone (y=1.52, h=3.92 in; up to 4.64 without a band) with top-left A/B/C
  (24 pt Regular #000000); centered journal-style Fig. N. caption (14 pt Bold+Regular)
  at y=5.56 (follows the figure down to 6.28); journal-style tables (`Table:` note = caption above); optional takeaway band (SUMMARY / KEY POINTS / QUESTION) at y=6.16;
  12 pt right footer slide number (n / total) and Ref-only left footer.
"""
import os
import re
import sys
from pathlib import Path

import yaml
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).parent
SLIDE_W = Emu(12192000)  # 13.333... in (16:9 widescreen)
SLIDE_H = Emu(6858000)   # 7.5 in

DEFAULT_FONT = "Arial"
ALLOWED_FONTS = {"Arial", "Helvetica"}

# Palette
BLACK = "000000"
INK = "1B2430"
BLUE = "1F4E8C"
MUTED = "6B7280"

# Typography hierarchy (exact Pt on 13.333" x 7.5" canvas)
PT_KICKER = 20
PT_DECK_TITLE = 44
PT_DECK_TITLE_LONG = 38
PT_DATE_AUTHOR = 20
PT_H1 = 24
PT_H2 = 16
PT_PANEL_LETTER = 24
PT_BODY = 16
PT_CAPTION = 14
PT_BAND_KICKER = 12
PT_FOOTER = 12
PT_TABLE = 14

# Layout geometry (inches)
MARGIN_X = 0.89
CONTENT_W = 11.55
Y_FIG_TOP = 1.52
H_FIG = 3.92
Y_CAPTION = 5.56
NO_BAND_EXTRA = 0.72  # figure grows, caption drops, when there is no takeaway band
H_CAPTION = 0.50
Y_FOOTER = 6.93
NUMERIC = r"([-+−<>~≤≥]?\s*\d[\d.,]*(\s*[±(]\s*[\d.,]+\)?)?\s*%?)?"  # empty cells count
H_FOOTER = 0.28


def load_meta(qmd_path: Path) -> dict:
    """Parse YAML front-matter from slides.qmd."""
    if not qmd_path.exists():
        return {}
    text = qmd_path.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return {}
    return yaml.safe_load(m.group(1)) or {}


def resolve_font(meta: dict) -> str:
    """Return configured font family (Arial or Helvetica), defaulting to Arial."""
    font = str(meta.get("font") or DEFAULT_FONT).strip()
    return font if font in ALLOWED_FONTS else DEFAULT_FONT


def resolve_output_path() -> Path:
    """Resolve target .pptx path from QUARTO_PROJECT_OUTPUT_FILES, CLI arg, or default."""
    env_out = os.environ.get("QUARTO_PROJECT_OUTPUT_FILES", "").strip()
    if env_out:
        return Path(env_out.splitlines()[0])
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    for candidate in (HERE / "_output" / "slides.pptx", HERE / "slides.pptx"):
        if candidate.exists():
            return candidate
    return HERE / "_output" / "slides.pptx"


def strip_shadow(shape) -> None:
    """Remove any shadow or theme effectRef from a shape, picture, or rule."""
    if getattr(shape, "has_table", False):
        return  # python-pptx has no shadow API for tables, and they carry none
    shape.shadow.inherit = False
    el = shape._element
    spPr = el.find(qn("p:spPr"))
    if spPr is not None:
        for tag in ("a:effectLst", "a:effectDag"):
            for node in spPr.findall(qn(tag)):
                spPr.remove(node)
        spPr.append(parse_xml('<a:effectLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"/>'))
    style_el = el.find(qn("p:style"))
    if style_el is not None:
        eff_ref = style_el.find(qn("a:effectRef"))
        if eff_ref is not None:
            eff_ref.set("idx", "0")


def style_run(run, font_name: str, pt: float, color: str, bold: bool = False, italic: bool = False) -> None:
    """Apply explicit font name, Pt size, color, and weight to a text run."""
    f = run.font
    f.name = font_name
    f.size = Pt(pt)
    f.bold = bold
    if italic:
        f.italic = True
    f.color.rgb = RGBColor.from_string(color)


def add_textbox(slide, x_in: float, y_in: float, w_in: float, h_in: float,
                text: str, font_name: str, pt: float, color: str,
                bold: bool = False, align=PP_ALIGN.LEFT):
    """Create a borderless, zero-margin, shadow-free textbox with a single styled paragraph."""
    tb = slide.shapes.add_textbox(Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    strip_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    style_run(r, font_name, pt, color, bold=bold)
    return tb


def add_rule(slide, x_in: float, y_in: float, w_in: float, h_in: float, color: str) -> None:
    """Add a solid thin horizontal rule rectangle with no shadow."""
    ln = slide.shapes.add_shape(1, Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    ln.fill.solid()
    ln.fill.fore_color.rgb = RGBColor.from_string(color)
    ln.line.fill.background()
    strip_shadow(ln)


def place_picture(pic, x_in: float, y_in: float, w_in: float, h_in: float) -> tuple[float, float, float, float]:
    """Center and scale a picture inside (x_in, y_in, w_in, h_in); strip shadow and return (x, y, w, h) in inches."""
    strip_shadow(pic)
    iw, ih = pic.image.size
    sc = min(w_in / iw, h_in / ih)
    pw, ph = iw * sc, ih * sc
    px = x_in + (w_in - pw) / 2
    py = y_in + (h_in - ph) / 2
    pic.left = Inches(px)
    pic.top = Inches(py)
    pic.width = Inches(pw)
    pic.height = Inches(ph)
    return px, py, pw, ph


def _set_bullet(p, level: int) -> None:
    """Ensure clean bullet character and indentation on a paragraph."""
    pPr = p._p.get_or_add_pPr()
    for tag in ("a:buNone", "a:buAutoNum", "a:buChar"):
        el = pPr.find(qn(tag))
        if el is not None:
            pPr.remove(el)
    char = "•" if level == 0 else "–"
    pPr.append(parse_xml(f'<a:buChar xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" char="{char}"/>'))
    indent_emu = int(Inches(0.24))
    mar_l = int(Inches(0.26 + level * 0.26))
    pPr.set("marL", str(mar_l))
    pPr.set("indent", str(-indent_emu))


def add_body_box(slide, x_in: float, y_in: float, w_in: float, h_in: float,
                 paras_spec: list[tuple[int, list[tuple]]],
                 font_name: str, bulleted: bool = True) -> None:
    """Create a shadow-free body textbox preserving paragraph levels and bold/italic/sub/superscript runs."""
    tb = slide.shapes.add_textbox(Inches(x_in), Inches(y_in), Inches(w_in), Inches(h_in))
    strip_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for idx, (lvl, runs) in enumerate(paras_spec):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.level = lvl
        p.space_after = Pt(8)
        if bulleted:
            _set_bullet(p, lvl)
        for txt, is_bold, is_italic, baseline in runs:
            r = p.add_run()
            r.text = txt
            style_run(r, font_name, PT_BODY, INK, bold=is_bold, italic=is_italic)
            if baseline:
                r._r.get_or_add_rPr().set("baseline", baseline)


def extract_paras(shape) -> list[tuple[int, list[tuple]]]:
    """Extract paragraph levels and (text, bold, italic, baseline) runs from a shape."""
    out = []
    for p in shape.text_frame.paragraphs:
        runs = []
        for r in p.runs:
            if r.text:
                runs.append((r.text, bool(r.font.bold), bool(r.font.italic), r._r.get_or_add_rPr().get("baseline")))
        if not runs and p.text:
            runs.append((p.text, False, False, None))
        if runs:
            out.append((p.level, runs))
    return out


_DIRECTIVE_NAMES = ("Subtitle", "Caption", "Condition", "Ref", "Summary", "Key points", "Question", "Table")
_DIR_SPLIT_RE = re.compile(r"(?:[\x0b\n]+|\s+(?=(?:" + "|".join(_DIRECTIVE_NAMES) + r"):))")


def extract_note_directives(slide) -> dict[str, str]:
    """Extract note directives (Subtitle, Caption, Condition, Ref, Summary, Key points, Question)
    while preserving remaining speaker notes."""
    found: dict[str, str] = {}
    ntf = slide.notes_slide.notes_text_frame
    prefixes = tuple(f"{d}:" for d in _DIRECTIVE_NAMES)
    for para in list(ntf.paragraphs):
        lines = _DIR_SPLIT_RE.split(para.text)
        kept = []
        for line in lines:
            matched = False
            for pref in prefixes:
                if line.startswith(pref):
                    key = pref[:-1].lower()
                    val = line[len(pref):].strip()
                    if val:
                        found[key] = val
                    matched = True
                    break
            if not matched:
                kept.append(line)
        if len(kept) != len(lines):
            if any(k.strip() for k in kept):
                para.text = "\n".join(kept)
            else:
                para._p.getparent().remove(para._p)
    return found


def set_white_bg(slide) -> None:
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(255, 255, 255)


def is_title_slide(slide, idx: int, pics: list, tables: list, meta: dict) -> bool:
    """Detect title slide via layout name, CENTER_TITLE placeholder, or YAML metadata."""
    if slide.slide_layout.name == "Title Slide":
        return True
    for sh in slide.shapes:
        if sh.is_placeholder and sh.placeholder_format.type == 3:  # CENTER_TITLE
            return True
    if idx == 1 and not pics and not tables and meta.get("layout") == "title":
        return True
    return False


def render_title_slide(slide, meta: dict, font_name: str) -> None:
    """Render Slide 1 Title Slide matching the reference deck."""
    title_txt = ""
    sub_parts: list[str] = []
    date_txt = ""
    for sh in slide.shapes:
        if not sh.has_text_frame:
            continue
        ph_type = sh.placeholder_format.type if sh.is_placeholder else None
        txt = sh.text_frame.text.strip()
        if not txt:
            continue
        if ph_type in (1, 3):  # TITLE or CENTER_TITLE
            title_txt = txt
        elif ph_type == 4:  # SUBTITLE
            sub_parts = [s.strip() for s in re.split(r"[\x0b\n]+", txt) if s.strip()]
        elif ph_type == 16:  # DATE
            date_txt = txt
        elif not title_txt:
            title_txt = txt
        else:
            sub_parts.append(txt)

    for sh in list(slide.shapes):
        sh._element.getparent().remove(sh._element)

    set_white_bg(slide)

    kicker = str(meta.get("kicker") or (sub_parts[0] if sub_parts else "") or meta.get("subtitle") or "").strip().upper()
    if kicker:
        add_textbox(slide, MARGIN_X, 2.45, CONTENT_W, 0.38, kicker, font_name, PT_KICKER, BLUE, bold=True)

    deck_title = title_txt or str(meta.get("title", "Presentation"))
    title_pt = PT_DECK_TITLE_LONG if len(deck_title) > 40 else PT_DECK_TITLE
    add_textbox(slide, MARGIN_X, 2.90, CONTENT_W, 1.40, deck_title, font_name, title_pt, BLACK, bold=True)

    add_rule(slide, MARGIN_X, 4.45, CONTENT_W, 0.04, INK)

    author_parts = sub_parts[1:] if (sub_parts and not meta.get("kicker")) else sub_parts
    date_val = date_txt or str(meta.get("date") or meta.get("report-date") or "").strip()
    meta_line_parts = [p for p in [*author_parts, date_val] if p]
    if meta_line_parts:
        add_textbox(slide, MARGIN_X, 4.65, CONTENT_W, 0.45,
                    " - ".join(meta_line_parts), font_name, PT_DATE_AUTHOR, INK, bold=False)


def match_labels_to_pics(pics: list, text_shapes: list) -> tuple[list[str], list]:
    """Match caption text shapes to pictures by horizontal proximity; return (labels, remaining_text_shapes)."""
    labels = [""] * len(pics)
    used = set()
    for i, pic in enumerate(pics):
        pic_cx = pic.left + pic.width / 2
        best_j = None
        best_dist = float("inf")
        for j, sh in enumerate(text_shapes):
            if j in used:
                continue
            paras = extract_paras(sh)
            if len(paras) != 1:
                continue
            sh_cx = sh.left + sh.width / 2
            dist = abs(sh_cx - pic_cx)
            if dist < best_dist and dist < SLIDE_W * 0.25:
                best_dist = dist
                best_j = j
        if best_j is not None:
            labels[i] = text_shapes[best_j].text_frame.text.strip()
            used.add(best_j)
    remaining = [sh for j, sh in enumerate(text_shapes) if j not in used]
    return labels, remaining


def add_journal_caption(slide, y_in: float, cap_text: str, fig_num: int, font_name: str) -> None:
    """Render centered journal-style caption: bold 'Fig. N.' / 'Scheme N.' + regular description."""
    m = re.match(r"^((?:Fig\.|Scheme)\s*\d+\.?)\s*(.*)$", cap_text, re.DOTALL)
    if m:
        lead, body = m.group(1), m.group(2)
        if not lead.endswith("."):
            lead += "."
    else:
        lead, body = f"Fig. {fig_num}.", cap_text

    tb = slide.shapes.add_textbox(Inches(MARGIN_X), Inches(y_in), Inches(CONTENT_W), Inches(H_CAPTION))
    strip_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r_lead = p.add_run()
    r_lead.text = lead + (" " if body else "")
    style_run(r_lead, font_name, PT_CAPTION, INK, bold=True)
    if body:
        r_body = p.add_run()
        r_body.text = body
        style_run(r_body, font_name, PT_CAPTION, INK, bold=False)


def add_takeaway_band(slide, kicker: str, text: str, font_name: str) -> None:
    """Render optional bottom takeaway band: 12 pt Bold #1F4E8C kicker + 16 pt Regular #1B2430 text."""
    add_textbox(slide, MARGIN_X, 6.20, 1.18, 0.35, kicker.upper(), font_name, PT_BAND_KICKER, BLUE, bold=True)
    tb = slide.shapes.add_textbox(Inches(2.12), Inches(6.16), Inches(10.32), Inches(0.68))
    strip_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    items = [x.strip() for x in text.split("|") if x.strip()]
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(2)
        m = re.match(r"^(A|B|C|Left|Right)\s+(.*)$", item)
        if m:
            r_lbl = p.add_run()
            r_lbl.text = m.group(1) + "  "
            style_run(r_lbl, font_name, PT_BODY, INK, bold=True)
            r_txt = p.add_run()
            r_txt.text = m.group(2)
            style_run(r_txt, font_name, PT_BODY, INK, bold=False)
        else:
            r_txt = p.add_run()
            r_txt.text = item
            style_run(r_txt, font_name, PT_BODY, INK, bold=False)


def add_table_caption(slide, y_in: float, num: int, text: str, font_name: str) -> None:
    """Paper-style caption above the table: bold 'Table N.' + regular description."""
    tb = add_textbox(slide, MARGIN_X, y_in, CONTENT_W, 0.35, f"Table {num}. ", font_name, PT_BODY, BLACK, bold=True)
    r = tb.text_frame.paragraphs[0].add_run()
    r.text = text
    style_run(r, font_name, PT_BODY, BLACK)


def _set_rules(cell, top: bool, bottom: bool) -> None:
    """Horizontal rules only; vertical borders are explicitly off."""
    tcPr = cell._tc.get_or_add_tcPr()
    ns = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
    for i, (tag, on) in enumerate((("lnL", False), ("lnR", False), ("lnT", top), ("lnB", bottom))):
        for old in tcPr.findall(qn(f"a:{tag}")):
            tcPr.remove(old)
        fill = f'<a:solidFill><a:srgbClr val="{BLACK}"/></a:solidFill>' if on else "<a:noFill/>"
        tcPr.insert(i, parse_xml(f'<a:{tag} {ns} w="{int(Pt(1.25)) if on else 0}">{fill}</a:{tag}>'))


def style_paper_table(tbl_sh, y_in: float, font_name: str) -> None:
    """Journal table: rule under header and at bottom, rules between row groups, no fills.
    A blank first-column cell continues the group above; with no blanks there are no inner rules."""
    tbl = tbl_sh.table
    tblPr = tbl._tbl.tblPr
    for attr in ("firstRow", "bandRow", "firstCol", "lastRow", "lastCol", "bandCol"):
        tblPr.set(attr, "0")
    style_id = tblPr.find(qn("a:tableStyleId"))
    if style_id is not None:
        style_id.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # No Style, No Grid

    rows = list(tbl.rows)
    text = [[c.text.strip() for c in row.cells] for row in rows]
    grouped = any(not r[0] for r in text[1:])
    ncol = len(text[0])
    numeric = [all(re.fullmatch(NUMERIC, r[j]) for r in text[1:]) and any(r[j] for r in text[1:])
               for j in range(ncol)]
    weight = [min(max(max(len(r[j]) for r in text), 10), 40) for j in range(ncol)]
    for col, w in zip(tbl.columns, weight):
        col.width = int(Inches(CONTENT_W) * w / sum(weight))
    tbl_sh.left, tbl_sh.top, tbl_sh.width = Inches(MARGIN_X), Inches(y_in), Inches(CONTENT_W)
    tbl_sh.height = Inches(0.42 * len(rows))

    last = len(rows) - 1
    for i, row in enumerate(rows):
        row.height = Inches(0.42)
        starts_group = grouped and i > 1 and bool(text[i][0])
        ends_group = grouped and i < last and bool(text[i + 1][0])
        for j, cell in enumerate(row.cells):
            _set_rules(cell, top=(i == 1 or starts_group), bottom=(i == 0 or i == last or ends_group))
            cell.fill.background()
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.08)
            for para in cell.text_frame.paragraphs:
                para.alignment = PP_ALIGN.RIGHT if numeric[j] else PP_ALIGN.LEFT
                for r in para.runs:
                    style_run(r, font_name, PT_TABLE, BLACK, bold=(i == 0 or (grouped and j == 0)))


def render_content_slide(slide, n: int, total: int, fig_num: int, meta: dict, font_name: str,
                         pics: list, tables: list, text_shapes: list) -> int:
    """Lay out content slide with fixed 2-line header, figure zone, centered Fig. N. caption, and takeaway band."""
    title_shape = next(
        (x for x in slide.shapes if x.is_placeholder and x.placeholder_format.type == 1),
        None,
    )
    h1_text = title_shape.text_frame.text.strip() if title_shape else ""
    if not h1_text:
        h1_text = str(meta.get("section") or meta.get("title") or f"Slide {n}")

    title_el = title_shape._element if title_shape is not None else None
    other_texts = [
        x for x in text_shapes
        if x._element is not title_el and x.text_frame.text.strip()
    ]
    other_texts.sort(key=lambda x: (x.left, x.top))

    directives = extract_note_directives(slide)

    # Detect archetype before removing shapes
    if len(pics) >= 2:
        archetype = "figure-compare"
        pics = pics[:3]
        _, _ = match_labels_to_pics(pics, other_texts)
        body_shapes = []
    elif len(pics) == 1:
        _, remaining = match_labels_to_pics(pics, other_texts)
        if remaining or slide.slide_layout.name == "Two Content":
            archetype = "figure-text"
            body_shapes = remaining
        else:
            archetype = "figure-full"
            body_shapes = []
    else:
        archetype = "text-only"
        body_shapes = other_texts


    body_paras: list[tuple[int, list[tuple]]] = []
    for sh in body_shapes:
        body_paras.extend(extract_paras(sh))

    for sh in list(slide.shapes):
        if sh.shape_type != 13 and not sh.has_table:
            sh._element.getparent().remove(sh._element)

    set_white_bg(slide)

    # Fixed 2-line header above divider rule at y=1.32
    add_textbox(slide, MARGIN_X, 0.39, CONTENT_W, 0.45, h1_text, font_name, PT_H1, BLACK, bold=True)
    h2_sub = directives.get("subtitle") or str(meta.get("subtitle-bar") or meta.get("report-date") or "").strip()
    if h2_sub:
        add_textbox(slide, MARGIN_X, 0.88, CONTENT_W, 0.32, h2_sub, font_name, PT_H2, BLUE, bold=True)
    add_rule(slide, MARGIN_X, 1.32, CONTENT_W, 0.03, INK)

    band_kicker, band_text = "", ""
    for k in ("summary", "key points", "question"):
        if k in directives:
            band_kicker = k.upper()
            band_text = directives[k]
            break
    has_band = bool(band_text)
    extra = 0.0
    if pics and not has_band:
        box_w = {"figure-full": CONTENT_W, "figure-text": CONTENT_W * 0.58}.get(
            archetype, (CONTENT_W - (0.40 if len(pics) == 2 else 0.30) * (len(pics) - 1)) / len(pics))
        natural_h = max(box_w * p.image.size[1] / p.image.size[0] for p in pics)
        extra = min(NO_BAND_EXTRA, max(0.0, natural_h - H_FIG))  # a wide image keeps the normal layout
    h_fig = H_FIG + extra

    cap_parts = [directives.get("caption", ""), directives.get("condition", "")]
    cap_text = " ".join(p for p in cap_parts if p).strip()
    if pics and cap_text and not cap_text.startswith("Scheme"):
        fig_num += 1  # only captioned figures take a number, so the sequence has no gaps

    if archetype == "figure-compare":
        k = len(pics)
        gap = 0.40 if k == 2 else 0.30
        col_w = (CONTENT_W - gap * (k - 1)) / k
        panel_letters = ("A", "B", "C")
        for i, pic in enumerate(pics):
            x0 = MARGIN_X + i * (col_w + gap)
            px, py, _, _ = place_picture(pic, x0, Y_FIG_TOP, col_w, h_fig)
            add_textbox(slide, px + 0.07, py + 0.01, 0.40, 0.40,
                        panel_letters[i], font_name, PT_PANEL_LETTER, BLACK, bold=False)

    elif archetype == "figure-full":
        place_picture(pics[0], MARGIN_X, Y_FIG_TOP, CONTENT_W, h_fig)

    elif archetype == "figure-text":
        left_w = CONTENT_W * 0.58
        gap = CONTENT_W * 0.04
        right_x = MARGIN_X + left_w + gap
        right_w = CONTENT_W - left_w - gap
        place_picture(pics[0], MARGIN_X, Y_FIG_TOP, left_w, h_fig)
        if body_paras:
            add_body_box(slide, right_x, Y_FIG_TOP, right_w, h_fig, body_paras, font_name, bulleted=True)

    else:  # text-only
        cur_y = 1.55
        y_end = 5.95 if has_band else 6.75
        if len(body_shapes) == 2 and not tables and abs(body_shapes[1].left - body_shapes[0].left) > SLIDE_W * 0.25:
            col_w = 5.55
            col_xs = (MARGIN_X, 6.89)
            for col_x, col_sh in zip(col_xs, body_shapes):
                c_paras = extract_paras(col_sh)
                if not c_paras:
                    continue
                first_runs = c_paras[0][1]
                first_txt = "".join(t for t, *_ in first_runs).strip()
                all_bold = all(r[1] for r in first_runs)
                if len(c_paras) > 1 and (all_bold or len(first_txt) <= 45):
                    add_textbox(slide, col_x, 1.65, col_w, 0.32, first_txt.upper(),
                                font_name, PT_BAND_KICKER, BLUE, bold=True)
                    add_body_box(slide, col_x, 2.00, col_w, y_end - 2.00,
                                 c_paras[1:], font_name, bulleted=True)
                else:
                    add_body_box(slide, col_x, 1.65, col_w, y_end - 1.65,
                                 c_paras, font_name, bulleted=len(c_paras) > 1)
        else:
            if body_paras:
                text_h = (y_end - cur_y) * (0.45 if tables else 1.0)
                add_body_box(slide, MARGIN_X, cur_y, CONTENT_W, text_h,
                             body_paras, font_name, bulleted=len(body_paras) > 1)
                cur_y += text_h + 0.15
            for tbl_sh in tables:
                if directives.get("table"):
                    meta["table_num"] = meta.get("table_num", 0) + 1
                    add_table_caption(slide, cur_y, meta["table_num"], directives["table"], font_name)
                    cur_y += 0.55
                style_paper_table(tbl_sh, cur_y, font_name)
                cur_y += Emu(tbl_sh.height).inches + 0.25

    if pics and cap_text:
        add_journal_caption(slide, Y_CAPTION + extra, cap_text, fig_num, font_name)

    if has_band:
        add_takeaway_band(slide, band_kicker, band_text, font_name)

    # Footer: left only if Ref: / ref: is present; right always shows "n / total"
    ref_txt = directives.get("ref") or str(meta.get("ref") or "").strip()
    if ref_txt:
        add_textbox(slide, MARGIN_X, Y_FOOTER, 9.80, H_FOOTER, ref_txt, font_name, PT_FOOTER, MUTED)
    add_textbox(slide, 10.94, Y_FOOTER, 1.50, H_FOOTER,
                f"{n} / {total}", font_name, PT_FOOTER, MUTED, align=PP_ALIGN.RIGHT)

    return fig_num


def process_presentation(out_path: Path, qmd_path: Path) -> None:
    """Apply 16:9 canvas, typography, and layout archetypes to out_path."""
    meta = load_meta(qmd_path)
    font_name = resolve_font(meta)
    prs = Presentation(out_path)
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    total = len(prs.slides)
    fig_num = 0
    for n, slide in enumerate(prs.slides, 1):
        pics = sorted([x for x in slide.shapes if x.shape_type == 13], key=lambda x: x.left)
        tables = [x for x in slide.shapes if x.has_table]
        text_shapes = [x for x in slide.shapes if x.has_text_frame and not x.has_table]

        if is_title_slide(slide, n, pics, tables, meta):
            render_title_slide(slide, meta, font_name)
        else:
            fig_num = render_content_slide(slide, n, total, fig_num, meta, font_name, pics, tables, text_shapes)

    prs.save(out_path)
    print(f"laid out {out_path} ({total} slides, {font_name}, 13.333x7.5 in)")


if __name__ == "__main__":
    out = resolve_output_path()
    qmd = out.parent.parent / "slides.qmd" if out.parent.name == "_output" else out.parent / "slides.qmd"
    if not qmd.exists():
        qmd = HERE / "slides.qmd"
    process_presentation(out, qmd)
