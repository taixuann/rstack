# Electrical properties: the pathway

How a device goes from its first measurement to its analysis: the properties layer of PSPP, at the device level (level 2). A measurement only supplies data. The order is the same for every two-terminal device, whatever it is made of:

**DC I-V → classify → measure what that type needs → analyse.**

## 1. Measure DC I-V first

It is the static measurement and the representative characterization of the device level. Nothing else is measured or analysed before it.

A type depends on how it was measured, so fix these before measuring and keep them the same for every device compared. The project chooses the values:

| Fix | Why |
|---|---|
| voltage range and current limit | a junction that switches at one range may not at a smaller one |
| sweep order and rate | hysteresis depends on them |
| cycles per junction | under 3 a junction cannot be named; more show whether a behaviour is steady |
| junctions per device | the shares of a device rest on them |

## 2. Classify

Cycle, junction, device; a batch is compared, not typed: [classification.md](classification.md). How it is run on the DC files: [dc-iv/pre-analysis/identify.md](dc-iv/pre-analysis/identify.md).

**The user checks the types on the junction grid before anything goes on.** Steps 3 and 4 start from accepted types.

## 3. By type: what comes from DC, what to measure next

The next measurements are (proposed); the frame chooses which to run. A value marked * is a performance value (how well the device does its job) and is reported as such only when the frame's main layer asks that; the others are properties (how the current follows the voltage).

| Type | From the DC already taken | Measure next | Which gives |
|---|---|---|---|
| `MJ`, `MJ.R` | current or `J` at a read voltage; rectification ratio (`MJ.R`) | I-V across thickness and area; I-V against temperature | `beta`, `Ea`, conduction mechanism |
| `vmem.T` | `Vth`*, on/off ratio* | pulses | switching time*, turn-off time*, energy* |
| `vmem.G` | hysteresis ratio, on/off ratio* | pulses, pulse trains | turn-off time*, change with pulse number |
| `nvmem.T` | `Vth`*, reset voltage*, on/off ratio* | read against time; repeated cycling; pulses | retention*, endurance*, switching time*, energy* |
| `nvmem.G` | hysteresis ratio, on/off ratio* | pulse trains; read against time | conductance with pulse number, retention* |
| `Ohmic` | resistance | nothing | counted |
| `Noisy` | nothing | check the contact, measure DC again | a new type |
| `Unidentified` | nothing | more DC cycles | a steady behaviour, or it stays |
| `Short` | nothing | nothing | counted (yield) |

Computed by the script today: current at a read voltage, `Vth`, hysteresis ratio. Not yet: `J`, a rectification ratio table, on/off ratio, reset voltage, resistance, anything from pulses or time.

Each type keeps its own values: do not pool `vmem` with `nvmem`. Where a later measurement disagrees with DC on volatile or non-volatile, the later one decides (proposed); record both.

## 4. Analyse

After classification, the cycles of one type go through three operations ([../../SKILL.md](../../SKILL.md)). Extract and overlay apply to every analysed type; fit needs a model.

```
cycles of one type ─┬─ overlay    the curves
                    ├─ extract    one number per junction ── fit across groups   (needs a model)
                    └─ fit        one representative curve                       (needs a model)
```

| Type | Overlay | Extract | Fit |
|---|---|---|---|
| `MJ`, `MJ.R` | I-V, +V to −V | current or `J` at a read voltage, rectification ratio | against thickness (`beta`) or temperature (`Ea`); one curve: log-log or a conduction model |
| `vmem.T`, `nvmem.T` | the loops | `Vth`, on/off ratio | no model agreed |
| `vmem.G`, `nvmem.G` | the loops | hysteresis ratio, on/off ratio | no model agreed |

In the script today: overlay for `MJ` only.

Analyses that hold for any type:

| Analysis | Against | Model | In the script |
|---|---|---|---|
| Thickness dependence | film thickness | `ln J` or value against d: `beta` | `fit --model exp` |
| Temperature dependence | T | Arrhenius: `Ea` | `fit --model arrhenius` |
| Slope of one curve | V | log-log | `fit --model loglog` |
| Conduction mechanism | V, T | ohmic, SCLC, Poole-Frenkel, Schottky, Fowler-Nordheim | no |
| Compliance and area dependence | current limit, area | none agreed | groups by `extract` |
| Yield | device, batch | junctions per type, as shares | junction table and map |

## Not here

Processing is the frame's samples table, not an analysis. A relation between layers (thickness against `Vth`, roughness against yield) belongs to the frame's `analysis.md`; this page only says how each value is obtained.

A device with more than two terminals (a transistor) needs its own classification page; the order above stays.
