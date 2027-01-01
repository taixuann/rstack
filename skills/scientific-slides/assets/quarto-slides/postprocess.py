#!/usr/bin/env python3
"""Post-process the Quarto .pptx into the deck layout.

Every size, colour and position comes from the theme (themes/*.yaml, `slide-theme:` in slides.qmd).
The background is always white. Layouts: title, figure-full, figure-compare, figure-text, text-only.
"""
import copy
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from lxml import etree  # a python-pptx dependency
from PIL import Image, ImageFont  # a python-pptx dependency
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.util import Emu, Inches, Pt

from theme import color, front_matter, load_theme

HERE = Path(__file__).parent
ALIGN = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}
T: dict = {}  # the loaded theme, set in process_presentation


def C(name: str) -> str:
    return color(T, name)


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


def add_text(slide, x_in: float, w_in: float, spec: dict, text: str, font_name: str,
             y_in: float | None = None, align=PP_ALIGN.LEFT, size=None):
    """A one-paragraph textbox styled by a theme entry (size, color, bold, y, height)."""
    return add_textbox(slide, x_in, spec["y"] if y_in is None else y_in, w_in, spec["height"], text, font_name,
                       size or spec["size"], C(spec["color"]), bold=spec.get("bold", False), align=align)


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
    indent_emu = int(Inches(T["body"]["bullet_indent"]))
    mar_l = int(Inches(T["body"]["bullet_margin"] + level * T["body"]["level_step"]))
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
        p.space_after = Pt(T["body"]["space_after"])
        if bulleted:
            _set_bullet(p, lvl)
        for txt, is_bold, is_italic, baseline in runs:
            r = p.add_run()
            r.text = txt
            style_run(r, font_name, T["body"]["size"], C(T["body"]["color"]), bold=is_bold, italic=is_italic)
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


_DIRECTIVE_NAMES = ("Subtitle", "Caption", "Condition", "Ref", "Summary", "Key points", "Question", "Plan", "Table", "Layout")
_DIR_SPLIT_RE = re.compile(r"(?:[\x0b\n]+|\s+(?=(?:" + "|".join(_DIRECTIVE_NAMES) + r"|Section|Anchor|Panel):))")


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

    tp, x, w = T["title_page"], T["canvas"]["margin"], T["canvas"]["content_width"]
    kicker = str(meta.get("kicker") or (sub_parts[0] if sub_parts else "") or meta.get("subtitle") or "").strip().upper()
    if kicker:
        add_text(slide, x, w, tp["kicker"], kicker, font_name)

    deck_title = title_txt or str(meta.get("title", "Presentation"))
    size = tp["title"]["size_long" if len(deck_title) > tp["title"]["long_over_chars"] else "size"]
    add_text(slide, x, w, tp["title"], deck_title, font_name, size=size)

    add_rule(slide, x, tp["rule"]["y"], w, tp["rule"]["thickness"], C(tp["rule"]["color"]))

    author_parts = sub_parts[1:] if (sub_parts and not meta.get("kicker")) else sub_parts
    date_val = date_txt or str(meta.get("date") or meta.get("report-date") or "").strip()
    meta_line_parts = [p for p in [*author_parts, date_val] if p]
    if meta_line_parts:
        add_text(slide, x, w, tp["author"], " - ".join(meta_line_parts), font_name)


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


def add_journal_caption(slide, y_in: float, cap_text: str, fig_num: int, font_name: str,
                        x_in: float | None = None, w_in: float | None = None, h_in: float | None = None) -> None:
    """Render centered journal-style caption: bold 'Fig. N.' / 'Scheme N.' + regular description."""
    m = re.match(r"^((?:Fig\.|Scheme)\s*\d+\.?)\s*(.*)$", cap_text, re.DOTALL)
    if m:
        lead, body = m.group(1), m.group(2)
        if not lead.endswith("."):
            lead += "."
    else:
        lead, body = f"Fig. {fig_num}.", cap_text

    cap = T["caption"]
    tb = slide.shapes.add_textbox(Inches(T["canvas"]["margin"] if x_in is None else x_in), Inches(y_in),
                                  Inches(w_in or T["canvas"]["content_width"]), Inches(h_in or cap["height"]))
    strip_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = ALIGN[cap["align"]]
    r_lead = p.add_run()
    r_lead.text = lead + (" " if body else "")
    style_run(r_lead, font_name, cap["size"], C(cap["color"]), bold=cap["label_bold"])
    if body:
        r_body = p.add_run()
        r_body.text = body
        style_run(r_body, font_name, cap["size"], C(cap["color"]), bold=False)


