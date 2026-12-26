# Structure

What the processing formed. Chemical structure is identity and connections: change it and you changed the chemistry. Physical structure is form, order and size: same chemistry, different packing or thickness.

Basic checks come first. Use an advanced one only for a named question. The tiers are a draft for the user to correct.

## Material

| Group | Part | What it covers | Basic | Advanced |
|---|---|---|---|---|
| Chemical | Composition and identity | elements, ratios, functional groups, oxidation or protonation state, isotopes | FTIR, Raman | XPS, ToF-SIMS, NMR (needs enough bulk material) |
| Chemical | Bonding and interactions | covalent, ionic, aromatic; hydrogen bond, stacking, ion pair | FTIR, Raman | SERS, XPS, NMR |
| Chemical | Electronic and steric effects | inductive and resonance effects, charge, crowding and access | UV-Vis, CV potential shift | XPS binding energy, NMR |
| Physical | Order and crystallinity | amorphous to single crystal, spacing, orientation | XRD | grazing-incidence XRD, TEM |
| Physical | Defects and porosity | vacancies, grain boundaries, pores, pinholes, cracks | optical microscopy, redox-probe CV | SEM, TEM, BET |
| Physical | Dimensions and surface | thickness, step height, roughness, grain size, density | optical microscopy, AFM, profilometry | ellipsometry, SEM cross-section |
| Energy | Levels and traps | HOMO and LUMO, band edges, gap, work function, traps | UV-Vis Tauc plot, CV onset | UPS, KPFM |

## Device

Ask where, then which type. An interface is a place, not a type: it has chemical, physical and energy sides. An electrolyte, air gap or gate counts as a layer.

| Where | Chemical | Physical | Energy |
|---|---|---|---|
| Each layer | composition, oxidation or protonation state, impurities | thickness, order, pores, defects | energy levels, work function, traps |
| Each interface | bonds, surface groups, oxide, diffusion | roughness, pinholes, contact | alignment, barrier, dipole, band bending |
| Whole device | | stack order, symmetry, measured area, layout, terminals, encapsulation | |

| Check | Basic | Advanced |
|---|---|---|
| Stack and geometry | fabrication log, optical microscopy, AFM step height | cross-section SEM or TEM, area and thickness series |
| Interfaces | AFM before the top contact | TEM with EDS or EELS, XPS |
| Energy | levels from literature, UV-Vis or CV (not a work function measurement) | UPS, KPFM |

## Circuit

A circuit has a logical side and a physical side. Chemistry and energy levels stay inside the devices.

Software is not a third side. For a programmable component, the program (firmware, capture script) and the data format are logical; the chip, converter, port and cable are physical; how the program behaves when it runs is a property. The least code the circuit needs to give a number belongs here. Processing across many devices, wireless links and data services belongs to the architecture level.

| Where | Logical | Physical |
|---|---|---|
| Each component | which one, its value or size; the program, if it runs one | variation, position; the chip that runs the program |
| Each connection | netlist, feedback; data format and rate | line resistance, parasitic capacitance, contacts, cable |
| Whole circuit | architecture, array size, read scheme | area, layout, heat, package |

Check: simulate, lay out, check the layout, then simulate again with the wiring effects.

Many tools see more than one part: Raman shows bonds and disorder; TEM with EDS shows shape and composition.
