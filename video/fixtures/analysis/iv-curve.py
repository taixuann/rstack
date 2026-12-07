"""iv-curve: current against voltage for each example device, with a straight-line fit. Example script for the demo; run through rstack_run.py."""
import csv
from pathlib import Path

import numpy as np
from load import load
from style import new_figure, save_figure, si_scale

IDS = ["a1", "a2", "a3"]
fig, ax = new_figure("nature-single", axes_width_mm=60, axes_height_mm=50)
rows = []
for i in IDS:
    df, _ = load(i)
    v, i_amp = df["voltage"].to_numpy(), df["current"].to_numpy()
    slope = np.polyfit(v, i_amp, 1)[0]  # siemens
    cur, unit = si_scale(i_amp, "A")
    ax.plot(v, cur, id=i)
    rows.append((i, len(v), 1.0 / slope))
    print(f"{i}: n={len(v)} points, resistance from slope = {1.0 / slope:.1f} ohm")
ax.set_xlabel("Voltage (V)")
ax.set_ylabel(f"Current ({unit})")
save_figure(fig, "iv-curve")

Path("tables").mkdir(exist_ok=True)
with open("tables/iv-curve_resistance.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "n_points", "resistance_ohm"])
    w.writerows((i, n, f"{r:.2f}") for i, n, r in rows)
