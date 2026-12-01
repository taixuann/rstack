#!/usr/bin/env python3
"""Lay out the Quarto pptx like the report look: header, rule, labelled figures, condition line, footer.
Text and figures come from slides.qmd; this file only sets geometry, fonts and colours.
Units: the design canvas is 1920 x 1080 px."""
import os, re, sys
from pathlib import Path
import yaml
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

HERE = Path(__file__).parent
FONT = "IBM Plex Sans"
INK, BLUE, GREY = "1B2430", "1F4E8C", "4A5563"
meta = yaml.safe_load((HERE / "slides.qmd").read_text().split("---")[1])

def run(prs, tf, text, px, color, bold=False, upper=False, align=None, spc=0):
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = text.upper() if upper else text
    f = r.font; f.name = FONT; f.size = Pt(px * 0.375); f.bold = bold; f.color.rgb = RGBColor.from_string(color)
    if spc: r._r.get_or_add_rPr().set("spc", str(int(spc * 37.5)))

def box(prs, s, x, y, w, h, text, px, color, **kw):
    k = prs.slide_width / 1920
    t = s.shapes.add_textbox(Emu(int(x*k)), Emu(int(y*k)), Emu(int(w*k)), Emu(int(h*k)))
    tf = t.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    run(prs, tf, text, px, color, **kw); return t

def place(pic, k, x, y, w, h):
    iw, ih = pic.image.size; sc = min(w / iw, h / ih)
    pw, ph = iw * sc, ih * sc
    pic.left, pic.top = Emu(int((x + (w - pw) / 2) * k)), Emu(int((y + (h - ph) / 2) * k))
    pic.width, pic.height = Emu(int(pw * k)), Emu(int(ph * k))

out = Path(os.environ.get("QUARTO_PROJECT_OUTPUT_FILES", str(HERE / "_output/slides.pptx")).split("\n")[0])
prs = Presentation(out); k = prs.slide_width / 1920
for n, s in enumerate(prs.slides, 1):
    title = next(x.text_frame.text for x in s.shapes if x.is_placeholder and x.placeholder_format.type == 1)
    pics = sorted([x for x in s.shapes if x.shape_type == 13], key=lambda x: x.left)
    labels = [x.text_frame.text for x in sorted((x for x in s.shapes if x.shape_type != 13 and x.has_text_frame and not (x.is_placeholder and x.placeholder_format.type == 1)), key=lambda x: x.left) if x.text_frame.text]
    ntf = s.notes_slide.notes_text_frame
    cond = ""
    para = ntf.paragraphs[0]
    if para.text.startswith("Condition: "):
        cond = para.text[len("Condition: "):]
        para._p.getparent().remove(para._p)
    for x in list(s.shapes):
        if x.shape_type != 13: x._element.getparent().remove(x._element)
    s.background.fill.solid(); s.background.fill.fore_color.rgb = RGBColor(255, 255, 255)
    box(prs, s, 128, 36, 1664, 60, title, 48, INK, bold=True)
    box(prs, s, 128, 96, 1664, 44, str(meta["report-date"]), 36, BLUE, bold=True)
    ln = s.shapes.add_shape(1, Emu(int(128*k)), Emu(int(148*k)), Emu(int(1664*k)), Emu(int(2*k)))
    ln.fill.solid(); ln.fill.fore_color.rgb = RGBColor.from_string(INK); ln.line.fill.background()
    for i, (pic, lab) in enumerate(zip(pics, labels)):
        x0 = 128 + i * 856
        box(prs, s, x0, 170, 808, 40, lab, 26, BLUE, bold=True, spc=2)
        place(pic, k, x0, 215, 808, 640)
    if cond: box(prs, s, 128, 872, 1664, 80, cond, 26, INK)
    box(prs, s, 128, 1008, 1300, 30, "Source: " + meta["source"], 24, GREY)
    box(prs, s, 1592, 1008, 200, 30, str(n), 24, GREY, align=PP_ALIGN.RIGHT)
prs.save(out); print("laid out", out)
