"""Step illustrations in 3D, for any layer: material processing, device fabrication, circuit assembly.

Rules built into the layout:
- every step is anchored on the centre of its base object; all centres of a row share one axis;
- the arrows run on that axis, with the same length and the same gap on both sides;
- an object is labelled in the step where it first appears;
- step titles are bold, "1. Bare pad";
- the last step shows the finished result, Step(..., finished=True).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, HERE.parent, *(q / "scripts" for q in HERE.parents)) if p.exists()]
import fig  # noqa: E402

OUT, _ = fig.args()
T = fig.theme()
S = T["steps"]
FILM, TAPE, BASE, STEEL, RED, BLUE, BLACK = (tuple(T["materials"][k]) for k in ("film", "tape", "substrate", "steel", "red", "blue", "black"))
KX, KY = 0.866, 0.40     # the isometric projection
BASE_CENTRE = (0, -20, 6)
ARROW, GAP, MARGIN, ROW = S["arrow"], S["gap"], S["margin"], S["row_height"]
TITLE_Y, ABOVE, BELOW, AXIS = 40, 90, 345, 215


def iso(x, y, z):
    return (x - y) * KX, (x + y) * KY - z


class Step:
    """One panel, drawn around its base centre at (0, 0) and placed afterwards."""

    def __init__(self, title, finished=False):
        self.finished = finished
        self.title, self.shapes, self.labels, self.xs = title, [], [], []
        self.ox, self.oy = iso(*BASE_CENTRE)

    def at(self, p):
        x, y = iso(*p)
        return x - self.ox, y - self.oy

    def poly(self, points, fill, stroke, holes=()):
        """holes: polygons cut through this face, so what lies below shows."""
        pts = [self.at(p) for p in points]
        self.xs += [x for x, _ in pts]
        self.shapes.append((pts, fill, stroke, [[self.at(p) for p in hole] for hole in holes]))

    def box(self, x0, x1, y0, y1, z0, z1, colors):
        top, left, right, edge = colors
        self.poly([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], left, edge)
        self.poly([(x1, y0, z1), (x1, y1, z1), (x1, y1, z0), (x1, y0, z0)], right, edge)
        self.poly([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], top, edge)

    def prism(self, x, y0, y1, z0, z1, tip, root, colors):
        """A block that narrows towards y0: a jaw or a grip."""
        top, left, right, edge = colors
        self.poly([(x - root, y1, z1), (x + root, y1, z1), (x + root, y1, z0), (x - root, y1, z0)], left, edge)
        self.poly([(x + tip, y0, z1), (x + root, y1, z1), (x + root, y1, z0), (x + tip, y0, z0)], right, edge)
        self.poly([(x - tip, y0, z1), (x + tip, y0, z1), (x + root, y1, z1), (x - root, y1, z1)], top, edge)

    def label(self, point, name, y, dx=0):
        """Leader from a point of the object straight up or down to its name."""
        x, py = self.at(point)
        self.labels.append((x, py, x + dx, y - AXIS, name))
        half = len(name) * 4.2
        self.xs += [x + dx - half, x + dx + half]

    def svg(self, cx):
        out = [f'<text x="{cx}" y="{TITLE_Y}" font-size="{S["title_size"]}" font-weight="700" text-anchor="middle" fill="{T["ink"]}">{self.title}</text>']
        mid = (min(self.xs) + max(self.xs)) / 2
        x0 = cx - mid
        for pts, fill, stroke, holes in self.shapes:
            d = "".join("M" + " L".join(f"{x0 + x:.1f} {AXIS + y:.1f}" for x, y in ring) + "Z" for ring in [pts, *holes])
            out.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}" stroke-width="{S["edge_width"]}" stroke-linejoin="round"/>')
        for ax, ay, tx, ty, name in self.labels:
            up = ty < ay
            end = AXIS + ty + (8 if up else -16)
            out += [f'<polyline points="{x0 + ax:.1f},{AXIS + ay:.1f} {x0 + tx:.1f},{end:.1f}" fill="none" stroke="{T["leader"]}" stroke-width="1.1"/>',
                    f'<circle cx="{x0 + ax:.1f}" cy="{AXIS + ay:.1f}" r="2.8" fill="{T["ink"]}"/>',
                    f'<text x="{x0 + tx:.1f}" y="{AXIS + ty:.1f}" font-size="{S["label_size"]}" text-anchor="middle" fill="{T["ink"]}">{name}</text>']
        return "".join(out)


def render(rows, name, out=None, extra=lambda steps, centres, dy: [], cfg=None):
    """rows: lists of Steps, read left to right then top to bottom. Writes <out>/<name>.svg (source) and .pdf (deliverable)."""
    assert rows[-1][-1].finished, "end with the finished result: the last step, all parts in place, Step(..., finished=True)"
    body, width = [], 0
    for r, steps in enumerate(rows):
        left, centres, edges = MARGIN, [], []
        for s in steps:
            w = max(max(s.xs) - min(s.xs), 150)
            centres.append(left + w / 2)
            edges.append((left, left + w))
            left += w + 2 * GAP + ARROW
        width = max(width, int(edges[-1][1] + MARGIN))
        row = [s.svg(c) for s, c in zip(steps, centres)] + extra(steps, centres, r * ROW)
        for (_, right), (next_left, _) in zip(edges, edges[1:]):
            assert abs(next_left - right - 2 * GAP - ARROW) < 1e-6, "uneven gap between steps"
            row.append(f'<path d="M{right + GAP:.1f} {AXIS} h{ARROW}" stroke="{T["arrow"]}" stroke-width="{S["arrow_width"]}" marker-end="url(#a)"/>')
        body.append(f'<g transform="translate(0,{r * ROW})">' + "".join(row) + "</g>")
    height = ROW * len(rows)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" font-family="{T["font"]}">'
           '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
           f'<path d="M0 0L10 5L0 10z" fill="{T["arrow"]}"/></marker></defs><rect width="{width}" height="{height}" fill="#FFFFFF"/>'
           + "".join(body) + "</svg>")
    fig.save(svg, Path(out or OUT), name, T, cfg, px=width * 2)
