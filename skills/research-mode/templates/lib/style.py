"""Figure style for every analysis script. Copied from rstack into <project>/analysis/lib/; the project owns this copy.

    from style import new_figure, save_figure, si_scale
    fig, ax = new_figure("nature-single")
    ...draw...
    save_figure(fig, "iv-sweep")        # in a script named scripts/iv-sweep.py

new_figure takes the preset by name from workspace tools/figrecipe/presets (RSTACK_PRESETS) or the bundled presets (RSTACK_BUNDLED_PRESETS): nature-single is a closed box,
nature-open an open L-frame (principle-frame-follows-the-data). It copies the preset into the run's config/ folder
and loads that copy. save_figure sets about 4 major ticks on linear axes, checks the figure rules and preset compliance
(figrules.check raises ValueError naming each violation; line width, marker size, font family, or font size differences
from the preset fail unless `override_reason` carries the user's approval, which is recorded in style_overrides.json),
and saves with figrecipe into figures/<figure>/ (<figure>.pdf is the deliverable; <figure>.yaml and <figure>_data/*.csv
are saved beside it; other formats such as svg/png are written only when requested via `extra_formats`).
"""
import json
import os
import shutil
from pathlib import Path

import figrecipe as fr
import matplotlib
import figrules
import yaml
from figrules import si_scale  # noqa: F401  (re-exported for scripts)
from matplotlib.ticker import MaxNLocator

_preset = {}


def color_for(condition):
    """Return the hex color for `condition` from scripts/config/colors.yaml or analysis/colors.yaml."""
    candidates = []
    if os.environ.get("RSTACK_RUN_DIR"):
        candidates.append(Path(os.environ["RSTACK_RUN_DIR"]) / "scripts/config/colors.yaml")
    else:
        candidates.append(Path("scripts/config/colors.yaml"))
    proj_colors = Path(os.environ.get("RSTACK_PROJECT", "..")) / "analysis/colors.yaml"
    if not proj_colors.is_file():
        proj_colors = Path(__file__).resolve().parents[1] / "colors.yaml"
    candidates.append(proj_colors)
    checked = []
    for cpath in candidates:
        if cpath.is_file():
            checked.append(str(cpath))
            mapping = (yaml.safe_load(cpath.read_text()) or {}).get("colors") or {}
            if condition in mapping:
                return mapping[condition]
    raise KeyError(f"{condition!r} missing from {', '.join(checked) or str(proj_colors)}; add it before plotting")


def new_figure(preset, **subplots_kwargs):
    src = Path(os.environ["RSTACK_PRESETS"]) / f"{preset}.yaml"
    if not src.is_file() and os.environ.get("RSTACK_BUNDLED_PRESETS"):
        cand = Path(os.environ["RSTACK_BUNDLED_PRESETS"]) / f"{preset}.yaml"
        if cand.is_file():
            src = cand
    if not src.is_file():
        raise FileNotFoundError(f"preset {preset!r} not found in {src.parent}")
    dst = Path(os.environ["RSTACK_RUN_DIR"]) / "config" / f"{preset}.yaml"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, dst)
    _preset["path"] = dst
    fr.load_style(str(dst))
    subplots_kwargs.setdefault("constrained_layout", False)  # otherwise figrecipe discards the mm sizing
    return fr.subplots(**subplots_kwargs)


def overrides(fig):
    """Lines, markers, and text fonts/sizes that differ from the loaded preset."""
    return figrules.preset_violations(fig, _preset["path"]) if "path" in _preset else []


def save_figure(fig, figure, ticks=4, name=None, extra_formats=(), override_reason=None):
    """Save a figure as PDF (+ figrecipe .yaml and _data/) after enforcing figure rules and the loaded preset.

    ticks: target number of major ticks on linear axes (the preset alone gives 7); None keeps the axes as drawn.
    name: optional image stem inside figures/<figure>/ (defaults to `figure`).
    extra_formats: opt-in extra formats (e.g. ("svg", "png")) written only when the user asks.
    override_reason: user-approved reason required to allow any difference from the loaded preset.
    """
    if ticks:
        for a in getattr(fig, "fig", fig).axes:
            for axis, scale in ((a.xaxis, a.get_xscale()), (a.yaxis, a.get_yscale())):
                if scale == "linear":
                    axis.set_major_locator(MaxNLocator(nbins=ticks))
    preset = _preset.get("path")
    if preset is None:
        raise ValueError("no preset loaded, so the figure cannot be checked: make it with new_figure(preset, ...)")
    over = figrules.check(fig, preset=preset, override_reason=override_reason)
    if preset and os.environ.get("RSTACK_RUN_DIR"):
        recorded = [f"{m} (reason: {override_reason.strip()})" for m in over] if over else []
        (Path(os.environ["RSTACK_RUN_DIR"]) / "style_overrides.json").write_text(json.dumps(recorded))
    stem = name or figure
    out = Path("figures") / figure
    out.mkdir(parents=True, exist_ok=True)
    run_id = Path(os.environ["RSTACK_RUN_DIR"]).name if os.environ.get("RSTACK_RUN_DIR") else None
    pdf = out / f"{stem}.pdf"
    fr.save(fig, pdf)
    raw_fig = getattr(fig, "fig", fig)
    if run_id:  # a copy of the figure still says which run made it; a hint only, rstack_run.py check compares hashes
        raw_fig.savefig(pdf, format="pdf", dpi=600, metadata={"Subject": f"rstack run {run_id}"})
    for fmt in extra_formats:
        ext = str(fmt).lstrip(".").lower()
        if not ext or ext == "pdf":
            continue
        target = out / f"{stem}.{ext}"
        if ext == "png":
            raw_fig.savefig(target, format="png", dpi=600)
            if run_id:
                from PIL import Image, PngImagePlugin
                info = PngImagePlugin.PngInfo()
                im = Image.open(target)
                for k, v in getattr(im, "text", {}).items():
                    info.add_text(k, v)
                info.add_text("rstack-run", run_id)
                im.save(target, pnginfo=info, dpi=im.info.get("dpi"))
        elif ext == "svg":
            with matplotlib.rc_context({"svg.fonttype": "none"}):  # text stays text, so Illustrator and Inkscape can edit it
                raw_fig.savefig(target, format="svg")
        else:
            raw_fig.savefig(target, format=ext, dpi=600)