def add_takeaway_band(slide, kicker: str, text: str, font_name: str) -> None:
    """Optional band under the caption: a small label and the text."""
    band, x = T["band"], T["canvas"]["margin"]
    label, body = band["label"], band["text"]
    add_text(slide, x, label["width"], label, kicker.upper(), font_name, y_in=band["y"] + label["dy"])
    tb = slide.shapes.add_textbox(Inches(x + body["x_offset"]), Inches(band["y"]),
                                  Inches(T["canvas"]["content_width"] - body["x_offset"]), Inches(body["height"]))
    strip_shadow(tb)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    items = [x.strip() for x in text.split("|") if x.strip()]
    ink = C(body["color"])
    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(body["space_after"])
        m = re.match(r"^(A|B|C|Left|Right)\s+(.*)$", item)
        if m:
            r_lbl = p.add_run()
            r_lbl.text = m.group(1) + "  "
            style_run(r_lbl, font_name, body["size"], ink, bold=True)
            r_txt = p.add_run()
            r_txt.text = m.group(2)
            style_run(r_txt, font_name, body["size"], ink, bold=False)
        else:
            r_txt = p.add_run()
            r_txt.text = item
            style_run(r_txt, font_name, body["size"], ink, bold=False)


def add_table_caption(slide, y_in: float, num: int, text: str, font_name: str) -> None:
    """Paper-style caption above the table: bold 'Table N.' + regular description."""
    m = re.match(r"^Table\s*\d+\.?\s*(.*)$", text, re.DOTALL)
    body = m.group(1) if m else text
    cap = T["table"]["caption"]
    tb = add_textbox(slide, T["canvas"]["margin"], y_in, T["canvas"]["content_width"], cap["height"],
                     f"Table {num}. ", font_name, cap["size"], C(cap["color"]), bold=True)
    if body:
        r = tb.text_frame.paragraphs[0].add_run()
        r.text = body
        style_run(r, font_name, cap["size"], C(cap["color"]))
    tb.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER   # captions are centred, above tables and below figures


def _set_rules(cell, top: bool, bottom: bool) -> None:
    """Horizontal rules only; vertical borders are explicitly off."""
    tcPr = cell._tc.get_or_add_tcPr()
    ns = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
    for i, (tag, on) in enumerate((("lnL", False), ("lnR", False), ("lnT", top), ("lnB", bottom))):
        for old in tcPr.findall(qn(f"a:{tag}")):
            tcPr.remove(old)
        fill = f'<a:solidFill><a:srgbClr val="{C(T["table"]["rule_color"])}"/></a:solidFill>' if on else "<a:noFill/>"
        tcPr.insert(i, parse_xml(f'<a:{tag} {ns} w="{int(Pt(T["table"]["rule_pt"])) if on else 0}">{fill}</a:{tag}>'))


def group_header(tbl) -> int:
    """Turn headers written `Group :: Column` into two header rows with the group merged.
    Returns the number of header rows."""
    head = [c.text.strip() for c in tbl.rows[0].cells]
    if not any("::" in h for h in head):
        return 1
    parts = [[s.strip() for s in h.split("::", 1)] if "::" in h else ["", h] for h in head]
    first = tbl._tbl.tr_lst[0]
    first.addprevious(copy.deepcopy(first))
    j = 0
    while j < len(parts):
        group, name = parts[j]
        end = j
        while group and end + 1 < len(parts) and parts[end + 1][0] == group:
            end += 1
        for k in range(j, end + 1):
            tbl.cell(0, k).text = (group or name) if k == j else ""
            tbl.cell(1, k).text = parts[k][1] if group else ""
        if not group:
            tbl.cell(0, j).merge(tbl.cell(1, j))
        elif end > j:
            tbl.cell(0, j).merge(tbl.cell(0, end))
        j = end + 1
    return 2


