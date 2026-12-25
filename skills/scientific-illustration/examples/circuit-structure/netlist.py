"""The connections, written once with their source, and checked before anything is drawn or wired.

  python3 netlist.py
"""
from pathlib import Path

import yaml

CFG = yaml.safe_load(Path(__file__).with_suffix(".yaml").read_text(encoding="utf-8"))
SOURCE = CFG["source"]
pins = lambda table: {str(k): (v[0], v[1] if len(v) > 1 else None) for k, v in table.items()}
MCU, MODULE = pins(CFG["board"]), pins(CFG["module"])
WIRES = [tuple(w) for w in CFG["wires"]]
CODE = CFG["code"]
FITS = {"power_in": "power", "ground": "ground", "analog_out": "analog_in", "digital_out": "digital_in"}


def check(wires, code=CODE):
    errors = []
    for mcu, mod in wires:
        if mcu not in MCU or mod not in MODULE:
            errors.append(f"unknown pin in {mcu} - {mod}")
            continue
        (have, volts), (kind, need) = MCU[mcu], MODULE[mod]
        if FITS[kind] != have:
            errors.append(f"{mod} ({kind}) cannot go to {mcu} ({have})")
        elif kind == "power_in" and volts != need:
            errors.append(f"{mod} needs {need} V, {mcu} gives {volts} V")
    for side, i in (("board", 0), ("module", 1)):
        used = [w[i] for w in wires]
        errors += [f"{side} pin {p} used twice" for p in sorted(set(used)) if used.count(p) > 1]
    errors += [f"{p} is not connected" for p in MODULE if p not in [w[1] for w in wires]]
    errors += [f"code reads {pin} for {mod}, the wiring goes to {dict((m, c) for c, m in wires).get(mod)}"
               for mod, pin in code.items() if (pin, mod) not in wires]
    return errors


if __name__ == "__main__":
    assert check(WIRES) == [], check(WIRES)
    for mcu, mod in WIRES:
        print(f"ok {mcu:4} - {mod}")
    print("source:", SOURCE)
    supply = next(i for i, (_, m) in enumerate(WIRES) if MODULE[m][0] == "power_in")
    other = next(p for p, (kind, volts) in MCU.items() if kind == "power" and volts != MODULE[WIRES[supply][1]][1])
    wrong = {"wrong supply voltage": [(other, WIRES[supply][1]) if i == supply else w for i, w in enumerate(WIRES)],
             "a pin left open": WIRES[1:],
             "one board pin used twice": WIRES[:-1] + [(WIRES[0][0], WIRES[-1][1])]}
    for label, wires in wrong.items():
        errors = check(wires)
        assert errors, f"accepted a wrong wiring: {label}"
        print(f"rejected, {label}: {errors[0]}")
    moved = {mod: "A5" for mod in CODE}
    print(f"rejected, code on other pins: {check(WIRES, moved)[0]}")
