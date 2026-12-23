# Performance

What it can do, compared with others. One performance node per level. It depends on the level and the kind of device; properties are how it behaves, performance is how well.

A material has performance only when the question gives it a job; then it is how well it does that job under use conditions.

## Device

First ask: what is this device's job, and compared with what? Then pick the two or three measures that show it. There is no fixed list.

| Example device | Input to output | Typical measures |
|---|---|---|
| Memristor | voltage to current | switching voltage, speed, energy, on/off ratio, retention or relaxation, endurance |
| Transistor | gate and drain voltage to current | mobility, on/off ratio, switching time |
| Solar cell | light to electricity | efficiency, stability |
| Energy harvester | motion to electricity | power density at a stated load |
| Chemical sensor | substance to signal | sensitivity, selectivity, detection limit, response time |
| Other | ask | ask what a user of this device would need |

Every device also needs: yield, number of samples, spread (cycle, device, sample, batch), stability over time, stated test conditions, and what it is compared with. Reliability results can be evidence for a new mechanism, not only a score.

A measured value such as transistor mobility belongs to that device, not to the material.

## Circuit

| Example circuit | Input to output | Typical measures |
|---|---|---|
| Logic gate | voltage levels to logic level | delay, power, noise margin |
| Amplifier | small signal to larger signal | gain, bandwidth, noise |
| Memory array | address and voltage to stored value | read margin, size, energy per operation |
| Oscillator or neuron | input current to spikes | frequency, energy per spike |
| Power or harvesting circuit | source to usable power | conversion efficiency at a stated load |

Every circuit: works as intended, power, speed, area, and yield despite device variation.

A measured device behaviour becomes the circuit's device model.
