"""The connections, written once with their source, and checked before anything is drawn or wired.

  python3 netlist.py
"""
SOURCE = "SparkFun AD8232 example sketch Heart_Rate_Display_Arduino.ino (signal and lead-off pins)"
# board pin -> (kind, volts)
MCU = {"3V3": ("power", 3.3), "5V": ("power", 5.0), "GND": ("ground", 0), "A0": ("analog_in", None),
       "D10": ("digital_in", None), "D11": ("digital_in", None)}
MODULE = {"3.3v": ("power_in", 3.3), "GND": ("ground", 0), "OUTPUT": ("analog_out", None),
          "LO+": ("digital_out", None), "LO-": ("digital_out", None)}
WIRES = [("3V3", "3.3v"), ("GND", "GND"), ("A0", "OUTPUT"), ("D10", "LO+"), ("D11", "LO-")]  # (MCU, module)
CODE = {"OUTPUT": "A0", "LO+": "D10", "LO-": "D11"}  # the pins the recording sketch reads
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
    wrong = {"5 V on the 3.3 V module": [("5V", "3.3v")] + WIRES[1:], "no ground": [WIRES[0]] + WIRES[2:],
             "signal on a digital pin": WIRES[:2] + [("D10", "OUTPUT"), ("A0", "LO+"), WIRES[4]]}
    for label, wires in wrong.items():
        errors = check(wires)
        assert errors, f"accepted a wrong wiring: {label}"
        print(f"rejected, {label}: {errors[0]}")
    print(f"rejected, code on other pins: {check(WIRES, {'OUTPUT': 'A5', 'LO+': 'D2', 'LO-': 'D3'})[0]}")
