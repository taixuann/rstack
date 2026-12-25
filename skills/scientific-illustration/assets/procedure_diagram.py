#!/usr/bin/env python3
"""Procedure diagram: one Pre -> Main -> Post for the whole procedure.

  procedure_diagram.py [out]     content: procedure_diagram.yaml (copy both: fig.py new)

A step is (title, detail, kind, setup, data): kind is mount | measure | finish; setup is up to two
lines of representative settings under the node; data names what the step saves ("" for none);
a name starting "check:" is check data (hollow star), any other is measurement data (filled star).
"""
import sys
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, *(q / "scripts" for q in [HERE, *HERE.parents])) if p.exists()]
import fig  # noqa: E402

SPEC = fig.config(__file__)
T = fig.theme(SPEC, HERE)
L = T["logic"]
for part in ("pre", "main", "post"):
    SPEC[part] = [tuple(step[k] for k in ("title", "detail", "kind", "setup", "data")) for step in SPEC[part]]
COLOR = {k: tuple(L[k]) for k in ("mount", "measure", "finish")}
GRAY, BLUE, NODE_W, GAP = L["grey"], L["loop"], L["node_width"], L["gap"]


def text(x, y, s, size=11, fill=L["text"], anchor="start", weight=400):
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
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" font-family="{T["font"]}">',
           '<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
           f'<path d="M2 1L8 5L2 9" fill="none" stroke="{L["note"]}" stroke-width="1.5"/></marker></defs>',
           f'<rect width="{width}" height="{height}" fill="#FFFFFF"/>',
           text(width - 16, 24, "ENVIRONMENT", 10.5, anchor="end", weight=600)]
    out += [text(width - 16, 40 + 14 * i, s, 10.5, L["note"], "end") for i, s in enumerate(spec["environment"])]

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
            out += [text(cx, y + 80 + 13 * j, t, 9.5, L["note"], "middle") for j, t in enumerate(setup[:2])]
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
        out.append(text(width / 2, loop_y + 18, spec["loop"], 11, L["loop_text"], "middle"))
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
                      text(16, 18, "Before step 1: " + spec["gate"], 12, L["warn"], weight=600),
                      '<g transform="translate(0,24)">'] + body + ["</g>"]
    return "\n".join(out + ["</svg>"])


if __name__ == "__main__":
    svg = build(SPEC)
    ElementTree.fromstring(svg)  # fails on broken XML
    saved = sum(bool(step[4]) for part in ("pre", "main", "post") for step in SPEC[part])
    assert svg.count("\u2605") + svg.count("\u2606") == saved + 2, "one star per data step, plus two in the legend"
    out, _ = fig.args()
    target = out if out.suffix == ".svg" else out / "procedure.svg"
    fig.save(svg, target.parent, target.stem, T, SPEC, px=2760)
