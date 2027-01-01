#!/usr/bin/env python3
"""Checks on what the reader sees: the rendered pages, and where every picture comes from.

  check_pages.py --selftest         prove each check fails on a known bad page or picture link
  check_pages.py --sources <deck>   check picture sources only (runs before render in deck.py build)
  check_pages.py --pages <deck>     check rendered pages only (<deck>/_output/pages/slides.pdf)
  check_pages.py <deck>             run both source and rendered-page checks; exit 1 on any FAIL

check_slides.py reads the .pptx; it cannot see where text wraps or how much of a page is empty. Rules are listed
in references/format-rules.md. The limits below were set from measured good and bad pages (2026-12-30).
"""
import ast
import importlib.util
import os
import re
import sys
from pathlib import Path

import yaml

PT = 72
HEAD_GAP = (-0.03, 0.30)     # inches between heading, second line and rule; measured good 0.10-0.17, bad 0.48
CAPTION_GAP = (-0.03, 0.50)  # inches between a figure and the caption under it
SIDE_FILL = (0.85, 0.90)     # a side-page figure fills this share of the page height, or of its width budget
FIG_PY = Path(__file__).resolve().parents[2] / "scientific-illustration" / "scripts" / "fig.py"
DRAFT_PY = Path(__file__).resolve().parents[2] / "analysis-control" / "scripts" / "draft.py"
DATA_PATH_RE = re.compile(r"(?<![A-Za-z0-9_])(?:results|analysis)/")
DATA_NAMES = {"results", "analysis"}


def _load_module(name: str, path: Path):
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _front_matter(qmd: Path) -> dict:
    m = re.match(r"^---\s*\n(.*?)\n---", qmd.read_text(encoding="utf-8"), re.DOTALL)
    return (yaml.safe_load(m.group(1)) or {}) if m else {}


def _frame_project(deck: Path) -> Path | None:
    for parent in (deck, *deck.parents):
        if (parent / "decision-frames").is_dir():
            return parent
    return None


def _find_project(deck: Path) -> Path | None:
    proj = _frame_project(deck)
    if proj is not None:
        return proj
    for parent in (deck, *deck.parents):
        if (parent / "analysis").is_dir():
            return parent
    return None


def _parts_under(path: Path, project: Path | None) -> tuple[str, ...]:
    if project is not None:
        try:
            return path.relative_to(project).parts
        except ValueError:
            pass
    return path.parts


def _in_analysis(resolved: Path, project: Path | None) -> bool:
    return "analysis" in _parts_under(resolved, project)


def _through_results(raw_path: Path, link: str, project: Path | None) -> bool:
    """The link as written goes through a results/ folder, not into an analysis/ path that happens to hold one."""
    parts = _parts_under(raw_path, project)
    return "results" in parts and "analysis" not in parts


def _image_links(qmd_text: str) -> list[str]:
    """Return every picture path from ![](...) and Panel: note lines in slides.qmd."""
    # alt text may hold [..], a path may be <with spaces>; postprocess.py reads Panel: anywhere after a space
    pictures = re.findall(r"!\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*(?:<([^>]+)>|([^)\s]+))", qmd_text)
    return [a or b for a, b in pictures] + re.findall(r"(?<!\S)Panel:[ \t]*(\S+)", qmd_text)


def _script_reads_data(py: Path) -> bool:
    """True when a Python builder script references results/ or analysis/ outside comments and docstrings."""
    text = py.read_text(encoding="utf-8")
    try:
        tree = ast.parse(text, filename=str(py))
    except SyntaxError:
        for line in text.splitlines():
            code = line.split("#", 1)[0]
            if DATA_PATH_RE.search(code) or re.search(r"""/\s*["'](?:results|analysis)["']|\bjoin\([^)]*["'](?:results|analysis)["']""", code):
                return True
        return False

    docstrings: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                docstrings.add(id(first.value))

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
            if DATA_PATH_RE.search(node.value):
                return True
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            if isinstance(node.right, ast.Constant) and node.right.value in DATA_NAMES:
                return True
        elif isinstance(node, ast.Call):
            fname = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            if fname in ("join", "joinpath", "Path"):
                if any(isinstance(a, ast.Constant) and a.value in DATA_NAMES for a in node.args):
                    return True
    return False


