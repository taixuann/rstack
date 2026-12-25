"""Device fabrication in steps: a thin-film patch through a shadow mask. Content: fabrication.yaml."""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, HERE.parent) if p.exists()]
from steps import *  # noqa: E402,F403

CFG = fig.config(__file__)
LAYERS = [(layer["name"], tuple(T["materials"][layer["material"]])) for layer in CFG["layers"]]
MASK, ADHESIVE = tuple(T["materials"]["mask"]), tuple(T["materials"]["adhesive"])
SITES = [tuple(p) for p in CFG["sites"]]


def ellipse(cx, cy, z, r=23):
    return [(cx + r * math.cos(a / 30 * math.tau), cy + r * math.sin(a / 30 * math.tau), z) for a in range(30)]


def electrodes(s, z, colors, height=3):
    top, side, _, edge = colors
    for x, y in SITES:
        s.box(x - 4, x + 4, -92, y - 18, z, z + height, colors)   # trace to the back edge
        s.poly(ellipse(x, y, z), side, edge)
        s.poly(ellipse(x, y, z + height), top, edge)


def openings(z, traces):
    """The holes of the mask or adhesive: a disk at each site, with its trace slot for the mask."""
    holes = []
    for x, y in SITES:
        ring = ellipse(x, y, z)
        if traces:  # one outline: the disk, broken at the back to let the trace slot run to the edge
            back = [(x - 4, y - 22.6, z), (x - 4, -92, z), (x + 4, -92, z), (x + 4, y - 22.6, z)]
            ring = [q for q in ring if not (q[1] < y - 21 and abs(q[0] - x) < 6)]
            first = next(i for i, q in enumerate(ring) if q[1] < y and q[0] > x)
            ring = ring[first:] + ring[:first] + back
        holes.append(ring)
    return holes


def sheet(s, z0, z1, colors, holes=()):
    top, left, right, edge = colors
    s.poly([(-85, 80, z1), (85, 80, z1), (85, 80, z0), (-85, 80, z0)], left, edge)
    s.poly([(85, -100, z1), (85, 80, z1), (85, 80, z0), (85, -100, z0)], right, edge)
    s.poly([(-85, -100, z1), (85, -100, z1), (85, 80, z1), (-85, 80, z1)], top, edge, holes)


def step(title, layers=0, mask=False, adhesive=False):
    s = Step(title)
    sheet(s, 0, 12, BASE)
    for k in range(layers):
        electrodes(s, 12 + 4 * k, LAYERS[k][1], 4)
    if mask:
        z = 16 + 4 * layers
        sheet(s, z - 4, z, MASK, openings(z, traces=True))
    if adhesive:
        sheet(s, 46, 50, ADHESIVE, openings(50, traces=False))
    return s


def vapour(rows):
    """Arrows of arriving material above the sheet of every deposition step."""
    def draw(steps, centres, dy):
        out = []
        for s, c in zip(steps, centres):
            if s not in deposit:
                continue
            x0 = c - (min(s.xs) + max(s.xs)) / 2
            for x in (-45, 0, 45):
                (ax, ay), (bx, by) = s.at((x, -10, 92)), s.at((x, -10, 48))
                out.append(f'<path d="M{x0 + ax:.1f} {AXIS + ay:.1f} L{x0 + bx:.1f} {AXIS + by:.1f}" stroke="{T["materials"]["film"][1]}" '
                           'stroke-width="1.5" stroke-dasharray="4 4" marker-end="url(#a)"/>')
        return out
    return draw


titles, labels, n = CFG["titles"], CFG["labels"], len(LAYERS)
one = step("1. " + titles["clean"])
one.label((-70, 55, 12), CFG["substrate"], ABOVE)
two = step("2. " + titles["mask"], mask=True)
two.label((60, -60, 16), labels["mask"], ABOVE)
deposit = []
for k, (name, _) in enumerate(LAYERS):
    s = step(f"{k + 3}. " + titles["deposit"].format(short=CFG["layers"][k]["short"]), layers=k + 1, mask=True)
    s.label((48, -5, 16 + 4 * k), name, BELOW)
    deposit.append(s)
strip = step(f"{n + 3}. " + titles["strip"], layers=n)
last = step(f"{n + 4}. " + titles["adhesive"], layers=n, adhesive=True)
last.label((60, -60, 50), labels["adhesive"], ABOVE)
done = Step(f"{n + 5}. " + titles["done"], finished=True)
sheet(done, 0, 12, BASE)
electrodes(done, 12, LAYERS[-1][1], 2)   # flat: the adhesive lies on the traces
sheet(done, 14, 18, ADHESIVE, openings(18, traces=False))
done.label((48, -5, 14), labels["site"], BELOW)
all_steps, k = [one, two, *deposit, strip, last, done], CFG["steps_per_row"]
render([all_steps[i:i + k] for i in range(0, len(all_steps), k)], CFG["name"], extra=vapour(None), cfg=CFG)
