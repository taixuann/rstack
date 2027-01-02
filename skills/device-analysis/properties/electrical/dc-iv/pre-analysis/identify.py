#!/usr/bin/env python3
"""DC I-V pre-analysis: one type per cycle (dual sweep), per junction and per device. See identify.md.
A device's config names its configuration (a crossbar, or single), the list of files and the data-control profile
that reads them. Every threshold, colour and size is in identify.yaml beside this file.

  identify.py --config DEVICE.yaml --out UNIT
  identify.py FILE... --out UNIT [--profile P.yaml] [--configuration crossbar|single] [--judgements FILE.yaml]
              [--plots grid map junctions] [--scale linear|log|both] [--junctions r2-c2 ...] [--preset P.yaml]
  identify.py --selftest

One run is one device (one sample). UNIT gets tables/ (cycle, junction and device types, one file list per type) and
figures/ (junction grid and map of the whole crossbar; junctions/<id>.pdf, every cycle of one junction in order),
all drawn by figrecipe under the preset, which is copied into UNIT/config/.
"""
import argparse
import csv
import itertools
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
os.environ.setdefault("SOURCE_DATE_EPOCH", "0")  # no creation date: a rerun keeps the bytes
import yaml  # noqa: E402

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[4] if len(HERE.parents) > 4 else HERE
sys.path[:0] = [str(HERE), *(str(p) for p in (PLUGIN / "data-control" / "scripts",) if p.is_dir())]
import crossbar  # noqa: E402
import validate_profile  # noqa: E402

PRESET = next((p for p in (HERE / "nature-single.yaml", PLUGIN / "figures" / "presets" / "nature-single.yaml") if p.is_file()),
              PLUGIN / "figures" / "presets" / "nature-single.yaml")  # when the config names none
PROFILE = next((p for p in (HERE / "keithley-2400--usth-amsn_v2.yaml",
                            PLUGIN / "data-control" / "references" / "profiles" / "keithley-2400--usth-amsn_v2.yaml") if p.is_file()),
               PLUGIN / "data-control" / "references" / "profiles" / "keithley-2400--usth-amsn_v2.yaml")  # likewise
PLOTS = {"crossbar": ("grid", "map", "junctions"), "single": ("junctions",)}  # grid and map need rows and columns

CFG = yaml.safe_load((HERE / "identify.yaml").read_text(encoding="utf-8"))
RULES, COLOUR, FIGURE = CFG["rules"], CFG["types"], CFG["figure"]
TYPES = tuple(COLOUR)  # of a sweep and of a junction
GREY = "#9CA3AF"


def _apply_sample(path, samples_path, sample_id, mine):
    """Load configuration and crossbar size for sample_id from samples.yaml; refuse missing id or conflicting config."""
    if not samples_path.is_file():
        raise SystemExit(f"{path}: samples file not found: {samples_path}")
    doc = yaml.safe_load(samples_path.read_text(encoding="utf-8")) or {}
    devices = doc.get("devices") if isinstance(doc, dict) else None
    if not isinstance(devices, dict) or sample_id not in devices:
        raise SystemExit(f"{path}: sample {sample_id!r} not in {samples_path}")
    entry = devices[sample_id]
    if not isinstance(entry, dict):
        raise SystemExit(f"{samples_path}: sample {sample_id!r} must be a mapping")
    conf = entry.get("configuration")
    if conf not in PLOTS:
        raise SystemExit(f"{samples_path}: sample {sample_id!r} configuration {conf!r} must be one of {sorted(PLOTS)}")
    if "configuration" in mine and mine["configuration"] != conf:
        raise SystemExit(f"{path}: configuration {mine['configuration']!r} differs from {samples_path} {sample_id!r} ({conf!r})")
    CFG["configuration"] = conf
    if conf == "crossbar":
        cb = entry.get("crossbar")
        ok = lambda v: isinstance(v, int) and not isinstance(v, bool) and v > 0
        if not isinstance(cb, dict) or not (ok(cb.get("rows")) and ok(cb.get("cols"))):
            raise SystemExit(f"{samples_path}: sample {sample_id!r} crossbar needs positive integer rows and cols")
        for k, v in (mine.get("crossbar") or {}).items():
            if k in ("rows", "cols") and v != cb[k]:
                raise SystemExit(f"{path}: crossbar.{k} {v!r} differs from {samples_path} {sample_id!r} ({cb[k]!r})")
        CFG["crossbar"]["rows"], CFG["crossbar"]["cols"] = cb["rows"], cb["cols"]
    elif "crossbar" in mine:
        raise SystemExit(f"{path}: crossbar is set, but {samples_path} {sample_id!r} is single")


