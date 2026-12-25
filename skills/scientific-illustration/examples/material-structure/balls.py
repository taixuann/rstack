"""Ball-and-stick drawing of 3D coordinates as SVG: back-to-front, one light, CPK colours."""
import shutil
import subprocess

import numpy as np

CPK = {"H": "#E8E8E8", "C": "#505860", "N": "#2F5FD0", "O": "#D93A3A", "Cu": "#C87B45"}
RADIUS = {"H": 0.22, "C": 0.34, "N": 0.33, "O": 0.32, "Cu": 0.62}


def rotate(points, ax, ay):
    ax, ay = np.radians(ax), np.radians(ay)
    rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
    ry = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
    return (points - points.mean(axis=0)) @ (rx @ ry).T


def mix(colour, other, t):
    a, b = (np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)]) for c in (colour, other))
    return "#%02X%02X%02X" % tuple((a * (1 - t) + b * t).round().astype(int))


def scene(symbols, xyz, bonds=(), lines=(), scale=44, x0=0.0, y0=0.0, radius=1.0):
    """SVG elements for atoms at (x0, y0); xyz in angstrom, already rotated; z towards the viewer."""
    project = lambda p: (x0 + p[0] * scale, y0 - p[1] * scale)
    items = []
    for a, b in bonds:
        (x1, y1), (x2, y2) = project(xyz[a]), project(xyz[b])
        items.append((min(xyz[a][2], xyz[b][2]) - 0.01, f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                      f'stroke="#9AA3AE" stroke-width="{0.13 * scale:.1f}" stroke-linecap="round"/>'))
    for s, p in zip(symbols, xyz):
        x, y = project(p)
        items.append((p[2], f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{RADIUS[s] * scale * radius:.1f}" fill="url(#{s})" '
                      f'stroke="{mix(CPK[s], "#000000", 0.45)}" stroke-width="1"/>'))
    cell = [f'<line x1="{project(a)[0]:.1f}" y1="{project(a)[1]:.1f}" x2="{project(b)[0]:.1f}" y2="{project(b)[1]:.1f}" '
            'stroke="#6B7280" stroke-width="1" stroke-dasharray="5 4"/>' for a, b in lines]
    return cell + [s for _, s in sorted(items, key=lambda i: i[0])]


def text(x, y, s, size=13, weight=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="middle" fill="#1F2937">{s}</text>'


def legend(x, y, symbols):
    out = []
    for i, s in enumerate(symbols):
        out += [f'<circle cx="{x + i * 56}" cy="{y}" r="7" fill="url(#{s})" stroke="{mix(CPK[s], "#000000", 0.45)}"/>',
                text(x + i * 56 + 20, y + 4, s, 12)]
    return out


def save(path, w, h, body):
    defs = "".join(f'<radialGradient id="{s}" cx="35%" cy="32%" r="70%"><stop offset="0" stop-color="{mix(c, "#FFFFFF", 0.55)}"/>'
                   f'<stop offset="1" stop-color="{c}"/></radialGradient>' for s, c in CPK.items())
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
                    f'font-family="Arial, Helvetica, sans-serif"><defs>{defs}</defs><rect width="100%" height="100%" fill="#FFFFFF"/>'
                    + "".join(body) + "</svg>")
    if shutil.which("rsvg-convert"):
        subprocess.run(["rsvg-convert", "-z", "2", "-o", str(path.with_suffix(".png")), str(path)], check=True)
    print("built", path)
