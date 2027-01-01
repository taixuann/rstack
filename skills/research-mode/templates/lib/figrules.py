#!/usr/bin/env python3
"""Figure rules for analysis figures: no title, 3-5 ticks per axis, decimal tick labels, SI-prefixed units, and preset compliance.

Import beside the figure code:
    from figrules import si_scale, check
    y, unit = si_scale(current_in_amps, "A")       # -> values in uA, "uA"
    ...plot, set labels...
    check(fig, preset=preset_path)                  # raises ValueError listing every violation
Preset differences (axes size, tick direction, line widths, marker sizes, font family, font sizes) fail unless `override_reason` carries the user's approval.
Call check(fig) before the figure is saved. `python3 figrules.py --selftest` tests the pure parts (and real figrecipe when available).
"""
import math, re, sys
from pathlib import Path

PREFIX = {-15: "f", -12: "p", -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G"}
SCI = re.compile(r"\d[eE][+-]?\d|×\s*10|\\times")
MM_TO_PT = 72 / 25.4


def si_scale(values, unit):
    """Scale values so the largest magnitude lies in [1, 1000) of a prefixed unit. Returns (values, unit)."""
    vals = list(values)
    top = max((abs(v) for v in vals if v and math.isfinite(v)), default=0)
    exp = 0 if top == 0 else max(-15, min(9, 3 * math.floor(math.log10(top) / 3)))
    return [v / 10 ** exp for v in vals], PREFIX[exp] + unit


def visible(axis):
    """(location, label text) of the major ticks inside the view; the locator also returns ticks outside it, which are not drawn."""
    lo, hi = sorted(axis.get_view_interval())
    eps = 1e-9 * ((hi - lo) or 1)
    return [(x, t.get_text()) for x, t in zip(axis.get_majorticklocs(), axis.get_ticklabels()) if lo - eps <= x <= hi + eps]


def _visible_tick_artists(axis):
    lo, hi = sorted(axis.get_view_interval())
    eps = 1e-9 * ((hi - lo) or 1)
    return [t for x, t in zip(axis.get_majorticklocs(), axis.get_ticklabels()) if lo - eps <= x <= hi + eps]


def _load_preset(preset):
    if isinstance(preset, dict):
        return preset
    import yaml
    return yaml.safe_load(Path(preset).read_text()) or {}


def _font_matches(text_obj, family):
    if not family:
        return True
    want = family.lower()
    if hasattr(text_obj, "get_fontname") and str(text_obj.get_fontname()).lower() == want:
        return True
    if hasattr(text_obj, "get_fontfamily"):
        fams = text_obj.get_fontfamily()
        if isinstance(fams, str):
            fams = [fams]
        if any(str(f).lower() == want for f in fams):
            return True
    return False


def _check_text(label, text_obj, expected_pt, family, out):
    if text_obj is None or not text_obj.get_text().strip():
        return
    if family and not _font_matches(text_obj, family):
        actual = text_obj.get_fontname() if hasattr(text_obj, "get_fontname") else text_obj.get_fontfamily()
        out.append(f"{label}: font {actual!r}, preset {family!r}")
    if expected_pt is not None and hasattr(text_obj, "get_fontsize"):
        sz = float(text_obj.get_fontsize())
        if abs(sz - float(expected_pt)) > 0.05:
            out.append(f"{label}: font size {sz:.2f} pt, preset {float(expected_pt):.2f} pt")


def preset_violations(fig, preset):
    """Compare a figure's lines, markers, and text fonts/sizes against a loaded preset dict or YAML path."""
    raw = getattr(fig, "fig", fig)
    p = _load_preset(preset)
    lines_cfg = p.get("lines") or {}
    markers_cfg = p.get("markers") or {}
    fonts_cfg = p.get("fonts") or {}
    widths = [float(lines_cfg[k]) * MM_TO_PT for k in ("linewidth_mm", "signal_linewidth_mm", "trace_mm", "errorbar_mm", "grid_mm") if lines_cfg.get(k)]
    markers = [float(markers_cfg[k]) * MM_TO_PT for k in ("size_mm", "scatter_mm", "flier_mm") if markers_cfg.get(k)]
    family = fonts_cfg.get("family")
    out = []
    for t in raw.findobj(lambda a: hasattr(a, "get_text")) if hasattr(raw, "findobj") else []:
        if set(t.get_text()) & set("\u00b7\u2022\u2219\u2027") or r"\cdot" in t.get_text():
            out.append(f"text {t.get_text()!r}: no middle dot, use a space or a comma")
    axes_cfg = p.get("axes") or {}
    if raw.axes and axes_cfg.get("width_mm") and axes_cfg.get("height_mm") and hasattr(raw, "get_size_inches"):
        box = raw.axes[0].get_position(original=True)  # the data axes; colorbars and insets come after it
        w, h = raw.get_size_inches()
        for name, got in (("width", box.width * w * 25.4), ("height", box.height * h * 25.4)):
            if abs(got - float(axes_cfg[f"{name}_mm"])) > 0.2:
                out.append(f"axes 0: {name} {got:.1f} mm, preset {float(axes_cfg[f'{name}_mm']):.1f} mm")
    direction = (p.get("ticks") or {}).get("direction")
    for i, ax in enumerate(raw.axes):
        for name, axis in (("x", getattr(ax, "xaxis", None)), ("y", getattr(ax, "yaxis", None))):
            ticks = axis.get_major_ticks() if direction and hasattr(axis, "get_major_ticks") else []
            if ticks and getattr(ticks[0], "_tickdir", direction) != direction:
                out.append(f"axes {i} {name} ticks: direction {ticks[0]._tickdir!r}, preset {direction!r}")
        for j, line in enumerate(getattr(ax, "lines", ())):
            label = line.get_label()
            name = label if label and not str(label).startswith("_") else f"#{j}"
            lw = float(line.get_linewidth())
            if widths and not any(abs(lw - w) <= 0.05 * w for w in widths):
                out.append(f"axes {i} line {name}: width {lw:.2f} pt, preset {widths[0]:.2f} pt")
            mk = line.get_marker()
            if markers and mk not in (None, "None", "none", " ", "", "_", "|"):  # _ and | are error bar caps
                ms = float(line.get_markersize())
                if not any(abs(ms - m) <= 0.05 * m for m in markers):
                    out.append(f"axes {i} line {name}: marker {ms:.2f} pt, preset {markers[0]:.2f} pt")
        if hasattr(ax, "xaxis"):
            _check_text(f"axes {i} x label", getattr(ax.xaxis, "label", None), fonts_cfg.get("axis_label_pt"), family, out)
            for t in _visible_tick_artists(ax.xaxis):
                _check_text(f"axes {i} x tick {t.get_text()!r}", t, fonts_cfg.get("tick_label_pt"), family, out)
        if hasattr(ax, "yaxis"):
            _check_text(f"axes {i} y label", getattr(ax.yaxis, "label", None), fonts_cfg.get("axis_label_pt"), family, out)
            for t in _visible_tick_artists(ax.yaxis):
                _check_text(f"axes {i} y tick {t.get_text()!r}", t, fonts_cfg.get("tick_label_pt"), family, out)
        _check_text(f"axes {i} title", getattr(ax, "title", None), fonts_cfg.get("title_pt"), family, out)
        leg = ax.get_legend() if hasattr(ax, "get_legend") else None
        if leg is not None:
            _check_text(f"axes {i} legend title", leg.get_title() if hasattr(leg, "get_title") else None, fonts_cfg.get("legend_pt"), family, out)
            for k, t in enumerate(leg.get_texts() if hasattr(leg, "get_texts") else ()):
                _check_text(f"axes {i} legend text #{k}", t, fonts_cfg.get("legend_pt"), family, out)
        for k, t in enumerate(getattr(ax, "texts", ())):
            _check_text(f"axes {i} text #{k}", t, fonts_cfg.get("annotation_pt"), family, out)
    _check_text("suptitle", getattr(raw, "_suptitle", None), fonts_cfg.get("suptitle_pt"), family, out)
    return out


def violations(axes):
    """axes: iterable of matplotlib-like Axes. Returns a list of rule violations."""
    out = []
    for i, ax in enumerate(axes):
        if ax.get_title():
            out.append(f"axes {i}: has a title; the caption carries the claim")
        for name, axis in (("x", ax.xaxis), ("y", ax.yaxis)):
            shown = visible(axis)
            n = len(shown)
            if not 3 <= n <= 5:
                out.append(f"axes {i}: {name} axis has {n} major ticks, want 3 to 5")
            if any(SCI.search(s) for _, s in shown) or axis.get_offset_text().get_text():
                out.append(f"axes {i}: {name} tick labels use scientific notation; rescale the unit instead")
    return out


def check(fig, preset=None, override_reason=None):
    """Check figure rules and (when `preset` is given) preset compliance.
    Returns the list of preset violations allowed under `override_reason` (empty when preset-true)."""
    raw = getattr(fig, "fig", fig)  # figrecipe's RecordingFigure keeps the matplotlib figure in .fig; its .axes holds wrappers
    raw.canvas.draw()  # tick labels exist only after a draw
    bad = violations(raw.axes)
    if bad:
        raise ValueError("figure rules:\n  " + "\n  ".join(bad))
    if preset is None:
        return []
    over = preset_violations(raw, preset)
    if over:
        if isinstance(override_reason, str) and override_reason.strip():
            return over
        raise ValueError("preset overrides require override_reason (user approval):\n  " + "\n  ".join(over))
    return []


def selftest():
    v, u = si_scale([2e-6, 5e-7], "A")
    assert u == "µA" and abs(v[0] - 2) < 1e-9 and abs(v[1] - 0.5) < 1e-9, (v, u)
    assert si_scale([1500.0], "V")[1] == "kV" and si_scale([0, 0], "V")[1] == "V" and si_scale([0.02], "V")[1] == "mV"

    class T:  # minimal stand-ins for matplotlib objects
        def __init__(self, s, font="Arial", size=8.0): self.s, self.font, self.size = s, font, size
        def get_text(self): return self.s
        def get_fontname(self): return self.font
        def get_fontfamily(self): return [self.font]
        def get_fontsize(self): return self.size

    class Line:
        def __init__(self, lw, marker="None", ms=4.25, label="a"): self.lw, self.mk, self.ms, self.lbl = lw, marker, ms, label
        def get_linewidth(self): return self.lw
        def get_marker(self): return self.mk
        def get_markersize(self): return self.ms
        def get_label(self): return self.lbl

    class Canvas:
        def draw(self): pass

    class Axis:
        def __init__(self, ticks, labels, off="", font="Arial", size=7.5, lsize=8.0):
            self.t, self.l, self.o = ticks, labels, off
            self.font, self.size = font, size
            self.label = T("V (V)", font=font, size=lsize)
        def get_majorticklocs(self): return self.t
        def get_view_interval(self): return (min(self.t), max(self.t))
        def get_ticklabels(self): return [T(s, font=self.font, size=self.size) for s in self.l]
        def get_offset_text(self): return T(self.o)

    class Ax:
        def __init__(self, title, x, y, lines=()):
            self.title_text, self.xaxis, self.yaxis, self.lines = title, x, y, list(lines)
            self.title = T(title, font="Arial", size=8.5)
            self.texts = []
        def get_title(self): return self.title_text
        def get_legend(self): return None

    class Fig:
        def __init__(self, axes): self.axes, self.canvas = axes, Canvas()

    ok = Axis([0, 1, 2, 3], ["0", "1", "2", "3"])
    assert violations([Ax("", ok, ok)]) == []
    assert any("title" in m for m in violations([Ax("T", ok, ok)]))
    assert any("2 major ticks" in m for m in violations([Ax("", Axis([0, 1], ["0", "1"]), ok)]))
    assert any("6 major ticks" in m for m in violations([Ax("", ok, Axis(range(6), list("012345")))]))
    assert any("scientific" in m for m in violations([Ax("", Axis([0, 1, 2], ["0", "1e-6", "2e-6"]), ok)]))
    assert any("scientific" in m for m in violations([Ax("", ok, Axis([0, 1, 2], ["0", "1", "2"], "1e-6"))]))
    class Wide(Axis):  # the locator returns ticks beyond the view; only the three inside count
        def get_view_interval(self): return (1, 3)
    assert violations([Ax("", Wide(range(6), list("012345")), ok)]) == [], "ticks outside the view were counted"

    preset = {
        "lines": {"linewidth_mm": 0.35},
        "markers": {"size_mm": 1.5},
        "fonts": {"family": "Arial", "axis_label_pt": 8.0, "tick_label_pt": 7.5},
    }
    good_fig = Fig([Ax("", ok, ok, [Line(0.35 * MM_TO_PT, "o", 1.5 * MM_TO_PT)])])
    assert check(good_fig, preset=preset) == []
    for label, bad_fig in (
        ("width", Fig([Ax("", ok, ok, [Line(2.5)])])),
        ("marker", Fig([Ax("", ok, ok, [Line(0.35 * MM_TO_PT, "o", 10.0)])])),
        ("font", Fig([Ax("", Axis([0, 1, 2, 3], ["0", "1", "2", "3"], font="Courier"), ok)])),
        ("font size", Fig([Ax("", Axis([0, 1, 2, 3], ["0", "1", "2", "3"], lsize=12.0), ok)])),
    ):
        try:
            check(bad_fig, preset=preset)
            raise AssertionError(f"preset override {label} should have failed")
        except ValueError as e:
            assert "override_reason" in str(e) and label in str(e), (label, e)
        allowed = check(bad_fig, preset=preset, override_reason="user approved")
        assert any(label in m for m in allowed), (label, allowed)

    # Exercise real figrecipe figures against a bundled preset when figrecipe is installed
    bundled = Path(__file__).resolve().parents[3] / "figures/presets/nature-single.yaml"
    try:
        import figrecipe as fr
        from matplotlib.ticker import MaxNLocator
    except ImportError:
        print("selftest ok (duck-typed; figrecipe not installed in this interpreter)")
        return
    assert bundled.is_file(), f"missing bundled preset {bundled}"

    def make(lw=None, ms=None, label_font=None, label_size=None, direction=None, **size):
        fr.load_style(str(bundled))
        fig, ax = fr.subplots(constrained_layout=False, **size)
        kw = {}
        if lw is not None:
            kw["linewidth"] = lw
        if ms is not None:
            kw["markersize"] = ms
        ax.plot([0, 1, 2, 3], [0, 1, 2, 3], marker="o", label="a", id="t", **kw)
        ax.text(0.5, 2.0, "note")  # before legend(): figrecipe resets font.size after ax.legend()
        lkw = {}
        if label_font is not None:
            lkw["fontfamily"] = label_font
        if label_size is not None:
            lkw["fontsize"] = label_size
        ax.set_xlabel("Voltage (V)", **lkw)
        ax.set_ylabel("Current (mA)")
        ax.legend()
        if direction:
            fig.fig.axes[0].tick_params(direction=direction)
        for a in fig.fig.axes:
            a.xaxis.set_major_locator(MaxNLocator(nbins=4))
            a.yaxis.set_major_locator(MaxNLocator(nbins=4))
        return fig

    assert check(make(), preset=bundled) == [], "clean default nature-single figure was rejected"
    for label, fig_bad in (
        ("width", make(lw=3.0)),
        ("marker", make(ms=10.0)),
        ("font", make(label_font="Times New Roman")),
        ("font size", make(label_size=12.0)),
        ("direction", make(direction="in")),
        ("width", make(axes_width_mm=80, axes_height_mm=50)),
    ):
        try:
            check(fig_bad, preset=bundled)
            raise AssertionError(f"figrecipe override {label} should have failed")
        except ValueError as e:
            assert "override_reason" in str(e) and label in str(e), (label, e)
        allowed = check(fig_bad, preset=bundled, override_reason="user approved")
        assert any(label in m for m in allowed), (label, allowed)
    class Dotted:
        axes = []
        def findobj(self, match): return [t for t in [T("mA\u00b7cm")] if match(t)]
    assert any("middle dot" in m for m in preset_violations(Dotted(), {})), "a middle dot must be reported"
    print("selftest ok (duck-typed + real figrecipe nature-single)")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        sys.exit(__doc__)