def _lines(page):
    import pymupdf

    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(s["text"] for s in line["spans"]).strip()
            if text:
                yield pymupdf.Rect(line["bbox"]), text, max(s["size"] for s in line["spans"]), line["spans"][0]["flags"] & 16


def check_page(n: int, page) -> list[str]:
    import pymupdf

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

    head = [ln for ln in lines if ln[2] >= 20 and ln[0].y0 < 2.5 * PT and not re.fullmatch(r"[A-Z]", ln[1])]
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
    """Every data figure is a PDF linked through results/ (and locked in frame projects); diagrams under
    illustration/ never read analysis/ or results/; photos/borrowed pictures are listed in media/sources.yaml."""
    bad, warn = [], []
    deck = deck.resolve()
    qmd_path = deck / "slides.qmd"
    qmd_text = qmd_path.read_text(encoding="utf-8")
    meta = _front_matter(qmd_path)
    is_draft = str(meta.get("figures", "")).strip().lower() == "draft"
    fproj = _frame_project(deck)
    proj = _find_project(deck)

    listed_file = deck / "media" / "sources.yaml"
    listed = (yaml.safe_load(listed_file.read_text(encoding="utf-8")) or {}) if listed_file.exists() else {}
    fig = _load_module("_fig", FIG_PY)
    draft = _load_module("_draft", DRAFT_PY) if fproj is not None else None
    checked_illus_roots: set[Path] = set()
    unlocked_figures = 0

    for link in _image_links(qmd_text):
        raw_path = Path(os.path.normpath(deck / link))
        if not raw_path.exists():
            bad.append(f"picture not found: {link}")
            continue
        resolved = raw_path.resolve()

        # Rule 1: anything resolving into analysis/ must be a PDF linked through results/
        if _in_analysis(resolved, proj):
            if not _through_results(raw_path, link, proj):
                bad.append(f"data figure must be linked through a results/ folder link, not directly from analysis/: {link}")
            if raw_path.suffix.lower() != ".pdf" or resolved.suffix.lower() != ".pdf":
                bad.append(f"data figure must be a PDF, got {raw_path.suffix or 'no extension'}: {link}")
            # Rule 2: in a frame project, data figures must also be locked (WARN only when figures: draft)
            if fproj is not None:
                if draft is None:
                    bad.append(f"cannot check lock (missing {DRAFT_PY}): {link}")
                else:
                    problem = draft.locked_problem(resolved, fproj)
                    unlocked_figures += bool(problem)
                    if problem:
                        if is_draft:
                            warn.append(f"draft figure {link}: {problem}")
                        else:
                            bad.append(f"figure not locked: {link}: {problem}")
            continue

        # Rule 3: diagrams under illustration/ must have a builder script that reads no measured data
        raw_parts = raw_path.parts
        if "illustration" in raw_parts:
            idx = len(raw_parts) - 1 - raw_parts[::-1].index("illustration")
            root = Path(*raw_parts[: idx + 1])
            scripts = [p for p in sorted(root.rglob("*.py")) if "__pycache__" not in p.parts]
            svg = resolved.with_suffix(".svg")
            if not scripts:
                bad.append(f"diagram without a builder script under illustration/: {link}")
            else:
                if root not in checked_illus_roots:
                    checked_illus_roots.add(root)
                    for py in scripts:
                        if _script_reads_data(py):
                            shown = py.relative_to(deck) if py.is_relative_to(deck) else py
                            bad.append(f"diagram script reads from results/ or analysis/ (must not contain measured data): {shown}")
                if svg.exists() and fig is not None:
                    bad += [f"diagram {link}: {e}" for e in fig.check(svg, 290, 6)]
            continue

        # Rule 1 (copies): media/ pictures must never come from analysis/ or results/ (a waiver does not excuse this)
        entry = listed.get(raw_path.name) or {}
        src_val = entry.get("source")
        if src_val:
            src_str = str(src_val)
            src_raw = Path(os.path.normpath(deck / src_str))
            src_resolved = (deck / src_str).resolve()
            src_parts = set(Path(os.path.normpath(src_str)).parts) | set(_parts_under(src_raw, proj)) | set(_parts_under(src_resolved, proj))
            if DATA_NAMES & src_parts:
                bad.append(f"media copy of a data figure is forbidden (even with a waiver): {link} (source: {src_str})")
                continue

        if entry.get("waiver"):
            warn.append(f"picture kept under a waiver: {link} - {entry['waiver']}")
        elif not src_val or not (deck / str(src_val)).resolve().exists():
            bad.append(f"picture of unknown origin: {link}. Link data figures as PDF through results/, "
                       "build diagrams under illustration/, or list photos/borrowed figures in media/sources.yaml with `source:`")
    if is_draft and fproj is not None and not unlocked_figures:
        warn.append("`figures: draft` is set and no data figure is unlocked: remove it from the front matter, or the pages keep the DRAFT stamp")
    return bad, warn


