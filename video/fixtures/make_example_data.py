"""Writes the three SYNTHETIC example I-V files (Keithley-2400 LabVIEW layout). Fixed seed, so the files are reproducible.
Each is an ohmic sweep -1 V to +1 V in 11 steps with a small current noise. Not measurements."""
import random
from pathlib import Path

OUT = Path(__file__).parent / "data"
# (file name as an instrument user might leave it, header time, resistance in ohm, seed)
FILES = [
    ("20260924-103615_keithley-2400.dual-sweep_[a.1]_iv.dual-sweep_r.example.txt", "10:36:15.79", 100.0, 1),
    ("20260924_keithley-2400.dual-sweep_[a.2]_iv.dual-sweep.txt", "10:52:07.31", 105.0, 2),
    ("20260924-111500_keithley-2400.dual-sweep_[a.3]_iv.dual-sweep.txt", "11:15:00.02", 98.0, 3),
]
OUT.mkdir(exist_ok=True)
for name, t, r, seed in FILES:
    rng = random.Random(seed)
    head = ["LabVIEW Measurement\t", "Writer_Version\t2", "Reader_Version\t2", "Separator\tTab", "Decimal_Separator\t.",
            "Multi_Headings\tNo", "X_Columns\tOne", "Time_Pref\tAbsolute", "Operator\texample", "Date\t2026/09/24", f"Time\t{t}",
            "***End_of_Header***", "", "Channels\t3", "Samples\t11\t11\t11", "Date\t" + "\t".join(["2026/09/24"] * 3),
            "Time\t" + "\t".join([t] * 3), "X_Dimension\tTime\tTime\tTime", "X0\t0\t0\t0", "Delta_X\t1\t1\t1",
            "***End_of_Header***", "X_Value\tUntitled\tUntitled 1\tUntitled 2\tComment"]
    rows = []
    for i in range(11):
        v = -1 + 0.2 * i
        rows.append(f"{i}\t{v:.3f}\t{v / r + rng.gauss(0, 2e-6):.6e}\t{i}\t")
    (OUT / name).write_text("\n".join(head + rows) + "\n")
