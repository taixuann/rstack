"""Two-layer checks for iv-curve. Exit 0 passes."""
import csv
import os
import pathlib

# Layer 1: a known answer, computed with the closed-form least-squares slope (independent of numpy.polyfit in the figure script).
xs = [-1 + 0.2 * k for k in range(11)]
ys = [x / 50.0 for x in xs]  # an ideal 50 ohm resistor
n = len(xs)
sx, sy = sum(xs), sum(ys)
slope = (n * sum(x * y for x, y in zip(xs, ys)) - sx * sy) / (n * sum(x * x for x in xs) - sx**2)
assert abs(1 / slope - 50.0) < 1e-9, "closed-form slope of an ideal 50 ohm resistor must give 50 ohm"

# Layer 2: the run's real outputs against the bounds written in docs/method.md (50 to 200 ohm, 3 devices, 11 points each).
out = pathlib.Path(os.environ["RSTACK_OUTPUTS"])
assert (out / "figures/iv-curve/iv-curve_data").is_dir(), "figure data missing"
table = list(csv.DictReader(open(out / "tables/iv-curve_resistance.csv")))
assert len(table) == 3, f"expected 3 devices, got {len(table)}"
for row in table:
    assert int(row["n_points"]) == 11, row
    assert 50 <= float(row["resistance_ohm"]) <= 200, row
print("iv-curve checks: known answer ok, 3 devices, 11 points each, resistance within 50 to 200 ohm")
