#!/usr/bin/env python3
"""AFM thickness (step height) and roughness, and the method figure that shows how. See method.md.

  afm.py --step FILM.ibw... [--ito BARE.ibw...] [--rough FILE.ibw] [--tilt both|glass|film] --out UNIT [--preset P.yaml]
  afm.py --selftest

UNIT is an analysis folder: writes UNIT/tables/afm-values.csv and, when --step and --rough are both given,
UNIT/figures/afm-method.pdf (first file of each).
Needs numpy, matplotlib, pymupdf, pillow, PyYAML and rsvg-convert. --preset sets the fonts.
"""
import argparse
import base64
import csv
import io
import re
import struct
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pymupdf  # noqa: E402
import yaml  # noqa: E402
from PIL import Image  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scientific-illustration" / "scripts"))
import fig  # noqa: E402

TILTS = ("both", "glass", "film")
EDGE_BEFORE, EDGE_AFTER = 1.0, 2.0  # um left out before the foot of the edge and after its ridge
STYLE = {"font.size": 10, "font.family": "Arial", "axes.linewidth": 0.6, "savefig.bbox": "standard"}


def preset_style(path):
    """The font family and sizes of a figure preset; panel sizes stay those of this layout."""
    fonts = (yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}).get("fonts") or {}
    keys = {"family": ("font.family",), "axis_label_pt": ("axes.labelsize",), "tick_label_pt": ("xtick.labelsize", "ytick.labelsize", "font.size")}
    return {rc: fonts[name] for name, rcs in keys.items() if name in fonts for rc in rcs}


def load(path):
    """Height in nm (ZSensorRetrace when stored) and scan size in um, from an Igor v5 .ibw AFM file."""
    b = Path(path).read_bytes()
    if struct.unpack_from("<h", b, 0)[0] != 5:
        raise SystemExit(f"{path}: not an IBW v5 little-endian file")
    kind = struct.unpack_from("<h", b, 64 + 16)[0]
    dims = [d for d in struct.unpack_from("<4i", b, 64 + 68) if d]
    a = np.frombuffer(b, {2: "<f4", 4: "<f8"}[kind], int(np.prod(dims)), 64 + 320).reshape(dims, order="F")
    text = b.decode("latin1")
    names = ("HeightRetrace", "ZSensorRetrace", "DeflectionRetrace", "LateralRetrace",
             "HeightTrace", "ZSensorTrace", "DeflectionTrace", "LateralTrace")
    labels = [n for _, n in sorted((text.find(n), n) for n in names if n in text)]
    channel = "ZSensorRetrace" if "ZSensorRetrace" in labels else "HeightRetrace"
    size = re.search(r"ScanSize:\s*([\d.eE+-]+)", text)
    return a[..., labels.index(channel)] * 1e9, float(size[1]) * 1e6


