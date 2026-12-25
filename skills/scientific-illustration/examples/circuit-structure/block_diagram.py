"""Engineering block diagram: white boxes with black borders, one text size, grey for what is outside
the board, one-way arrows that run straight and meet each box at its middle.
(Style rules after nguyenquanicd/VLSIT_ASIC_SOC_AI_SKILLS, vlsit-physical-block-diagram.)"""
import shutil
import subprocess
import sys
from pathlib import Path

W, H, SIZE = 1360, 340, 17
o, BOXES, WIRES = [], [], []


def text(x, y, s, weight=400, anchor="middle", fill="#000000"):
    o.append(f'<text x="{x}" y="{y}" font-size="{SIZE}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill}">{s}</text>')


def block(x, y, w, h, *lines, outside=False):
    """Box with its label in the middle; returns the box."""
    fill, edge, ink = ("#F5F5F5", "#666666", "#333333") if outside else ("#FFFFFF", "#000000", "#000000")
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{edge}" stroke-width="1.6"/>')
    for k, line in enumerate(lines):
        text(x + w / 2, y + h / 2 + 6 + 21 * (k - (len(lines) - 1) / 2), line, fill=ink)
    BOXES.append((x, y, w, h))
    return x, y, w, h


def frame(x, y, w, h, name):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="#000000" stroke-width="2.4"/>')
    text(x + w / 2, y + h - 12, name, 700)


def check_wires():
    """No wire may run through a box: walk each H/V segment and compare it with every box."""
    for d in WIRES:
        x = y = 0.0
        for part in d.replace("M", "M ").replace("H", "H ").replace("V", "V ").split():
            if part in "MHV":
                mode = part
                continue
            if mode == "M":
                x, mode = float(part), "Y"
                continue
            if mode == "Y":
                y = float(part)
                continue
            nx, ny = (float(part), y) if mode == "H" else (x, float(part))
            for bx, by, w, h in BOXES:
                inside_x = min(x, nx) < bx + w - 2 and max(x, nx) > bx + 2
                inside_y = min(y, ny) < by + h - 2 and max(y, ny) > by + 2
                assert not (inside_x and inside_y), f"wire {d} runs through the box at {bx},{by}"
            x, y = nx, ny


def arrow(d, label="", x=0, y=0):
    WIRES.append(d)
    o.append(f'<path d="{d}" fill="none" stroke="#000000" stroke-width="1.6" marker-end="url(#a)"/>')
    if label:
        text(x, y, label)


TOP, LOW = 100, 220  # the two row centres
frame(230, 30, 640, 280, "AD8232")
frame(960, 30, 170, 280, "Arduino Uno")
block(30, TOP - 30, 130, 60, "Electrodes", "RA, LA", outside=True)
block(30, LOW - 30, 130, 60, "Electrode", "RL", outside=True)
block(270, TOP - 30, 170, 60, "Instrument.", "amplifier")
block(500, TOP - 30, 130, 60, "Filter")
block(690, TOP - 30, 150, 60, "Output", "amplifier")
block(270, LOW - 30, 120, 60, "Right-leg", "drive")
block(590, LOW - 30, 160, 60, "Lead-off", "detection")
block(985, TOP - 30, 120, 60, "ADC")
block(985, LOW - 30, 120, 60, "Digital", "inputs")
block(1220, TOP - 30, 120, 60, "Computer", outside=True)

arrow(f"M160 {TOP} H269")
arrow(f"M440 {TOP} H499")
arrow(f"M630 {TOP} H689")
arrow(f"M840 {TOP} H984", "OUTPUT", 915, TOP - 10)
arrow(f"M1105 {TOP} H1219", "USB", 1175, TOP - 10)
arrow(f"M330 {TOP + 30} V{LOW - 31}")
arrow(f"M270 {LOW} H161")
arrow(f"M418 {TOP + 30} V{LOW} H589")
arrow(f"M750 {LOW} H984", "LO+, LO&#8722;", 915, LOW - 10)

check_wires()
out = Path(sys.argv[1] if len(sys.argv) > 1 else "renders")
out.mkdir(parents=True, exist_ok=True)
svg = out / "block-diagram.svg"
svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Arial, Helvetica, sans-serif">'
               '<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
               f'<path d="M0 0L10 5L0 10z" fill="#000000"/></marker></defs><rect width="{W}" height="{H}" fill="#FFFFFF"/>'
               + "".join(o) + "</svg>")
if shutil.which("rsvg-convert"):
    subprocess.run(["rsvg-convert", "-w", str(W * 2), "-o", str(svg.with_suffix(".png")), str(svg)], check=True)
print("built", svg)
