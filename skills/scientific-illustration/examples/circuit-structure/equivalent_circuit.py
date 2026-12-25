"""Circuit schematic with standard symbols (IEC resistors). Needs schemdraw and rsvg-convert.
A model circuit, not a measurement: values come from a fit, never typed here."""
import shutil
import subprocess
import sys
from pathlib import Path

import schemdraw
import schemdraw.elements as elm

out = Path(sys.argv[1] if len(sys.argv) > 1 else "renders")
out.mkdir(parents=True, exist_ok=True)
schemdraw.use("svg")
elm.style(elm.STYLE_IEC)
with schemdraw.Drawing(show=False) as d:
    d.config(unit=2.4, fontsize=13, font="Arial", bgcolor="white", margin=0.3)
    d += elm.Dot(open=True).label("electrode", "left")
    d += elm.Line().right(0.6)
    d += elm.Resistor().right().label("$R_s$")
    d += elm.Dot()
    d.push()
    d += elm.Line().up(0.9)
    d += elm.Resistor().right().label("$R_{ct}$")
    d += elm.Line().down(0.9)
    d.pop()
    d += elm.Line().down(0.9)
    d += elm.CPE().right().label("CPE", "bottom")
    d += elm.Line().up(0.9)
    d += elm.Dot()
    d += elm.Line().right(0.6)
    d += elm.Dot(open=True).label("body", "right")
svg = out / "equivalent-circuit.svg"
d.save(str(svg))
if shutil.which("rsvg-convert"):
    subprocess.run(["rsvg-convert", "-z", "3", "-b", "white", "-o", str(svg.with_suffix(".png")), str(svg)], check=True)
print("built", svg)