def style_paper_table(tbl_sh, y_in: float, font_name: str) -> None:
    """Journal table: rule under header and at bottom, rules between row groups, no fills.
    A blank first-column cell continues the group above; with no blanks there are no inner rules."""
    table, width = T["table"], T["canvas"]["content_width"]
    tbl = tbl_sh.table
    tblPr = tbl._tbl.tblPr
    for attr in ("firstRow", "bandRow", "firstCol", "lastRow", "lastCol", "bandCol"):
        tblPr.set(attr, "0")
    style_id = tblPr.find(qn("a:tableStyleId"))
    if style_id is not None:
        style_id.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # No Style, No Grid

    heads = group_header(tbl)
    rows = list(tbl.rows)
    text = [[c.text.strip() for c in row.cells] for row in rows]
    grouped = any(not r[0] for r in text[heads:])
    ncol = len(text[0])
    pad, floor = (5, 13) if heads == 2 else (0, 10)  # grouped headers mean many short columns: keep each on one line
    weight = [min(max(max(len(r[j]) for r in text[heads - 1:]) + pad, floor), 40) for j in range(ncol)]
    for col, w in zip(tbl.columns, weight):
        col.width = int(Inches(width) * w / sum(weight))
    tbl_sh.left, tbl_sh.top, tbl_sh.width = Inches(T["canvas"]["margin"]), Inches(y_in), Inches(width)
    tbl_sh.height = Inches(table["row_height"] * len(rows))

    last = len(rows) - 1
    for i, row in enumerate(rows):
        row.height = Inches(table["row_height"])
        starts_group = grouped and i > heads and bool(text[i][0])
        ends_group = grouped and heads <= i < last and bool(text[i + 1][0])
        for j, cell in enumerate(row.cells):
            under_header = i == heads - 1 or (i < heads - 1 and bool(text[i + 1][j]))  # also under a group name
            _set_rules(cell, top=(i == heads or starts_group), bottom=(under_header or i == last or ends_group))
            cell.fill.background()
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(table["cell_margin"] / heads)  # many columns: thinner margins
            for para in cell.text_frame.paragraphs:
                para.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER   # row labels left, every value centred
                for r in para.runs:
                    style_run(r, font_name, table["size"], C(table["color"]), bold=(i < heads or (grouped and j == 0)))


def wrap_lines(text: str, pt: float, bold: bool, width_in: float) -> list[str]:
    """Break `text` ourselves, with a margin, so no renderer re-wraps it and its height is known exactly.
    A break at " - " is preferred. Measured in Arial when it can be loaded."""
    try:
        font = ImageFont.truetype("Arial Bold.ttf" if bold else "Arial.ttf", round(pt * 10))
        measure = font.getlength                                   # in tenths of a point at this size
    except OSError:
        measure = lambda s: len(s) * pt * 10 * (0.6 if bold else 0.54)
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and measure(trial) > width_in * 720 * 0.92:
            head, dash, tail = line.rpartition(" - ")
            if dash and measure(f"{tail} {word}") <= width_in * 720 * 0.92:
                lines.append(f"{head} -")
                line = f"{tail} {word}"
            else:
                lines.append(line)
                line = word
        else:
            line = trial
    return lines + [line]


def add_lines(slide, x: float, y: float, w: float, lines: list[str], font_name: str, pt: float, color: str) -> float:
    """One bold textbox with exactly these lines; returns its height in inches."""
    height = len(lines) * pt * 1.2 / 72
    box = add_textbox(slide, x, y, w, height, lines[0], font_name, pt, color, bold=True)
    para = box.text_frame.paragraphs[0]
    for text in lines[1:]:
        para.add_line_break()
        run = para.add_run()
        run.text = text
        style_run(run, font_name, pt, color, bold=True)
    return height


