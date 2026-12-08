# iv-example

Plan and checks: [docs/method.md](docs/method.md). Plan review: [docs/plan-review.md](docs/plan-review.md). Inputs: [inputs.yaml](inputs.yaml). Accepted results: [docs/results/](docs/results/).

## Question

Example: are the three example devices ohmic, and do their resistances agree? The answer decides whether the three can be compared as one group.

## Hypotheses

Written before any run.

| Hypothesis | Label | Supports if | Refutes if |
|---|---|---|---|
| H1: each device is ohmic from -1 V to 1 V | confirmatory | the plotted current is a straight line through the origin | the curve bends or loops away from the line |
| H2: the three resistances lie within 50 to 200 ohm | confirmatory | every fitted resistance is inside the bounds in the method | any device falls outside them |

## Tasks

One task per figure or table; the task names it. `rstack_run.py` runs them in this order and ticks them.

### Check

### Main

- [x] `iv-curve` current against voltage for each example device, with the resistance from the fitted slope
### Verify

## Runs

| run | inputs | note | status |
|---|---|---|---|
| 20261001-090001 | a1,a2,a3 | example run | verified |