def check_pages(deck: Path) -> list[str]:
    import pymupdf

    pdf = deck / "_output" / "pages" / "slides.pdf"
    if not pdf.exists():
        return [f"no rendered pages at {pdf}: build the deck first"]
    bad = []
    with pymupdf.open(pdf) as doc:
        for n, page in enumerate(doc, 1):
            if n > 1:                                          # the title page has its own layout
                bad += check_page(n, page)
    return bad


def check_deck(deck: Path) -> tuple[list[str], list[str]]:
    bad, warn = check_sources(deck)
    bad += check_pages(deck)
    return bad, warn


def selftest() -> None:
    """Known answers: a clean page passes; each broken page or picture link is reported."""
    import hashlib
    import tempfile
    import pymupdf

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

    # Panel letters (24 pt) must not be counted as headings on side pages or panel pages
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40), False)
    pix.clear_with(128)
    doc = pymupdf.open()
    side_pg = doc.new_page(width=w, height=h)
    side_pg.insert_image(pymupdf.Rect(9, 9, 531, 531), pixmap=pix, keep_proportion=False)
    side_pg.insert_text((14, 28), "A", fontsize=24, fontname="helv")
    side_pg.insert_text((560, 45), "Side Heading", fontsize=22, fontname="hebo")
    side_pg.draw_rect(pymupdf.Rect(560, 62, 945, 64), fill=(0, 0, 0))
    side_pg.insert_text((560, 100), "Fig. 1. (A) Main. (B) Inset.", fontsize=14)
    side_pg.insert_image(pymupdf.Rect(590, 140, 920, 470), pixmap=pix, keep_proportion=False)
    side_pg.insert_text((560, 160), "B", fontsize=24, fontname="helv")
    assert check_page(2, side_pg) == [], check_page(2, side_pg)

    doc2 = pymupdf.open()
    pan_pg = doc2.new_page(width=w, height=h)
    pan_pg.insert_text((64, 50), "Heading", fontsize=24, fontname="hebo")
    pan_pg.insert_text((64, 114), "Second line", fontsize=16, fontname="hebo")
    pan_pg.draw_rect(pymupdf.Rect(64, 127, 896, 129), fill=(0, 0, 0))
    pan_pg.insert_text((28, 155), "A", fontsize=24, fontname="helv")
    pan_pg.insert_text((486, 155), "B", fontsize=24, fontname="helv")
    pan_pg.insert_image(pymupdf.Rect(22, 168, 460, 400), pixmap=pix, keep_proportion=False)
    pan_pg.insert_image(pymupdf.Rect(480, 168, 938, 400), pixmap=pix, keep_proportion=False)
    pan_pg.insert_text((300, 422), "Fig. 1. (A) Left. (B) Right.", fontsize=14)
    assert any("gap" in f for f in check_page(2, pan_pg)), check_page(2, pan_pg)

    def sha256(p: Path) -> str:
        return hashlib.sha256(p.read_bytes()).hexdigest()

    # Non-frame deck: unknown origin, missing, waiver on stray, media copy of analysis/results (with waiver)
    with tempfile.TemporaryDirectory() as tmp:
        deck = Path(tmp) / "deck"
        (deck / "media").mkdir(parents=True)
        (deck / "media" / "stray.png").write_bytes(b"x")
        (deck / "media" / "copy.png").write_bytes(b"x")
        (deck / "slides.qmd").write_text("![](media/stray.png)\n![](media/missing.png)\n", encoding="utf-8")
        found = check_sources(deck)[0]
        assert any("unknown origin" in f for f in found) and any("not found" in f for f in found), found
        (deck / "media" / "sources.yaml").write_text("stray.png: {waiver: test}\n", encoding="utf-8")
        assert not any("unknown origin" in f for f in check_sources(deck)[0])

    # Frame project: test every hard rule
    with tempfile.TemporaryDirectory() as tmp:
        proj = Path(tmp).resolve() / "proj"
        unit = proj / "analysis" / "struct" / "m"
        figs = unit / "figures"
        figs.mkdir(parents=True)
        unl_figs = proj / "analysis" / "struct" / "u" / "figures"
        unl_figs.mkdir(parents=True)
        locked_pdf = figs / "locked.pdf"
        unlocked_pdf = unl_figs / "unlocked.pdf"
        after_pdf = figs / "after.pdf"
        changed_pdf = figs / "changed.pdf"
        bad_png = figs / "plot.png"
        locked_pdf.write_bytes(b"%PDF-1.4 locked")
        unlocked_pdf.write_bytes(b"%PDF-1.4 unlocked")
        after_pdf.write_bytes(b"%PDF-1.4 after")
        changed_pdf.write_bytes(b"%PDF-1.4 v2")
        bad_png.write_bytes(b"\x89PNG")
        (unit / "lock.yaml").write_text(
            yaml.safe_dump({"files": {
                "analysis/struct/m/figures/locked.pdf": sha256(locked_pdf),
                "analysis/struct/m/figures/changed.pdf": hashlib.sha256(b"%PDF-1.4 v1").hexdigest(),
            }}),
            encoding="utf-8",
        )

        card_figs = proj / "decision-frames" / "F01-x" / "results" / "c" / "figures"
        card_figs.mkdir(parents=True)
        for p in (locked_pdf, after_pdf, changed_pdf, bad_png):
            (card_figs / p.name).symlink_to(Path("../../../../../analysis/struct/m/figures") / p.name)
        (card_figs / unlocked_pdf.name).symlink_to(Path("../../../../../analysis/struct/u/figures") / unlocked_pdf.name)

        deck = proj / "decision-frames" / "F01-x" / "slides" / "deck"
        (deck / "media").mkdir(parents=True)
        (deck / "illustration").mkdir(parents=True)
        (deck / "media" / "copy_a.png").write_bytes(b"x")
        (deck / "media" / "copy_r.png").write_bytes(b"x")
        (deck / "media" / "sources.yaml").write_text(
            "copy_a.png: {source: ../../../../analysis/struct/m/figures/locked.pdf, waiver: old}\n"
            "copy_r.png: {source: ../../results/c/figures/locked.pdf}\n",
            encoding="utf-8",
        )

        def write_qmd(body: str, draft: bool = False) -> None:
            head = "---\ntitle: T\nfigures: draft\n---\n" if draft else "---\ntitle: T\n---\n"
            (deck / "slides.qmd").write_text(head + body, encoding="utf-8")

        # 1. Locked PDF through results/ (both image and Panel:) passes cleanly
        write_qmd("![](../../results/c/figures/locked.pdf)\n\n::: notes\nPanel: ../../results/c/figures/locked.pdf\n:::\n")
        assert check_sources(deck) == ([], []), check_sources(deck)

        # 2. Direct analysis/ link fails (even in figures: draft)
        write_qmd("![](../../../../analysis/struct/m/figures/locked.pdf)\n", draft=True)
        bad = check_sources(deck)[0]
        assert any("results/" in f for f in bad), bad

        (proj / "analysis/struct/m/results").mkdir()
        (proj / "analysis/struct/m/results/f.pdf").write_bytes(b"x")
        write_qmd("![](../../../../analysis/struct/m/results/f.pdf)\n", draft=True)
        assert any("through a results/" in f for f in check_sources(deck)[0])

        direct = "../../../../analysis/struct/m/figures/locked.pdf"
        for hidden in (f"![a [b] c](<{direct}>)\n", f"::: notes\nCaption: x. Panel: {direct}\n:::\n"):
            write_qmd(hidden)
            assert any("results/" in f for f in check_sources(deck)[0]), hidden
        builder = deck / "illustration" / "path.py"
        builder.write_text('from pathlib import Path\nd = Path("analysis", "t.csv")\n', encoding="utf-8")
        assert _script_reads_data(builder)
        builder.unlink()

        # 3. Non-PDF through results/ fails (even in figures: draft)
        write_qmd("![](../../results/c/figures/plot.png)\n", draft=True)
        bad = check_sources(deck)[0]
        assert any("must be a PDF" in f for f in bad), bad

        # 4. media/ copy of analysis/ or results/ figure fails even with a waiver and figures: draft
        write_qmd("![](media/copy_a.png)\n![](media/copy_r.png)\n", draft=True)
        bad = check_sources(deck)[0]
        assert sum("media copy" in f for f in bad) == 2, bad

        # 5. Unlocked figure fails in normal deck, warns only in figures: draft
        write_qmd("![](../../results/c/figures/unlocked.pdf)\n", draft=False)
        bad, warn = check_sources(deck)
        assert any("not locked" in f for f in bad) and not warn, (bad, warn)
        write_qmd("![](../../results/c/figures/unlocked.pdf)\n", draft=True)
        bad, warn = check_sources(deck)
        assert not bad and any("not locked" in w for w in warn), (bad, warn)

        # 5b. figures: draft with every figure locked warns: the final deck would keep the stamp
        write_qmd("![](../../results/c/figures/locked.pdf)\n", draft=True)
        bad, warn = check_sources(deck)
        assert not bad and any("no data figure is unlocked" in w for w in warn), (bad, warn)
        write_qmd("text only\n", draft=True)
        assert any("no data figure is unlocked" in w for w in check_sources(deck)[1]), check_sources(deck)
        write_qmd("![](../../results/c/figures/locked.pdf)\n![](../../results/c/figures/unlocked.pdf)\n", draft=True)
        assert not any("no data figure is unlocked" in w for w in check_sources(deck)[1])
        write_qmd("![](../../results/c/figures/locked.pdf)\n", draft=False)
        assert check_sources(deck) == ([], []), check_sources(deck)

        # 6. Figure changed after lock / made after lock fails in normal deck, warns only in figures: draft
        write_qmd("![](../../results/c/figures/changed.pdf)\n", draft=False)
        bad, warn = check_sources(deck)
        assert any("changed since the lock" in f for f in bad), (bad, warn)
        write_qmd("![](../../results/c/figures/changed.pdf)\n", draft=True)
        bad, warn = check_sources(deck)
        assert not bad and any("changed since the lock" in w for w in warn), (bad, warn)
        write_qmd("![](../../results/c/figures/after.pdf)\n", draft=False)
        bad, warn = check_sources(deck)
        assert any("not part of the lock" in f for f in bad), (bad, warn)

        # 7. Panel: line breaking rules fails (direct analysis/, non-PDF, unlocked)
        write_qmd("::: notes\nPanel: ../../../../analysis/struct/m/figures/locked.pdf\n:::\n")
        assert any("results/" in f for f in check_sources(deck)[0])
        write_qmd("::: notes\nPanel: ../../results/c/figures/plot.png\n:::\n")
        assert any("must be a PDF" in f for f in check_sources(deck)[0])
        write_qmd("::: notes\nPanel: ../../results/c/figures/unlocked.pdf\n:::\n")
        assert any("not locked" in f for f in check_sources(deck)[0])

        # 8. illustration/ script reading results/ fails; comment mentioning results/ or analysis/ passes
        (deck / "illustration" / "fig.png").write_bytes(b"\x89PNG")
        (deck / "illustration" / "build.py").write_text('"""Not reading analysis/."""\n# see results/x.csv\nx = 1\n', encoding="utf-8")
        write_qmd("![](illustration/fig.png)\n")
        assert check_sources(deck) == ([], []), check_sources(deck)
        (deck / "illustration" / "build.py").write_text('data = open("../../results/c/data.csv").read()\n', encoding="utf-8")
        bad = check_sources(deck)[0]
        assert any("diagram script reads" in f for f in bad), bad

    print("check_pages selftest ok")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--selftest"]:
        selftest()
        sys.exit(0)
    if len(args) == 2 and args[0] == "--sources":
        failures, warnings = check_sources(Path(args[1]).resolve())
        label = "picture sources"
    elif len(args) == 2 and args[0] == "--pages":
        failures, warnings = check_pages(Path(args[1]).resolve()), []
        label = "rendered pages"
    elif len(args) == 1 and not args[0].startswith("-"):
        failures, warnings = check_deck(Path(args[0]).resolve())
        label = "rendered pages and picture sources"
    else:
        sys.exit(__doc__)
    for w in warnings:
        print("WARN", w)
    for f in failures:
        print("FAIL", f)
    print(f"{label}: {len(failures)} FAIL, {len(warnings)} WARN")
    sys.exit(1 if failures else 0)