def _rgb(im: Image.Image) -> Image.Image:
    """Flatten transparent images onto white so white-border trimming does not see alpha as ink."""
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        bg = Image.new("RGB", im.size, (255, 255, 255))
        rgba = im.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[3])
        return bg
    return im.convert("RGB")


def trim_panels(slide, pics) -> list:
    """Cut the white border off the deck's copy of each panel (the figure file is not touched) and return the new pixel
    sizes. Panels of one pixel size get one shared cut, so their axes stay aligned. Crops PNG pixels directly rather
    than using PowerPoint's crop property, which LibreOffice ignores on PDF export."""
    Image.MAX_IMAGE_PIXELS = None
    parts = [slide.part.related_part(pic._element.blip_rId) for pic in pics]
    images = [_rgb(Image.open(io.BytesIO(part.blob))) for part in parts]
    boxes = [im.convert("L").point(lambda v: 255 if v < 250 else 0).getbbox() or (0, 0, *im.size) for im in images]
    if len({im.size for im in images}) == 1:
        boxes = [tuple(f(box[k] for box in boxes) for k, f in enumerate((min, min, max, max)))] * len(boxes)
    sizes = []
    for part, im, (l, t, r, b) in zip(parts, images, boxes):
        pad = round(0.008 * im.width)
        cut = im.crop((max(l - pad, 0), max(t - pad, 0), min(r + pad, im.width), min(b + pad, im.height)))
        out = io.BytesIO()
        cut.save(out, "PNG")
        part._blob = out.getvalue()
        sizes.append(cut.size)
    return sizes


def place_panels(slide, pics, font_name: str) -> None:
    """Page types "panels A B" and "panels A B C": as large as the page allows, white border cropped, one scale,
    each letter drawn above its panel's top left. The caption then sits right under them."""
    p = {"margin": 0.3, "gap": 0.15, "top": 1.45, "letter": 0.38, "bottom": 6.05, **T.get("panels", {})}
    letter = T["figure"]["panel_letter"]
    k = len(pics)
    col = (T["canvas"]["width"] - 2 * p["margin"] - p["gap"] * (k - 1)) / k
    sizes = trim_panels(slide, pics)
    room = p["bottom"] - p["top"] - p["letter"]
    scale = min(min(col / w, room / h) for w, h in sizes)                      # inches per pixel
    y = p["top"] + p["letter"] + (room - max(h for _, h in sizes) * scale) / 2
    for i, (pic, (w, h)) in enumerate(zip(pics, sizes)):
        x = p["margin"] + i * (col + p["gap"]) + (col - w * scale) / 2
        strip_shadow(pic)
        pic.left, pic.top, pic.width, pic.height = Inches(x), Inches(y), Inches(w * scale), Inches(h * scale)
        add_textbox(slide, x + letter["dx"], y - p["letter"], letter["box"], letter["box"], "ABC"[i], font_name,
                    letter["size"], C(letter["color"]), bold=letter["bold"])


def is_draft_deck(meta: dict) -> bool:
    return str(meta.get("figures", "")).strip().lower() == "draft"


