#!/usr/bin/env python3
"""Rebuild every example into a temporary folder and run the checks they carry. Exit 1 on any failure."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
RUNS = ["material-structure/verify.py", "material-structure/skeletal.py", "material-structure/ball_stick.py",
        "material-structure/lattice.py", "device-processing/fabrication.py", "circuit-structure/block_diagram.py",
        "circuit-structure/equivalent_circuit.py", "circuit-structure/netlist.py", "circuit-processing/assembly.py",
        "device-structure/build_hong_1t1r.py", "../assets/procedure_diagram.py"]

failed = []
with tempfile.TemporaryDirectory() as out:
    for name in RUNS:
        script = (HERE / name).resolve()
        args = {"verify.py": [], "netlist.py": [], "procedure_diagram.py": [f"{out}/procedure.svg"],
                "build_hong_1t1r.py": ["--out", f"{out}/hong", "--styles", "flat-vector"]}.get(script.name, [out])
        run = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, cwd=script.parent,
                             env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        print(f"{'ok  ' if run.returncode == 0 else 'FAIL'} {name}")
        if run.returncode:
            failed.append(name)
            print("     " + (run.stderr.strip().splitlines() or ["no message"])[-1])
print("all examples build" if not failed else f"{len(failed)} failed")
sys.exit(1 if failed else 0)
