# Characterization

The measurement that shows structure or properties. A method is not a type of structure or property: pick the property first (`structure.md`, `properties.md`), then the method.

## Table

One per characterization question:

`Technique | Target info | Raw -> Processing | Analysis / Model | Verification | Comparison (Int / Ext) | Time | Cost | Priority`

`Time` and `Cost` are relative (`low`, `med`, `high`); exact hours and fees stay `TODO: unknown` until confirmed. Priority by default: low time and cost is P1 (every sample), medium is P2 (samples that pass P1), high is P3 (representative samples and mechanism checks). If the question depends on a costlier technique, rank it higher and write why.

## Custom techniques

A setup you build or adapt yourself. Before its numbers count:

| Check | What to write down |
|---|---|
| Known reference | the part or signal with a known value it was tested on, and the result (goes in `Verification`) |
| Same across samples | settings, wiring and code version used for every sample in one comparison |
| Change | a changed setup is characterization tuning: check it again, and do not compare across versions without saying so |

Write `(custom)` after the name in the `Technique` column.

## CV, CA and EIS: what each one gives

> **One-line mental model:** **`CV`** shows *where* reactions happen & *how* current scales · **`CA`** shows *how much charge* moves at one bias & *how fast* it decays · **`EIS`** *separates* bulk, interface, and diffusion by frequency *without* driving a large reaction.

| Technique | Stimulus & Mode | Distinct Properties Extracted | Key Symbols & Equations | Blind Spot *(Needs Partner)* |
|---|---|---|---|---|
| **CV** *(Cyclic Voltammetry)* | Swept potential `V(t)` at scan rate `v` *(large signal, dynamic)* | • **Redox energetics** (onset, formal potential)<br>• **Reversibility / kinetics**<br>• **Mechanism** (*surface/capacitive* vs. *diffusion*)<br>• **Permeability / blocking %** *(w/ redox probe)*<br>• **Charge capacity / ECSA** | `E_pa`, `E_pc`, `E⁰' = (E_pa+E_pc)/2`<br>`ΔE_p`, `I_pa/\|I_pc\|`<br>`I ∝ vᵇ` (`b ≈ 0.5` diff., `b ≈ 1` cap.)<br>Randles–Ševčík → `D`<br>`Q+`, `Q−`, `C_s`, `suppression %` | Cannot separate `R_s` vs. `R_ct` cleanly; mixes capacitive + faradaic current at one rate |
| **CA** *(Chronoamperometry)* | Constant bias step `V = const.` vs. time `t` | • **Charge & charge density** (*dose metric*)<br>• **Equivalent moles reacted**<br>• **Diffusion kinetics** (`D` or `C`)<br>• **Steady-state leakage & relaxation timescale `τ`** | `Q_raw = ∫ I dt`, `Q_corr = ∫ (I − I_ss) dt`<br>`q = Q/A` (µC/cm²), `n_eq = Q/(nF)`<br>Cottrell: `I = k_C t⁻¹/² + I_ss` → `D`<br>`I_0`, `I_ss`, `τ` | Does **not** prove *which* reaction carried the charge (protonation vs. oxidation vs. side reaction) |
| **EIS** *(Impedance Spectroscopy)* | Tiny AC sine `E_ac` (`~5–10 mV`) across frequency `f` *(linear, near-equilibrium)* | • **Separated resistances** (bulk vs. interface vs. film)<br>• **Interfacial capacitance & roughness/heterogeneity**<br>• **Ion diffusion impedance & regime**<br>• **Exchange current / rate constant**<br>• **Characteristic relaxation timescale** | `R_s`, **`R_ct`**, `R_f`<br>`C_dl`, CPE (`Q`, **`n`**), `C_eff`<br>Warburg (`A_W` / `σ_W`, **`γ`**) → `D`<br>`i₀ = RT/(nFR_ct)`, `k⁰`<br>`\|Z\|_lf`, `φ_max`, `f_apex` (`τ = 1/2πf`) | Model-dependent (ECM ambiguity); cannot tell *chemical* cause of `R_ct` jump (protonation vs. densification) |

*(Other EC techniques to slot in later if needed: **`OCP`** resting potential / drift · **`LSV/Tafel`** onset & overpotential / slope `α, i₀` · **`DPV/SWV`** trace-level redox peak resolution · **`GCD`** charge/discharge capacitance & Coulombic efficiency.)*
