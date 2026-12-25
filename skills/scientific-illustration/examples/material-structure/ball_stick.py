"""3D ball-and-stick of a molecule. Coordinates are computed from SMILES (one low-energy
conformer by MMFF, not a measured structure). Needs rdkit and numpy.

  python3 ball_stick.py [out]
"""
import sys
from pathlib import Path

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem

from balls import legend, rotate, save, scene, text
from verify import checked

# 3D name -> (checked structure, title); a polymer unit is capped with H at both ends
SHOWN = {"dopamine": ("dopamine", "Dopamine"), "polyimide-unit": ("polyimide-pmda-oda", "PMDA-ODA repeat unit, capped with H")}


def capped(name):
    mol = Chem.RWMol(checked(name))
    for atom in mol.GetAtoms():
        if not atom.GetAtomicNum():
            atom.SetAtomicNum(1)  # the chain end becomes the capping H
    Chem.SanitizeMol(mol)
    return mol


def check_geometry(mol, xyz):
    """Bonded atoms near the sum of their covalent radii; atoms three or more bonds apart do not collide."""
    table, apart = Chem.GetPeriodicTable(), Chem.GetDistanceMatrix(mol)
    for i, a in enumerate(mol.GetAtoms()):
        for j in range(i + 1, mol.GetNumAtoms()):
            d = np.linalg.norm(xyz[i] - xyz[j])
            if apart[i][j] == 1:
                expect = table.GetRcovalent(a.GetAtomicNum()) + table.GetRcovalent(mol.GetAtomWithIdx(j).GetAtomicNum())
                assert 0.75 < d / expect < 1.2, f"bond {i + 1}-{j + 1} is {d:.2f} A, expected about {expect:.2f}"
            elif apart[i][j] > 2:
                assert d > 1.5, f"atoms {i + 1} and {j + 1} collide ({d:.2f} A)"


out = Path(sys.argv[1] if len(sys.argv) > 1 else "renders")
out.mkdir(parents=True, exist_ok=True)
for name, (source, title) in SHOWN.items():
    mol = Chem.AddHs(capped(source))
    assert AllChem.EmbedMolecule(mol, randomSeed=7) == 0, "no 3D coordinates"
    AllChem.MMFFOptimizeMolecule(mol, maxIters=2000)
    xyz = mol.GetConformer().GetPositions()
    check_geometry(mol, xyz)
    xyz = xyz - xyz.mean(axis=0)
    xyz = rotate(xyz @ np.linalg.svd(xyz)[2].T, -25, 10)  # widest plane faces the viewer, then tilt
    symbols = [a.GetSymbol() for a in mol.GetAtoms()]
    bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx()) for b in mol.GetBonds()]
    span = np.ptp(xyz, axis=0)
    w, h = int(span[0] * 44 + 120), int(span[1] * 44 + 170)
    body = scene(symbols, xyz, bonds, x0=w / 2, y0=h / 2 - 20)
    used = [s for s in ("C", "N", "O", "H") if s in symbols]
    body += [text(w / 2, h - 50, title, 13, 600)] + legend(w / 2 - 28 * len(used) + 10, h - 22, used)
    save(out / f"{name}-3d.svg", w, h, body)