def render_side_slide(slide, n: int, total: int, fig_num: int, font_name: str, pic,
                      h1: str, h2: str, cap: str, ref: str, inset=None) -> int:
    """`Layout: side` - one figure at full slide height on the left; heading, rule, caption and page number in a
    right-hand column. The rule sits directly under the heading, however many lines the heading wraps to."""
    hd, foot, c = T["header"], T["footer"], T["caption"]
    side = {"pad": 0.12, "gap": 0.2, "column_min": 2.7, "h1_size": 22, "space": 0.1, **T.get("side", {})}
    page_w, page_h = T["canvas"]["width"], T["canvas"]["height"]
    pad, space = side["pad"], side["space"]
    iw, ih = pic.image.size
    fig_w = min((page_h - 2 * pad) * iw / ih, page_w - 2 * pad - side["gap"] - side["column_min"])
    for sh in list(slide.shapes):
        if sh.shape_type != 13:
            sh._element.getparent().remove(sh._element)
    set_white_bg(slide)
    mx, my, _, _ = place_picture(pic, pad, pad, fig_w, page_h - 2 * pad)
    letter = T["figure"]["panel_letter"]
    x = pad + fig_w + side["gap"]
    w = page_w - x - 0.2
    y = hd["h1"]["y"]
    for text, size, color in ((h1, side["h1_size"], hd["h1"]["color"]), (h2, hd["h2"]["size"], hd["h2"]["color"])):
        if text:
            y += add_lines(slide, x, y, w, wrap_lines(text, size, True, w), font_name, size, C(color)) + space
    add_rule(slide, x, y, w, hd["rule"]["thickness"], C(hd["rule"]["color"]))
    y += hd["rule"]["thickness"] + 2 * space
    if cap:
        if not cap.startswith("Scheme"):
            fig_num += 1
        full_cap = cap if re.match(r"^(?:Fig\.|Scheme)\s*\d+\.?", cap) else f"Fig. {fig_num}. {cap}"
        height = (len(wrap_lines(full_cap, c["size"], False, w)) * c["size"] * 1.2 / 72 if inset is not None
                  else foot["y"] - foot["height"] - y)
        add_journal_caption(slide, y, cap, fig_num, font_name, x, w, height)
        y += height + space
    if inset is not None:                      # a second figure sits in the column, under the caption
        ix, iy, _, _ = place_picture(inset, x + letter["box"], y, w - letter["box"],
                                     foot["y"] - y - (foot["height"] if ref else 0))
        for text, lx, ly in (("A", mx + letter["dx"], my + letter["dy"]), ("B", ix - letter["box"], iy)):
            add_textbox(slide, lx, ly, letter["box"], letter["box"], text, font_name, letter["size"],
                        C(letter["color"]), bold=letter["bold"])
    if ref:
        add_text(slide, x, w, foot, ref, font_name, y_in=foot["y"] - foot["height"])
    add_text(slide, page_w - 0.2 - foot["number_width"], foot["number_width"], foot, f"{n} / {total}",
             font_name, align=PP_ALIGN.RIGHT)
    return fig_num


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

    if directives.get("layout", "").lower() == "side":
        if len(pics) in (1, 2) and not tables and not other_texts and not {"summary", "key points", "question", "plan"} & set(directives):
            cap = " ".join(p for p in (directives.get("caption"), directives.get("condition")) if p)
            ref = directives.get("ref", "")
            if is_draft_deck(meta):
                ref = f"DRAFT - {ref}" if ref else "DRAFT"
            return render_side_slide(slide, n, total, fig_num, font_name, pics[0], h1_text,
                                     directives.get("subtitle", ""), cap, ref,
                                     pics[1] if len(pics) == 2 else None)
        print(f"WARN slide {n}: `Layout: side` needs one figure (plus at most one inset) and no body text, table or band; normal layout used")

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

    hd, fg, tx = T["header"], T["figure"], T["text_page"]
    x0_page, width = T["canvas"]["margin"], T["canvas"]["content_width"]
    add_text(slide, x0_page, width, hd["h1"], h1_text, font_name)
    h2_sub = directives.get("subtitle") or str(meta.get("subtitle-bar") or meta.get("report-date") or "").strip()
    if h2_sub:
        add_text(slide, x0_page, width, hd["h2"], h2_sub, font_name)
    add_rule(slide, x0_page, hd["rule"]["y"], width, hd["rule"]["thickness"], C(hd["rule"]["color"]))

    band_kicker, band_text = "", ""
    for k in ("plan", "summary", "key points", "question"):
        if k in directives:
            band_kicker = k.upper()
            band_text = directives[k]
            break
    has_band = bool(band_text)
    extra = 0.0
    gap_of = lambda k: fg["gap_two"] if k == 2 else fg["gap_three"]
    if pics and not has_band:
        box_w = {"figure-full": width, "figure-text": width * fg["text_split"]}.get(
            archetype, (width - gap_of(len(pics)) * (len(pics) - 1)) / len(pics))
        natural_h = max(box_w * p.image.size[1] / p.image.size[0] for p in pics)
        room = round(fg["height_without_band"] - fg["height"], 4)
        extra = min(room, max(0.0, natural_h - fg["height"]))  # a wide image keeps the normal layout
    h_fig = fg["height"] + extra

    cap_parts = [directives.get("caption", ""), directives.get("condition", "")]
    cap_text = " ".join(p for p in cap_parts if p).strip()
    if pics and cap_text and not cap_text.startswith("Scheme"):
        fig_num += 1  # only captioned figures take a number, so the sequence has no gaps

    top = fg["top"]
    panels = archetype == "figure-compare" and not has_band
    if panels:
        place_panels(slide, pics, font_name)

    elif archetype == "figure-compare":
        k = len(pics)
        gap = gap_of(k)
        col_w = (width - gap * (k - 1)) / k
        letter = fg["panel_letter"]
        for i, pic in enumerate(pics):
            x0 = x0_page + i * (col_w + gap)
            px, py, _, _ = place_picture(pic, x0, top, col_w, h_fig)
            add_textbox(slide, px + letter["dx"], py + letter["dy"], letter["box"], letter["box"],
                        "ABC"[i], font_name, letter["size"], C(letter["color"]), bold=letter["bold"])

    elif archetype == "figure-full":
        place_picture(pics[0], x0_page, top, width, h_fig)

    elif archetype == "figure-text":
        left_w = width * fg["text_split"]
        gap = width * fg["text_gap"]
        right_x = x0_page + left_w + gap
        right_w = width - left_w - gap
        place_picture(pics[0], x0_page, top, left_w, h_fig)
        if body_paras:
            add_body_box(slide, right_x, top, right_w, h_fig, body_paras, font_name, bulleted=True)

    else:  # text-only (single-column only; no 2-column bullet walls)
        cur_y = tx["top"]
        y_end = tx["bottom_with_band"] if has_band else tx["bottom"]
        if body_paras:
            text_h = (y_end - cur_y) * (tx["table_share"] if tables else 1.0)
            add_body_box(slide, x0_page, cur_y, width, text_h,
                         body_paras, font_name, bulleted=len(body_paras) > 1)
            cur_y += text_h + tx["block_gap"]
        for tbl_sh in tables:
            if directives.get("table"):
                meta["table_num"] = meta.get("table_num", 0) + 1
                add_table_caption(slide, cur_y, meta["table_num"], directives["table"], font_name)
                cur_y += T["table"]["caption"]["space"]
            style_paper_table(tbl_sh, cur_y, font_name)
            cur_y += Emu(tbl_sh.height).inches + T["table"]["gap_after"]

    if pics and cap_text:
        lowest = max((pic.top + pic.height) / 914400 for pic in pics)      # the caption follows its figure
        add_journal_caption(slide, lowest + 0.14 if panels else min(T["caption"]["y"] + extra, lowest + 0.14),
                            cap_text, fig_num, font_name)

    if has_band:
        add_takeaway_band(slide, band_kicker, band_text, font_name)

    # Footer: left shows DRAFT (when figures: draft) and/or Ref:; right always shows "n / total"
    ref_txt = directives.get("ref") or str(meta.get("ref") or "").strip()
    if is_draft_deck(meta):
        ref_txt = f"DRAFT - {ref_txt}" if ref_txt else "DRAFT"
    foot = T["footer"]
    if ref_txt:
        add_text(slide, x0_page, foot["ref_width"], foot, ref_txt, font_name)
    add_text(slide, x0_page + width - foot["number_width"], foot["number_width"], foot,
             f"{n} / {total}", font_name, align=PP_ALIGN.RIGHT)

    return fig_num