def configure(path):
    """Override defaults from a YAML with the same sections and keys; an unknown one is an error."""
    base = Path(path).resolve().parent
    mine = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    for section, values in mine.items():
        if section == "configuration":
            CFG[section] = values
            continue
        unknown = set(values) - set(CFG.get(section, {}))
        if section not in CFG or unknown:
            raise SystemExit(f"{path}: unknown {sorted(unknown) or section}; see identify.yaml")
        CFG[section].update(values)
    data = mine.get("data", {})
    for key in ("profile", "judgements", "root", "samples"):
        if data.get(key):
            CFG["data"][key] = str(base / data[key])
    if bool(data.get("samples")) != bool(data.get("sample")):
        raise SystemExit(f"{path}: give both data.samples and data.sample")
    if data.get("samples") and data.get("sample"):
        _apply_sample(path, Path(CFG["data"]["samples"]), data["sample"], mine)
    if "inputs" in data:
        CFG["data"]["inputs"] = str(base / data["inputs"]) if isinstance(data["inputs"], str) else data["inputs"]
        CFG["data"]["root"] = CFG["data"]["root"] or str(base)
    if mine.get("figure", {}).get("preset"):
        CFG["figure"]["preset"] = str(base / mine["figure"]["preset"])


def style(out=None):
    """Load the figure preset; with `out`, keep a copy of it beside the results."""
    path = Path(FIGURE["preset"] or PRESET)
    if out:
        (Path(out) / "config").mkdir(parents=True, exist_ok=True)
        shutil.copy(path, Path(out) / "config" / path.name)
    return crossbar.load_preset(path)


def inputs():
    """The files of data.inputs: a list, or a YAML file holding a list or analysis-control's `raw_files:` or `inputs:` entries. An entry
    is a path (or a glob) relative to data.root."""
    listed = CFG["data"]["inputs"]
    if isinstance(listed, str):
        listed = yaml.safe_load(Path(listed).read_text(encoding="utf-8"))
        listed = (listed.get("inputs") or listed.get("raw_files")) if isinstance(listed, dict) else listed
    files = []
    for entry in listed or []:
        p = Path(CFG["data"]["root"] or ".") / (entry["path"] if isinstance(entry, dict) else entry)
        found = [p] if p.is_file() else sorted(p.parent.glob(p.name))
        if not found:
            raise SystemExit(f"data.inputs: no file {p}")
        files += found
    return files


def family(k):
    """"Mem" for the four switching types, "MJ" for MJ and MJ.R, else the type itself."""
    return "Mem" if "mem" in k else "MJ" if k.startswith("MJ") else k


def load(path):
    """The cycle in one file, read through the data-control profile (data.profile)."""
    path, data = Path(path), CFG["data"]
    doc = yaml.safe_load(Path(data["profile"] or PROFILE).read_text(encoding="utf-8"))
    try:
        got = validate_profile.read_series(doc, path)
    except ValueError as error:
        raise SystemExit(str(error))
    column = {quantity: got["columns"][name] for name, quantity in got["quantity"].items()}
    missing = [q for q in ("voltage", "current", "time") if q not in column]
    if missing:
        raise SystemExit(f"{path.name}: the profile has no column of quantity {missing}")
    V, I, time = (np.array(column[q]) for q in ("voltage", "current", "time"))
    listed = got["meta"].get(data["programmed"], "")  # the programmed voltages, when the instrument writes them
    programmed = np.array([float(x) for x in listed.split(";") if x.strip()])
    V_set = programmed[:len(V)] if programmed.size else V
    junction = re.search(data["junction"], path.name) if data["junction"] else None
    if CFG["configuration"] == "crossbar" and not junction:
        raise SystemExit(f"{path.name}: needs a junction id ({data['junction']}) in the name")
    return [dict(name=path.name, path=path, j=junction[0] if junction else "device",
                 at=(int(junction[1]), int(junction[2])) if junction and junction.re.groups == 2 else None,
                 V=V, I=I, t=time, V_set=V_set, cc=float(got["meta"].get(data["limit"]) or np.inf),
                 set=float(programmed.max() if programmed.size else np.abs(V).max()),
                 order=(path.name[:15], time[0]))]  # data-control's grammar starts a name with the run's date and time


def parse(path):
    """The first cycle of a file."""
    return load(path)[0]


def excursions(V_set):
    """[(sign, out, back)] in the order swept: for each polarity the cycle reaches, the slice from zero to the extreme
    and the slice back to zero. Read from the programmed progression, so any point count and either order."""
    top, found = np.abs(V_set).max(), []
    for sign in (1, -1):
        w = sign * V_set
        peak = int(np.argmax(w))
        if not w[peak] > 0.05 * top:
            continue
        near = w <= 0.01 * w[peak]
        before, after = np.nonzero(near[:peak])[0], np.nonzero(near[peak:])[0]
        start, end = before[-1] if before.size else 0, peak + after[0] if after.size else len(w) - 1
        found.append((sign, slice(start, peak + 1), slice(peak, end + 1)))
    return sorted(found, key=lambda e: e[1].start)


# ---------------------------------------------------------------- one type per cycle

def noisy(s):
    current = np.abs(s["I"])
    top = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(current, 2, mode="edge"), 5), axis=1).max()
    return bool(top < RULES["noise_a"] or (top < RULES["noisy_a"] and np.median(np.abs(np.diff(s["I"], 2))) > RULES["jagged"] * top))


