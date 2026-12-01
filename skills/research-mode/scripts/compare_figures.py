#!/usr/bin/env python3
"""Prove two renderings show the same figure.

  compare_figures.py svg-pdf STEM                 STEM.svg against STEM.pdf (same figure, two formats)
  compare_figures.py old-new OLD.pdf NEW.pdf      a figure rebuilt from raw data against the figure it replaces
  compare_figures.py --selftest
  options: --dpi 600  --max-bad 0.01   (share of ink pixels with no ink within 2 px in the other rendering)

Both files are rasterised at the same dpi (pdftoppm for pdf, rsvg-convert for svg), then compared: page size within
1 px, pdf text equal (pdftotext) when both are pdf, and the share of ink pixels (grey < 128) that have no ink within
2 px in the other rendering, at most --max-bad. Two renderers anti-alias differently, so pixel equality is the wrong test.
Exit 1 and print each difference when a check fails. Needs poppler (pdftoppm, pdftotext), rsvg-convert, numpy, Pillow.
"""
import argparse, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image


def raster(path, dpi, tmp):
    path = Path(path)
    out = Path(tmp) / (path.stem + "-" + path.suffix[1:] + ".png")
    if path.suffix == ".pdf":
        subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-singlefile", str(path), str(out.with_suffix(""))], check=True)
    elif path.suffix == ".svg":
        subprocess.run(["rsvg-convert", "-d", str(dpi), "-p", str(dpi), "-b", "white", "-o", str(out), str(path)], check=True)
    else:
        sys.exit(f"{path}: pdf or svg only")
    return np.asarray(Image.open(out).convert("L"), dtype=np.int16)


def text(path):
    return " ".join(subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True, check=True).stdout.split())


def near(ink, r=2):
    """Ink grown by r px in every direction."""
    p = np.pad(ink, r)
    out = np.zeros_like(ink)
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out |= p[dy:dy + ink.shape[0], dx:dx + ink.shape[1]]
    return out


def compare(a, b, dpi=600, max_bad=0.01):
    out = []
    with tempfile.TemporaryDirectory() as td:
        ia, ib = raster(a, dpi, td), raster(b, dpi, td)
        if abs(ia.shape[0] - ib.shape[0]) > 1 or abs(ia.shape[1] - ib.shape[1]) > 1:
            return [f"page size differs: {ia.shape[::-1]} px vs {ib.shape[::-1]} px at {dpi} dpi"]
        h, w = min(ia.shape[0], ib.shape[0]), min(ia.shape[1], ib.shape[1])
        xa, xb = ia[:h, :w] < 128, ib[:h, :w] < 128
        miss = (xa & ~near(xb)).sum() + (xb & ~near(xa)).sum()
        bad = float(miss / max(1, xa.sum() + xb.sum()))
        if bad > max_bad:
            out.append(f"{bad:.2%} of ink pixels have no match in the other rendering (limit {max_bad:.2%})")
    if Path(a).suffix == Path(b).suffix == ".pdf" and text(a) != text(b):
        out.append("pdf text differs")
    return out


def selftest():
    with tempfile.TemporaryDirectory() as td:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        def fig(path, y):
            f, ax = plt.subplots(figsize=(3, 2)); ax.plot([0, 1, 2], y); ax.set_xlabel("x")
            for ext in ("pdf", "svg"):
                f.savefig(f"{path}.{ext}")
            plt.close(f)
        fig(f"{td}/a", [0, 1, 0]); fig(f"{td}/b", [0, 1, 0]); fig(f"{td}/c", [2, 0, 2])
        assert not compare(f"{td}/a.svg", f"{td}/a.pdf"), "same figure, two formats"
        assert not compare(f"{td}/a.pdf", f"{td}/b.pdf"), "same figure twice"
        assert compare(f"{td}/a.svg", f"{td}/c.pdf"), "different figure passed"
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest(); sys.exit(0)
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["svg-pdf", "old-new"]); p.add_argument("files", nargs="+")
    p.add_argument("--dpi", type=int, default=600); p.add_argument("--max-bad", type=float, default=0.01)
    a = p.parse_args()
    pairs = [(a.files[0] + ".svg", a.files[0] + ".pdf")] if a.mode == "svg-pdf" else [tuple(a.files)]
    bad = 0
    for x, y in pairs:
        r = compare(x, y, a.dpi, a.max_bad)
        print(f"{'FAIL' if r else 'ok  '} {x} vs {y}" + "".join(f"\n     {l}" for l in r)); bad += bool(r)
    sys.exit(1 if bad else 0)