def _rough_level(z, gap=0.08):
    """A first plane fitted together with a step, only to find where the edge is."""
    n, m = z.shape
    k, prof = max(3, n // 100), np.median(z, axis=1)
    e = int(np.argmax([abs(np.median(prof[i:i + k]) - np.median(prof[i - k:i])) for i in range(k, n - k)])) + k
    i, j = np.meshgrid(np.arange(n), np.arange(m), indexing="ij")
    use, right = np.abs(i - e) > gap * n, i > e
    a, b, c, h = np.linalg.lstsq(np.c_[i[use], j[use], np.ones(use.sum()), right[use]], z[use], rcond=None)[0]
    flat = z - (a * i + b * j + c) - min(h, 0)
    low = use & (right if h < 0 else ~right)
    return flat, low, use & ~low


def regions(z, um):
    """Masks of the glass side, the film side (edge strip left out of both) and the strip's limits per scan line."""
    flat, low, high = _rough_level(z)
    n, m = z.shape
    dx, x = um / n, (np.arange(n) + 0.5) * um / n
    flip = bool(high[:, 0].nonzero()[0].mean() < low[:, 0].nonzero()[0].mean())  # work with glass on the left
    mid = int((~(low[:, 0] | high[:, 0])).nonzero()[0].mean())
    v, raw, mid = (flat[::-1], z[::-1], n - 1 - mid) if flip else (flat, z, mid)
    a = max(mid - int(8 / dx), 0)
    r0 = a + int(np.argmax(np.median(v, axis=1)[a:mid + int(8 / dx)]))
    near = int(2.5 / dx)
    ridge = r0 - near + np.argmax(v[r0 - near:r0 + near], axis=0)
    k, keep = np.arange(m), np.ones(m, bool)
    for _ in range(4):  # a straight edge through the ridges, outlier lines dropped
        line = np.polyfit(k[keep], ridge[keep], 1)
        res = ridge - np.polyval(line, k)
        keep = np.abs(res) < max(3, 2.5 * np.median(np.abs(res)))
    shift = np.rint(np.polyval(line, k) - r0).astype(int)
    aligned = np.full((n, m), np.nan)
    for q, d in enumerate(shift):
        i = np.arange(max(0, -d), min(n, n - d))
        aligned[i, q] = raw[i + d, q]
    profile = np.nanmedian(aligned, axis=1)
    part = (x > 1) & (x < x[r0] - 8)
    slope = np.polyfit(x[part], profile[part], 1)[0]
    for _ in range(3):  # foot of the edge and glass tilt, refined together
        prof = profile - slope * x
        r = r0 - near + int(np.argmax(prof[r0 - near:r0 + near]))
        base = np.median(prof[part])
        foot = max(i for i in range(r) if prof[i] < base + 0.02 * (prof[r] - base))
        part = (x > 1) & (x < x[foot] - 1)
        slope = np.polyfit(x[part], profile[part], 1)[0]
    band = np.array([x[foot] - EDGE_BEFORE, x[r] + EDGE_AFTER])
    place = x[:, None] - shift[None, :] * dx
    glass, film = place < band[0], place > band[1]
    lo, hi = band[0] + shift * dx, band[1] + shift * dx
    if flip:
        glass, film, lo, hi = glass[::-1], film[::-1], um - hi, um - lo
    return glass, film, (lo, hi)


def tilt(z, um, glass, film, on):
    """Subtract the tilt plane fitted on the glass, on the film, or on both (two parallel planes); glass at zero."""
    X, Y = np.meshgrid((np.arange(z.shape[0]) + 0.5) * um / z.shape[0], (np.arange(z.shape[1]) + 0.5) * um / z.shape[1], indexing="ij")
    used = {"glass": glass, "film": film, "both": glass | film}[on]
    columns = [X[used], Y[used], np.ones(used.sum())] + ([film[used]] if on == "both" else [])
    k = np.linalg.lstsq(np.stack(columns, 1), z[used], rcond=None)[0]
    out = z - k[0] * X - k[1] * Y - k[2]
    step = k[3] * film if on == "both" else 0
    out -= np.nanmedian(np.where(used, out - step, np.nan), axis=0)  # line jumps, scan line by scan line
    return out - np.median(out[glass])


def peak_of(values, near, reach=40, step=0.5):
    """Tallest point of the distribution within `reach` nm of `near`, and its half-height positions."""
    c, b = np.histogram(values, np.arange(near - 2 * reach, near + 2 * reach, step))
    c, x = np.convolve(c, np.ones(5) / 5, "same"), (b[1:] + b[:-1]) / 2
    top = int(np.argmax(np.where(np.abs(x - near) < reach, c, 0)))
    lo = hi = top
    while lo > 0 and c[lo] > c[top] / 2:
        lo -= 1
    while hi < len(c) - 1 and c[hi] > c[top] / 2:
        hi += 1
    return float(x[top]), (float(x[lo]), float(x[hi]))


def step_height(z, um, on="both"):
    """Level, leave the edge strip out, and read the two peaks of the height distribution of everything else."""
    glass, film, edge = regions(z, um)
    level = tilt(z, um, glass, film, on)
    values = level[(glass | film) & np.isfinite(level)]
    (low, low_span), (high, high_span) = peak_of(values, 0.0), peak_of(values, float(np.median(level[film])))
    return {"step": high - low, "peaks": (low, high), "spans": (low_span, high_span),
            "fwhm_glass": low_span[1] - low_span[0], "fwhm_film": high_span[1] - high_span[0],
            "level": level, "values": values, "edge": edge, "glass": glass, "film": film}


def roughness(z):
    """Remove one plane fitted on this surface only; Sa and Sq over the whole area."""
    i, j = np.mgrid[0:z.shape[0], 0:z.shape[1]]
    A = np.c_[i.ravel(), j.ravel(), np.ones(z.size)]
    flat = z - (A @ np.linalg.lstsq(A, z.ravel(), rcond=None)[0]).reshape(z.shape)
    d = flat - flat.mean()
    return float(np.abs(d).mean()), float(np.sqrt((d ** 2).mean())), flat


# ---------------------------------------------------------------- the method figure

SIDE, GAPB, BAR, LEFT, RIGHT, PAD, PLOT_H, PLOT_BOTTOM = 45.0, 1.5, 2.5, 13.0, 17.0, 3.0, 30.0, 11.0  # mm
MM = LEFT + SIDE + GAPB + BAR + RIGHT


def _panel(height):
    f = plt.figure(figsize=(MM / 25.4, height / 25.4))
    return f, lambda x, y, w, h: f.add_axes([x / MM, y / height, w / MM, h / height])


def _image(img, um, edge=None):
    lo, hi = np.percentile(img, (0.1, 99.9))
    img, top = img - lo, hi - lo
    f, axes = _panel(SIDE + 2 * PAD)
    ax, cax = axes(LEFT, PAD, SIDE, SIDE), axes(LEFT + SIDE + GAPB, PAD, BAR, SIDE)
    im = ax.imshow(img.T, origin="lower", extent=[0, um, 0, um], vmin=0, vmax=top, cmap="inferno", aspect="auto")
    ax.set_xticks([])
    ax.set_yticks([])
    if edge is not None:  # the strip left out of the distribution
        y = (np.arange(img.shape[1]) + 0.5) * um / img.shape[1]
        ax.fill_betweenx(y, edge[0], edge[1], color="white", alpha=0.25, lw=0)
        for side in edge:
            ax.plot(side, y, ls="--", color="white", lw=0.7)
        ax.set_xlim(0, um)
        ax.set_ylim(0, um)
    bar = 10 if um >= 30 else 2
    ax.plot([0.05 * um, 0.05 * um + bar], [0.07 * um] * 2, color="white", lw=1.5, solid_capstyle="butt")
    ax.text(0.05 * um + bar / 2, 0.09 * um, f"{bar} µm", color="white", ha="center", va="bottom")
    cb = f.colorbar(im, cax=cax)
    ticks = [v for v in matplotlib.ticker.MaxNLocator(5).tick_values(0, top) if 0 <= v < 0.92 * top] + [top]
    cb.set_ticks(ticks)
    cb.set_ticklabels([f"{v:.0f}" for v in ticks[:-1]] + [f"{top:.0f} nm"])
    cb.ax.tick_params(direction="out", width=0.6)
    return f


def _step_plot(d):
    f, axes = _panel(PLOT_H + PLOT_BOTTOM + PAD)
    ax = axes(LEFT, PLOT_BOTTOM, SIDE, PLOT_H)
    low, high = d["peaks"]
    half = max(150.0, 0.83 * d["step"])
    xlim = ((low + high) / 2 - half, (low + high) / 2 + half)
    counts, bins = np.histogram(d["values"], 300, xlim)
    x, p = (bins[1:] + bins[:-1]) / 2, counts / (d["values"].size * (bins[1] - bins[0])) * 1000
    top = 1.1 * p.max()
    ax.plot(x, p, color="#002BFF", lw=1)
    for v in (low, high):
        ax.axvline(v, ls="--", color="black", lw=0.6)
    ax.annotate("", xy=(high, 0.68 * top), xytext=(low, 0.68 * top), arrowprops=dict(arrowstyle="<->", color="black", lw=0.6, shrinkA=0, shrinkB=0))
    ax.text((low + high) / 2, 0.72 * top, f"{d['step']:.1f} nm", ha="center", va="bottom")
    for (left, right), side in zip(d["spans"], (1, -1)):
        h = p[(x >= left) & (x <= right)].max() / 2
        ax.plot([left, right], [h, h], color="black", lw=1.2, solid_capstyle="butt")
        ax.text((right if side > 0 else left) + side * 0.03 * (xlim[1] - xlim[0]), 0.36 * top, f"FWHM\n{right - left:.1f}",
                ha="left" if side > 0 else "right", va="center", fontsize=6)
    ax.set_xlim(*xlim)
    ax.set_ylim(0, top)
    ax.set_xticks([low, high], [f"{low:.1f}", f"{high:.1f}"])
    ax.set_xlabel("height (nm)")
    ax.set_ylabel("p ($\\mu$m$^{-1}$)")
    return f


def _rough_plot(flat, sa):
    f, axes = _panel(PLOT_H + PLOT_BOTTOM + PAD)
    ax = axes(LEFT, PLOT_BOTTOM, SIDE, PLOT_H)
    d = flat - flat.mean()
    h, b = np.histogram(d, 200, tuple(np.percentile(d, (0.1, 99.5))), density=True)
    ax.plot((b[1:] + b[:-1]) / 2, h * 1000, color="#002BFF", lw=1)
    for v in (-sa, 0, sa):
        ax.axvline(v, ls="--" if v else "-", color="black", lw=0.6)
    ax.set_xticks([-sa, sa], [f"-{sa:.1f}", f"+{sa:.1f}"])
    ax.set_yticks([])
    ax.set_ylim(0)
    ax.set_xlabel("height - mean (nm)")
    ax.set_ylabel("share of pixels")
    return f


def _fit_region(z, mask):
    """The raw image with the pixels the plane is fitted to tinted green."""
    f = plt.figure(figsize=(2, 2))
    ax = f.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.imshow(z.T, origin="lower", cmap="gray", aspect="auto")
    tint = np.zeros(mask.T.shape + (4,))
    tint[mask.T] = (0.06, 0.72, 0.45, 0.55)
    ax.imshow(tint, origin="lower", aspect="auto")
    return f


def _png(f):
    """A figure as a data URI on a transparent page, and where its ink starts and ends (fractions of the width)."""
    buf = io.BytesIO()
    f.savefig(buf, format="pdf", transparent=True)
    plt.close(f)
    pix = pymupdf.open("pdf", buf.getvalue())[0].get_pixmap(dpi=300, alpha=True)
    ink = Image.open(io.BytesIO(pix.tobytes("png"))).getchannel("A").getbbox()
    return "data:image/png;base64," + base64.b64encode(pix.tobytes("png")).decode(), pix.width / pix.height, (ink[0] / pix.width, ink[2] / pix.width)


def method_figure(step_scan, rough_scan, on, out):
    """Raw image -> tilt plane -> level and cut the edge -> height distribution -> values; roughness below."""
    (z, um), (r, rum) = step_scan, rough_scan
    d = step_height(z, um, on)
    sa, sq, flat = roughness(r)
    raw_step, level = _png(_image(z, um)), _png(_image(d["level"], um, d["edge"]))
    dist, rdist = _png(_step_plot(d)), _png(_rough_plot(flat, sa))
    raw_rough, flat_img = _png(_image(r, rum)), _png(_image(flat, rum))
    choices = [(label, _png(_fit_region(z, mask))) for label, mask in
               (("on the glass", d["glass"]), ("on the film", d["film"]), ("on both", d["glass"] | d["film"]))]

    W, GAP, PADX, Y1, Y2, THUMB, SPACE = 430, 90, 14, 330, 770, 110, 140
    centre = {"image": 0.5, "dist": (PAD + PLOT_H / 2) / (PLOT_H + PLOT_BOTTOM + PAD)}

    def t(x, y, s, size=30, fill="#1F2937", weight=400, anchor="middle"):
        return f'<text x="{x:.0f}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'

    def img(x0, yc, data, kind):
        uri, aspect, _, column = data
        h = W / aspect
        return f'<image x="{x0 - column * W:.0f}" y="{yc - centre[kind] * h:.0f}" width="{W}" height="{h:.0f}" xlink:href="{uri}"/>'

    def shared(*panels):
        left, right = min(p[2][0] for p in panels), max(p[2][1] for p in panels)
        return (right - left) * W, [(*p, left) for p in panels]

    def line(path, head=False):
        return f'<path d="{path}" fill="none" stroke="#5F5E5A" stroke-width="3"' + (' marker-end="url(#a)"' if head else "") + "/>"

    def arrow(x0, x1, y):
        return line(f"M{x0:.0f} {y} H{x1:.0f}", True)

    def box(x, yc, h, lines):
        top = yc - 20 * (len(lines) - 1) + 10
        return (f'<rect x="{x:.0f}" y="{yc - h / 2}" width="290" height="{h}" rx="14" fill="#E6F1FB" stroke="#185FA5" stroke-width="2"/>'
                + "".join(t(x + 145, top + 40 * k, s, 30 if k == 0 else 26, weight=700 if k == 0 else 400) for k, s in enumerate(lines)))

    w_raw, (raw_step, raw_rough) = shared(raw_step, raw_rough)
    w_lev, (level, flat_img) = shared(level, flat_img)
    w_dis, (dist, rdist) = shared(dist, rdist)
    x_raw = 30
    x_thumb = x_raw + w_raw + GAP + 40
    x_lev = x_thumb + THUMB + GAP + 40
    x_dis = x_lev + w_lev + GAP
    x_val = x_dis + w_dis + GAP
    width = x_val + 290 + 30
    b = []
    for x, head, sub in ((x_raw + w_raw / 2, "1. Raw image", f"{um:.0f} µm, across the edge"), (x_thumb + THUMB / 2, "2. Tilt plane", "choose where to fit"),
                         (x_lev + w_lev / 2, "3. Level, cut edge", "edge strip left out"), (x_dis + w_dis / 2, "4. Height distribution", "whole remaining area"),
                         (x_val + 145, "5. Values", "")):
        b += [t(x, 42, head, 34, weight=700), t(x, 80, sub, 25, "#6B7280")]
    trunk_in, trunk_out = x_thumb - 45, x_thumb + THUMB + 45
    b += [t(30, 130, "Step height", 34, weight=700, anchor="start"), img(x_raw, Y1, raw_step, "image")]
    for k, (name, data) in enumerate(choices):
        cy = Y1 + (k - 1) * SPACE
        b += [f'<image x="{x_thumb:.0f}" y="{cy - THUMB / 2}" width="{THUMB}" height="{THUMB}" preserveAspectRatio="none" xlink:href="{data[0]}"/>',
              t(x_thumb + THUMB / 2, cy + THUMB / 2 + 22, name, 22),
              arrow(trunk_in, x_thumb - PADX, cy), line(f"M{x_thumb + THUMB + PADX:.0f} {cy} H{trunk_out:.0f}")]
    b += [line(f"M{x_raw + w_raw + PADX:.0f} {Y1} H{trunk_in:.0f}"), line(f"M{trunk_in:.0f} {Y1 - SPACE} V{Y1 + SPACE}"),
          line(f"M{trunk_out:.0f} {Y1 - SPACE} V{Y1 + SPACE}"), arrow(trunk_out, x_lev - PADX, Y1),
          img(x_lev, Y1, level, "image"), arrow(x_lev + w_lev + PADX, x_dis - PADX, Y1),
          img(x_dis, Y1, dist, "dist"), arrow(x_dis + w_dis + PADX, x_val - PADX, Y1),
          box(x_val, Y1, 190, ["step height", "FWHM, glass peak", "FWHM, film peak"])]
    b += [t(x_val + 145, Y1 + 135 + 34 * k, s, 24) for k, s in enumerate(("same chain on bare ITO", "thickness = film step", "minus ITO step"))]
    b += [f'<path d="M30 590 H{width - 30:.0f}" stroke="#D1D5DB" stroke-width="2"/>',
          t(30, 632, "Roughness", 34, weight=700, anchor="start"), img(x_raw, Y2, raw_rough, "image"),
          arrow(x_raw + w_raw + PADX, x_lev - PADX, Y2),
          t(x_thumb + THUMB / 2, Y2 - 18, "plane on this", 26), t(x_thumb + THUMB / 2, Y2 + 40, "surface only", 26),
          img(x_lev, Y2, flat_img, "image"), arrow(x_lev + w_lev + PADX, x_dis - PADX, Y2),
          img(x_dis, Y2, rdist, "dist"), arrow(x_dis + w_dis + PADX, x_val - PADX, Y2),
          box(x_val, Y2, 160, ["Sa, Sq", "whole area"]),
          t(30, 950, f"One scan of each as the example. Green: pixels the plane is fitted to. Level and distribution shown: tilt {on}.", 25, "#6B7280", anchor="start")]
    theme = fig.theme({}, Path(out))
    images = [s for s in b if s.startswith("<image")]  # pictures first, so no line or label is hidden under one
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {width:.0f} 975" '
           f'width="{width:.0f}" height="975" font-family="{theme["font"]}">'
           '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
           '<path d="M0 0L10 5L0 10" fill="none" stroke="#5F5E5A" stroke-width="1.8"/></marker></defs>'
           f'<rect width="{width:.0f}" height="975" fill="#FFFFFF"/>' + "".join(images + [s for s in b if not s.startswith("<image")]) + "</svg>")
    fig.save(svg, Path(out), "afm-method", theme, {})
    (Path(out) / "afm-method.svg").unlink()  # an analysis folder holds PDF only


