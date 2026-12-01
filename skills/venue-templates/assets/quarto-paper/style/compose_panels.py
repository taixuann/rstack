"""Build figures from their source images before rendering, and record where every panel came from.

Spec:   media/figures.yml        Output: media/_composed/<name>.png        Record: media/sources.lock.yaml
Run from anywhere. Panels are read in place from their sources (analysis/, figures/design/, figures/used/, archive);
nothing is copied. Each panel has a `kind`:
  analysis  a promoted artifact under analysis/        design    a file under figures/design/
  external  anything else; `origin` says where it came from and who made it
The lock holds the sha256 of every source. If a source changes after it was recorded, this prints
CHANGED and leaves the lock alone until you run `compose_panels.py --accept`. `--check` exits 1 on
any change or unrecorded source (freeze.py uses it).
A figure with any SVG panel is composed as one SVG (panels stay vector, letters are text) and written as <name>.svg, <name>.pdf
(vector, for PDF output; style/labels.lua swaps it in) and <name>.png (600 dpi, for Word).
A figure with `label: false` is passed through untouched (single image, no letter, no trim).
Printed size is set here, never in the .qmd: the PNG is saved with a resolution that makes its width
`width.single` (one panel) or `width.multi` (two or more panels in a row) from figures.yml; Word and LaTeX
both place a picture at its stored size. `panels: N` says how many panels a ready-made image holds."""
import argparse
import base64
import hashlib
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path
import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "media"
LOCK = MEDIA / "sources.lock.yaml"
FONTS = ["/System/Library/Fonts/Supplemental/{}.ttf", "/Library/Fonts/{}.ttf", "/usr/share/fonts/truetype/msttcorefonts/{}.ttf"]
KINDS = ("analysis", "design", "external")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def panel(entry):
    """Normalise a row entry (string or dict) and check its kind."""
    e = {"src": entry} if isinstance(entry, str) else dict(entry)
    path = (ROOT / e["src"]).resolve()
    if not path.is_file():
        sys.exit(f"source not found: {e['src']}")
    kind = e.get("kind", "external")
    if kind not in KINDS:
        sys.exit(f"{e['src']}: kind must be one of {KINDS}")
    parts = path.parts
    if kind == "analysis" and "analysis" not in parts:
        sys.exit(f"{e['src']}: kind analysis must point under analysis/")
    if kind == "design" and "design" not in parts:
        sys.exit(f"{e['src']}: kind design must point under figures/design/")
    if kind == "external" and not e.get("origin"):
        sys.exit(f"{e['src']}: kind external needs `origin` (where it came from, who made it)")
    return {**e, "kind": kind, "path": path}


def trim(im, pad=6):
    box = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
    if not box:
        return im
    l, t, r, b = box
    return im.crop((max(l - pad, 0), max(t - pad, 0), min(r + pad, im.width), min(b + pad, im.height)))


def raster(path, dpi=600):
    """An SVG source is the figure; the PNG made here is only what Word and the composer read."""
    out = Path(tempfile.mkdtemp()) / (Path(path).stem + ".png")
    subprocess.run(["rsvg-convert", "-d", str(dpi), "-p", str(dpi), "-b", "white", "-o", str(out), str(path)], check=True)
    return out


def load(path, do_trim=True):
    if Path(path).suffix == ".svg":
        path = raster(path)
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):
        im = Image.alpha_composite(Image.new("RGBA", im.size, "white"), im.convert("RGBA"))
    im = im.convert("RGB")
    return trim(im) if do_trim else im


