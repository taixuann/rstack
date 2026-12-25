"""Engineering block diagram: boxes with black borders, one text size, grey for what is outside the
board, one-way arrows that run straight and meet each box at its middle. Content: block_diagram.yaml.
(Style after nguyenquanicd/VLSIT_ASIC_SOC_AI_SKILLS, vlsit-physical-block-diagram.)"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, HERE.parent, *(q / "scripts" for q in HERE.parents)) if p.exists()]
import fig  # noqa: E402

OUT, _ = fig.args()
CFG = fig.config(__file__)
T = fig.theme(CFG, HERE)
B, (W, H), ROWS, HIGH = T["block"], CFG["size"], CFG["rows"], CFG["box_height"]
o = []


def text(x, y, s, weight=400, fill=None):
    o.append(f'<text x="{x}" y="{y}" font-size="{B["size"]}" font-weight="{weight}" text-anchor="middle" fill="{fill or B["box"][2]}">{escape(s)}</text>')


for frame in CFG["frames"]:
    x, y, w, h = frame["box"]
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{B["box"][1]}" stroke-width="{B["frame_line"]}"/>')
    text(x + w / 2, y + h - 12, frame["name"], 700, B["box"][2])
for b in CFG["blocks"].values():
    fill, edge, ink = B["outside" if b.get("outside") else "box"]
    y = ROWS[b["row"]] - HIGH / 2
    o.append(f'<rect x="{b["x"]}" y="{y:g}" width="{b["width"]}" height="{HIGH}" fill="{fill}" stroke="{edge}" stroke-width="{B["line"]}"/>')
    for k, line in enumerate(b["lines"]):
        text(b["x"] + b["width"] / 2, y + HIGH / 2 + 6 + 21 * (k - (len(b["lines"]) - 1) / 2), line, fill=ink)
for a in CFG["arrows"]:
    start, end = CFG["blocks"][a["from"]], CFG["blocks"][a["to"]]
    y0, y1 = ROWS[start["row"]], ROWS[end["row"]]
    if y0 == y1:
        right = end["x"] > start["x"]
        d = f'M{start["x"] + start["width"] if right else start["x"]} {y0} H{end["x"] - 1 if right else end["x"] + end["width"] + 1}'
    else:
        d = f'M{a["drop"]} {y0 + HIGH // 2} V'
        under = end["x"] <= a["drop"] <= end["x"] + end["width"]
        d += f'{y1 - HIGH // 2 - 1}' if under else f'{y1} H{end["x"] - 1}'
    o.append(f'<path d="{d}" fill="none" stroke="{T["arrow"]}" stroke-width="{B["line"]}" marker-end="url(#a)"/>')
    if "label" in a:
        text(a["label_x"], y1 - 10, a["label"], fill=B["box"][2])

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="{T["font"]}">'
       '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
       f'<path d="M0 0L10 5L0 10z" fill="{T["arrow"]}"/></marker></defs><rect width="{W}" height="{H}" fill="#FFFFFF"/>'
       + "".join(o) + "</svg>")
fig.save(svg, OUT, CFG["name"], T, CFG, px=W * 2)
