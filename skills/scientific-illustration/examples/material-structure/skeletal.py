"""2D skeletal formulae in the ACS 1996 drawing style (bond 14.4 pt, line 0.6 pt, 120 degree chains).
The structure comes from SMILES, never drawn by hand. Needs rdkit.

  python3 skeletal.py [out]
"""
import shutil
import subprocess
import sys
from pathlib import Path

from rdkit import Chem
from rdkit.Chem import rdDepictor
from rdkit.Chem.Draw import rdMolDraw2D
from rdkit.Geometry import Point3D

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, HERE.parent, *(q / "scripts" for q in HERE.parents)) if p.exists()]
import fig  # noqa: E402
from verify import MOLECULES, POLYMERS, checked  # noqa: E402

def add_brackets(mol):
    """Repeat-unit brackets across the two end bonds, with n (RDKit draws them from a substance group)."""
    conf = mol.GetConformer()
    group = Chem.CreateMolSubstanceGroup(mol, "SRU")
    for atom in mol.GetAtoms():
        if atom.GetAtomicNum():
            group.AddAtomWithIdx(atom.GetIdx())
    for end in [a for a in mol.GetAtoms() if not a.GetAtomicNum()]:
        inner = end.GetNeighbors()[0]
        a, b = conf.GetAtomPosition(inner.GetIdx()), conf.GetAtomPosition(end.GetIdx())
        dx, dy = b.x - a.x, b.y - a.y
        length = (dx * dx + dy * dy) ** 0.5
        mx, my, px, py = (a.x + b.x) / 2, (a.y + b.y) / 2, -dy / length * 0.75, dx / length * 0.75
        ends = [(mx + px, my + py, 0.0), (mx - px, my - py, 0.0)]
        ends.sort(key=lambda q: -q[1])
        if a.x < b.x:  # the closing bracket opens towards the unit
            ends.reverse()
        group.AddBracket(tuple(Point3D(*q) for q in (ends[0], ends[1], (0.0, 0.0, 0.0))))
    group.SetProp("LABEL", "n")


def draw(name, out):
    polymer = name in POLYMERS
    mol = Chem.Mol(checked(name))  # fails if the structure is not the referenced one
    rdDepictor.SetPreferCoordGen(True)
    rdDepictor.Compute2DCoords(mol)
    rdDepictor.NormalizeDepiction(mol)  # main axis horizontal (IUPAC GR-3.1)
    rdDepictor.StraightenDepiction(mol)  # bonds on 30 degree steps
    if polymer:
        add_brackets(mol)
    drawer = rdMolDraw2D.MolDraw2DSVG(-1, -1)
    opts = drawer.drawOptions()
    opts.useBWAtomPalette()  # colour only to emphasise (IUPAC GR-0.5)
    for atom in mol.GetAtoms():
        if not atom.GetAtomicNum():
            atom.SetProp("atomLabel", "")
    rdMolDraw2D.DrawMoleculeACS1996(drawer, mol)
    drawer.FinishDrawing()
    svg = out / f"{name}.svg"
    svg.write_text(drawer.GetDrawingText())
    if shutil.which("rsvg-convert"):  # 600 dpi of the true size
        subprocess.run(["rsvg-convert", "-z", "8.333", "-b", "white", "-o", str(svg.with_suffix(".png")), str(svg)], check=True)
    print("built", svg)


if __name__ == "__main__":
    out, _ = fig.args()
    out.mkdir(parents=True, exist_ok=True)
    for name in [*MOLECULES, *POLYMERS]:
        draw(name, out)