def svg_panel(path, idx, do_trim=True):
    """One SVG source as an embeddable piece: its ink box (pixels at 600 dpi, for layout) and its markup with ids made unique."""
    src = Path(path).read_text()
    root = re.search(r"<svg\b[^>]*>", src)
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', root.group(0)).group(1).split()]
    inner = src[root.end():src.rindex("</svg>")]
    inner = re.sub(r"<metadata>.*?</metadata>", "", inner, flags=re.S)
    inner = re.sub(r'\bid="([^"]+)"', rf'id="p{idx}_\1"', inner)
    inner = re.sub(r'url\(#([^)]+)\)', rf'url(#p{idx}_\1)', inner)
    inner = re.sub(r'(href=")#([^"]+)"', rf'\1#p{idx}_\2"', inner)
    im = load(path, do_trim)
    full = Image.open(raster(path)).size
    k = vb[2] / full[0]  # svg units per pixel
    if do_trim:
        box = ImageChops.difference(Image.open(raster(path)).convert("RGB"), Image.new("RGB", full, "white")).getbbox()
        l, t, r, b = box
        l, t, r, b = max(l - 6, 0), max(t - 6, 0), min(r + 6, full[0]), min(b + 6, full[1])
    else:
        l, t, r, b = 0, 0, full[0], full[1]
    return {"w": r - l, "h": b - t, "crop": (vb[0] + l * k, vb[1] + t * k, (r - l) * k, (b - t) * k), "inner": inner}


def png_panel(path, do_trim=True):
    im = load(path, do_trim)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return {"w": im.width, "h": im.height, "png": base64.b64encode(buf.getvalue()).decode()}


def place(pn, x, y, w, h):
    """The piece, cropped to its ink box and scaled into a w x h box at x, y."""
    if "png" in pn:
        return f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" href="data:image/png;base64,{pn["png"]}"/>'
    c = " ".join(f"{v:.4f}" for v in pn["crop"])
    return f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="{c}" preserveAspectRatio="none">{pn["inner"]}</svg>'


def compose_svg(rows, label, w_cm, single):
    """Same layout as compose(), written as one SVG: panels stay vector, letters are text. Returns SVG markup."""
    n = 0
    base = []
    for row in rows:
        r = []
        for p in row:
            n += 1
            r.append(svg_panel(p["path"], n, not single) if p["path"].suffix == ".svg" else png_panel(p["path"], not single))
        base.append(r)
    h0 = min(pn["h"] for row in base for pn in row)
    sc = [[(round(pn["w"] * h0 / pn["h"]), h0) for pn in row] for row in base]
    if single:
        px = gut = gap = 0
        W = sc[0][0][0]
    else:
        W = max(sum(w for w, _ in row) for row in sc)
        for _ in range(3):
            px = round(label["size"] * W)
            gut, gap = round(px * 1.1), round(px * 0.8)
            W = max(sum(w for w, _ in row) + gap * len(row) for row in sc)
    H = h0 + gut
    out, k = [], 0
    bold = ' font-weight="bold"' if label["bold"] else ""
    for ri, row in enumerate(base):
        x = (W - sum(w + gap for w, _ in sc[ri]) + gap) // 2
        for pn, (w, h) in zip(row, sc[ri]):
            out.append(place(pn, x, ri * H + gut, w, h))
            if not single:
                ch = chr(ord("A" if label["case"] == "upper" else "a") + k)
                out.append(f'<text x="{x}" y="{ri * H + round(px * 0.905)}" font-family="{label["font"]}, Helvetica, sans-serif" font-size="{px}" fill="black"'
                           f'{bold}>{ch}</text>')
            x += w + gap
            k += 1
    wcm, hcm = w_cm, w_cm * H * len(base) / W
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{wcm}cm" height="{hcm:.4f}cm" '
            f'viewBox="0 0 {W} {H * len(base)}"><rect width="100%" height="100%" fill="white"/>' + "".join(out) + "</svg>")


def render_svg(svg_text, out_base):
    """Write <name>.svg, then the vector <name>.pdf and the 600 dpi <name>.png (for Word) from it."""
    svg = out_base.with_suffix(".svg")
    svg.write_text(svg_text)
    subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(out_base.with_suffix(".pdf")), str(svg)], check=True)
    subprocess.run(["rsvg-convert", "-d", "600", "-p", "600", "-b", "white", "-o", str(out_base.with_suffix(".png")), str(svg)], check=True)