def synthetic(mirror=False):
    """A 50 um scan: tilted glass, a 180 nm edge with a ridge, slanted, line jumps and noise."""
    rng = np.random.default_rng(1)
    x = (np.arange(512) + 0.5) * 50 / 512
    d = x[:, None] - (25 + 0.03 * x[None, :])
    z = 15 * np.clip((d + 7) / 3, 0, 1) + np.clip((d + 4) / 4, 0, 1) * 165 + 50 * np.exp(-(d / 0.5) ** 2)
    z = z + 0.6 * x[:, None] + 0.3 * x[None, :] + rng.normal(0, 5, (1, 512)) + rng.normal(0, 2, (512, 512))
    return z[::-1] if mirror else z


def selftest():
    """Known answers: a 180 nm step under each tilt choice, both ways round; noise of 3 nm on a tilted surface."""
    for mirror in (False, True):
        for on in TILTS:
            got = step_height(synthetic(mirror), 50, on)["step"]
            assert abs(got - 180) < 2, (on, mirror, got)
    rng = np.random.default_rng(0)
    surface = rng.normal(0, 3, (256, 256)) + 0.5 * np.arange(256)[:, None]
    sa, sq, _ = roughness(surface)
    assert abs(sq - 3) < 0.1 and abs(sa - 3 * 0.798) < 0.1, (sa, sq)
    matplotlib.rcParams.update(STYLE)
    with tempfile.TemporaryDirectory() as tmp:
        method_figure((synthetic(), 50.0), (surface[:128, :128], 10.0), "both", tmp)
        assert (Path(tmp) / "afm-method.pdf").is_file(), "no method figure (is rsvg-convert installed?)"
    print("afm selftest ok")


