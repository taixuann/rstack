# Classification of two-terminal junctions

What a junction is, read from its DC I-V, before any other measurement or analysis. The pathway that uses it is [electrical.md](electrical.md). The numbers below are the defaults in [identify.yaml](dc-iv/pre-analysis/identify.yaml), which a project may override.

## Levels

| Level | Is | Gets |
|---|---|---|
| Cycle | one dual sweep (0 to +V to −V to 0), one file | one type from its shape |
| Junction | one crosspoint, all its cycles in order | the type of its steady behaviour |
| Device | one sample, all its junctions | the count and share of every junction type; one name, the most common one (proposed; a tie is `mixed`) |
| Batch | devices made in the same run; their recipes may differ | no type: compare its devices by their shares |

Within a batch the run is shared, so a difference between devices comes from their recipes or from device-to-device spread. Across batches the run changes too: do not read that difference as a recipe effect.

## Types

| Type | Means | A cycle is this when | Analysed |
|---|---|---|---|
| `Short` | indeterminate | at the current limit while under 0.3 of the range, or a straight line below 2 kΩ | counted only |
| `Noisy` | indeterminate | under 20 nA, or under 50 nA and jagged | counted only |
| `Ohmic` | resistor-like | a straight line (both ways together), 2 kΩ or more | counted only |
| `vmem.T` | volatile memristive, threshold | switching, volatile, jumps | yes |
| `vmem.G` | volatile memristive, gradual | switching, volatile, no jump | yes |
| `nvmem.T` | non-volatile memristive, threshold | switching, non-volatile, jumps | yes |
| `nvmem.G` | non-volatile memristive, gradual | switching, non-volatile, no jump | yes |
| `MJ.R` | molecular junction, rectifying (asymmetric) | not switching, `abs(I(+V)/I(-V))` of 5 or more, either way round | yes |
| `MJ` | molecular junction, symmetric | none of the above | yes |
| `Unidentified` | indeterminate | fits nothing above (the user's eye); for a junction, also no steady behaviour | counted only |

A cycle is tested in this order: `Short`, `Noisy`, `Ohmic`, then switching or MJ.

- **Switching (`mem`)**: on either side, at one voltage (0.1 V or more, both currents over 10 nA), the way back and the way out differ ten times or more. Hysteresis under that stays `MJ` or `MJ.R`, and the ratio is kept (`hysteresis_ratio`). A straight line with hysteresis is no longer straight, so the same rule applies to it.
- **Threshold (`.T`)**: the current rises ten times or more in one step on the way out, to +V or to −V. **Gradual (`.G`)**: it does not.
- **Volatile (`vmem`)**: it switches on, and on the way back it is no longer ten times above the way out under 0.15 V or, after a + switch, at −0.2 V. Else **non-volatile (`nvmem`)**, also a cycle that only switches off (it was on when it started).

DC only shows whether a junction is still on near 0 V: "volatile" here is a DC reading, not a turn-off time.

## A junction takes a behaviour only when it is steady

One cycle that does something else does not name the junction.

1. **Short**: every cycle is Short.
2. Set the Short cycles aside. Take the longest run of one family (switching, MJ, Ohmic, Noisy, Unidentified) of 3 or more cycles in a row (a tie: the later run). Its family names the junction:
   - switching: `nvmem` or `vmem`, and `.T` or `.G`, each by most cycles of the run (a tie: the last one);
   - MJ: `MJ.R` if the run rectifies, else `MJ`;
   - else the family itself.
3. **Unidentified**: no such run. A junction with fewer than 3 cycles cannot be named.

Kept beside the name: the number of cycles, the length of the run, the share of all cycles in that family and, for switching, the share of the run that agrees on volatility and on `.T` or `.G`. A junction that did something and ends Short is marked.

## The user's eye

The user looks at the sweeps and overrides any cycle's type. Their call wins and is recorded as theirs.