def note_values(slide, key: str) -> list[str]:
    """Values of `key: value` note lines; Pandoc may have joined the lines with spaces."""
    notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
    return [line[len(key) + 1:].strip() for line in _DIR_SPLIT_RE.split(notes) if line.startswith(key + ":")]


def resolve_anchor_links(prs) -> None:
    """A link "#id" in the text jumps to the slide whose notes have `Anchor: id` (pandoc leaves it a dead web link)."""
    where = {}
    for slide in prs.slides:
        for name in note_values(slide, "Anchor"):
            where[name] = slide
    for slide in prs.slides:
        for link in list(slide._element.iter(qn("a:hlinkClick"))):
            old = link.get(qn("r:id"))
            rel = slide.part.rels[old]
            if not (rel.is_external and rel.target_ref.startswith("#")):
                continue
            name = rel.target_ref[1:]
            if name not in where:
                raise SystemExit(f"link #{name}: no slide has `Anchor: {name}` in its notes")
            target = where[name]
            link.set(qn("r:id"), slide.part.relate_to(target.part, RT.SLIDE))
            link.set("action", "ppaction://hlinksldjump")
            slide.part.drop_rel(old)


def add_back_links(prs, font_name: str) -> None:
    """A slide reached by an in-deck link gets a "Back" link to the first slide that links to it;
    following slides with the same title (a continued page) get it too."""
    slides = list(prs.slides)
    title = lambda sl: next((x.text_frame.text for x in sl.shapes if x.has_text_frame), "")
    back = {}
    for i, sl in enumerate(slides):
        for rel_id in [h.get(qn("r:id")) for h in sl._element.iter(qn("a:hlinkClick"))
                       if h.get("action") == "ppaction://hlinksldjump"]:
            target = next(k for k, other in enumerate(slides) if other.part is sl.part.related_part(rel_id))
            for k in range(target, len(slides)):
                if title(slides[k]) != title(slides[target]):
                    break
                back.setdefault(k, i)
    foot = T["footer"]
    for k, i in back.items():
        x = T["canvas"]["margin"] + T["canvas"]["content_width"] - foot["number_width"] - 0.9  # left of the page number
        add_text(slides[k], x, 0.8, foot, "\u2190 Back", font_name, align=PP_ALIGN.RIGHT)
        run = slides[k].shapes[-1].text_frame.paragraphs[0].runs[0]
        rel_id = slides[k].part.relate_to(slides[i].part, RT.SLIDE)
        link = run._r.get_or_add_rPr().add_hlinkClick(rel_id)
        link.set("action", "ppaction://hlinksldjump")


