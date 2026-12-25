"""Step illustrations in 3D, for any layer: material processing, device fabrication, circuit assembly.

Rules built into the layout:
- every step is anchored on the centre of its base object; all centres of a row share one axis;
- the arrows run on that axis, with the same length and the same gap on both sides;
- an object is labelled in the step where it first appears;
- step titles are bold, "1. Bare pad".
"""
import shutil
import subprocess
import sys
from pathlib import Path

KX, KY = 0.866, 0.40
FILM = ("#E3925A", "#A9602D", "#C2753E", "#7A421C")   # top, left face, right face, edge
TAPE = ("#F2B07A", "#C98148", "#DD965D", "#8A4F22")
BASE = ("#F1DFA9", "#CDB063", "#DFC67C", "#8C6D2B")
STEEL = ("#D5DCE4", "#8C99A8", "#AEB9C6", "#4B5768")
RED, BLUE, BLACK = ("#EF5350", "#B71C1C", "#D32F2F", "#7F1010"), ("#4F86F7", "#1E40AF", "#2563EB", "#14296B"), ("#4B5563", "#111827", "#1F2937", "#000000")
BASE_CENTRE = (0, -20, 6)
ARROW, GAP, MARGIN = 56, 24, 30
TITLE_Y, ABOVE, BELOW, AXIS, ROW = 40, 90, 345, 215, 375


def iso(x, y, z):
    return (x - y) * KX, (x + y) * KY - z


class Step:
    """One panel, drawn around its base centre at (0, 0) and placed afterwards."""

    def __init__(self, title):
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
        out = [f'<text x="{cx}" y="{TITLE_Y}" font-size="16" font-weight="700" text-anchor="middle" fill="#0F172A">{self.title}</text>']
        mid = (min(self.xs) + max(self.xs)) / 2
        x0 = cx - mid
        for pts, fill, stroke, holes in self.shapes:
            d = "".join("M" + " L".join(f"{x0 + x:.1f} {AXIS + y:.1f}" for x, y in ring) + "Z" for ring in [pts, *holes])
            out.append(f'<path d="{d}" fill="{fill}" fill-rule="evenodd" stroke="{stroke}" stroke-width="1.1" stroke-linejoin="round"/>')
        for ax, ay, tx, ty, name in self.labels:
            up = ty < ay
            end = AXIS + ty + (8 if up else -16)
            out += [f'<polyline points="{x0 + ax:.1f},{AXIS + ay:.1f} {x0 + tx:.1f},{end:.1f}" fill="none" stroke="#334155" stroke-width="1.1"/>',
                    f'<circle cx="{x0 + ax:.1f}" cy="{AXIS + ay:.1f}" r="2.8" fill="#0F172A"/>',
                    f'<text x="{x0 + tx:.1f}" y="{AXIS + ty:.1f}" font-size="13.5" text-anchor="middle" fill="#0F172A">{name}</text>']
        return "".join(out)


def render(rows, name, out=None, extra=lambda steps, centres, dy: []):
    """rows: lists of Steps, read left to right then top to bottom. Writes <out>/<name>.svg and .png."""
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
            row.append(f'<path d="M{right + GAP:.1f} {AXIS} h{ARROW}" stroke="#000000" stroke-width="2" marker-end="url(#a)"/>')
        body.append(f'<g transform="translate(0,{r * ROW})">' + "".join(row) + "</g>")
    height = ROW * len(rows)
    out = Path(out or (sys.argv[1] if len(sys.argv) > 1 else "renders"))
    out.mkdir(parents=True, exist_ok=True)
    svg = out / f"{name}.svg"
    svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" font-family="Arial, Helvetica, sans-serif">'
                   '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
                   f'<path d="M0 0L10 5L0 10z" fill="#000000"/></marker></defs><rect width="{width}" height="{height}" fill="#FFFFFF"/>'
                   + "".join(body) + "</svg>")
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", str(width * 2), "-o", str(svg.with_suffix(".png")), str(svg)], check=True)
    print("built", svg)
