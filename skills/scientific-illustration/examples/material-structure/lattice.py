"""Crystal structure: the unit cell and a surface slab, from ASE's tabulated lattice constant
(or read a CIF with ase.io.read). Needs ase and numpy.

  python3 lattice.py [out]

Say in the caption: the slab is ideal, not relaxed.
"""
import sys
from itertools import product
from pathlib import Path

import numpy as np
from ase.build import bulk, fcc111

from balls import legend, rotate, save, scene, text

out = Path(sys.argv[1] if len(sys.argv) > 1 else "renders")
out.mkdir(parents=True, exist_ok=True)

crystal = bulk("Cu", "fcc", cubic=True)
a = crystal.cell[0, 0]
assert abs(a - 3.615) < 0.02, "lattice constant differs from the handbook value for Cu"
periodic = crystal.repeat(3)
near = periodic.get_distances(0, range(1, len(periodic)), mic=True)
assert sum(np.isclose(near, a / np.sqrt(2))) == 12 and near.min() > a / np.sqrt(2) - 0.01, "not face-centred cubic"
frac = [(x, y, z) for x, y, z in product((0, 0.5, 1), repeat=3) if (x * 2 + y * 2 + z * 2) % 2 == 0]  # fcc sites
corners = np.array(list(product((0, 1), repeat=3))) * a
edges = [(i, j) for i in range(8) for j in range(i + 1, 8) if np.isclose(np.linalg.norm(corners[i] - corners[j]), a)]
both = rotate(np.vstack([np.array(frac) * a, corners]), 16, -24)
atoms, box = both[:len(frac)], both[len(frac):]
body = scene(["Cu"] * len(atoms), atoms, lines=[(box[i], box[j]) for i, j in edges], scale=56, x0=190, y0=190, radius=0.62)
body += [text(190, 360, "Unit cell, face-centred cubic", 13, 600), text(190, 380, f"a = {a:.2f} Å")]

slab = fcc111("Cu", size=(6, 4, 3), vacuum=4, orthogonal=True)
pos = rotate(slab.positions, -60, 0)
body += scene(["Cu"] * len(pos), pos, scale=26, x0=600, y0=190, radius=1.45)
body += [text(600, 360, "(111) surface, three layers", 13, 600)]
body += legend(390, 420, ["Cu"])
save(out / "copper.svg", 820, 450, body)