def shrink_pictures(prs, dpi: int = 300) -> None:
    """Resample each embedded picture to `dpi` at the size it is shown. Phone and tablet viewers leave very large
    images blank; the figure files in analysis/ are not touched."""
    wanted: dict = {}                                    # image part -> widest size any slide shows it at
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.shape_type == 13:
                part = slide.part.related_part(shape._element.blip_rId)
                wanted[part] = max(wanted.get(part, 0), round(shape.width / 914400 * dpi))
    Image.MAX_IMAGE_PIXELS = None                        # our own figures, some exported at 1000 dpi
    for part, width in wanted.items():
        im = Image.open(io.BytesIO(part.blob))
        if im.format != "PNG" or im.width <= width:
            continue
        out = io.BytesIO()
        im.convert("RGBA" if "A" in im.mode else "RGB").resize((width, round(im.height * width / im.width)), Image.LANCZOS).save(out, "PNG", optimize=True)
        part._blob = out.getvalue()


def add_sections(prs) -> None:
    """PowerPoint sections (collapsible groups in the thumbnail list): a slide whose notes have `Section: <name>`
    starts one; the slides before the first such slide are "Overview"."""
    groups = [("Overview", [])]
    for slide_id, slide in zip(prs.slides._sldIdLst, prs.slides):
        for name in note_values(slide, "Section")[:1]:
            groups.append((name, []))
        groups[-1][1].append(slide_id.get("id"))
    if len(groups) == 1:
        return
    p14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
    root = prs.part._element
    ext_list = root.find(qn("p:extLst"))
    if ext_list is None:
        ext_list = etree.SubElement(root, qn("p:extLst"))
    ext = etree.SubElement(ext_list, qn("p:ext"), uri="{521415D9-36F7-43E2-AB2F-B90AF26B5E84}")
    sections = etree.SubElement(ext, f"{{{p14}}}sectionLst", nsmap={"p14": p14})
    for name, ids in groups:
        guid = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, name)).upper() + "}"
        holder = etree.SubElement(etree.SubElement(sections, f"{{{p14}}}section", name=name, id=guid), f"{{{p14}}}sldIdLst")
        for i in ids:
            etree.SubElement(holder, f"{{{p14}}}sldId", id=i)


