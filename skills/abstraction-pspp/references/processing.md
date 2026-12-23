# Processing

What you change before testing. Three stages; pre and post are optional. A stage is listed only when changing it would change the structure or the properties. Weighing, buffers, rinsing and drying belong to the procedure unless one of them is the thing being changed.

For each stage ask: target (thickness, geometry), knob, how it is checked, spread between samples, what is still unknown.

## Pre-processing: what the sample needs before the main step

| Family | Examples | Status |
|---|---|---|
| Patterning | lithography, shadow mask, lift-off; bottom electrode | the user's example |
| Surface preparation | cleaning, O2 or Ar plasma, UV-ozone, only when it is the variable | from the taxonomy |

## Main processing: what builds the material or the device

| | Wet (liquid) | Dry (vacuum, vapour, plasma) |
|---|---|---|
| Bottom-up (build from atoms or molecules) | electropolymerization (CV), spin or dip coating, sol-gel, chemical bath, hydrothermal, electroplating, self-assembly, immersion, drop-cast, blade, inkjet, spray, electrospinning, spray pyrolysis | ALD, CVD, e-beam or thermal evaporation, sputtering, MBE, PLD |
| Top-down (remove or shape bulk) | wet etching, stripping and lift-off, liquid-phase exfoliation | RIE or ICP etching, FIB milling, mechanical or laser shaping |

Nanoelectronic devices are mostly bottom-up.

Practical trade-off (user's note): electropolymerization is good for electroactive organics at room temperature and gives a live CV check, but struggles in very narrow or steep edges. ALD or CVD coat narrow edges evenly; e-beam or thermal evaporation gives directional metals and carbon.

## Post-processing: what changes it afterwards

| Family | Examples |
|---|---|
| Doping or protonation | chronoamperometry, immersion in acid (wet); ion implant, gas (dry) |
| Annealing | vacuum oven, hotplate, rapid thermal annealing |
| Encapsulation or passivation | PDMS, parylene, epoxy, ALD cap |
| Transfer and bonding | 2D material transfer, stamping, wire bonding |
| Electrical conditioning | forming, wake-up, burn-in |
| Special drying | supercritical drying for porous or MEMS parts |

Patterning can sit in any stage: bottom electrode (pre), channel or feature (main), top contact (post).

The user works in electrochemistry. Treat other families as things to learn or ask about, not as known.
