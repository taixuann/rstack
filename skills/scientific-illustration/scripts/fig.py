#!/usr/bin/env python3
"""Shared by every figure script: the theme, the figure's YAML, saving, and the layout check.

  fig.py new <example script> <dir>   copy an example into a folder that builds on its own
  fig.py check <figure.svg>           check an SVG: text overlaps, lines through text or boxes, size

Theme: --theme NAME, or FIG_THEME, or `theme:` in the figure's YAML, or the `slide-theme:` of a
slides.qmd above the figure, else default.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import yaml

HERE = Path(__file__).resolve().parent
THEMES = next((p for p in (HERE / "themes", HERE.parent / "themes") if p.is_dir()), HERE / "themes")
FONTS = Path("/System/Library/Fonts/Supplemental")


def args():
    """(output folder, theme named on the command line or None)."""
    rest = sys.argv[1:]
    theme = None
    if "--theme" in rest:
        i = rest.index("--theme")
        theme = rest[i + 1]
        del rest[i:i + 2]
    return Path(rest[0] if rest else "renders"), theme


def config(script) -> dict:
    """The YAML with the script's name, beside it."""
    return yaml.safe_load(Path(script).with_suffix(".yaml").read_text(encoding="utf-8"))


def merge(base: dict, over: dict, where: str = "") -> dict:
    out = dict(base)
    for key, value in over.items():
        if key not in base:
            raise SystemExit(f"theme: unknown setting `{where}{key}`")
        out[key] = merge(base[key], value, f"{where}{key}.") if isinstance(base[key], dict) and where != "materials." else value
    return out


def slide_theme(folder: Path):
    for d in [folder, *folder.parents][:5]:
        qmd = d / "slides.qmd"
        if qmd.exists():
            m = re.search(r"^slide-theme:\s*([\w-]+)", qmd.read_text(encoding="utf-8"), re.M)
            return m.group(1) if m else None


def theme(cfg: dict | None = None, folder: Path | None = None) -> dict:
    name = args()[1] or os.environ.get("FIG_THEME") or (cfg or {}).get("theme") or slide_theme(folder or Path.cwd()) or "default"
    read = lambda n: yaml.safe_load((THEMES / f"{n}.yaml").read_text(encoding="utf-8"))
    base = read("default")
    if name == "default":
        return base
    if not (THEMES / f"{name}.yaml").exists():
        print(f"no figure theme `{name}`: using default")
        return base
    over = read(name)
    over.pop("extends", None)
    return merge(base, over)


def _text_box(el, dx, dy):
    size = float(el.get("font-size", 12))
    s = "".join(el.itertext())
    font = FONTS / ("Arial Bold.ttf" if el.get("font-weight") in ("bold", "600", "700") else "Arial.ttf")
    try:
        from PIL import ImageFont
        width = ImageFont.truetype(str(font), 100).getlength(s) * size / 100
    except (ImportError, OSError):
        width = 0.55 * size * len(s)  # no Arial here: an estimate
    x = float(el.get("x", 0)) + dx - {"middle": width / 2, "end": width}.get(el.get("text-anchor"), 0)
    y = float(el.get("y", 0)) + dy
    return [x, y - 0.72 * size, x + width, y + 0.18 * size], size, s


def _segments(el, dx, dy):
    tag = el.tag.split("}")[-1]
    if tag == "line":
        return [((float(el.get("x1")) + dx, float(el.get("y1")) + dy), (float(el.get("x2")) + dx, float(el.get("y2")) + dy))]
    if tag == "polyline":
        n = [float(v) for v in re.findall(r"-?[\d.]+", el.get("points"))]
        pts = [(n[i] + dx, n[i + 1] + dy) for i in range(0, len(n), 2)]
        return list(zip(pts, pts[1:]))
    d = el.get("d", "")
    if re.search(r"[CcQqAaSsTt]", d):
        return []  # curves are not checked
    out, x, y = [], 0.0, 0.0
    for cmd, body in re.findall(r"([MLHVZmlhvz])([^MLHVZmlhvz]*)", d):
        n = [float(v) for v in re.findall(r"-?[\d.]+", body)]
        for i in range(0, len(n), 1 if cmd in "HhVv" else 2):
            nx, ny = {"H": lambda: (n[i] + dx, y), "h": lambda: (x + n[i], y), "V": lambda: (x, n[i] + dy), "v": lambda: (x, y + n[i]),
                      "l": lambda: (x + n[i], y + n[i + 1])}.get(cmd, lambda: (n[i] + dx, n[i + 1] + dy))()
            if cmd not in "Mm" or i:
                out.append(((x, y), (nx, ny)))
            x, y = nx, ny
    return out


def _crosses(p, q, box):
    """Does the segment p-q enter the box? (Liang-Barsky.)"""
    t0, t1, dx, dy = 0.0, 1.0, q[0] - p[0], q[1] - p[1]
    for d, dist in ((-dx, p[0] - box[0]), (dx, box[2] - p[0]), (-dy, p[1] - box[1]), (dy, box[3] - p[1])):
        if d == 0:
            if dist < 0:
                return False
        else:
            t = dist / d
            t0, t1 = (max(t0, t), t1) if d < 0 else (t0, min(t1, t))
    return t0 < t1