def _ratios(s):
    """{+1 or -1: (way back / way out, way out / way back)}, each the largest at one voltage of rules.from_v or more
    with both currents over rules.above_a."""
    V, current = np.abs(s["V"]), np.abs(s["I"])
    found = {}
    for sign, out, back in excursions(s["V_set"]):
        o, b = np.argsort(V[out]), np.argsort(V[back])
        top = min(V[out].max(), V[back].max())
        if top <= RULES["from_v"] + 0.05:
            continue
        v = np.linspace(RULES["from_v"], top, 100)
        i_out, i_back = np.interp(v, V[out][o], current[out][o]), np.interp(v, V[back][b], current[back][b])
        ok = (i_out > RULES["above_a"]) & (i_back > RULES["above_a"])
        if ok.sum() >= 5:
            ratio = i_back[ok] / i_out[ok]
            found[sign] = float(ratio.max()), float(1 / ratio.min())
    return found


def hysteresis(s):
    """Way back against way out at one voltage, whichever is larger, on either side; 1 for none."""
    return max([1.0, *(r for pair in _ratios(s).values() for r in pair)])


def volatility(s):
    """For a Mem sweep. Volatile: it switched on and is off again near 0 V (under 0.15 V), or, after a + switch, at
    -0.2 V. Else non-volatile, also when it only switches off (it was on when it started from 0 V). A sweep shows only whether it is still on; how fast it turns off needs pulses."""
    ratios = _ratios(s)
    swept = excursions(s["V_set"])
    up = [k for k, (sign, _, _) in enumerate(swept) if ratios.get(sign, (0, 0))[0] >= RULES["hysteresis"]]
    if not up:
        return "non-volatile"
    V, current = np.abs(s["V"]), np.abs(s["I"])
    _, out, back = swept[up[0]]
    o = np.argsort(V[out])
    low = (V[back] > 0.02) & (V[back] < RULES["off_below_v"])
    if not (low.any() and np.median(current[back][low] / np.maximum(np.interp(V[back][low], V[out][o], current[out][o]), 1e-10)) > RULES["hysteresis"]):
        return "volatile"
    if up[0] + 1 < len(swept):  # still on at the start of the other polarity
        def at(piece):
            return current[piece][int(np.argmin(np.abs(V[piece] - RULES["recheck_v"])))]
        if not at(swept[up[0] + 1][1]) > RULES["hysteresis"] * max(at(out), 1e-9):
            return "volatile"
    return "non-volatile"


def vth(s, side=1):
    """Vth: the voltage size before the first step where the current rises rules.jump times, on the way out to +V (side 1)
    or to -V (side -1). None without one."""
    piece = next((out for sign, out, _ in excursions(s["V_set"]) if sign == side), None)
    if piece is None:
        return None
    v, current = np.abs(s["V"][piece]), np.abs(s["I"][piece])
    held = np.nonzero(current >= RULES["compliance"] * s["cc"])[0]
    end = held[0] + 1 if held.size else len(current)
    v, current = v[:end], current[:end]
    hit = np.nonzero((current[1:] >= RULES["jump"] * np.maximum(current[:-1], 1e-12)) & (current[1:] > RULES["jump_above_a"])
                     & (v[:-1] >= RULES["jump_from_v"]))[0]
    return float(v[hit[0]]) if hit.size else None


def kind(s):
    """One of TYPES (Unidentified only comes from the user's eye)."""
    V, current = s["V"], s["I"]
    free = np.abs(current) < RULES["compliance"] * s["cc"]
    if free.sum() < 8:
        straight, low = True, True  # at the limit at once
    elif np.ptp(V[free]) == 0 or np.ptp(current[free]) == 0:
        straight, low = False, False
    else:
        slope, b = np.polyfit(V[free], current[free], 1)
        r2 = 1 - np.sum((current[free] - slope * V[free] - b) ** 2) / np.sum((current[free] - current[free].mean()) ** 2)
        straight, low = bool(r2 > RULES["straight_r2"]), bool(slope > 1 / RULES["short_ohm"])
    held = (~free).mean() > 0.5 and np.abs(V).max() < RULES["short_range"] * s["set"]
    if held or (straight and low):
        return "Short"
    if noisy(s):
        return "Noisy"
    if straight:
        return "Ohmic"
    return mem_type(s) if hysteresis(s) >= RULES["hysteresis"] else mj_type(s)


def mem_type(s):
    """vmem or nvmem (volatility), then .T when the current jumps tenfold on the way out to +V or -V, else .G."""
    jumps = vth(s) is not None or vth(s, -1) is not None
    return ("vmem" if volatility(s) == "volatile" else "nvmem") + (".T" if jumps else ".G")


def mj_type(s):
    return "MJ.R" if rectifies([s]) else "MJ"


def typed(sweeps, judged):
    """[(type, "user" or "auto")] in sweep order; the user's eye judgement ({sweep number|all|auto type or family: type})
    wins. A judgement "Mem" or "MJ" says which family; the rule splits it. "Weird" is the old word for Unidentified."""
    out = []
    for n, s in enumerate(sweeps, 1):
        own = judged.get(n, judged.get("all"))
        auto = None if own else kind(s)
        own = own or judged.get(auto) or judged.get(family(auto))
        if not own:
            out.append((auto, "auto"))
            continue
        split = {"Mem": mem_type, "MJ": mj_type}.get(own)
        out.append((split(s) if split else "Unidentified" if own == "Weird" else own, "user"))
    unknown = {k for k, _ in out} - set(TYPES)
    if unknown:
        raise SystemExit(f"judgements: unknown type {sorted(unknown)}; use {TYPES}")
    return out


