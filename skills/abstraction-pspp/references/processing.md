# Processing

What you change before testing. Three stages; pre and post are optional. A stage is listed only when changing it would change the structure or the properties. Cleaning, polishing, weighing, buffers, rinsing and drying belong to the procedure unless one of them is the thing being changed (SKILL.md, processing and procedure).

For each stage ask: target (thickness, geometry), knob, how it is checked, spread between samples, what is still unknown.

## Pre-processing: what you change on the surface or pattern before the main step

| Family | Examples |
|---|---|
| Patterning | lithography, shadow mask, lift-off; bottom electrode |
| Plasma treatment | O2 or Ar plasma, UV-ozone |
| Surface activation | creating or changing surface groups |

Substrate cleaning and polishing are procedure, unless one of them is what you are changing.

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
| Cross-linking | chemical, thermal or light |
| Annealing | vacuum oven, hotplate, rapid thermal annealing |
| Encapsulation or passivation | PDMS, parylene, epoxy, ALD cap |
| Transfer and bonding | 2D material transfer, stamping, wire bonding |
| Electrical conditioning | forming, wake-up, burn-in |
| Special drying | supercritical drying for porous or MEMS parts |

Patterning can sit in any stage: bottom electrode (pre), channel or feature (main), top contact (post).

The user works in electrochemistry. Treat other families as things to learn or ask about, not as known.

## Device

| Stage | What it covers | Procedure, not processing |
|---|---|---|
| Pre | electrode or channel pattern, plasma treatment, surface activation | cleaning, polishing |
| Main | depositing the active layer, contacts, gate or electrolyte | mounting, loading |
| Post | doping, protonation, cross-linking, annealing, encapsulation, electrical forming | drying, storage |

## Circuit

What the circuit must do is its job, so it belongs under performance, not processing.

| Stage | What it covers | Procedure, not processing |
|---|---|---|
| Pre | which devices and device model, chip or board | setting up the simulator |
| Main | topology, sizes or values, array size, layout, wiring or fabrication | simulation runs, layout rule checks, soldering |
| Post | trimming, calibration, programming or forming, packaging | functional test |
