#!/usr/bin/env python3
"""DC I-V analysis: the values of each type, then extract, overlay and fit. Types come from
../pre-analysis/identify.py. See analysis.md.

  dc_iv.py FILE... --out UNIT [--judgements FILE.yaml] [--steady N] [--read V...] [--preset P.yaml]
                                                            identify, mean I-V of the MJ junctions, method figure
  dc_iv.py extract SPEC.yaml --out UNIT [--read V]          one number per junction, with its spread
  dc_iv.py overlay SPEC.yaml --out UNIT                     the curves, median and 25 to 75% band
  dc_iv.py fit TABLE.csv|SWEEP.txt --model exp|arrhenius|loglog --out UNIT [--x COL --y COL] [--between LO HI]
  dc_iv.py compare SPEC.yaml --out UNIT [--read V] [--fit exp|arrhenius]   the three on one page
  dc_iv.py --selftest
"""
import argparse
import base64
import csv
import itertools
import os
import re
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
import numpy as np

matplotlib.use("Agg")
os.environ.setdefault("SOURCE_DATE_EPOCH", "0")  # no creation date: a rerun keeps the bytes
import matplotlib.pyplot as plt  # noqa: E402
import pymupdf  # noqa: E402
import yaml  # noqa: E402

HERE = Path(__file__).resolve().parent
_fallback = [HERE.parent / "pre-analysis"]
if len(HERE.parents) > 3:
    _fallback.append(HERE.parents[3] / "structure" / "afm")
if len(HERE.parents) > 4:
    _fallback.append(HERE.parents[4] / "scientific-illustration" / "scripts")
sys.path[:0] = [str(HERE), *(str(p) for p in _fallback if p.is_dir())]
import fig  # noqa: E402
import identify  # noqa: E402
from afm import STYLE, _png, preset_style  # noqa: E402
from identify import (COLOUR, GREY, RULES, classify, device_type, family, hysteresis, junction_map, loop, parse,  # noqa: E402
                      synthetic, vth, write)

DROP = 0.03


def branch(s):
    """(set voltage, current) from the positive peak to the negative trough, voltage ascending."""
    listed = s["V_set"]
    p = int(np.argmax(listed))
    q = int(np.argmin(listed[p:])) + p
    return listed[p:q + 1][::-1], s["I"][p:q + 1][::-1]


def mj_mean(J):
    """Mean I-V of the MJ and MJ.R junctions at the setting (range, limit) most junctions have; None if there is none."""
    by = {j: [s for s, k in zip(d["sweeps"], d["kinds"]) if k.startswith("MJ")] for j, d in J.items() if d["name"].startswith("MJ")}
    settings = [c for sweeps in by.values() for c in {(s["set"], s["cc"]) for s in sweeps}]
    if not settings:
        return None
    half, limit = max(set(settings), key=settings.count)
    grid = np.round(np.arange(-int(half * 100), int(half * 100) + 1) * 0.01, 2)
    per = {}
    for j, sweeps in by.items():
        curves = []
        for s in sweeps:
            if (s["set"], s["cc"]) != (half, limit):
                continue
            v, current = branch(s)
            complete = v[0] <= -half + 1e-9 and v[-1] >= half - 1e-9
            if complete and (-np.diff(current)).max() <= DROP * np.abs(current).max():  # else noisy
                curves.append(np.interp(grid, v, current))
        if curves:
            per[j] = np.mean(curves, axis=0)
    if not per:
        return None
    stack = np.array(list(per.values()))
    return dict(grid=grid, per=per, mean=stack.mean(axis=0), sd=stack.std(axis=0), half=half, limit=limit)


# ---------------------------------------------------------------- values of the switching junctions

def per_junction(d, holds, value=vth):
    """(median of `value` over a junction's sweeps of one kind, "vmem" or "nvmem"; how many have it; how many there are)."""
    got = [value(s) for s, k in zip(d["sweeps"], d["kinds"]) if k.startswith(holds + ".")]
    found = [v for v in got if v is not None]
    return (float(np.median(found)) if found else None), len(found), len(got)


def _switching(spec, out, value, stem, column, ylabel, log):
    """One value per junction, vmem and nvmem sweeps apart (a junction with both counts in both), then per group n,
    median and quartiles. One figure for each, on the same axis."""
    x_name, groups = load_groups(spec)
    out = Path(out)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(exist_ok=True)
    rows, stats = [], []
    for g in groups:
        J = classify(g["files"], g["judged"])
        for holds in ("vmem", "nvmem"):
            got = {j: per_junction(d, holds, value) for j, d in J.items() if "mem" in d["name"]}
            got = {j: v for j, v in got.items() if v[2]}
            g[holds] = {j: v for j, (v, _, _) in got.items() if v is not None}
            rows += [[g["label"], g["x"], holds, j, "" if v is None else f"{v:.3g}", found, total] for j, (v, found, total) in got.items()]
            v = np.array(list(g[holds].values()))
            summary = [f"{s:.3g}" for s in (np.median(v), *np.percentile(v, (25, 75)))] if v.size else ["", "", ""]
            stats.append([g["label"], g["x"], holds, v.size, *summary, len(got), sum(f for _, f, _ in got.values()), sum(n for _, _, n in got.values())])
    write(out / f"tables/dc-{stem}.csv", ["group", x_name, "type", "junction", column, "sweeps_with_value", "sweeps"], rows)
    write(out / f"tables/dc-{stem}-stats.csv", ["group", x_name, "type", "n", "median", "q25", "q75", "junctions", "sweeps_with_value", "sweeps"], stats)
    print((out / f"tables/dc-{stem}-stats.csv").read_text(encoding="utf-8"))
    every = [v for g in groups for holds in ("vmem", "nvmem") for v in g[holds].values()]

    for holds in ("vmem", "nvmem"):
        def draw(ax):
            for i, (g, colour) in enumerate(zip(groups, _shades(len(groups)))):
                v = np.array(list(g[holds].values()))
                if v.size:
                    q25, median, q75 = np.percentile(v, (25, 50, 75))
                    ax.plot(i - 0.12 + np.linspace(-0.16, 0.16, v.size), v, "o", ms=2.4, color=colour, alpha=0.7, lw=0)
                    ax.errorbar(i + 0.22, median, yerr=[[median - q25], [q75 - median]], fmt="s", ms=3, color="black", capsize=2, lw=0.9)
            ax.set_xticks(range(len(groups)), [f"{g['label']}\nn={len(g[holds])}" for g in groups])
            ax.set_xlim(-0.6, len(groups) - 0.4)
            if every:
                ax.set_ylim(*((min(every) / 2, max(every) * 2) if log else (0, max(every) * 1.1)))

        _figure(draw, out / f"figures/dc-{stem}-{holds}.pdf", "", f"{ylabel}, {holds}", log)
    return groups