# ---------------------------------------------------------------- one name per junction, then the device

def rectifies(sweeps):
    ratios = []
    for s in sweeps:
        sides = []
        for sign, out, _ in sorted(excursions(s["V_set"]), key=lambda e: -e[0]):
            v, current = np.abs(s["V"][out]), np.abs(s["I"][out])
            keep = current < RULES["compliance"] * s["cc"]
            sides.append((v[keep], current[keep]))
        if len(sides) == 2 and all(v.size for v, _ in sides):
            top = min(v.max() for v, _ in sides)
            plus, minus = (np.interp(top, v, i) for v, i in sides)
            if plus > 1e-9 and minus > 1e-9:
                ratios.append(plus / minus)
    return bool(ratios) and max(np.median(ratios), 1 / np.median(ratios)) >= RULES["rectify"]


def steady_run(kinds, steady=None):
    """Positions of the longest run of `steady` (rules.steady) or more cycles of one family, one after the other; Short cycles are
    set aside; a tie: the later run. Empty without one."""
    body = [i for i, k in enumerate(kinds) if k != "Short"]
    runs = [list(g) for _, g in itertools.groupby(body, key=lambda i: family(kinds[i]))]
    best = max(runs[::-1], key=len, default=[])
    return best if len(best) >= (steady or RULES["steady"]) else []


def _most(flags):
    """True when most flags are; a tie: the last one."""
    return 2 * sum(flags) > len(flags) or (2 * sum(flags) == len(flags) and flags[-1])


def name(kinds, mj_rectifies=False, steady=None):
    """Short if every cycle is. Else the family of the steady run names the junction, Unidentified without one:
    switching is nvmem or vmem and .T or .G by most cycles of the run, MJ is MJ.R when the run rectifies."""
    if all(k == "Short" for k in kinds):
        return "Short"
    of = [kinds[i] for i in steady_run(kinds, steady)]
    if not of:
        return "Unidentified"
    if family(of[0]) == "Mem":
        return ("nvmem" if _most([k.startswith("nv") for k in of]) else "vmem") + (".T" if _most([k.endswith(".T") for k in of]) else ".G")
    if family(of[0]) == "MJ":
        return "MJ.R" if mj_rectifies else "MJ"
    return of[0]


def device_type(J):
    """A device (one sample): (its most common junction type, "mixed" on a tie; junctions of it; junctions measured)."""
    names = [d["name"] for d in J.values()]
    top = max(names.count(k) for k in TYPES)
    leading = [k for k in TYPES if names.count(k) == top]
    return leading[0] if len(leading) == 1 else "mixed", top, len(names)


def classify(files, judgements=None, steady=None):
    """{junction: {sweeps, kinds, by, name, ended, cycles, run, share, holds_share, jumps_share}} of one sample.
    cycles: those not Short; run: how many are in the steady run; share: of the cycles, those of its family;
    holds_share and jumps_share: of a switching run, the cycles that agree with the name on volatility and on .T/.G."""
    J = {}
    for s in sorted((c for f in files for c in load(f)), key=lambda s: s["order"]):
        J.setdefault(s["j"], []).append(s)
    out = {}
    for j, sweeps in sorted(J.items()):
        pairs = typed(sweeps, (judgements or {}).get(j, {}))
        kinds = [k for k, _ in pairs]
        run = steady_run(kinds, steady)
        of = [kinds[i] for i in run]
        label = name(kinds, bool(of) and family(of[0]) == "MJ" and rectifies([sweeps[i] for i in run]), steady)
        cycles = sum(k != "Short" for k in kinds)
        d = dict(at=sweeps[0]["at"], sweeps=sweeps, kinds=kinds, by=[b for _, b in pairs], name=label, cycles=cycles, run=len(run),
                 share=sum(family(k) == family(of[0]) for k in kinds) / cycles if of else None,
                 holds_share=None, jumps_share=None,
                 ended=kinds[-1] == "Short" and label != "Short")  # it did something, then shorted
        if "mem" in label:
            holds, jumps = label.split(".")
            d["holds_share"] = sum(k.startswith(holds + ".") for k in of) / len(of)
            d["jumps_share"] = sum(k.endswith("." + jumps) for k in of) / len(of)
        out[j] = d
    return out


# ---------------------------------------------------------------- what comes out

