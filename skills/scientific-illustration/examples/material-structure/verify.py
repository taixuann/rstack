"""Check that every structure is the right one before it is drawn. Needs rdkit.

  python3 verify.py     check all, and print every bond for a human read

A molecule must have the InChIKey the database gives. A polymer unit, taken apart at its imide
bonds, must give back exactly its two monomers. Both compare connectivity and bond orders, so a
moved group or a wrong double bond fails.
"""
from pathlib import Path

import yaml
from rdkit import Chem

DATA = yaml.safe_load(Path(__file__).with_name("structures.yaml").read_text(encoding="utf-8"))
MOLECULES = {n: (m["smiles"], m["inchikey"]) for n, m in DATA["molecules"].items()}
POLYMERS = {n: (p["smiles"], set(p["monomers"])) for n, p in DATA["polymers"].items()}

def close_ends(unit):
    """Bond the two * neighbours to each other: a one-unit ring with the same bonds as the chain."""
    mol = Chem.RWMol(unit)
    ends = [a.GetIdx() for a in mol.GetAtoms() if not a.GetAtomicNum()]
    assert len(ends) == 2, "a repeat unit has two * ends"
    first, second = (mol.GetAtomWithIdx(i).GetNeighbors()[0].GetIdx() for i in ends)
    mol.AddBond(first, second, Chem.BondType.SINGLE)
    for i in sorted(ends, reverse=True):
        mol.RemoveAtom(i)
    Chem.SanitizeMol(mol)
    return mol


def fragments(mol):
    """Undo every imide condensation: cut both N-C bonds and put the anhydride oxygen back.
    Done on the Kekule form, because RDKit reads the imide ring as aromatic."""
    mol = Chem.RWMol(mol)
    Chem.Kekulize(mol, clearAromaticFlags=True)
    acyl = lambda c: c.GetSymbol() == "C" and any(
        b.GetBondType() == Chem.BondType.DOUBLE and b.GetOtherAtom(c).GetSymbol() == "O" for b in c.GetBonds())
    imides = []
    for n in mol.GetAtoms():
        carbons = [c.GetIdx() for c in n.GetNeighbors() if acyl(c)]
        if n.GetSymbol() == "N" and len(carbons) == 2:
            imides.append((n.GetIdx(), *carbons))
    for n, c1, c2 in imides:
        mol.RemoveBond(n, c1)
        mol.RemoveBond(n, c2)
        o = mol.AddAtom(Chem.Atom("O"))
        mol.AddBond(c1, o, Chem.BondType.SINGLE)
        mol.AddBond(c2, o, Chem.BondType.SINGLE)
        atom = mol.GetAtomWithIdx(n)
        atom.SetNoImplicit(False)
        atom.SetNumExplicitHs(0)
    Chem.SanitizeMol(mol)
    return Chem.GetMolFrags(mol, asMols=True)


def checked(name):
    """The molecule for a name, or an AssertionError. The drawing scripts use only this."""
    if name in MOLECULES:
        smiles, key = MOLECULES[name]
        mol = Chem.MolFromSmiles(smiles)
        assert mol, f"{name}: impossible valence"
        got = Chem.MolToInchiKey(mol)
        assert got == key, f"{name}: InChIKey {got}, database says {key}"
        return mol
    smiles, keys = POLYMERS[name]
    mol = Chem.MolFromSmiles(smiles)
    assert mol, f"{name}: impossible valence"
    got = {Chem.MolToInchiKey(f) for f in fragments(close_ends(mol))}
    assert got == keys, f"{name}: taking the unit apart gives {sorted(got)}, not its monomers"
    return mol


if __name__ == "__main__":
    order = {Chem.BondType.SINGLE: "-", Chem.BondType.DOUBLE: "=", Chem.BondType.TRIPLE: "#"}
    for name in [*MOLECULES, *POLYMERS]:
        mol = Chem.Mol(checked(name))
        Chem.Kekulize(mol, clearAromaticFlags=True)
        label = lambda a: (a.GetSymbol() if a.GetAtomicNum() else "*") + str(a.GetIdx() + 1)
        bonds = [label(b.GetBeginAtom()) + order[b.GetBondType()] + label(b.GetEndAtom()) for b in mol.GetBonds()]
        print(f"ok {name}: {len(bonds)} bonds\n  " + " ".join(bonds))

    # self-test: moving or changing a group must be rejected
    if "polyimide-pmda-oda" in POLYMERS:
        right = POLYMERS["polyimide-pmda-oda"]
        for wrong in (right[0].replace("Oc5ccc(*)cc5", "Oc5cccc(*)c5"), right[0].replace("Oc5ccc", "Cc5ccc")):
            POLYMERS["polyimide-pmda-oda"] = (wrong, right[1])
            try:
                checked("polyimide-pmda-oda")
            except AssertionError:
                continue
            raise SystemExit(f"the check accepted a wrong structure: {wrong}")
        POLYMERS["polyimide-pmda-oda"] = right
        print("self-test ok: wrong structures are rejected")
