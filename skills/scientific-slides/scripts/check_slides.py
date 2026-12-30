#!/usr/bin/env python3
"""Check a built deck (.pptx) against its theme and the page rules.
Exit 1 on any failure; each failure names what to change.

  check_slides.py [file.pptx]

Sizes and positions are read from the deck's theme (its themes/ folder, else the template's)."""
import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "assets" / "quarto-slides")]  # beside theme.py in a deck
from theme import front_matter, load_theme  # noqa: E402

# a warning, not a failure: some are real science (Raman D1 band, vitamin B1)
INTERNAL_ID = re.compile(r"\b(?:(?i:frame) ?\d+|F\d\d|[ABDL][1-5]|U\d\d?|PSPP)\b")
OUTLINE_TITLES = {"outline", "table of contents", "contents", "agenda"}
BARE_CLOSING_TITLES = {"thank you", "thank you!", "thanks", "thanks!", "questions", "questions?", "q&a", "q & a"}


def _check_pptx_runs(runs, slide_num, allowed_fonts, floor, min_spec_pt, label, bad):
    for r in runs:
        if not r.text.strip():
            continue
        snippet = r.text.strip()[:30]
        fname = r.font.name
        if fname is None or fname not in allowed_fonts:
            bad.append(f"slide {slide_num}: disallowed font {fname!r} on '{snippet}' (allowed: {allowed_fonts}): set `font` in the theme or slides.qmd")
        if r.font.size is None:
            bad.append(f"slide {slide_num}: missing explicit font size on '{snippet}': postprocess.py must set Pt()")
        else:
            pt = r.font.size.pt
            if pt < floor:
                bad.append(f"slide {slide_num}: font size {pt:.1f} pt < {floor} pt minimum floor on '{snippet}': split content instead of shrinking font")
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


def check_pptx(path, theme):
    from pptx import Presentation
    from pptx.enum.text import PP_ALIGN
    from pptx.oxml.ns import qn
    from pptx.util import Emu

    prs = Presentation(path)
    bad = []
    allowed_fonts, floor = theme["allowed_fonts"], theme["min_size"]
    canvas, header, foot, band = theme["canvas"], theme["header"], theme["footer"], theme["band"]
    band_left = canvas["margin"] + band["label"]["width"] + 0.03
    cols_y = theme["text_page"]["columns_top"]
    under = lambda size: size - 0.5  # a rendered size may round half a point under the theme
    w_in, h_in = prs.slide_width.inches, prs.slide_height.inches
    if abs(w_in - canvas["width"]) > 0.05 or abs(h_in - canvas["height"]) > 0.05:
        bad.append(f"slide dimensions {w_in:.3f} x {h_in:.3f} in, expected {canvas['width']:.3f} x {canvas['height']} in: run postprocess.py")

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
                            _check_pptx_runs(p.runs, n, allowed_fonts, floor, under(theme["table"]["size"]), "table", bad)
            elif sh.has_text_frame:
                txt = sh.text_frame.text.strip()
                if not txt:
                    continue
                visible_texts.append(txt)
                is_footer = sh.top.inches >= foot["y"] - 0.13
                is_band_kicker = (not is_footer) and (sh.top.inches >= band["y"] - 0.16) and (sh.left.inches < band_left) and (txt.upper() in {"SUMMARY", "KEY POINTS", "QUESTION"})
                is_col_kicker = (not is_footer) and (cols_y - 0.15 <= sh.top.inches <= cols_y + 0.15) and txt.isupper() and (len(txt) <= 45)
                is_h1 = (not is_footer) and (sh.top.inches < header["h2"]["y"] - 0.18)
                is_caption = (not is_footer) and (not is_band_kicker) and bool(re.match(r"^(Fig\.|Scheme)\s*\d+", txt))
                is_h2_or_body = (not is_footer) and (not is_band_kicker) and (not is_col_kicker) and (not is_h1) and (not is_caption) and (sh.top.inches >= header["h2"]["y"] - 0.08) and (not (len(txt) == 1 and txt in "ABC"))

                if is_caption:
                    kind, num = re.match(r"(Fig\.|Scheme)\s*(\d+)", txt).groups()
                    if int(num) != numbers.get(kind, 0) + 1:
                        bad.append(f"slide {n}: {kind} {num} out of sequence (expected {numbers.get(kind, 0) + 1}): renumber the captions")
                    numbers[kind] = int(num)
                    for p in sh.text_frame.paragraphs:
                        if p.text.strip() and p.alignment != PP_ALIGN.CENTER:
                            bad.append(f"slide {n}: figure caption '{p.text.strip()[:30]}' is not center-aligned (PP_ALIGN.CENTER)")

                if is_footer or is_band_kicker or is_col_kicker:
                    min_spec, label = under(min(foot["size"], band["label"]["size"], theme["text_page"]["kicker"]["size"])), "footer/kicker"
                elif is_h1:
                    min_spec, label = under(header["h1"]["size"] - 1.5), "H1"
                elif is_caption:
                    min_spec, label = under(theme["caption"]["size"]), "caption"
                elif is_h2_or_body:
                    min_spec, label = under(min(header["h2"]["size"], theme["body"]["size"], band["text"]["size"], theme["table"]["caption"]["size"])), "H2/body"
                else:
                    min_spec, label = floor, "text"

                sh_max_pt = 0.0
                for p in sh.text_frame.paragraphs:
                    _check_pptx_runs(p.runs, n, allowed_fonts, floor, min_spec, label, bad)
                    for r in p.runs:
                        if r.text.strip() and r.font.size is not None:
                            sh_max_pt = max(sh_max_pt, r.font.size.pt)
                max_pt = max(max_pt, sh_max_pt)

                if sh.top.inches < header["h2"]["y"] - 0.08 and sh_max_pt >= header["h1"]["size"] - 2:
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
        for sh in slide.shapes:
            if sh.has_text_frame and re.match(r"Table\s+\d+\.", sh.text_frame.text.strip()):
                if any(p.text.strip() and p.alignment != PP_ALIGN.CENTER for p in sh.text_frame.paragraphs):
                    bad.append(f"slide {n}: table caption is not center-aligned (references/format-rules.md)")
        for t in tables:
            off = [c.text for row in t.table.rows for j, c in enumerate(row.cells)
                   if j and c.text.strip() and any(p.alignment != PP_ALIGN.CENTER for p in c.text_frame.paragraphs)]
            if off:
                bad.append(f"slide {n}: {len(off)} table value(s) not centred, e.g. '{off[0][:20]}': run postprocess.py")
            if t.width.inches < canvas["content_width"] - 0.05 or sum(col.width for col in t.table.columns) < t.width - Emu(91440):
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

        is_title_slide = (slide.slide_layout.name == "Title Slide") or (max_pt >= theme["title_page"]["title"]["size_long"] - 2 and not pics and not tables)
        if n == 1:
            slide1_is_title = is_title_slide
        if n == total:
            last_title = slide_title_txt

        if not is_title_slide:
            if not has_title:
                bad.append(f"slide {n}: missing non-empty H1 title at the top")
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
    ap.add_argument("file", nargs="?", default="_output/slides.pptx")  # no argument: Quarto post-render
    f = Path(ap.parse_args().file).resolve()
    deck = f.parent.parent if f.parent.name == "_output" else f.parent
    meta = front_matter(deck / "slides.qmd")
    theme = load_theme(deck, str(meta.get("slide-theme") or "default"))
    bad = check_pptx(f, theme)
    for b in bad:
        print("FAIL", b)
    print("ok" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