def font(name, bold, px):
    base = name + (" Bold" if bold else "")
    for tpl in FONTS:
        f = Path(tpl.format(base))
        if f.exists():
            return ImageFont.truetype(str(f), px)
    sys.exit(f"font not found: {base}. Install it or change label.font in media/figures.yml")


def compose(rows, label):
    """Each panel gets a letter gutter on top; the letter sits over the panel's left edge, panels are `gap` apart."""
    base = [[load(p["path"]) for p in row] for row in rows]
    h0 = min(im.height for row in base for im in row)  # never upscale
    base = [[im.resize((round(im.width * h0 / im.height), h0), Image.LANCZOS) for im in row] for row in base]
    W = max(sum(im.width for im in row) for row in base)
    for _ in range(3):  # letter size depends on width, width depends on gutter
        px = round(label["size"] * W)
        gut = round(px * 1.1)
        gap = round(px * 0.8)
        W = max(sum(im.width for im in row) + gap * len(row) for row in base)
    f = font(label["font"], label["bold"], px)
    H = h0 + gut
    canvas = Image.new("RGB", (W, H * len(base)), "white")
    d = ImageDraw.Draw(canvas)
    n = 0
    for r, row in enumerate(base):
        x = (W - sum(im.width + gap for im in row) + gap) // 2
        for im in row:
            canvas.paste(im, (x, r * H + gut))
            d.text((x, r * H), chr(ord("A" if label["case"] == "upper" else "a") + n), font=f, fill="black")
            x += im.width + gap
            n += 1
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--accept", action="store_true", help="record the current sources as the new lock")
    ap.add_argument("--check", action="store_true", help="exit 1 if any source changed or is unrecorded")
    a = ap.parse_args()
    spec = yaml.safe_load((MEDIA / "figures.yml").read_text())
    lock = yaml.safe_load(LOCK.read_text()) if LOCK.exists() else {}
    out = MEDIA / "_composed"
    out.mkdir(exist_ok=True)
    new, problems = {}, []
    for name, fig in spec["figures"].items():
        rows = [[panel(e) for e in row] for row in fig["rows"]]
        label = {**spec["label"], **{k: v for k, v in fig.items() if k in ("case", "bold", "font", "size")}}
        n_panels = fig.get("panels") or max(len(r) for r in rows)
        w_cm = float(str(spec["width"]["single" if n_panels == 1 else "multi"]).removesuffix("cm"))
        if any(p["path"].suffix == ".svg" for row in rows for p in row):
            render_svg(compose_svg(rows, label, w_cm, fig.get("label") is False), out / name)
            img = None
        elif fig.get("label") is False:
            img = load(rows[0][0]["path"], do_trim=False)
        else:
            img = compose([[{"path": p["path"]} for p in row] for row in rows], label)
        if img is not None:
            dpi = img.width / (w_cm / 2.54)
            img.save(out / f"{name}.png", dpi=(dpi, dpi))
        rec = [{"src": p["src"], "kind": p["kind"], "sha256": sha(p["path"]), **({"origin": p["origin"]} if p.get("origin") else {})}
               for row in rows for p in row]
        new[name] = rec
        old = {r["src"]: r["sha256"] for r in lock.get(name, [])}
        for r in rec if lock else []:
            if r["src"] not in old:
                problems.append(f"UNRECORDED {name}: {r['src']}")
            elif old[r["src"]] != r["sha256"]:
                problems.append(f"CHANGED    {name}: {r['src']} (source changed since it was recorded)")
        print("composed", name)
    for p in problems:
        print("WARNING", p, file=sys.stderr)
    if a.accept or not lock:
        LOCK.write_text("# Source hashes of every panel. Written by style/compose_panels.py --accept.\n" + yaml.safe_dump(new, sort_keys=False, allow_unicode=True))
        print("lock written:", LOCK.relative_to(ROOT))
    elif a.check and problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