def raster_pdf(src: Path, deck: Path) -> Path:
    """Convert a PDF figure to PNG in <deck>/_raster/ (untracked) using pdftoppm."""
    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        raise SystemExit(f"FAIL pdf-to-png: pdftoppm not found; cannot convert {src}")
    out_dir = deck / "_raster"
    out_dir.mkdir(exist_ok=True)
    digest = hashlib.sha1(os.path.relpath(src, deck).encode("utf-8")).hexdigest()[:12]
    stem = out_dir / f"{src.stem}-{digest}"
    png = stem.with_suffix(".png")
    png.unlink(missing_ok=True)
    r = subprocess.run([pdftoppm, "-png", "-singlefile", "-scale-to", "4000", str(src), str(stem)],
                       capture_output=True, text=True)
    if r.returncode or not png.is_file() or png.stat().st_size == 0:
        msg = (r.stderr or r.stdout).strip() or "no output produced"
        raise SystemExit(f"FAIL pdf-to-png: cannot convert {src}: {msg}")
    return png


def process_presentation(out_path: Path, qmd_path: Path) -> None:
    """Apply 16:9 canvas, typography, and layout archetypes to out_path."""
    global SLIDE_W
    meta = front_matter(qmd_path)
    name = str(meta.get("slide-theme") or "default")
    T.update(load_theme(qmd_path.parent, name))
    font_name = str(meta.get("font") or T["font"]).strip()
    if font_name not in T["allowed_fonts"]:
        raise SystemExit(f"font {font_name!r} is not in the theme's allowed_fonts {T['allowed_fonts']}")
    prs = Presentation(out_path)
    SLIDE_W = prs.slide_width = Emu(round(T["canvas"]["width"] * 914400))
    prs.slide_height = Emu(round(T["canvas"]["height"] * 914400))

    total = len(prs.slides)
    fig_num = 0
    for n, slide in enumerate(prs.slides, 1):
        for k, extra in enumerate(note_values(slide, "Panel")):  # a third panel: Pandoc drops a third column
            panel_path = qmd_path.parent / extra
            if not panel_path.is_file():
                raise SystemExit(f"FAIL slide {n}: Panel file not found: {extra}")
            if panel_path.suffix.lower() == ".pdf":
                panel_path = raster_pdf(panel_path, qmd_path.parent)
            slide.shapes.add_picture(str(panel_path), prs.slide_width + k, 0, width=Inches(1))
        pics = sorted([x for x in slide.shapes if x.shape_type == 13], key=lambda x: x.left)
        tables = [x for x in slide.shapes if x.has_table]
        text_shapes = [x for x in slide.shapes if x.has_text_frame and not x.has_table]

        if is_title_slide(slide, n, pics, tables, meta):
            render_title_slide(slide, meta, font_name)
        else:
            fig_num = render_content_slide(slide, n, total, fig_num, meta, font_name, pics, tables, text_shapes)

    resolve_anchor_links(prs)
    add_back_links(prs, font_name)
    shrink_pictures(prs)
    add_sections(prs)
    prs.save(out_path)
    print(f"laid out {out_path} ({total} slides, theme {name}, {font_name})")


if __name__ == "__main__":
    out = resolve_output_path()
    qmd = out.parent.parent / "slides.qmd" if out.parent.name == "_output" else out.parent / "slides.qmd"
    if not qmd.exists():
        qmd = HERE / "slides.qmd"
    process_presentation(out, qmd)
