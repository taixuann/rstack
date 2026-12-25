# Chemical and crystal structures

Never draw atoms and bonds by hand: generate them from SMILES or a CIF, so valence and geometry are right, and say where the structure came from. Needs `rdkit` (molecules) and `ase` (lattices).

**2D skeletal formula first.** Use 3D only when shape or packing is the point.

| Form | For | Example |
|---|---|---|
| 2D skeletal | molecules, monomers, polymer repeat units | `examples/material-structure/skeletal.py` |
| 3D ball-and-stick | shape, conformation, contact with a surface | `examples/material-structure/ball_stick.py` |
| Lattice, surface | metals, oxides, carbons, 2D materials | `examples/material-structure/lattice.py` |

## Correct before it is drawn

A structure is drawn only after it passes a check against a source other than the one that typed it (`examples/material-structure/verify.py`; add each new structure to `structures.yaml`).

| Structure | Check |
|---|---|
| Molecule | InChIKey equals the database record (PubChem, or the CAS or ChEBI entry), with its ID written beside it |
| Polymer unit | taken apart at the linking bonds, it gives exactly the monomers, by InChIKey |
| Stereochemistry | the full InChIKey, stereo layer included |
| 3D | every bond length near the sum of covalent radii, no collisions |
| Lattice | lattice constant against a cited value, coordination number and neighbour distance |

`verify.py` also prints every bond: read it against the source. A structure with no database record (a proposed intermediate, a network polymer such as polydopamine) is labelled `proposed`, with the paper it comes from. Never present it as confirmed. A check that passes says the drawing matches the reference, not that the reference is the material in the lab.

## 2D skeletal: drawing settings (ACS Document 1996)

| Setting | Value |
|---|---|
| Bond length | 14.4 pt |
| Line width | 0.6 pt |
| Bold (wedge) width | 2.0 pt |
| Hash spacing | 2.5 pt |
| Margin width | 1.6 pt |
| Double-bond spacing | 18% of bond length |
| Chain angle | 120° |
| Atom labels, captions | Arial or Helvetica, 10 pt |

`rdMolDraw2D.DrawMoleculeACS1996` applies them. Place the figure at its true size or scale it as a whole; never stretch it. A target journal's own settings win.

## 2D skeletal: conventions (IUPAC Recommendations 2008, GR numbers)

- One bond length within a structure (GR-1.1); chains zigzag at 120° (GR-4.1); rings of up to eight atoms as regular polygons (GR-3.3.1).
- Main axis horizontal (GR-3.1.1); principal groups to the right (GR-3.1.2); an isolated six-ring has a vertical bond at its left (GR-3.4.2).
- Carbon unlabelled when bonded to two or more atoms (GR-2.1.2); hydrogens on labelled atoms written out (GR-2.1.1).
- Aromatic rings as Kekulé bonds; a circle or curve only to stress delocalisation (GR-6).
- Black; colour only for emphasis, in the caption's terms, never red against green (GR-0.5).
- Wedge and hash only for real stereochemistry; no dashed bonds for coordination (GR-1.7).
- Polymer: brackets across the two end bonds with `n` (common convention).

Source: Brecher, *Pure Appl. Chem.* 2008, 80, 277-410, <https://iupac.qmul.ac.uk/drawing/drawing.html>.

## 3D and lattices

- CPK colours with a legend; say what the coordinates are (computed conformer, CIF, ideal slab).
- A computed conformer is one possibility, not a measured structure. Capping atoms on a repeat unit are named in the caption.
- A structure that is not known (amorphous or evaporated carbon, a polymer film's packing) is labelled `illustrative`.
- Ball-and-stick does not show bond order: state it in 2D beside it when it matters.
