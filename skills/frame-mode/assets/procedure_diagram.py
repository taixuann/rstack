#!/usr/bin/env python3
"""Procedure diagram: Part A reference (once per session) -> Part B sample loop.

  procedure_diagram.py [out.svg]     copy this file next to your figures and edit SPEC

A step is (title, detail, kind, setup): kind is mount | measure | compute; setup is up to two
lines of representative settings written under the node. Use plain text or Unicode symbols.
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
    "a_title": "Part A - Reference check (run once per session)",
    "a": [("Mount reference", "TODO: which", "mount", []),
          ("Measure", "TODO: method", "measure", ["TODO: force / measure"]),
          ("Verify", "TODO: pass rule", "measure", [])],
    "compare": ["compare TODO: quantity (unit)", "against the Part A reference"],
    "b_title": "Part B - Sample runs (repeat per sample / replicate)",
    "b": [("Mount sample", "TODO: fixture", "mount", []),
          ("Measure", "TODO: method", "measure", ["TODO: range, step", "TODO: limit, rate"]),
          ("Compute / log", "TODO: formula", "compute", [])],
    "loop": "Repeat for each sample (settings are representative; record the real ones)",
    "legend": {"mount": "Mount or attach", "measure": "Measure", "compute": "Compute / next sample"},
}
COLOR = {"mount": ("#E6F1FB", "#185FA5", "#0C447C"), "measure": ("#E1F5EE", "#0F6E56", "#085041"),
         "compute": ("#FAEEDA", "#854F0B", "#633806")}
GRAY, BLUE, NODE_W, GAP = "#888780", "#185FA5", 190, 34


def text(x, y, s, size=11, fill="#444441", anchor="start", weight=400):
    return (f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" '
            f'font-weight="{weight}">{escape(s)}</text>')


def line(d, color=GRAY, dash="", arrow=True):
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.4" stroke-dasharray="{dash}"'
            + (' marker-end="url(#a)"' if arrow else "") + "/>")


def row(steps, x0, y, first):
    out = []
    for i, (title, detail, kind, setup) in enumerate(steps):
        x, (fill, edge, ink) = x0 + i * (NODE_W + GAP), COLOR[kind]
        cx = x + NODE_W / 2
        out.append(f'<rect x="{x}" y="{y}" width="{NODE_W}" height="58" rx="8" fill="{fill}" stroke="{edge}"/>')
        out += [text(cx, y + 24, f"{first + i}  {title}", 12, ink, "middle", 600),
                text(cx, y + 43, detail, 10.5, ink, "middle")]
        out += [text(cx, y + 76 + 13 * j, s, 9.5, "#5F5E5A", "middle") for j, s in enumerate(setup[:2])]
        if i:
            out.append(line(f"M {x - GAP + 2} {y + 29} L {x - 3} {y + 29}"))
    return out


def build(spec):
    n_a, n_b = len(spec["a"]), len(spec["b"])
    width = max(920, 56 + max(n_a, n_b) * (NODE_W + GAP) - GAP)
    a_end = 28 + n_a * (NODE_W + GAP) - GAP
    width = max(width, a_end + 300)  # room for the comparison text and ENVIRONMENT
    a_box_h, b_top = 134, 162
    node_y, loop_y = b_top + 34, b_top + 34 + 108
    height = loop_y + 82
    mid = 28 + min(1, n_b - 1) * (NODE_W + GAP) + NODE_W / 2
    drop = a_end + 24  # leaves Part A, crosses in the gap between the boxes, lands on a sample step
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" font-family="Arial, Helvetica, sans-serif">',
           '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
           f'<path d="M2 1L8 5L2 9" fill="none" stroke="#5F5E5A" stroke-width="1.5"/></marker></defs>',
           f'<rect width="{width}" height="{height}" fill="#FFFFFF"/>',
           text(width - 16, 24, "ENVIRONMENT", 10.5, anchor="end", weight=600)]
    out += [text(width - 16, 40 + 14 * i, s, 10.5, "#5F5E5A", "end") for i, s in enumerate(spec["environment"])]
    out.append(f'<rect x="16" y="12" width="{a_end - 4}" height="{a_box_h}" rx="10" fill="none" stroke="{GRAY}" stroke-dasharray="5 4"/>')
    out.append(text(28, 32, spec["a_title"], 11.5, weight=600))
    out += row(spec["a"], 28, 44, 1)
    # comparison arrow: from the last reference node, down onto a sample measurement
    start_y = 73
    out.append(line(f"M {a_end} {start_y} L {drop} {start_y} L {drop} {b_top - 8} L {mid} {b_top - 8} L {mid} {node_y - 3}",
                    dash="5 4"))
    out += [text(drop + 14, 92 + 16 * i, s, 11, "#5F5E5A") for i, s in enumerate(spec["compare"])]
    out.append(f'<rect x="16" y="{b_top}" width="{width - 32}" height="{loop_y - b_top + 30}" rx="10" fill="none" stroke="{BLUE}" stroke-dasharray="6 4"/>')
    out.append(text(28, b_top + 20, spec["b_title"], 11.5, "#0C447C", weight=600))
    out += row(spec["b"], 28, node_y, n_a + 1)
    last = 28 + (n_b - 1) * (NODE_W + GAP) + NODE_W / 2
    # runs below the setup lines, and returns left of the first node so it never crosses them
    out.append(line(f"M {last} {node_y + 58 if not spec['b'][-1][3] else node_y + 96} L {last} {loop_y} L 22 {loop_y} "
                    f"L 22 {node_y + 29} L 26 {node_y + 29}", BLUE))
    out.append(text(width / 2, loop_y + 18, spec["loop"], 11, "#0C447C", "middle"))
    x = 28
    for kind, label in spec["legend"].items():
        fill, edge, _ = COLOR[kind]
        out.append(f'<rect x="{x}" y="{height - 40}" width="14" height="14" rx="3" fill="{fill}" stroke="{edge}"/>')
        out.append(text(x + 22, height - 29, label, 11.5))
        x += 250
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
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "procedure.svg")
    target.write_text(svg, encoding="utf-8")
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-w", "2760", "-o", str(target.with_suffix(".png")), str(target)], check=True)
    print("built", target)