def main():
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--step", nargs="+", default=[], help="film step scans")
    ap.add_argument("--ito", nargs="+", default=[], help="bare substrate step scans, for thickness")
    ap.add_argument("--rough", help="one roughness scan")
    ap.add_argument("--tilt", choices=TILTS, default="both")
    ap.add_argument("--out", required=True)
    ap.add_argument("--preset", help="the project's figure preset YAML (its fonts)")
    a = ap.parse_args()
    matplotlib.rcParams.update(STYLE)
    if a.preset:
        matplotlib.rcParams.update(preset_style(a.preset))
    out, tables, figures = Path(a.out), Path(a.out) / "tables", Path(a.out) / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(exist_ok=True)
    rows, steps = [], {"film": [], "substrate": []}
    for role, files in (("film", a.step), ("substrate", a.ito)):
        for f in files:
            d = step_height(*load(f), a.tilt)
            steps[role].append(d["step"])
            rows.append({"file": Path(f).name, "role": role, "tilt": a.tilt, "step_nm": round(d["step"], 1),
                         "fwhm_glass_nm": round(d["fwhm_glass"], 1), "fwhm_top_nm": round(d["fwhm_film"], 1)})
    if a.rough:
        sa, sq, _ = roughness(load(a.rough)[0])
        rows.append({"file": Path(a.rough).name, "role": "roughness", "sa_nm": round(sa, 2), "sq_nm": round(sq, 2)})
    with open(tables / "afm-values.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["file", "role", "tilt", "step_nm", "fwhm_glass_nm", "fwhm_top_nm", "sa_nm", "sq_nm"])
        writer.writeheader()
        writer.writerows(rows)
    print((tables / "afm-values.csv").read_text(encoding="utf-8"))
    if steps["film"] and steps["substrate"]:
        print(f"thickness = {np.mean(steps['film']) - np.mean(steps['substrate']):.1f} nm "
              f"(mean of {len(steps['film'])} film and {len(steps['substrate'])} substrate scans, tilt {a.tilt})")
    if a.step and a.rough:
        method_figure(load(a.step[0]), load(a.rough), a.tilt, figures)


if __name__ == "__main__":
    main()
