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
import fig  # noqa: E402

out, _ = fig.args()
CFG = fig.config(__file__)
EL, CELL, SURF = CFG["element"], CFG["cell"], CFG["surface"]

assert CFG["structure"] == "fcc", "this script builds face-centred cubic lattices"
crystal = bulk(EL, "fcc", cubic=True)
a = crystal.cell[0, 0]
assert abs(a - CFG["a_reference"]) < 0.02, f"lattice constant {a:.3f} differs from the reference {CFG['a_reference']}"
periodic = crystal.repeat(3)
near = periodic.get_distances(0, range(1, len(periodic)), mic=True)
assert sum(np.isclose(near, a / np.sqrt(2))) == 12 and near.min() > a / np.sqrt(2) - 0.01, "not face-centred cubic"
frac = [(x, y, z) for x, y, z in product((0, 0.5, 1), repeat=3) if (x * 2 + y * 2 + z * 2) % 2 == 0]  # fcc sites
corners = np.array(list(product((0, 1), repeat=3))) * a
edges = [(i, j) for i in range(8) for j in range(i + 1, 8) if np.isclose(np.linalg.norm(corners[i] - corners[j]), a)]
both = rotate(np.vstack([np.array(frac) * a, corners]), *CELL["view"])
atoms, box = both[:len(frac)], both[len(frac):]
body = scene([EL] * len(atoms), atoms, lines=[(box[i], box[j]) for i, j in edges], scale=CELL["scale"], x0=190, y0=190, radius=CELL["atom_radius"])
body += [text(190, 360, CELL["title"], 13, 600), text(190, 380, f"a = {a:.2f} \u00c5")]

slab = fcc111(EL, size=tuple(SURF["size"]), vacuum=4, orthogonal=True)
pos = rotate(slab.positions, *SURF["view"])
body += scene([EL] * len(pos), pos, scale=SURF["scale"], x0=600, y0=190, radius=SURF["atom_radius"])
body += [text(600, 360, SURF["title"], 13, 600)]
body += legend(390, 420, [EL])
save(out / f"{CFG['name']}.svg", 820, 450, body, CFG)
