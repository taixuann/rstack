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

Input to output, as for a device.

| Type | Examples |
|---|---|
| Static | transfer curve, noise margin, sneak current, read margin, static power |
| Dynamic | delay, frequency response, oscillation, spiking |

Conditions to vary: the input (amplitude, frequency, load), the circuit (array size, component sizes), the environment (temperature, supply voltage, noise).

## Architecture, system and application

Named and parked. Add their categories when a project reaches them.

## CV, CA and EIS: what each one gives

> **One-line mental model:** **`CV`** shows *where* reactions happen & *how* current scales · **`CA`** shows *how much charge* moves at one bias & *how fast* it decays · **`EIS`** *separates* bulk, interface, and diffusion by frequency *without* driving a large reaction.

| Technique | Stimulus & Mode | Distinct Properties Extracted | Key Symbols & Equations | Blind Spot *(Needs Partner)* |
|---|---|---|---|---|
| **CV** *(Cyclic Voltammetry)* | Swept potential `V(t)` at scan rate `v` *(large signal, dynamic)* | • **Redox energetics** (onset, formal potential)<br>• **Reversibility / kinetics**<br>• **Mechanism** (*surface/capacitive* vs. *diffusion*)<br>• **Permeability / blocking %** *(w/ redox probe)*<br>• **Charge capacity / ECSA** | `E_pa`, `E_pc`, `E⁰' = (E_pa+E_pc)/2`<br>`ΔE_p`, `I_pa/\|I_pc\|`<br>`I ∝ vᵇ` (`b ≈ 0.5` diff., `b ≈ 1` cap.)<br>Randles–Ševčík → `D`<br>`Q+`, `Q−`, `C_s`, `suppression %` | Cannot separate `R_s` vs. `R_ct` cleanly; mixes capacitive + faradaic current at one rate |
| **CA** *(Chronoamperometry)* | Constant bias step `V = const.` vs. time `t` | • **Charge & charge density** (*dose metric*)<br>• **Equivalent moles reacted**<br>• **Diffusion kinetics** (`D` or `C`)<br>• **Steady-state leakage & relaxation timescale `τ`** | `Q_raw = ∫ I dt`, `Q_corr = ∫ (I − I_ss) dt`<br>`q = Q/A` (µC/cm²), `n_eq = Q/(nF)`<br>Cottrell: `I = k_C t⁻¹/² + I_ss` → `D`<br>`I_0`, `I_ss`, `τ` | Does **not** prove *which* reaction carried the charge (protonation vs. oxidation vs. side reaction) |
| **EIS** *(Impedance Spectroscopy)* | Tiny AC sine `E_ac` (`~5–10 mV`) across frequency `f` *(linear, near-equilibrium)* | • **Separated resistances** (bulk vs. interface vs. film)<br>• **Interfacial capacitance & roughness/heterogeneity**<br>• **Ion diffusion impedance & regime**<br>• **Exchange current / rate constant**<br>• **Characteristic relaxation timescale** | `R_s`, **`R_ct`**, `R_f`<br>`C_dl`, CPE (`Q`, **`n`**), `C_eff`<br>Warburg (`A_W` / `σ_W`, **`γ`**) → `D`<br>`i₀ = RT/(nFR_ct)`, `k⁰`<br>`\|Z\|_lf`, `φ_max`, `f_apex` (`τ = 1/2πf`) | Model-dependent (ECM ambiguity); cannot tell *chemical* cause of `R_ct` jump (protonation vs. densification) |

*(Other EC techniques to slot in later if needed: **`OCP`** resting potential / drift · **`LSV/Tafel`** onset & overpotential / slope `α, i₀` · **`DPV/SWV`** trace-level redox peak resolution · **`GCD`** charge/discharge capacitance & Coulombic efficiency.)*
