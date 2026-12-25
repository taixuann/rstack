"""Circuit assembly in steps: joining a thin-film pad to a lead. Content: assembly.yaml."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, HERE.parent) if p.exists()]
from steps import *  # noqa: E402,F403

CFG = fig.config(__file__)


def pad(s, x):
    p, t = CFG["pad"], CFG["trace"]
    s.box(x - p["half"], x + p["half"], p["from"], p["to"], 12, 15, FILM)
    s.box(x - t["half"], x + t["half"], t["from"], p["from"], 12, 15, FILM)


def tape(s, x, z=15):
    s.box(x - 14, x + 14, 0, 62, z, z + 5, TAPE)


def step(spec):
    s = Step(spec["title"], spec.get("finished", False))
    xs, clips = spec.get("pads", [0]), spec.get("clips", [])
    half = 95 if len(xs) > 1 else 62
    for x in xs if clips else []:   # lower jaw first: the sheet hides what is under it
        s.prism(x, 50, 96, -9, -2, 5, 9, STEEL)
    s.box(-half, half, -100, 60, 0, 12, BASE)
    for x in xs:
        pad(s, x)
    for x in xs if spec.get("tape") else []:
        tape(s, x)
    for x, colour in zip(xs, clips):
        s.prism(x, 40, 96, 21, 27, 5, 9, STEEL)
        s.prism(x, 94, 134, 2, 22, 9, 13, tuple(T["materials"][colour]))
    if "held_tape" in spec:
        tape(s, 0, spec["held_tape"])
    for label in spec.get("labels", []):
        s.label(label["at"], label["name"], ABOVE if label["side"] == "above" else BELOW, label.get("dx", 0))
    return s


STEPS = [step(spec) for spec in CFG["steps"]]


def drop_arrow(steps, centres, dy):
    """A held part coming down on its place."""
    out = []
    for s, c, spec in zip(steps, centres, CFG["steps"]):
        if "held_tape" in spec:
            x0 = c - (min(s.xs) + max(s.xs)) / 2
            a, b = s.at((0, 31, spec["held_tape"] - 6)), s.at((0, 31, 22))
            out.append(f'<path d="M{x0 + a[0]:.1f} {AXIS + a[1]:.1f} L{x0 + b[0]:.1f} {AXIS + b[1]:.1f}" stroke="{T["arrow"]}" '
                       'stroke-width="1.6" marker-end="url(#a)"/>')
    return out


render([STEPS], CFG["name"], extra=drop_arrow, cfg=CFG)
