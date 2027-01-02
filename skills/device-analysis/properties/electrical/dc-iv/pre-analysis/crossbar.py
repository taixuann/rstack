"""Figures of a two-terminal crossbar device for identify.py, drawn with figrecipe under a figure preset:

  grid          every junction's curves at its row and column
  category_map  one square per junction, coloured by its type
  cycle_panels  every cycle of one junction on its own panel, raw, to judge by eye

(layouts ported from a lab screening script). The preset gives the fonts, spines, ticks and line widths; this file
only says how large a cell is and where it sits. Each figure is saved as PDF with its figrecipe recipe (.yaml, data inside).
`python3 crossbar.py` checks all three.
"""
import tempfile
import warnings
from pathlib import Path

import figrecipe as fr
import matplotlib
import numpy as np
import yaml

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

GREY = "#9CA3AF"


def load_preset(path):
    """Make `path` the figrecipe style of every figure that follows; returns its settings."""
    fr.load_style(str(path))
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def figure(rows, cols, axes_mm, space_mm=(0, 0), margin_mm=(15, 10, 10, 2.5), **kwargs):
    """A figrecipe figure under the loaded preset, laid out in mm. margin_mm: left, right, bottom, top. figrecipe 0.35
    takes the cell size but not the margins and spacing, so the cells are placed here."""
    fig, axes = fr.subplots(rows, cols, axes_width_mm=axes_mm[0], axes_height_mm=axes_mm[1], panel_labels=False,
                            constrained_layout=False, **kwargs)
    axes, raw = np.array(axes, dtype=object).reshape(rows, cols), getattr(fig, "fig", fig)  # one shape for any rows, cols
    (w, h), (sw, sh), (left, right, bottom, top) = axes_mm, space_mm, margin_mm
    width, height = left + cols * w + (cols - 1) * sw + right, bottom + rows * h + (rows - 1) * sh + top
    raw.set_size_inches(width / 25.4, height / 25.4)
    for r in range(rows):
        for c in range(cols):
            axes[r][c].set_position([(left + c * (w + sw)) / width, (height - top - (r + 1) * h - r * sh) / height, w / width, h / height])
    return fig, axes, raw


def save(fig, path):
    # each cell has its own scale on purpose, so figrecipe's same-range check does not apply
    with warnings.catch_warnings():  # its overlap check reads the margin-less layout and tick labels outside the limits
        warnings.filterwarnings("ignore", message="Figure-quality conflict")
        fr.save(fig, path, validate=False, validate_axis_range_alignment=False, verbose=False, data_format="inline")  # one recipe file
    raw = getattr(fig, "fig", fig)
    raw.savefig(path, bbox_inches=None)  # the laid-out page: fr.save's crop cuts multi-line cell titles (as the screening did)
    plt.close(raw)


def size(places, rows, cols):
    """(rows, cols) of the device as made, grown if a junction lies outside it."""
    return max([rows, *(r for r, _ in places)]), max([cols, *(c for _, c in places)])


def _ticks(ax, log=False):
    ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3))
    if not log:
        ax.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3))


def grid(path, cells, rows, cols, preset, *, xlabel, ylabel, legend=(), legend_title=None, log_limits=None, cell_mm=(38, 30)):
    """cells: {(row, col): {"curves": [(x, y, colour)], "title": text, "frame": colour or None}}, rows and columns
    from 1. legend: [(label, colour)]. Each cell has its own y scale; with log_limits all share one log axis of |y|."""
    xs = [v for cell in cells.values() for x, _, _ in cell["curves"] for v in (np.min(x), np.max(x))]
    lo, hi = min(xs), max(xs)
    lines = max(cell["title"].count("\n") + 1 for cell in cells.values())
    text, thin = preset["fonts"]["annotation_pt"], preset["lines"]["trace_mm"] * 72 / 25.4
    fig, axes, raw = figure(rows, cols, cell_mm, (13, 4 + 0.45 * text * lines), (15, 3, 13, 14 + 0.45 * text * lines), sharex=True)
    for r in range(rows):
        for c in range(cols):
            ax, cell = axes[r][c], cells.get((r + 1, c + 1))
            for n, (x, y, colour) in enumerate(cell["curves"] if cell else []):
                ax.plot(x, np.maximum(np.abs(y), log_limits[0]) if log_limits else y, color=colour, lw=thin, alpha=0.8,
                        id=f"r{r + 1}c{c + 1}_{n}")
            ax.set_title(cell["title"] if cell else f"r{r + 1}-c{c + 1}", fontsize=text, color="black" if cell else GREY)
            if cell and cell.get("frame"):
                for side in ax.spines.values():
                    side.set_color(cell["frame"])
                    side.set_linewidth(2)
            if c == 0:
                ax.set_ylabel(ylabel)
            if r == rows - 1:
                ax.set_xlabel(xlabel)
            if not cell:
                ax.text(0.5, 0.5, "not measured", ha="center", va="center", transform=ax.transAxes, fontsize=text, color=GREY)
                ax.set_yticks([])
            elif log_limits:
                ax.set_yscale("log")
                ax.set_ylim(*log_limits)
            _ticks(ax, bool(log_limits) or not cell)
            ax.set_xlim(lo - 0.05 * (hi - lo), hi + 0.05 * (hi - lo))
    if legend:
        raw.legend(handles=[plt.Line2D([], [], color=colour, lw=2, label=label) for label, colour in legend],
                   loc="upper center", ncol=min(len(legend), 10), frameon=False, title=legend_title)
    save(fig, path)


