"""Circuit schematic with standard symbols (IEC resistors). Content: equivalent_circuit.yaml.
A model circuit, not a measurement: values come from a fit, never typed here. Needs schemdraw."""
import sys
from pathlib import Path

import schemdraw
import schemdraw.elements as elm

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, HERE.parent, *(q / "scripts" for q in HERE.parents)) if p.exists()]
import fig  # noqa: E402

OUT, _ = fig.args()
CFG = fig.config(__file__)
T = fig.theme(CFG, HERE)
schemdraw.use("svg")
elm.style(elm.STYLE_IEC)
with schemdraw.Drawing(show=False) as d:
    d.config(unit=2.4, fontsize=13, font=T["font"].split(",")[0], color=T["block"]["box"][2], bgcolor="white", margin=0.3)
    d += elm.Dot(open=True).label(CFG["terminals"][0], "left")
    d += elm.Line().right(0.6)
    d += elm.Resistor().right().label(CFG["series"])
    d += elm.Dot()
    d.push()
    d += elm.Line().up(0.9)
    d += elm.Resistor().right().label(CFG["parallel_top"])
    d += elm.Line().down(0.9)
    d.pop()
    d += elm.Line().down(0.9)
    d += elm.CPE().right().label(CFG["parallel_bottom"], "bottom")
    d += elm.Line().up(0.9)
    d += elm.Dot()
    d += elm.Line().right(0.6)
    d += elm.Dot(open=True).label(CFG["terminals"][1], "right")
OUT.mkdir(parents=True, exist_ok=True)
svg = OUT / f'{CFG["name"]}.svg'
d.save(str(svg))
fig.save(svg.read_text(), OUT, CFG["name"], T, {**CFG, "target_width_mm": 90}, zoom=3, extra=["-b", "white"])
