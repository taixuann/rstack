"""Device fabrication in steps: a three-electrode thin-film patch through a shadow mask.
Edit LAYERS for a real stack. Say in the caption that thicknesses are not to scale, and which
steps or choices (stack order, patterning) are still to confirm."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from steps import *  # noqa: E402,F403

SUBSTRATE = "Polymer film"
LAYERS = [("Metal film", FILM), ("Interlayer", ("#C9D3DF", "#8C99A8", "#AEBACA", "#566478")),
          ("Top coating", ("#5B6675", "#343D4A", "#47515F", "#1F262F"))]
MASK = ("#B7C3D0", "#7C8899", "#98A4B4", "#4B5768")
ADHESIVE = ("#DCEBF5", "#A9C4DA", "#C2D9EC", "#4A7A9B")
SITES = [(-48, -5), (48, -5), (0, 45)]   # electrode centres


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


def vapour(*at):
    """Arrows of arriving material above the sheet of the given steps."""
    def draw(steps, centres, dy):
        out = []
        for i in at_rows.get(dy, ()):
            s, x0 = steps[i], centres[i] - (min(steps[i].xs) + max(steps[i].xs)) / 2
            for x in (-45, 0, 45):
                (ax, ay), (bx, by) = s.at((x, -10, 92)), s.at((x, -10, 48))
                out.append(f'<path d="M{x0 + ax:.1f} {AXIS + ay:.1f} L{x0 + bx:.1f} {AXIS + by:.1f}" stroke="#A9602D" '
                           'stroke-width="1.5" stroke-dasharray="4 4" marker-end="url(#a)"/>')
        return out
    return draw


one = step("1. Clean the substrate")
one.label((-70, 55, 12), SUBSTRATE, ABOVE)
two = step("2. Fix the shadow mask", mask=True)
two.label((60, -60, 16), "Shadow mask", ABOVE)
deposit = []
for k, (name, _) in enumerate(LAYERS):
    s = step(f"{k + 3}. Deposit the {name.split()[-1].lower()}", layers=k + 1, mask=True)
    s.label((48, -5, 16 + 4 * k), name, BELOW)
    deposit.append(s)
six = step("6. Remove the mask", layers=3)
seven = step("7. Add the adhesive", layers=3, adhesive=True)
seven.label((60, -60, 50), "Adhesive with openings", ABOVE)
rows = [[one, two, deposit[0], deposit[1]], [deposit[2], six, seven]]
at_rows = {0: (2, 3), ROW: (0,)}
render(rows, "fabrication", extra=vapour())
