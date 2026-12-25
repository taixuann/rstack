#!/usr/bin/env python3
"""Procedure diagram: one Pre -> Main -> Post for the whole procedure.

  procedure_diagram.py [out.svg]     copy this file next to your figures and edit SPEC

A step is (title, detail, kind, setup, data): kind is mount | measure | finish; setup is up to two
lines of representative settings under the node; data names what the step saves ("" for none);
a name starting "check:" is check data (hollow star), any other is measurement data (filled star).
"""
import subprocess
import shutil
import sys
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

SPEC = {
    "gate": "",  # safety or approval needed before step 1, e.g. "consent and isolation confirmed"
    "environment": ["TODO: room or fixture", "T and humidity: not logged"],
    "pre": [("Reference check", "TODO: which", "measure", ["TODO: force / measure"], "check: reference"),
            ("Mount sample", "TODO: fixture", "mount", [], ""),
            ("Contact check", "TODO: pass rule", "measure", [], "check: contact")],
    "main": [("Measure", "TODO: method", "measure", ["TODO: range, step", "TODO: limit, rate"], "measurement")],
    "post": [("Unmount", "store sample", "finish", [], "")],
    "loop_from": 2,  # step number the repeat goes back to; 0 for no repeat
    "loop": "Repeat for each sample (settings are representative; record the real ones)",
    "legend": {"mount": "Mount or attach", "measure": "Measure", "finish": "Finish"},
}
COLOR = {"mount": ("#E6F1FB", "#185FA5", "#0C447C"), "measure": ("#E1F5EE", "#0F6E56", "#085041"),
         "finish": ("#FAEEDA", "#854F0B", "#633806")}
GRAY, BLUE, NODE_W, GAP = "#888780", "#185FA5", 190, 34


def text(x, y, s, size=11, fill="#444441", anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{escape(s)}</text>')


def line(d, color=GRAY, dash="", arrow=True):
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.4" stroke-dasharray="{dash}"'
            + (' marker-end="url(#a)"' if arrow else "") + "/>")


def star(data):
    return "\u2606" if data.startswith("check:") else "\u2605"


def build(spec):
    pre, rest = spec["pre"], spec["main"] + spec["post"]
    span = lambda n: n * (NODE_W + GAP) - GAP
    width = max(920, 56 + span(len(rest)) + GAP, 56 + span(len(pre)) + 260)  # 260: ENVIRONMENT
    top = 46  # node y of the first row; the second row is the same height further down
    low = 204
    loop_y = low + 126
    height = loop_y + 74
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" font-family="Arial, Helvetica, sans-serif">',
           '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
           f'<path d="M2 1L8 5L2 9" fill="none" stroke="#5F5E5A" stroke-width="1.5"/></marker></defs>',
           f'<rect width="{width}" height="{height}" fill="#FFFFFF"/>',
           text(width - 16, 24, "ENVIRONMENT", 10.5, anchor="end", weight=600)]
    out += [text(width - 16, 40 + 14 * i, s, 10.5, "#5F5E5A", "end") for i, s in enumerate(spec["environment"])]

    def box(label, x, y, n):
        return [f'<rect x="{x - 12}" y="{y - 32}" width="{span(n) + 24}" height="138" rx="10" fill="none" stroke="{GRAY}" stroke-dasharray="5 4"/>',
                text(x, y - 12, label, 11.5, weight=600)]

    pos, number = [], 1
    for label, steps, x0, y in (("Pre", pre, 28, top), ("Main", spec["main"], 28, low),
                                ("Post", spec["post"], 28 + len(spec["main"]) * (NODE_W + GAP) + GAP, low)):
        out += box(label, x0, y, len(steps))
        for i, (title, detail, kind, setup, data) in enumerate(steps):
            x, (fill, edge, ink) = x0 + i * (NODE_W + GAP), COLOR[kind]
            cx = x + NODE_W / 2
            out.append(f'<rect x="{x}" y="{y}" width="{NODE_W}" height="64" rx="8" fill="{fill}" stroke="{edge}"/>')
            out += [text(cx, y + 20, f"{number}  {title}", 12, ink, "middle", 600),
                    text(cx, y + 37, detail, 10.5, ink, "middle")]
            if data:
                out.append(text(cx, y + 55, f"{star(data)} {data}", 10.5, ink, "middle", 600))
            out += [text(cx, y + 80 + 13 * j, t, 9.5, "#5F5E5A", "middle") for j, t in enumerate(setup[:2])]
            pos.append((x, y))
            number += 1
    for (x1, y1), (x2, y2) in zip(pos, pos[1:]):
        if y1 == y2:
            out.append(line(f"M {x1 + NODE_W + 2} {y1 + 32} L {x2 - 3} {y2 + 32}"))
        else:  # end of Pre down to the start of Main, through the gap between the rows
            out.append(line(f"M {x1 + NODE_W} {y1 + 32} h 22 V {y2 - 46} H {x2 + NODE_W / 2} V {y2 - 3}"))
    if spec["loop_from"]:
        (lx, _), (tx, ty) = pos[-1], pos[spec["loop_from"] - 1]
        out.append(line(f"M {lx + NODE_W / 2} {low + 64} V {loop_y} H 8 V {ty + 100} H {tx + 14} V {ty + 67}", BLUE))
        out.append(text(width / 2, loop_y + 18, spec["loop"], 11, "#0C447C", "middle"))
    x = 28
    for kind, label in spec["legend"].items():
        fill, edge, _ = COLOR[kind]
        out.append(f'<rect x="{x}" y="{height - 34}" width="14" height="14" rx="3" fill="{fill}" stroke="{edge}"/>')
        out.append(text(x + 22, height - 23, label, 11.5))
        x += 190
    out.append(text(x, height - 23, "\u2605 measurement data   \u2606 check data", 11.5, weight=600))
    if spec["gate"]:  # sits above everything, so it is read before step 1
        head, body = out[:2], out[3:]
        head[0] = head[0].replace(f'height="{height}"', f'height="{height + 24}"')
        out = head + [f'<rect width="{width}" height="{height + 24}" fill="#FFFFFF"/>',
                      text(16, 18, "Before step 1: " + spec["gate"], 12, "#A32D2D", weight=600),
                      '<g transform="translate(0,24)">'] + body + ["</g>"]
    return "\n".join(out + ["</svg>"])


if __name__ == "__main__":
    svg = build(SPEC)
    ElementTree.fromstring(svg)  # fails on broken XML
    saved = sum(bool(step[4]) for part in ("pre", "main", "post") for step in SPEC[part])
    assert svg.count("\u2605") + svg.count("\u2606") == saved + 2, "one star per data step, plus two in the legend"
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "procedure.svg")
    target.write_text(svg, encoding="utf-8")
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", "2760", "-o", str(target.with_suffix(".png")), str(target)], check=True)
    print("built", target)