def write(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(head)
        writer.writerows(rows)


def tables(J, out):
    rows = []
    for j, d in J.items():
        for n, (s, k, by) in enumerate(zip(d["sweeps"], d["kinds"], d["by"]), 1):
            plus, minus = (vth(s), vth(s, -1)) if "mem" in k else (None, None)
            rows.append([j, n, s["set"], k, by, f"{hysteresis(s):.3g}", plus, minus, s["name"]])
    write(out / "dc-sweep-types.csv", ["junction", "sweep", "programmed_V", "type", "judged_by", "hysteresis_ratio", "Vth_V",
                                        "Vth_negative_V", "file"], rows)
    write(out / "dc-junction-types.csv", ["junction", "name", "ended", "cycles", "steady_run", "family_share", "volatility_share", "jump_share"],
          [[j, d["name"], "then short" if d["ended"] else "", d["cycles"], d["run"],
            *("" if d[k] is None else f"{d[k]:.2f}" for k in ("share", "holds_share", "jumps_share"))] for j, d in J.items()])
    write(out / "dc-device-type.csv", ["type", "junctions_of_type", "junctions", *TYPES],
          [[*device_type(J), *(sum(d["name"] == k for d in J.values()) for k in TYPES)]])
    for label in ("MJ", "MJ.R", "vmem.T", "vmem.G", "nvmem.T", "nvmem.G"):  # inputs of later analyses
        files = [s["name"] for d in J.values() if d["name"] == label for s, k in zip(d["sweeps"], d["kinds"]) if family(k) == family(label)]
        (out / f"dc-files-{label}.txt").write_text("".join(f + "\n" for f in files), encoding="utf-8")


def _size(J):
    return crossbar.size([d["at"] for d in J.values()], CFG["crossbar"]["rows"], CFG["crossbar"]["cols"])


def junction_map(J, path):
    """One square per junction, coloured by its type; a red corner when it did something and then shorted."""
    crossbar.category_map(path, {d["at"]: d["name"] for d in J.values()}, COLOUR, *_size(J), style(),
                          marked={d["at"] for d in J.values() if d["ended"]}, mark_colour=COLOUR["Short"], mark_label="then short")


def junction_grid(J, path, log=False):
    """The crossbar as measured, every cycle of each junction overlaid. Above each cell its type and the steady run.
    Signed current, each cell on its own scale; with `log`, |I| on one shared log axis."""
    by_type = FIGURE["color_by"] == "type"
    amps = sorted({s["set"] for d in J.values() for s in d["sweeps"]})
    other = iter(FIGURE["other_colours"] * len(amps))
    ranges = {a: FIGURE["range_colours"].get(a) or next(other) for a in amps}
    cells = {}
    for j, d in J.items():
        steady = f" ({d['run']} of {d['cycles']})" if d["run"] else ""
        cells[d["at"]] = dict(curves=[(s["V"], s["I"] * 1e6, COLOUR[k] if by_type else ranges[s["set"]])
                                      for s, k in zip(d["sweeps"], d["kinds"])],
                              title=f"{j}: {d['name']}{steady}",
                              frame=COLOUR[d["name"]] if by_type else None)
    seen = {k for d in J.values() for k in (*d["kinds"], d["name"])}
    crossbar.grid(path, cells, *_size(J), style(), xlabel="V (V)", ylabel="|I| (µA)" if log else "I (µA)",
                  legend=[(k, COLOUR[k]) for k in TYPES if k in seen] if by_type else [(f"±{a:g} V", ranges[a]) for a in amps],
                  legend_title="line: cycle type, frame: junction type" if by_type else None,
                  log_limits=FIGURE["log_limits"] if log else None, cell_mm=FIGURE["cell_mm"])


def junction_cycles(d, path, log=False):
    """Raw current against voltage, one panel per cycle in the order measured, the way out and the way back apart."""
    cycles = []
    for n, (s, k) in enumerate(zip(d["sweeps"], d["kinds"]), 1):
        parts = [(s["V"][piece], s["I"][piece] * 1e6, FIGURE["back_colour" if half else "out_colour"], ("going out", "coming back")[half])
                 for _, out, back in excursions(s["V_set"]) for half, piece in enumerate((out, back))]
        cycles.append(dict(parts=parts, title=f"sweep {n}, ±{s['set']:g} V: {k}"))
    crossbar.cycle_panels(path, cycles, style(), xlabel="V (V)", ylabel="|I| (µA)" if log else "I (µA)",
                          log_floor=FIGURE["log_limits"][0] if log else None)


def run(files, out, judgements=None, steady=None):
    """Identify one device: the type of every cycle, junction and the device; tables, map and grid."""
    out = Path(out)
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(exist_ok=True)
    if CFG["configuration"] not in PLOTS:
        raise SystemExit(f"configuration: {CFG['configuration']!r} is not one of {sorted(PLOTS)}")
    plots = FIGURE["plots"] or PLOTS[CFG["configuration"]]
    if set(plots) - set(PLOTS[CFG["configuration"]]):
        raise SystemExit(f"figure.plots: a {CFG['configuration']} configuration has only {PLOTS[CFG['configuration']]}")
    J = classify(files, judgements, steady)
    # a single layout has no map or grid, so its sweeps are all there is to show
    wanted = J if FIGURE["junctions"] == "all" or CFG["configuration"] == "single" else FIGURE["junctions"]
    missing = [j for j in wanted if j not in J]
    if missing:
        raise SystemExit(f"figure.junctions: not among the files: {missing}")
    style(out)
    tables(J, out / "tables")
    if "map" in plots:
        junction_map(J, out / "figures" / "dc-junction-map.pdf")
    if FIGURE["scale"] not in ("linear", "log", "both"):
        raise SystemExit(f"figure.scale: {FIGURE['scale']!r} is not linear, log or both")
    if "junctions" not in plots:
        wanted = []
    if wanted:
        (out / "figures" / "junctions").mkdir(exist_ok=True)
    for log, tail in ((False, ""), (True, "-log")):
        asked = FIGURE["scale"] in ("both", "log" if log else "linear")
        # a figure already drawn is redrawn even when not asked again, so it never keeps an old type
        grid = out / "figures" / f"dc-junction-grid{tail}.pdf"
        if "grid" in plots and (asked or grid.is_file()):
            junction_grid(J, grid, log)
        for j in J:
            path = out / "figures" / "junctions" / f"{j}{tail}.pdf"
            if (asked and j in wanted) or path.is_file():
                junction_cycles(J[j], path, log)
    print("device: {}, {} of {} junctions".format(*device_type(J)))
    print("junctions per type:", {k: sum(d["name"] == k for d in J.values()) for k in TYPES})
    return J


# ---------------------------------------------------------------- command line and self-test

def synthetic(path, current, limit=1e-2):
    """Write a 0 to 1 to -1 to 0 V sweep in the instrument's text layout; current(V) gives amperes."""
    up = np.linspace(0, 1, 51)
    v = np.round(np.concatenate([up, up[::-1][1:], -up[1:], -up[::-1][1:]]), 2)
    listed = ";".join(f"{x:.2f}" for x in v)
    rows = "".join(f"\t{x}\t{i}\t{n}\t" + (f"Voltage list: {listed} | Compliance level: {limit}" if n == 0 else "") + "\n"
                   for n, (x, i) in enumerate(zip(v, current(v))))
    Path(path).write_text("***End_of_Header***\nX_Value\tUntitled\tUntitled 1\tUntitled 2\tComment\n" + rows, encoding="utf-8")


def loop(v):
    out = v * 1e-5
    out[51:101] *= 20  # a way back twenty times higher
    out[151:] *= 20
    return out


def selftest():
    """Known answers: a cycle of each type, the naming rules, the outputs."""
    CFG["data"]["profile"] = str(HERE / "example" / "profile.yaml")
    noise = np.random.default_rng(0).normal(0, 2e-9, 201)
    cases = {"Short": lambda v: v / 500, "Ohmic": lambda v: v * 1e-5, "MJ": lambda v: v ** 3 * 1e-5,
             "Noisy": lambda v: noise, "vmem.G": loop}
    with tempfile.TemporaryDirectory() as tmp:
        files = []
        for n, (label, current) in enumerate(cases.items(), 1):
            files.append(Path(tmp) / f"{label}_r1-c{n}.txt")
            synthetic(files[-1], current)
            assert kind(parse(files[-1])) == label, (label, kind(parse(files[-1])))
        assert name(["vmem.G"] * 3 + ["Short"]) == "vmem.G" and name(["Short", "Short"]) == "Short"
        assert name(["MJ"] * 4 + ["nvmem.G"] + ["MJ"] * 3, True) == "MJ.R", "one switching cycle does not name the junction"
        assert name(["MJ", "MJ", "vmem.T", "nvmem.T", "vmem.T"]) == "vmem.T", "a later steady run, volatility by most"
        assert name(["MJ"] * 3 + ["vmem.G"] * 3) == "vmem.G", "a tie: the later run"
        assert name(["MJ", "Short", "MJ", "MJ"]) == "MJ" and name(["MJ", "vmem.T"] * 3) == "Unidentified"
        assert name(["Ohmic"] * 3) == "Ohmic" and name(["Noisy"] * 3) == "Noisy" and name(["MJ", "MJ"]) == "Unidentified"
        CFG["configuration"], FIGURE["junctions"] = "single", []
        run(files[:1], Path(tmp) / "one", steady=1)
        assert list((Path(tmp) / "one" / "figures" / "junctions").glob("*.pdf")), "a single layout draws its sweeps"
        CFG["configuration"], FIGURE["junctions"] = "crossbar", ["r1-c1"]
        run(files, Path(tmp) / "again", steady=1)
        sweep = Path(tmp) / "again" / "figures" / "junctions" / "r1-c1.pdf"
        before = sweep.read_bytes()
        FIGURE["junctions"] = []
        run(files, Path(tmp) / "again", {"r1-c1": {"all": "Noisy"}}, steady=1)
        assert sweep.read_bytes() != before, "a junction figure on disk follows the user's new call"
        FIGURE["junctions"] = "all"
        synthetic(Path(tmp) / "diode_r9-c1.txt", lambda v: np.where(v > 0, v ** 3 * 1e-5, v ** 3 * 1e-6))
        diode = parse(Path(tmp) / "diode_r9-c1.txt")
        assert kind(diode) == "MJ.R" and typed([diode], {"all": "MJ"}) == [("MJ.R", "user")], kind(diode)
        assert typed([diode], {"all": "Weird"}) == [("Unidentified", "user")]
        assert device_type({1: {"name": "MJ"}, 2: {"name": "Short"}, 3: {"name": "MJ"}}) == ("MJ", 2, 3)
        assert device_type({1: {"name": "vmem.T"}, 2: {"name": "MJ"}}) == ("mixed", 1, 2), "a tie has no single type"
        FIGURE["scale"] = "both"
        J = run(files, Path(tmp) / "unit", steady=1)
        FIGURE["scale"] = "linear"
        assert [J[f"r1-c{n}"]["name"] for n in range(1, 6)] == ["Short", "Ohmic", "MJ", "Noisy", "vmem.G"], [d["name"] for d in J.values()]
        judged = classify(files, {"r1-c3": {"all": "Mem"}}, steady=1)
        assert judged["r1-c3"]["name"] == "nvmem.G" and judged["r1-c3"]["by"] == ["user"], "the user's eye must win"
        for name_ in ("tables/dc-sweep-types.csv", "tables/dc-junction-types.csv", "tables/dc-device-type.csv",
                      "figures/dc-junction-map.pdf", "figures/dc-junction-grid.pdf", "figures/dc-junction-grid-log.pdf",
                      "figures/junctions/r1-c3.pdf", "figures/junctions/r1-c3-log.pdf"):
            assert (Path(tmp) / "unit" / name_).is_file(), name_
        def steps(v):  # tenfold at 0.3 V, a hundredfold at 0.6 V: the first one is Vth
            return np.sign(v) * np.where(np.abs(v) > 0.6, 1e-3, np.where(np.abs(v) > 0.3, 1e-5, 2e-7))
        synthetic(Path(tmp) / "steps_r1-c1.txt", steps)
        assert abs(vth(parse(Path(tmp) / "steps_r1-c1.txt")) - 0.3) < 1e-6, vth(parse(Path(tmp) / "steps_r1-c1.txt"))
        def held(until):  # switched on the way out; the way back stays high from the peak to sample `until`
            def current(v):
                out = v * 1e-6
                out[31:until] = v[31:until] * 1e-4
                return out
            return current
        for n, (until, state) in enumerate(((81, "volatile"), (201, "non-volatile")), 4):
            synthetic(Path(tmp) / f"sw_r1-c{n}.txt", held(until))
            sweep = parse(Path(tmp) / f"sw_r1-c{n}.txt")
            assert kind(sweep) == ("vmem.T" if state == "volatile" else "nvmem.T") and vth(sweep) is not None, (kind(sweep), vth(sweep))
        (Path(tmp) / "mine.yaml").write_text("rules: {rectify: 20}\nfigure: {color_by: type}\ncrossbar: {rows: 2}\n")
        saved = {k: dict(v) for k, v in CFG.items() if isinstance(v, dict)}
        configure(Path(tmp) / "mine.yaml")
        assert kind(diode) == "MJ", "a project's threshold must win over the default"
        assert _size(J) == (2, 6)
        junction_grid(J, Path(tmp) / "by-type.pdf")
        for k, v in saved.items():
            CFG[k].update(v)
        (Path(tmp) / "typo.yaml").write_text("rules: {rectfy: 20}\n")
        try:
            configure(Path(tmp) / "typo.yaml")
        except SystemExit:
            pass
        else:
            raise AssertionError("a misspelled key must stop the run")
        up = np.linspace(0, 1, 11)
        for first in (1, -1):  # either polarity first, any point count
            parts = excursions(first * np.concatenate([up, up[::-1][1:], -up[1:], -up[::-1][1:]]))
            assert [(e[0], e[1].start, e[1].stop, e[2].stop) for e in parts] == [(first, 0, 11, 21), (-first, 20, 31, 41)], parts
        v = np.concatenate([up, up[::-1][1:], -up[1:], -up[::-1][1:]])  # another instrument: a profile is all it needs
        (Path(tmp) / "plain_R2C3.csv").write_text("volts;amps;secs\n" + "".join(f"{x:.2f};{x ** 3 * 1e-5};{n}\n" for n, x in enumerate(v)))
        (Path(tmp) / "plain.yaml").write_text(
            "schema_version: 1\nid: t/plain\nequipment_id: t\nvariants:\n  iv:\n    when: {extensions: ['.csv']}\n"
            "    format: {kind: first-row-header, delimiter: ';'}\n    rows: {header: 1, data_start: 2}\n    columns:\n"
            "      v: {role: channel, header: volts, quantity: voltage}\n      i: {role: channel, header: amps, quantity: current}\n"
            "      s: {role: progression, header: secs, quantity: time}\n")
        (Path(tmp) / "list.yaml").write_text("inputs:\n- {id: a, path: plain_R2C3.csv}\n")
        (Path(tmp) / "device.yaml").write_text("data: {junction: 'R(\\d)C(\\d)', profile: plain.yaml, inputs: list.yaml}\n"
                                               "crossbar: {rows: 2, cols: 4}\nfigure: {junctions: []}\n")
        configure(Path(tmp) / "device.yaml")
        got = run(inputs(), Path(tmp) / "plain", steady=1)
        assert list(got) == ["R2C3"] and got["R2C3"]["at"] == (2, 3) and got["R2C3"]["kinds"] == ["MJ"], got
        FIGURE["plots"], FIGURE["junctions"], CFG["data"]["junction"], CFG["configuration"] = None, "all", None, "single"
        run(inputs(), Path(tmp) / "one", steady=1)
        assert (Path(tmp) / "one/figures/junctions/device.pdf").is_file() and not (Path(tmp) / "one/figures/dc-junction-map.pdf").exists()
        CFG["configuration"] = "crossbar"
        for k, v in saved.items():
            CFG[k].clear()
            CFG[k].update(v)
        # data.samples / data.sample lookup, conflict checks, and single layout
        samples_yaml = Path(tmp) / "samples.yaml"
        samples_yaml.write_text(
            "devices:\n"
            "  ex1:\n"
            "    level: device\n"
            "    structure: [bottom electrode, film, top electrode]\n"
            "    configuration: crossbar\n"
            "    crossbar: {rows: 3, cols: 4}\n"
            "    area: (yours)\n"
            "    made: {date: (yours), differs: (yours)}\n"
            "  ex2:\n"
            "    level: device\n"
            "    structure: [bottom electrode, film, top electrode]\n"
            "    configuration: single\n"
            "    area: (yours)\n"
            "    made: {date: (yours), differs: (yours)}\n"
        )
        def must_stop(cfg_text, expected):
            cfg_path = Path(tmp) / "bad.yaml"
            cfg_path.write_text(cfg_text)
            try:
                configure(cfg_path)
            except SystemExit as e:
                assert expected in str(e), (expected, str(e))
            else:
                raise AssertionError(f"expected stop ({expected}): {cfg_text}")

        must_stop("data: {samples: samples.yaml}\n", "both data.samples and data.sample")
        must_stop("data: {sample: ex1}\n", "both data.samples and data.sample")
        must_stop("data: {samples: missing.yaml, sample: ex1}\n", "not found")
        must_stop("data: {samples: samples.yaml, sample: ghost}\n", "not in")
        must_stop("configuration: single\ndata: {samples: samples.yaml, sample: ex1}\n", "differs")
        must_stop("crossbar: {rows: 6, cols: 6}\ndata: {samples: samples.yaml, sample: ex1}\n", "differs")
        must_stop("crossbar: {rows: 2, cols: 2}\ndata: {samples: samples.yaml, sample: ex2}\n", "is single")
        for k, v in saved.items():
            CFG[k].clear()
            CFG[k].update(v)
        CFG["configuration"] = "crossbar"
        (Path(tmp) / "from_samples.yaml").write_text("data: {samples: samples.yaml, sample: ex1}\n")
        configure(Path(tmp) / "from_samples.yaml")
        assert CFG["configuration"] == "crossbar" and CFG["crossbar"] == {"rows": 3, "cols": 4}, CFG["crossbar"]
        # matching override is allowed
        (Path(tmp) / "from_samples_same.yaml").write_text("configuration: crossbar\ncrossbar: {rows: 3, cols: 4}\ndata: {samples: samples.yaml, sample: ex1}\n")
        configure(Path(tmp) / "from_samples_same.yaml")
        assert CFG["configuration"] == "crossbar" and CFG["crossbar"] == {"rows": 3, "cols": 4}
        # single entry from samples.yaml
        (Path(tmp) / "from_samples_single.yaml").write_text("data: {samples: samples.yaml, sample: ex2}\n")
        configure(Path(tmp) / "from_samples_single.yaml")
        assert CFG["configuration"] == "single"
        CFG["configuration"] = "crossbar"
        for k, v in saved.items():
            CFG[k].clear()
            CFG[k].update(v)
        synthetic(Path(tmp) / "smooth_r1-c2.txt", lambda v: v * 1e-4)
        assert vth(parse(Path(tmp) / "smooth_r1-c2.txt")) is None, "a straight line has no Vth"
    print("identify selftest ok")


def main():
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="without any: data.inputs of --config")
    ap.add_argument("--out", required=True)
    ap.add_argument("--judgements", help="YAML {junction: {cycle number|all|auto type or family: type}}, the user's eye")
    ap.add_argument("--config", help="the device's YAML, overriding keys of identify.yaml")
    ap.add_argument("--profile", help="the data-control profile that reads the files (default: data.profile)")
    ap.add_argument("--configuration", choices=tuple(PLOTS), help="how the junctions are laid out (default: the config's)")
    ap.add_argument("--plots", nargs="+", choices=PLOTS["crossbar"], help="which pictures (default: all of the configuration)")
    ap.add_argument("--steady", type=int, help="cycles of one behaviour in a row that name a junction")
    ap.add_argument("--preset", help="the project's figrecipe preset YAML")
    ap.add_argument("--junctions", nargs="+", help="which junctions get their own figure (default: figure.junctions)")
    ap.add_argument("--scale", choices=("linear", "log", "both"), help="the current axis (default: figure.scale)")
    a = ap.parse_args()
    if a.config:
        configure(a.config)
    if a.preset:
        FIGURE["preset"] = a.preset
    if a.profile:
        CFG["data"]["profile"] = a.profile
    if a.configuration:
        CFG["configuration"] = a.configuration
    if a.plots:
        FIGURE["plots"] = a.plots
    if a.scale:
        FIGURE["scale"] = a.scale
    if a.junctions:
        FIGURE["junctions"] = "all" if a.junctions == ["all"] else a.junctions
    judged = a.judgements or CFG["data"]["judgements"]
    judgements = yaml.safe_load(Path(judged).read_text(encoding="utf-8")) if judged else None
    files = a.files or inputs()
    if not files:
        ap.error("no files: name them, or set data.inputs in --config")
    run(files, a.out, judgements, a.steady)


if __name__ == "__main__":
    main()