def category_map(path, names, colours, rows, cols, preset, marked=(), mark_colour="#c84630", mark_label="marked"):
    """names: {(row, col): category}; colours: {category: colour}, in the order of the legend. A marked junction gets
    a corner of mark_colour."""
    side = min(preset["axes"]["width_mm"] / cols, preset["axes"]["height_mm"] / rows)
    fig, axes, raw = figure(1, 1, (side * cols, side * rows), margin_mm=(10, 52, 3, 9))
    ax = axes[0][0]
    for r in range(1, rows + 1):
        for c in range(1, cols + 1):
            got = names.get((r, c))
            ax.add_patch(Rectangle((c - 1, r - 1), 1, 1, facecolor=colours[got] if got else "white",
                                   edgecolor="white" if got else "#D1D5DB", lw=1.2 if got else 0.8))
            if (r, c) in marked:
                ax.add_patch(Polygon([(c, r - 1), (c, r - 0.45), (c - 0.55, r - 1)], facecolor=mark_colour, edgecolor="white", lw=0.8))
    ax.set_xlim(0, cols)
    ax.set_ylim(rows, 0)
    ax.set_xticks([k + .5 for k in range(cols)], [f"c{k + 1}" for k in range(cols)])
    ax.set_yticks([k + .5 for k in range(rows)], [f"r{k + 1}" for k in range(rows)])
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    count = list(names.values()).count
    entries = [(colour, f"{k}: {count(k)}") for k, colour in colours.items() if count(k)]
    if marked:
        entries.append((mark_colour, f"Corner: {mark_label}: {len(marked)}"))
    if len(names) < rows * cols:
        entries.append(("white", f"Not measured: {rows * cols - len(names)}"))
    handles = [Rectangle((0, 0), 1, 1, facecolor=c, edgecolor=GREY if c == "white" else c) for c, _ in entries]
    raw.legend(handles, [t for _, t in entries], loc="center right", frameon=False, handlelength=1.1, handleheight=1.1)
    save(fig, path)


def cycle_panels(path, cycles, preset, *, xlabel, ylabel, per_row=4, cell_mm=(44, 36), log_floor=None):
    """cycles: [{"parts": [(x, y, colour, label)], "title": text}], in the order measured. With log_floor, |y| on a log
    axis, values under the floor drawn on it."""
    rows = -(-len(cycles) // per_row)
    lines = max(c["title"].count("\n") + 1 for c in cycles)
    text = preset["fonts"]["annotation_pt"]
    fig, axes, raw = figure(rows, per_row, cell_mm, (17, 12 + 0.45 * text * lines), (16, 3, 12, 12 + 0.45 * text * lines))
    flat = [ax for row in axes for ax in row]
    for n, (ax, cycle) in enumerate(zip(flat, cycles)):
        for i, (x, y, colour, label) in enumerate(cycle["parts"]):
            ax.plot(x, np.maximum(np.abs(y), log_floor) if log_floor else y, color=colour, label=label, id=f"s{n + 1}_{i}")
        ax.set_title(cycle["title"], fontsize=text)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        if log_floor:
            ax.set_yscale("log")
        _ticks(ax, bool(log_floor))
    for ax in flat[len(cycles):]:
        ax.axis("off")
    handles = dict((label, plt.Line2D([], [], color=colour, lw=2)) for _, _, colour, label in cycles[0]["parts"])
    raw.legend(handles.values(), handles.keys(), loc="upper center", ncol=len(handles), frameon=False)
    save(fig, path)


if __name__ == "__main__":
    assert size([(1, 2), (8, 1)], 6, 6) == (8, 6)
    _here = Path(__file__).resolve().parent
    _preset = _here / "nature-single.yaml"
    if not _preset.is_file() and len(_here.parents) > 4:
        _preset = _here.parents[4] / "figures/presets/nature-single.yaml"
    preset = load_preset(_preset)
    with tempfile.TemporaryDirectory() as tmp:
        x = np.linspace(0, 10, 20)  # any x, not only a voltage
        grid(Path(tmp) / "g.pdf", {(1, 1): dict(curves=[(x, x, "#000000")], title="r1-c1")}, 2, 3, preset, xlabel="t (s)",
             ylabel="y", legend=[("a", "#000000")])
        grid(Path(tmp) / "log.pdf", {(2, 3): dict(curves=[(x, x, "#000000")], title="r2-c3", frame="#c84630")}, 2, 3, preset,
             xlabel="t (s)", ylabel="|y|", log_limits=(1e-2, 20))
        category_map(Path(tmp) / "m.pdf", {(1, 1): "good"}, {"good": "#2a9d8f"}, 2, 3, preset, marked={(1, 1)})
        cycle_panels(Path(tmp) / "c.pdf", [dict(parts=[(x, x, "#000000", "out")], title="1")] * 5, preset, xlabel="V (V)",
                     ylabel="I (µA)")
        cycle_panels(Path(tmp) / "cl.pdf", [dict(parts=[(x, x, "#000000", "out")], title="1")], preset, xlabel="V (V)",
                     ylabel="|I| (µA)", log_floor=1e-4)
        for n in ("g", "log", "m", "c"):
            assert (Path(tmp) / f"{n}.pdf").stat().st_size and (Path(tmp) / f"{n}.yaml").is_file(), f"no pdf or recipe: {n}"
    print("crossbar selftest ok")