def check(svg: Path, width_mm: float | None = None, min_pt: float = 0.0) -> list[str]:
    root = ElementTree.parse(svg).getroot()
    view = root.get("viewBox")
    left = top = 0.0
    if view:
        left, top, W, H = (float(v) for v in view.split())
    else:
        W, H = (float(re.sub(r"[a-z%]+$", "", root.get(a))) for a in ("width", "height"))
    texts, lines, wires, boxes = [], [], [], []

    def walk(el, dx, dy):
        tag = el.tag.split("}")[-1]
        if tag in ("defs", "marker", "title", "desc"):
            return
        m = re.match(r"translate\(\s*(-?[\d.]+)[ ,]*(-?[\d.]+)?", el.get("transform", ""))
        if m:
            dx, dy = dx + float(m.group(1)), dy + float(m.group(2) or 0)
        if tag == "text" and "".join(el.itertext()).strip():
            texts.append(_text_box(el, dx, dy))
        elif tag in ("line", "polyline") or (tag == "path" and el.get("fill") == "none"):
            segs = _segments(el, dx, dy)
            lines.extend(segs)
            if el.get("marker-end"):
                wires.extend(segs)
        elif tag == "rect" and el.get("fill") not in (None, "none") and "%" not in el.get("width", ""):
            x, y, w, h = (float(el.get(a, 0)) for a in ("x", "y", "width", "height"))
            if w < W - 1:
                boxes.append([x + dx, y + dy, x + dx + w, y + dy + h])
        for child in el:
            walk(child, dx, dy)

    walk(root, -left, -top)
    errors = []
    shrink = lambda b, k: [b[0] + k, b[1] + k, b[2] - k, b[3] - k]
    errors += [f"middle dot in text, use a comma or a new line: '{s}'" for _, _, s in texts if set(s) & set("\u00b7\u2022\u2219\u2027")]
    for i, (a, size, s) in enumerate(texts):
        if a[0] < -1 or a[1] < -1 or a[2] > W + 1 or a[3] > H + 1:
            errors.append(f"text leaves the figure: '{s}'")
        for b, _, other in texts[i + 1:]:
            if min(a[2], b[2]) - max(a[0], b[0]) > 1 and min(a[3], b[3]) - max(a[1], b[1]) > 1:
                errors.append(f"text on text: '{s}' and '{other}'")
        if any(_crosses(p, q, shrink(a, 1.5)) for p, q in lines):
            errors.append(f"a line runs through the text '{s}'")
        cx, cy = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2
        for r in boxes:
            if r[0] < cx < r[2] and r[1] < cy < r[3] and (a[0] < r[0] - 1 or a[2] > r[2] + 1):
                errors.append(f"text is wider than its box: '{s}'")
        if width_mm and min_pt:
            pt = size * width_mm / W / 0.3528
            if pt < min_pt:
                errors.append(f"text too small once placed ({pt:.1f} pt at {width_mm} mm wide): '{s}'")
    errors += [f"a wire runs through a box at {r[0]:.0f},{r[1]:.0f}" for r in boxes if any(_crosses(p, q, shrink(r, 2)) for p, q in wires)]
    return sorted(set(errors))


def save(svg_text: str, out: Path, name: str, th: dict, cfg: dict | None = None, zoom: float = 2, px: int = 0, extra=(), png: bool = False):
    """Write <out>/<name>.svg (source for checks) and <out>/<name>.pdf (deliverable), then check the layout.
    PNG is written only when `png=True` (user request). Stops the build on a finding."""
    out.mkdir(parents=True, exist_ok=True)
    svg = out / f"{name}.svg"
    svg.write_text(svg_text, encoding="utf-8")
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(svg.with_suffix(".pdf")), str(svg)], check=True)
        if png:
            size = ["-w", str(px)] if px else ["-z", str(zoom)]
            subprocess.run(["rsvg-convert", *size, *extra, "-o", str(svg.with_suffix(".png")), str(svg)], check=True)
    cfg = cfg or {}
    errors = check(svg, cfg.get("target_width_mm", th["target_width_mm"]), th["min_final_pt"])
    for e in errors:
        print("CHECK", e)
    if errors:
        raise SystemExit(f"{name}: {len(errors)} layout problem(s); the figure was written to {svg} to look at")
    print("built", svg.with_suffix(".pdf"))


def new(example: Path, dest: Path) -> None:
    """Copy one example with its YAML, helpers and themes."""
    dest.mkdir(parents=True, exist_ok=True)
    stem_files = [example, example.with_suffix(".yaml")]
    helpers = {"ball_stick.py": ["balls.py", "verify.py", "structures.yaml"], "lattice.py": ["balls.py"], "skeletal.py": ["verify.py", "structures.yaml"],
               "assembly.py": ["../steps.py"], "fabrication.py": ["../steps.py"]}
    stem_files += [(example.parent / h).resolve() for h in helpers.get(example.name, [])]
    for f in stem_files:
        if f.exists():
            if (dest / f.name).exists():
                raise SystemExit(f"{dest / f.name} exists: not overwritten")
            shutil.copy(f, dest / f.name)
    shutil.copy(HERE / "fig.py", dest / "fig.py")
    shutil.copytree(THEMES, dest / "themes", dirs_exist_ok=True)
    print(f"new figure in {dest}: edit {example.with_suffix('.yaml').name}, then python3 {example.name}")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "new":
        new(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    elif len(sys.argv) == 3 and sys.argv[1] == "check":
        found = check(Path(sys.argv[2]))
        print("\n".join(found) or "ok")
        sys.exit(bool(found))
    else:
        sys.exit(__doc__)