def extract_hysteresis(spec, out):
    """Hysteresis size of the switching junctions."""
    return _switching(spec, out, hysteresis, "hysteresis", "ratio", "hysteresis ratio", True)


def extract_vth(spec, out):
    """Vth of the switching junctions, over the sweeps that jump."""
    return _switching(spec, out, vth, "vth", "Vth_V", "Vth (V)", False)


# ---------------------------------------------------------------- the method figure

def _thumb(s, colour, lw=1.6):
    f = plt.figure(figsize=(2.2, 1.8))
    ax = f.add_axes([0.03, 0.03, 0.94, 0.94])
    ax.plot(s["V"], s["I"] * 1e6, color="#000000", lw=lw)
    ax.set_xticks([])
    ax.set_yticks([])
    for side in ax.spines.values():
        side.set_color(colour)
        side.set_linewidth(5)
    return _png(f)[0]


def _plot(draw):
    f = plt.figure(figsize=(62 / 25.4, 44 / 25.4))
    ax = f.add_axes([15 / 62, 11 / 44, 45 / 62, 31 / 44])
    draw(ax)
    ax.set_xlabel("voltage (V)")
    ax.set_ylabel("current (µA)")
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3))
    ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3))
    return _png(f)[0]


def method_figure(J, mean, out, steady=None):
    """Check each sweep -> check each junction -> branch by junction type -> values and file lists."""
    steady = steady or RULES["steady"]
    every = [(s, k) for d in J.values() for s, k in zip(d["sweeps"], d["kinds"])]
    mems = [j for j, d in J.items() if "mem" in d["name"] and d["name"].endswith(".T")] or [j for j, d in J.items() if "mem" in d["name"]]
    example = max(mems or J, key=lambda j: (len({family(k) for k in J[j]["kinds"]}) > 1, min(len(J[j]["sweeps"]), 8)))
    history = list(zip(J[example]["sweeps"], J[example]["kinds"]))[:8]
    with tempfile.TemporaryDirectory() as tmp:
        junction_map(J, Path(tmp) / "map.pdf")
        pix = pymupdf.open(Path(tmp) / "map.pdf")[0].get_pixmap(dpi=300, alpha=True)
        picture = "data:image/png;base64," + base64.b64encode(pix.tobytes("png")).decode()
        map_aspect = pix.width / pix.height
    theme = fig.theme({}, Path(out))
    ink, muted = "#1F2937", "#6B7280"

    def t(x, y, s, size=28, fill=ink, weight=400, anchor="middle"):
        return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'

    def img(x, y, w, uri, aspect):
        return f'<image x="{x}" y="{y}" width="{w}" height="{w / aspect:.0f}" xlink:href="{uri}"/>'

    def line(path, head=False, dashed=False):
        return (f'<path d="{path}" fill="none" stroke="#5F5E5A" stroke-width="3"' + (' marker-end="url(#a)"' if head else "")
                + (' stroke-dasharray="12 8"' if dashed else "") + "/>")

    def box(x, y, w, h, lines, edge="#185FA5", fill="#E6F1FB", dashed=False):
        top = y + h / 2 - 17 * (len(lines) - 1) + 9
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{edge}" stroke-width="2.5"'
                + (' stroke-dasharray="12 8"' if dashed else "") + "/>"
                + "".join(t(x + w / 2, top + 34 * k, s, 27 if k == 0 else 23, weight=700 if k == 0 else 400) for k, s in enumerate(lines)))

    b = []
    for x, head, sub in ((245, "1. Check each cycle", "one type per dual sweep"), (775, "2. Junction, then device", "its cycles, then all junctions"),
                         (1430, "3. Branch by junction type", "only mem and MJ go on"), (1945, "4. Values", "and file lists")):
        b += [t(x, 44, head, 34, weight=700), t(x, 82, sub, 25, muted)]
    rules = [("MJ", "MJ, MJ.R", "no switching"), ("Mem", "vmem, nvmem", f"out and back differ {RULES['hysteresis']}x"),
             ("Short", "Short", "at limit, or below 2 kΩ"), ("Ohmic", "Ohmic", "straight, 2 kΩ or more"),
             ("Noisy", "Noisy", "under 20 nA, or jagged"), ("Unidentified", "Unidentified", "your eye only")]
    for i, (key, label, rule) in enumerate(rules):
        x, y = 30 + (i % 2) * 220, 120 + (i // 2) * 250
        # the clearest signal of that type, not the first one met
        sweep = max((s for s, k in every if family(k) == key), key=lambda s: np.abs(s["I"]).max(), default=None)
        if sweep is None:
            b.append(box(x + 20, y, 170, 139, ["none here"], GREY, "#FFFFFF", True))
        else:
            b.append(img(x + 20, y, 170, _thumb(sweep, COLOUR["vmem.T" if key == "Mem" else key]), 2.2 / 1.8))
        b += [t(x + 105, y + 170, label, 27, weight=700), t(x + 105, y + 200, rule, 19, muted)]

    b.append(t(775, 128, f"junction {example}, in order, each on its own scale", 23, muted))
    for i, (sweep, label) in enumerate(history):
        x, y = 565 + (i % 4) * 108, 140 + (i // 4) * 110
        b += [img(x, y, 96, _thumb(sweep, COLOUR[label], 2.4), 2.2 / 1.8), t(x + 48, y + 100, f"{i + 1} {label}", 19)]
    b.append(box(555, 372, 440, 245, ["Name of the junction", "Short: every cycle is Short", f"else one behaviour, {steady} or more in a row",
                                      "the longest such run names it", "mem: v or nv, T or G, by most of it", "MJ: MJ.R if it rectifies",
                                      "no such run: Unidentified"], GREY, "#FFFFFF"))
    kind_, of_it, measured = device_type(J)
    b += [t(775, 640, f"device: {kind_}, {of_it} of {measured} junctions", 23, ink, 700), img(555, 655, 440, picture, map_aspect)]

    mem, mj, dead = COLOUR["vmem.T"], COLOUR["MJ.R"], COLOUR["Short"]
    b += [line("M1010 485 H1060"), line("M1060 250 V850"), line("M1060 250 H1105", True), line("M1060 555 H1105", True), line("M1060 850 H1105", True)]
    b += [f'<rect x="1112" y="125" width="8" height="250" fill="{mem}"/>', t(1140, 150, "vmem, nvmem (.T, .G)", 30, mem, 700, "start")]
    if mems:
        def overlay(ax):
            for sweep, label in zip(J[example]["sweeps"], J[example]["kinds"]):
                if "mem" in label:
                    ax.plot(sweep["V"], sweep["I"] * 1e6, color=mem, lw=0.7)
        b.append(img(1125, 165, 290, _plot(overlay), 62 / 44))
    b += [box(1440, 205, 310, 110, ["T: Vth, first jump", "G: hysteresis size"], mem, "#FFFFFF"), line("M1755 260 H1795", True),
          box(1800, 205, 290, 110, ["Value per junction", "vmem, nvmem apart"])]
    b += [f'<rect x="1112" y="430" width="8" height="250" fill="{mj}"/>', t(1140, 455, "MJ, MJ.R", 30, mj, 700, "start")]
    if mean:
        def means(ax):
            for current in mean["per"].values():
                ax.plot(mean["grid"], current * 1e6, color="#bdbdbd", lw=0.6)
            ax.plot(mean["grid"], mean["mean"] * 1e6, color="#000000", lw=1.2)
        b.append(img(1125, 470, 290, _plot(means), 62 / 44))
    b += [box(1440, 500, 310, 130, ["Mean I-V", "+V to −V branch,", "junction, then sample"], mj, "#FFFFFF"), line("M1755 565 H1795", True),
          box(1800, 500, 290, 130, ["I at read voltages", "J needs area", "ln J against d"])]
    b += [f'<rect x="1112" y="795" width="8" height="110" fill="{dead}"/>', t(1140, 842, "Short, Noisy,", 26, dead, 700, "start"), t(1140, 876, "Ohmic, Unidentified", 26, dead, 700, "start"),
          box(1440, 795, 310, 110, ["Left out", "counted in the map"], dead, "#FFFFFF"), line("M1755 850 H1795", True),
          box(1800, 795, 290, 110, ["Yield", "junctions per type"])]
    b.append(box(1440, 945, 650, 90, ["mem and MJ file lists: later analyses"], GREY, "#FFFFFF"))
    b += [t(30, 990, "mem = vmem (off again near 0 V) or nvmem (still on). .T jumps tenfold; .G does not and has no Vth.", 23, muted, anchor="start"),
          t(30, 1024, f".R rectifies {RULES['rectify']} times or more. A device (the sample) takes its most common junction type.", 23, muted, anchor="start")]

    images = [s for s in b if s.startswith("<image")]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 2120 1055" width="2120" height="1055" font-family="{theme["font"]}">'
           '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
           '<path d="M0 0L10 5L0 10" fill="none" stroke="#5F5E5A" stroke-width="1.8"/></marker></defs>'
           '<rect width="2120" height="1055" fill="#FFFFFF"/>' + "".join(images + [s for s in b if not s.startswith("<image")]) + "</svg>")
    fig.save(svg, Path(out), "dc-iv-method", theme, {})
    (Path(out) / "dc-iv-method.svg").unlink()  # an analysis folder holds PDF only


def run(files, out, judgements=None, steady=None, read=(0.2, 0.5)):
    """Identify one device (pre-analysis), then the mean I-V of its MJ junctions and the method figure."""
    out = Path(out)
    J = identify.run(files, out, judgements, steady)
    mean = mj_mean(J)
    if mean:
        write(out / "tables/dc-mean-iv.csv", ["V", "mean_uA", "sd_uA", "junctions"],
              [[v, round(m * 1e6, 4), round(sd * 1e6, 4), len(mean["per"])] for v, m, sd in zip(mean["grid"], mean["mean"], mean["sd"])])
        for v in read:
            k = int(np.argmin(np.abs(mean["grid"] - v)))
            if abs(mean["grid"][k] - v) < 0.006:
                print(f"at {v} V: {mean['mean'][k] * 1e6:.3g} +- {mean['sd'][k] * 1e6:.3g} uA over {len(mean['per'])} MJ junctions")
    if identify.CFG["configuration"] != "single":  # the method figure is built around the crossbar map
        method_figure(J, mean, out / "figures", steady)
    return J


# ---------------------------------------------------------------- main analysis: extract, overlay, fit
# Three separate operations. Extract and overlay always show the junctions' spread; fit always shows its points.

def load_groups(spec_path):
    """SPEC: {x_name, groups: [{label, x, files: [path or glob], judgements: {...} or a file}]}; paths relative to the SPEC.
    A single group without `judgements:` takes the config's file; with more groups each names its own, so no call is lost."""
    spec_path = Path(spec_path)
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    groups = []
    for g in spec["groups"]:
        files = []
        for entry in g["files"]:
            p = Path(entry) if Path(entry).is_absolute() else spec_path.parent / entry
            files += sorted(p.parent.glob(p.name)) if "*" in p.name else [p]
        if not files:
            raise SystemExit(f"group {g['label']}: no files")
        judged, config = g.get("judgements"), identify.CFG["data"]["judgements"]
        if judged is None and config:
            if len(spec["groups"]) > 1:
                raise SystemExit(f"group {g['label']}: the config names one sample's judgements; give each group its own "
                                 "`judgements:` (a file, or {} for none)")
            judged = config
        if isinstance(judged, str):
            judged = yaml.safe_load((spec_path.parent / judged).read_text(encoding="utf-8"))
        groups.append(dict(label=str(g["label"]), x=float(g["x"]), files=files, judged=judged))
    return spec.get("x_name", "x"), sorted(groups, key=lambda g: g["x"])


def select(spec, out):
    """For each group, its MJ junctions at the setting (range, limit) most of them have."""
    x_name, groups = load_groups(spec)
    out = Path(out)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(exist_ok=True)
    for g in groups:
        J = classify(g["files"], g["judged"])
        g["mean"] = mj_mean(J)
        if g["mean"] is None:
            raise SystemExit(f"group {g['label']}: no MJ junction with a complete sweep")
        g["setting"] = f"{g['mean']['half']:g} V, {g['mean']['limit'] * 1000:g} mA"
        g["count"] = {k: sum(family(d["name"]) == k for d in J.values()) for k in ("MJ", "Mem")}
        g["junctions"] = len(J)
    return x_name, groups, out


def _shades(n):
    return [plt.get_cmap("viridis")(v) for v in np.linspace(0.05, 0.8, n)]


def _figure(draw, path, xlabel, ylabel, log=False, sheet=False):
    """One data figure, saved as its own PDF and returned as a picture for the method sheet."""
    if sheet:  # a small panel of a method page, not a result
        f = plt.figure(figsize=(62 / 25.4, 44 / 25.4))
        ax = f.add_axes([15 / 62, 11 / 44, 45 / 62, 31 / 44])
    else:
        preset = identify.style()
        made, axes, f = identify.crossbar.figure(1, 1, (preset["axes"]["width_mm"], preset["axes"]["height_mm"]), margin_mm=(18, 4, 14, 4))
        ax = axes[0][0]
    draw(ax)
    if log:
        ax.set_yscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if sheet:
        f.savefig(path)
        return _png(f)[0]
    identify.crossbar.save(made, path)


def extract(groups, x_name, read, out):
    """One number per junction (current at `read` V), then per group: n, median, quartiles. Draws every point."""
    for g in groups:
        k = int(np.argmin(np.abs(g["mean"]["grid"] - read)))
        if abs(g["mean"]["grid"][k] - read) > 0.006:
            raise SystemExit(f"group {g['label']}: {read} V is outside its {g['mean']['half']:g} V range")
        g["values"] = {j: float(c[k]) * 1e6 for j, c in g["mean"]["per"].items()}
    write(out / "tables/dc-values.csv", ["group", x_name, "junction", "I_uA", "read_V", "setting"],
          [[g["label"], g["x"], j, f"{v:.6g}", read, g["setting"]] for g in groups for j, v in g["values"].items()])
    rows = []
    for g in groups:
        v = np.array(list(g["values"].values()))
        rows.append([g["label"], g["x"], v.size, *(f"{s:.4g}" for s in (np.median(v), *np.percentile(v, (25, 75)), v.mean(), v.std())),
                     g["setting"], g["junctions"], g["count"]["MJ"], g["count"]["Mem"]])
    write(out / "tables/dc-group-stats.csv", ["group", x_name, "n", "median_uA", "q25_uA", "q75_uA", "mean_uA", "sd_uA", "setting",
                                              "junctions", "MJ", "Mem"], rows)
    print((out / "tables/dc-group-stats.csv").read_text(encoding="utf-8"))

    def draw(ax):
        for i, (g, colour) in enumerate(zip(groups, _shades(len(groups)))):
            v = np.array(list(g["values"].values()))
            q25, median, q75 = np.percentile(v, (25, 50, 75))
            ax.plot(i - 0.12 + np.linspace(-0.16, 0.16, v.size), v, "o", ms=2.4, color=colour, alpha=0.7, lw=0)
            ax.errorbar(i + 0.22, median, yerr=[[median - q25], [q75 - median]], fmt="s", ms=3, color="black", capsize=2, lw=0.9)
        ax.set_xticks(range(len(groups)), [f"{g['label']}\nn = {len(g['values'])}" for g in groups])

    return _figure(draw, out / "figures/dc-extract.pdf", "", f"I at {read:g} V (µA)", True)


def overlay(groups, out):
    """The curves themselves: per group the median over junctions and the 25 to 75% band."""
    table = []
    for g in groups:
        stack = np.abs(np.array(list(g["mean"]["per"].values()))) * 1e6
        g["band"] = np.percentile(stack, (25, 50, 75), axis=0)
        table += [[g["label"], v, f"{m:.6g}", f"{lo:.6g}", f"{hi:.6g}", len(stack)] for v, lo, m, hi in zip(g["mean"]["grid"], *g["band"])]
    write(out / "tables/dc-overlay.csv", ["group", "V", "median_uA", "q25_uA", "q75_uA", "n"], table)

    def draw(ax):
        for g, colour in zip(groups, _shades(len(groups))):
            low, median, high = g["band"]
            keep = median < RULES["compliance"] * g["mean"]["limit"] * 1e6  # at the limit the curve is the instrument's
            v = g["mean"]["grid"]
            ax.fill_between(v, np.where(keep, low, np.nan), np.where(keep, high, np.nan), color=colour, alpha=0.25, lw=0)
            ax.plot(v, np.where(keep, median, np.nan), color=colour, lw=1.1, label=f"{g['label']} (n = {len(g['mean']['per'])})")
        ax.legend(frameon=False, fontsize=7)

    return _figure(draw, out / "figures/dc-overlay.pdf", "voltage (V)", "current size (µA)", True)


MODELS = {"exp": "y = A exp(-b x)", "arrhenius": "y = A exp(-Ea / kT), x in kelvin", "loglog": "y = A x^m"}


def fit_points(x, y, model, n=2000):
    """Fit `model` to points (several may share an x). Returns the value, an interval and how it was made."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    if np.any(y <= 0) or (model != "exp" and np.any(x <= 0)):
        raise SystemExit(f"{model}: values must be above zero to take a logarithm")
    at = np.unique(x)
    if at.size < 3:
        raise SystemExit("a fit needs at least three different x")
    X = {"exp": lambda v: v, "arrhenius": lambda v: 1 / v, "loglog": np.log}[model]
    scale = {"exp": -1.0, "arrhenius": -8.617333e-5, "loglog": 1.0}[model]
    groups = [y[x == a] for a in at]
    medians = np.array([np.median(g) for g in groups])
    slope, intercept = np.polyfit(X(at), np.log(medians), 1)
    value = slope * scale
    residual = np.log(medians) - (slope * X(at) + intercept)
    r2 = 1 - np.sum(residual ** 2) / np.sum((np.log(medians) - np.log(medians).mean()) ** 2)
    if any(g.size > 1 for g in groups):
        rng = np.random.default_rng(0)
        draws = [np.polyfit(X(at), np.log([np.median(rng.choice(g, g.size)) for g in groups]), 1)[0] * scale for _ in range(n)]
        low, high, how = *np.percentile(draws, (16, 84)), "resampling the points at each x (16th to 84th)"
    else:
        error = np.sqrt(np.sum(residual ** 2) / (at.size - 2) / np.sum((X(at) - X(at).mean()) ** 2)) * abs(scale)
        low, high, how = value - error, value + error, "one standard error of the line"
    pairs = [] if at.size > 6 else [float(np.diff(np.log(medians[i:i + 2]))[0] / np.diff(X(at[i:i + 2]))[0] * scale) for i in range(at.size - 1)]
    predict = lambda grid: np.exp(intercept + slope * X(grid))  # noqa: E731
    return dict(model=model, value=float(value), low=float(low), high=float(high), how=how, pairs=pairs, r2=float(r2), predict=predict, x=x, y=y)


def describe(fitted, x_name):
    unit = re.search(r"\(([^)]*)\)", x_name)
    if fitted["model"] == "arrhenius":
        return "Ea", " eV"
    if fitted["model"] == "loglog":
        return "slope", ""
    return "β", f" per {unit[1]}" if unit else ""


def fit_figure(fitted, x_name, y_name, out):
    """The points (median and quartiles where an x repeats) with the line, and its numbers in a table."""
    symbol, per = describe(fitted, x_name)
    write(out / "tables/dc-fit.csv", ["model", "fit", "value", "low", "high", "interval", "between_neighbours", "r2_of_medians"],
          [[MODELS[fitted["model"]], symbol, f"{fitted['value']:.4g}", f"{fitted['low']:.4g}", f"{fitted['high']:.4g}", fitted["how"],
            " ".join(f"{v:.3g}" for v in fitted["pairs"]), f"{fitted['r2']:.3f}"]])
    print(f"{symbol} = {fitted['value']:.3g}{per} ({fitted['low']:.3g} to {fitted['high']:.3g}, {fitted['how']}); r2 {fitted['r2']:.3f}"
          + ("; between neighbours " + ", ".join(f"{v:.2g}" for v in fitted["pairs"]) if fitted["pairs"] else ""))

    def draw(ax):
        x, y = fitted["x"], fitted["y"]
        at = np.unique(x)
        q = np.array([np.percentile(y[x == a], (25, 50, 75)) for a in at])
        ax.errorbar(at, q[:, 1], yerr=[q[:, 1] - q[:, 0], q[:, 2] - q[:, 1]], fmt="o", color="black", ms=4 if at.size < 20 else 2.5, capsize=2, lw=0.9)
        grid = np.linspace(at.min(), at.max(), 100)
        ax.plot(grid, fitted["predict"](grid), color="#002BFF", lw=1)
        if fitted["model"] == "loglog":
            ax.set_xscale("log")

    return _figure(draw, out / "figures/dc-fit.pdf", x_name, y_name, True)


def fit(data, model, out, x=None, y=None, between=None):
    """Fit alone: a table (CSV with columns x and y), or one representative sweep (.txt, its way out on the + side)."""
    out = Path(out)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(exist_ok=True)
    if str(data).endswith(".csv"):
        rows = list(csv.DictReader(open(data, encoding="utf-8")))
        if not (x and y) or x not in rows[0] or y not in rows[0]:
            raise SystemExit(f"give --x and --y from the columns {list(rows[0])}")
        xs, ys, x_name, y_name = [float(r[x]) for r in rows], [float(r[y]) for r in rows], x, y
    else:
        s = parse(data)
        peak = int(np.argmax(s["V"] >= 0.999 * s["V"].max()))
        xs, ys, x_name, y_name = s["V"][:peak + 1], np.abs(s["I"][:peak + 1]) * 1e6, "voltage (V)", "current (µA)"
    xs, ys = np.asarray(xs), np.asarray(ys)
    if between:
        keep = (xs >= between[0]) & (xs <= between[1])
        xs, ys = xs[keep], ys[keep]
    fitted = fit_points(xs, ys, model)
    fit_figure(fitted, x_name, y_name, out)
    return fitted


def compare(spec, out, read=0.2, model=None):
    """Extract, overlay and, with `model`, fit on the extracted numbers; then the sheet that shows the three."""
    x_name, groups, out = select(spec, out)
    extract(groups, x_name, read, out)
    overlay(groups, out)
    fitted = None
    if model:
        x = [g["x"] for g in groups for _ in g["values"]]
        y = [v for g in groups for v in g["values"].values()]
        fitted = fit_points(x, y, model)
        fit_figure(fitted, x_name, f"I at {read:g} V (µA)", out)
    main_sheet(groups, x_name, read, fitted, out / "figures")
    return groups, fitted


def main_sheet(groups, x_name, read, fitted, out):
    """One page: how extract, overlay and fit follow from one file list. Its panels only picture the method;
    the figures to report are those of extract, overlay and fit."""
    scratch = tempfile.TemporaryDirectory()
    panels = Path(scratch.name)
    shades = [plt.get_cmap("viridis")(v) for v in np.linspace(0.05, 0.8, len(groups))]

    def extract(ax):
        for i, (g, colour) in enumerate(zip(groups, shades)):
            v = np.array(list(g["values"].values()))
            ax.plot(i + np.linspace(-0.18, 0.18, v.size), v, "o", ms=2.6, color=colour, alpha=0.7, lw=0)
            ax.plot([i - 0.28, i + 0.28], [np.median(v)] * 2, color="black", lw=1.2)
        ax.set_xticks(range(len(groups)), [g["label"] for g in groups])

    def overlay(ax):
        for g, colour in zip(groups, shades):
            m = g["mean"]
            keep = np.abs(m["mean"]) < RULES["compliance"] * m["limit"]
            ax.plot(m["grid"][keep], np.abs(m["mean"][keep]) * 1e6, color=colour, lw=1.1, label=g["label"])
        ax.legend(frameon=False, fontsize=7)

    current = f"I at {read:g} V (\u00b5A)"
    pictures = [_figure(extract, panels / "extract.pdf", "group", current, True, sheet=True),
                _figure(overlay, panels / "overlay.pdf", "voltage (V)", "current size (\u00b5A)", True, sheet=True)]
    if fitted:
        def against(ax):
            x = np.array([g["x"] for g in groups])
            values = [np.array(list(g["values"].values())) for g in groups]
            median = np.array([np.median(v) for v in values])
            q = np.array([np.percentile(v, (25, 75)) for v in values])
            ax.errorbar(x, median, yerr=[median - q[:, 0], q[:, 1] - median], fmt="o", color="black", ms=4, capsize=2)
            grid = np.linspace(x.min(), x.max(), 100)
            ax.plot(grid, fitted["predict"](grid), color="#002BFF", lw=1)
        pictures.append(_figure(against, panels / "fit.pdf", x_name, current, True, sheet=True))

    scratch.cleanup()
    theme = fig.theme({}, Path(out))
    if fitted:
        symbol, per = describe(fitted, x_name)
    ink, muted = "#1F2937", "#6B7280"

    def t(x, y, s, size=28, fill=ink, weight=400, anchor="middle"):
        return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'

    def box(x, y, w, h, lines, edge="#185FA5", fill="#E6F1FB"):
        top = y + h / 2 - 17 * (len(lines) - 1) + 9
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{edge}" stroke-width="2.5"/>'
                + "".join(t(x + w / 2, top + 34 * k, s, 27 if k == 0 else 23, weight=700 if k == 0 else 400) for k, s in enumerate(lines)))

    def img(x, y, uri, w=520):
        return f'<image x="{x}" y="{y}" width="{w}" height="{w * 44 / 62:.0f}" xlink:href="{uri}"/>'

    def arrow(path):
        return f'<path d="{path}" fill="none" stroke="#5F5E5A" stroke-width="3" marker-end="url(#a)"/>'

    b = []
    for x, head, sub_ in ((200, "1. Select", "one file list, one condition"), (710, "2. Take out", "a number, or the curve"),
                          (1340, "3. Fit", "across the groups"), (1915, "Read", "and compare")):
        b += [t(x, 44, head, 34, weight=700), t(x, 82, sub_, 25, muted)]
    shown = groups if len(groups) <= 5 else groups[:4]
    lines = ["MJ junctions", "range and limit used:"] + [f"{g['label']}: {g['setting']}" for g in shown] + ([] if shown is groups else ["..."])
    b.append(box(30, 340, 340, 90 + 34 * len(lines), lines, "#9CA3AF", "#FFFFFF"))
    b += [t(450, 140, "Extract", 30, weight=700, anchor="start"), img(450, 150, pictures[0]),
          t(450, 590, "Overlay", 30, weight=700, anchor="start"), img(450, 600, pictures[1]),
          arrow("M374 470 H410 V335 H444"), arrow("M374 470 H410 V785 H444")]
    if fitted:
        b += [arrow("M980 335 H1074"), img(1080, 150, pictures[2]), arrow("M1610 335 H1724"),
              box(1730, 230, 370, 210, [f"{symbol} = {fitted['value']:.2f}{per}",
                                        f"junction spread: {fitted['low']:.2f} to {fitted['high']:.2f}",
                                        "between neighbours:", ", ".join(f"{v:.2f}" for v in fitted["pairs"])]),
              t(1345, 565, "check the line against the points", 24, muted)]
    else:
        b += [arrow("M980 335 H1724"), box(1730, 260, 370, 150, ["Spread per group", "median and quartiles"])]
    b += [arrow("M980 785 H1724"), box(1730, 710, 370, 150, ["Shape of the curves", "between groups"])]
    n = ", ".join(f"{g['label']}: {len(g['values'])}" for g in shown)
    b += [t(30, 995, f"One value per junction, then per group (median). Junctions: {n}.", 24, muted, anchor="start"),
          t(30, 1030, f"The x-axis here is {x_name}; temperature, compliance or humidity use the same three steps.", 24, muted, anchor="start")]
    images = [s for s in b if s.startswith("<image")]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 2120 1055" width="2120" height="1055" font-family="{theme["font"]}">'
           '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
           '<path d="M0 0L10 5L0 10" fill="none" stroke="#5F5E5A" stroke-width="1.8"/></marker></defs>'
           '<rect width="2120" height="1055" fill="#FFFFFF"/>' + "".join(images + [s for s in b if not s.startswith("<image")]) + "</svg>")
    fig.save(svg, Path(out), "dc-main-method", theme, {})
    (Path(out) / "dc-main-method.svg").unlink()


# ---------------------------------------------------------------- command line and self-test

def selftest():
    """Known answers: a mean, the three operations, the values of the switching junctions, the method figure."""
    identify.CFG["data"]["profile"] = str(HERE.parent / "pre-analysis" / "example" / "profile.yaml")
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for n, current in enumerate((lambda v: v / 500, lambda v: v * 1e-5, lambda v: v ** 3 * 1e-5, loop), 1):
            files.append(Path(tmp) / f"one_r1-c{n}.txt")
            synthetic(files[-1], current)
        J = run(files, Path(tmp) / "unit", steady=1, read=(0.5,))
        spec, calls = Path(tmp) / "spec.yaml", Path(tmp) / "calls.yaml"
        calls.write_text("r1-c2: {all: Ohmic}\n")
        one = {"label": "a", "x": 1, "files": [files[0].name]}
        identify.CFG["data"]["judgements"] = str(calls)
        spec.write_text(yaml.safe_dump({"groups": [one]}))
        assert load_groups(spec)[1][0]["judged"] == {"r1-c2": {"all": "Ohmic"}}, "the user's calls reach the values"
        spec.write_text(yaml.safe_dump({"groups": [one, {**one, "label": "b", "judgements": {}}]}))
        try:
            load_groups(spec)
            raise AssertionError("two samples, one without its own calls, must stop")
        except SystemExit:
            pass
        calls.write_text("r1-c1: {all: Noisy}\n")
        argv, sys.argv = sys.argv, ["dc_iv.py", *map(str, files), "--out", str(Path(tmp) / "told"), "--steady", "1"]
        main()
        sys.argv = argv
        assert "r1-c1,Noisy" in (Path(tmp) / "told/tables/dc-junction-types.csv").read_text(), "the files command takes the config's calls"
        identify.CFG["data"]["judgements"] = None
        mean = mj_mean({"r1-c3": J["r1-c3"]})
        assert abs(mean["mean"][int(np.argmin(np.abs(mean["grid"] - 0.5)))] - 0.125e-5) < 2e-8, "mean of a cubic at 0.5 V"
        assert (Path(tmp) / "unit/figures/dc-iv-method.pdf").is_file(), "no method figure (is rsvg-convert installed?)"
        groups = []
        for x in (1, 2, 3):  # current falls as exp(-0.5 x): the fit must return 0.5
            for n, again in itertools.product((1, 2, 3), "abc"):  # three cycles a junction
                synthetic(Path(tmp) / f"g{x}_{again}_r{n}-c1.txt", lambda v: v ** 3 * 1e-5 * n * np.exp(-0.5 * x))
            groups.append({"label": f"g{x}", "x": x, "files": [f"g{x}_*.txt"]})
        (Path(tmp) / "spec.yaml").write_text(yaml.safe_dump({"x_name": "d", "groups": groups}))
        groups_, fitted = compare(Path(tmp) / "spec.yaml", Path(tmp) / "cmp", read=0.5, model="exp")
        assert abs(fitted["value"] - 0.5) < 0.01 and fitted["low"] <= fitted["value"] <= fitted["high"], fitted
        assert all(g["band"][0][-1] <= g["band"][1][-1] <= g["band"][2][-1] for g in groups_), "the overlay band must hold its median"
        for name_ in ("dc-extract", "dc-overlay", "dc-fit", "dc-main-method"):
            assert (Path(tmp) / f"cmp/figures/{name_}.pdf").is_file(), name_
        alone = fit(Path(tmp) / "cmp/tables/dc-values.csv", "exp", Path(tmp) / "alone", "d", "I_uA")
        assert abs(alone["value"] - fitted["value"]) < 1e-4, "fit on the saved table must equal the fit after extract"
        synthetic(Path(tmp) / "power_r1-c1.txt", lambda v: np.sign(v) * v ** 2 * 1e-5)
        slope = fit(Path(tmp) / "power_r1-c1.txt", "loglog", Path(tmp) / "one", between=(0.1, 0.9))
        assert abs(slope["value"] - 2) < 0.01 and "standard error" in slope["how"], slope
        def held(until):  # switched on the way out; the way back stays high from the peak to sample `until`
            def current(v):
                out = v * 1e-6
                out[31:until] = v[31:until] * 1e-4
                return out
            return current
        for n, (until, state) in enumerate(((81, "volatile"), (201, "non-volatile")), 4):
            for again in "bc":
                synthetic(Path(tmp) / f"sw_{again}_r1-c{n}.txt", held(until))
            synthetic(Path(tmp) / f"sw_r1-c{n}.txt", held(until))
        (Path(tmp) / "sw.yaml").write_text('x_name: order\ngroups:\n- {label: S, x: 1, files: ["sw_*.txt"]}\n')
        extract_vth(Path(tmp) / "sw.yaml", Path(tmp) / "sw")
        extract_hysteresis(Path(tmp) / "sw.yaml", Path(tmp) / "sw")
        for stem in ("vth", "hysteresis"):
            got = [line.split(",") for line in (Path(tmp) / f"sw/tables/dc-{stem}.csv").read_text().splitlines()[1:]]
            assert [(row[2], row[3]) for row in got] == [("vmem", "r1-c4"), ("nvmem", "r1-c5")], got
            assert all((Path(tmp) / f"sw/figures/dc-{stem}-{holds}.pdf").is_file() for holds in ("vmem", "nvmem"))
        T = np.array([300.0, 320.0, 340.0])
        assert abs(fit_points(T, np.exp(-0.3 / (8.617333e-5 * T)), "arrhenius")["value"] - 0.3) < 1e-6, "Arrhenius energy"
    print("dc_iv selftest ok")


def main():
    matplotlib.rcParams.update(STYLE)
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        return
    if sys.argv[1:2] and sys.argv[1] in ("extract", "overlay", "fit", "compare"):
        what = sys.argv[1]
        ap = argparse.ArgumentParser(prog=f"dc_iv.py {what}")
        ap.add_argument("input", help="a table or a sweep for fit; else the YAML of groups (method.md)")
        ap.add_argument("--out", required=True)
        ap.add_argument("--preset")
        ap.add_argument("--config")
        if what == "extract":
            ap.add_argument("--value", choices=("current", "vth", "hysteresis"), default="current")
        if what in ("extract", "compare"):
            ap.add_argument("--read", type=float, default=0.2)
        if what == "compare":
            ap.add_argument("--fit", choices=("exp", "arrhenius"))
        if what == "fit":
            ap.add_argument("--model", choices=tuple(MODELS), required=True)
            ap.add_argument("--x")
            ap.add_argument("--y")
            ap.add_argument("--between", type=float, nargs=2, metavar=("LO", "HI"), help="the x range to fit")
        a = ap.parse_args(sys.argv[2:])
        if a.config:
            identify.configure(a.config)
        if a.preset:
            matplotlib.rcParams.update(preset_style(a.preset))
            identify.FIGURE["preset"] = a.preset
        if what == "fit":
            fit(a.input, a.model, a.out, a.x, a.y, a.between)
        elif what == "compare":
            compare(a.input, a.out, a.read, a.fit)
        elif what == "extract" and a.value == "vth":
            extract_vth(a.input, a.out)
        elif what == "extract" and a.value == "hysteresis":
            extract_hysteresis(a.input, a.out)
        else:
            x_name, groups, out = select(a.input, a.out)
            extract(groups, x_name, a.read, out) if what == "extract" else overlay(groups, out)
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--judgements", help="YAML {junction: {cycle number|all|auto type or family: type}}, the user's eye")
    ap.add_argument("--config", help="YAML overriding keys of ../pre-analysis/identify.yaml")
    ap.add_argument("--steady", type=int, help="cycles of one behaviour in a row that name a junction")
    ap.add_argument("--read", type=float, nargs="+", default=[0.2, 0.5], help="voltages to read the mean current at")
    ap.add_argument("--preset", help="the project's figure preset YAML (its fonts)")
    a = ap.parse_args()
    if a.config:
        identify.configure(a.config)
    if a.preset:
        matplotlib.rcParams.update(preset_style(a.preset))
        identify.FIGURE["preset"] = a.preset
    judged = a.judgements or identify.CFG["data"]["judgements"]
    judgements = yaml.safe_load(Path(judged).read_text(encoding="utf-8")) if judged else None
    run(a.files, a.out, judgements, a.steady, a.read)


if __name__ == "__main__":
    main()
