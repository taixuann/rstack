#!/usr/bin/env python3
"""Print a draft 'Steps as run' block for a log.md session, read from raw-file headers.

Usage: log_from_headers.py FOLDER      (a data/raw/<date>/ folder; read-only)
       log_from_headers.py --selftest

Reads Keithley/LabVIEW .txt (Operator, Date, Voltage list, Compliance) and Autolab .txt/.csv-style
CV/CA exports (columns only). Values come from the file or are derived from its columns and are
marked as such. Whatever a file cannot tell prints as `TODO: unknown`, then one question list.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

UNK = "TODO: unknown"
NAME = re.compile(r"^(\d{8})-(\d{6})_([^_]+)\.([^_]+)_\[(.*?)\]_([^_]+)_r\.\[(.*?)\]")
JUNC = re.compile(r"_(r\d+-c\d+)$")


def head(path, n=40):
    with open(path, errors="replace") as f:
        return [next(f, "") for _ in range(n)]


def num(x):
    return float(x.replace(",", "."))


def keithley(path):
    lines = head(path, 40)
    out = {"operator": UNK, "date": UNK, "volts": None, "compliance": None}
    for ln in lines:
        k = ln.split("\t")[0]
        if k == "Operator" and len(ln.split("\t")) > 1:
            out["operator"] = ln.split("\t")[1].strip() or UNK
        if k == "Date" and out["date"] == UNK:
            out["date"] = ln.split("\t")[1].strip()
        m = re.search(r"Voltage list:\s*([-\d.;]+)", ln)
        if m:
            out["volts"] = [num(v) for v in m.group(1).strip(";").split(";") if v]
        m = re.search(r"Compliance level:\s*([-\d.eE+]+)", ln)
        if m:
            out["compliance"] = m.group(1)
    return out


def autolab(path):
    rows = []
    with open(path, errors="replace") as f:
        cols = next(f).strip().split(";")
        for ln in f:
            p = ln.strip().split(";")
            if len(p) == len(cols):
                rows.append(dict(zip(cols, p)))
    return cols, rows


def cv_summary(rows):
    e = [num(r["Potential applied (V)"]) for r in rows]
    t = [num(r["Time (s)"]) for r in rows]
    de, dt = abs(e[1] - e[0]), t[1] - t[0]
    return {"cycles": max(int(r["Scan"]) for r in rows), "vmin": min(e), "vmax": max(e),
            "rate_mV_s": de / dt * 1000, "ranges": sorted({r["Current range"] for r in rows})}


def ca_summary(rows):
    v = [num(r["WE(1).Potential (V)"]) for r in rows]
    t = [num(r["Corrected time (s)"]) for r in rows]
    return {"potential": sum(v[len(v) // 2:]) / len(v[len(v) // 2:]), "duration": max(t),
            "ranges": sorted({r["Current range"] for r in rows}),
            "overload": sum(1 for r in rows if r.get("Overload"))}


def draft(folder):
    folder = Path(folder)
    out, ask = [], []
    iv = defaultdict(list)
    for f in sorted(p for p in folder.iterdir() if p.suffix == ".txt"):
        m = NAME.match(f.name)
        if not m:
            out.append(f"- `{f.name}`: name does not follow the raw-file pattern; {UNK}")
            continue
        _, hms, inst, mode, dev, kind, tag = m.groups()
        if inst.startswith("keithley"):
            j = JUNC.search(dev)
            iv[(dev.split("_")[0] if j else dev, j.group(1) if j else UNK, tag)].append((hms, f))
        elif inst.startswith("autolab"):
            cols, rows = autolab(f)
            if mode == "cv":
                s = cv_summary(rows)
                out.append(f"- CV, {inst}, `{dev}`: {s['cycles']} cycles, {s['vmin']:+.2f} to {s['vmax']:+.2f} V, "
                           f"{s['rate_mV_s']:.0f} mV/s, current range {', '.join(s['ranges'])} "
                           f"(read from file; vertices, rate and cycles derived from the columns). Reference electrode, electrolyte, "
                           f"start potential: {UNK}. File: `{f.name}`")
            elif mode == "ca":
                s = ca_summary(rows)
                ov = f"; {s['overload']} point(s) flagged overload" if s["overload"] else ""
                out.append(f"- CA, {inst}, `{dev}`: {s['potential']:+.2f} V for {s['duration']:.0f} s, current range "
                           f"{', '.join(s['ranges'])}{ov} (read from file, derived from the columns). File: `{f.name}`")
            else:
                out.append(f"- `{f.name}`: Autolab mode `{mode}` not parsed; {UNK}")
        else:
            out.append(f"- `{f.name}`: instrument `{inst}` not parsed; {UNK}")
    ops, groups = set(), defaultdict(list)
    for (dev, junc, tag), fs in iv.items():
        h = keithley(fs[0][1])
        ops.add(h["operator"])
        v = h["volts"]
        if v:
            steps = sorted({round(abs(b - a), 4) for a, b in zip(v, v[1:])})
            sweep = f"{v[0]:+.2f} to {max(v):+.2f} to {min(v):+.2f} to {v[-1]:+.2f} V, step {'/'.join(map(str, steps))} V, {len(v)} points"
        else:
            sweep = f"voltage list {UNK}"
        comp = f"compliance level {h['compliance']} (unit not stated in file)" if h["compliance"] else f"compliance {UNK}"
        groups[(dev, tag, sweep, comp)].append((fs[0][0], junc, len(fs)))
    for (dev, tag, sweep, comp), js in groups.items():
        js.sort()
        order = ", ".join(f"{j} ({n})" for _, j, n in js)
        out.append(f"- I-V, Keithley 2400, `{dev}`, tag `{tag}`: {sweep}, {comp} (read from file header). "
                   f"{len(js)} junctions in order of first file, with sweep counts (from filenames): {order}.")
    print(f"### Steps as run (draft, read from file: `{folder}`)\n")
    print("\n".join(out) or f"- no raw files found; {UNK}")
    print("\nOperator (file header):", ", ".join(sorted(ops)) if ops else UNK)
    ask += ["1. Operator (full name or initials as in the log)?" if ops else "1. Operator?",
            "2. Junctions skipped or measured twice, and why (order above comes from file times)?",
            "3. What do the tags in the filenames mean (for example r.[skim])?",
            "4. Solutions and consumables used: name, batch, preparation date (age at use)?",
            "5. Anything unusual (equipment, environment, interruptions, files saved before labels existed)?"]
    print("\nQuestions for the user (one list):")
    print("\n".join(ask))


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        v = ";".join(f"{x/100:.2f}" for x in list(range(0, 101, 5)) + list(range(95, -101, -5)) + list(range(-95, 1, 5)))
        (d / "20261218-095823_keithley-2400.dual-sweep_[cu-ec-pda.q19-ito.2_r1-c1]_iv.dual-sweep_r.[skim]_001.txt").write_text(
            "LabVIEW Measurement\t\nOperator\tAMSN\nDate\t2026/12/18\n***End_of_Header***\t\nX_Value\tU\n\t1\t2\t3\tVoltage list: "
            + v + " | Compliance level: 0.000100\n")
        (d / "20261217-133900_autolab-usth.cv_[pda.q19-ito.2]_cv.deposition_r.[5cycles].txt").write_text(
            "Potential applied (V);Time (s);WE(1).Current (A);WE(1).Potential (V);Scan;Index;Q+;Q-;Current range\n"
            "0.0;0.0;1e-9;0;1;1;0;0;100 nA\n0.02;1.0;1e-9;0;1;2;0;0;100 nA\n0.5;2.0;1e-9;0;2;3;0;0;100 nA\n-0.5;3.0;1e-9;0;5;4;0;0;100 nA\n")
        (d / "20261217-134300_autolab-usth.ca_[pda.q19-ito.2]_ca.protonation_r.[0.35V-120s].txt").write_text(
            "Time (s);WE(1).Potential (V);WE(1).Current (A);Corrected time (s);Index;Current range;Overload\n"
            "1;0.349;1e-6;0;1;1 µA;Current overload\n2;0.35;1e-6;60;2;10 µA;\n3;0.35;1e-6;120;3;10 µA;\n")
        h = keithley(next(d.glob("*keithley*")))
        assert h["operator"] == "AMSN" and h["compliance"] == "0.000100" and len(h["volts"]) == 81, h
        _, rows = autolab(next(d.glob("*cv*")))
        s = cv_summary(rows)
        assert s["cycles"] == 5 and s["vmax"] == 0.5 and round(s["rate_mV_s"]) == 20, s
        _, rows = autolab(next(d.glob("*ca*")))
        s = ca_summary(rows)
        assert s["duration"] == 120 and s["overload"] == 1 and round(s["potential"], 2) == 0.35, s
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 2:
        draft(sys.argv[1])
    else:
        sys.exit(__doc__)
