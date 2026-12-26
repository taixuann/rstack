# Properties

How the system responds when you push it with voltage, current, light, force or heat, at a given frequency, time, temperature, size or pH. The mechanism lives here and is tested here. Each category is also a topic to understand.

Pick the category the question needs. The tiers are a draft for the user to correct.

## Material

| Category | What it covers | Basic | Advanced |
|---|---|---|---|
| Electrochemical | redox reactions, charge transfer, blocking | CV, chronoamperometry, EIS | EQCM, SECM, scan-rate and frequency analysis |
| Ionic | movement of ions and protons: conductivity, activation energy, transference | EIS | temperature and humidity series, D2O isotope effect |
| Electrical | movement of electrons: conductivity, mobility, permittivity, insulation | I-V, four-point probe | temperature-dependent I-V, Hall, C-V |
| Optical | interaction with light: absorption, transmission, emission, refractive index | UV-Vis | ellipsometry, photoluminescence |
| Mechanical | response to force: stiffness, hardness, adhesion | scratch or tape test | nanoindentation, AFM force curves |
| Thermal | response to heat: stability, heat capacity, conduction | repeat at set temperatures | TGA, DSC |
| Magnetic | response to a magnetic field; only when the question needs it | none by default | VSM, SQUID |
| Chemical stability | degradation in its environment: swelling, dissolution, oxidation | soak and re-measure | controlled-atmosphere and long-time series |

## Device

A device turns an input into an output (voltage to current, light to electricity, motion to electricity, substance to signal). Properties are how the output follows the input.

| Type | Question it answers | Examples |
|---|---|---|
| Static | What output when the input is held, or changed slowly? | I-V, transfer and output curves, J-V and quantum efficiency, calibration curve |
| Dynamic | How does the output change with time or frequency, and does it remember earlier inputs? | switching and relaxation, response and recovery, frequency response, drift, bias stress |

A slow sweep with hysteresis is quasi-static: record the sweep rate. A pulse is a way of applying the input, not a third type.

Name a measurement method (pulses, impedance, C-V) only when it is used; a method is not a type of property. Optical, mechanical or other responses count only when the device's job needs them.

Mechanism is why the structure gives this response: at least two rivals. To separate them, change conditions, only those the question needs. These are conditions, not properties.

| What you change | Examples |
|---|---|
| The input | amplitude, speed or frequency, pulse width, load |
| The sample | area, thickness |
| The environment | temperature, humidity, isotope |

Electrical tools for a memory or switching device: I-V sweeps and conduction fits (ohmic, SCLC, Poole-Frenkel, Schottky, Fowler-Nordheim); pulses on a scope.

## Circuit

Input to output, as for a device. Read it for the whole circuit, then for each component and connection in `structure.md`, so a bad output can be traced to one of them.

| Where | Examples |
|---|---|
| Each component | gain and frequency response, offset, noise; for a program, the sampling rate reached, jitter, latency |
| Each connection | resistance, contact stability, added noise; for data, lost or broken samples |
| Whole circuit | the input-to-output types below |

| Type | Examples |
|---|---|
| Static | transfer curve, noise margin, sneak current, read margin, static power |
| Dynamic | delay, frequency response, oscillation, spiking |

Conditions to vary: the input (amplitude, frequency, load), the circuit (array size, component sizes), the environment (temperature, supply voltage, noise).

## Architecture, system and application

Named and parked. Add their categories when a project reaches them.
