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
        "device-structure/build_hong_1t1r.py", "../assets/procedure_diagram.py", "../../scientific-slides/assets/frame-setup/overview_diagram.py"]

sys.path.insert(0, str(HERE.parent / "scripts"))
from fig import check  # noqa: E402

# the layout check itself must catch each kind of mistake
BAD = {"text on text": '<text x="50" y="50">alpha</text><text x="60" y="52">beta</text>',
       "line runs through": '<text x="50" y="50">alpha</text><path d="M20 47 H150" fill="none" stroke="#000"/>',
       "wire runs through": '<rect x="60" y="20" width="40" height="60" fill="#fff"/><path d="M20 50 H150" fill="none" marker-end="url(#a)"/>',
       "leaves the figure": '<text x="190" y="50">alpha</text>',
       "too small": '<text x="50" y="50" font-size="3">alpha</text>',
       "middle dot": '<text x="50" y="50">a \u00b7 b</text>'}

failed = []
with tempfile.TemporaryDirectory() as tmp:
    for label, body in BAD.items():
        svg = Path(tmp) / "bad.svg"
        svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100">{body}</svg>')
        if not any(label in found for found in check(svg, 90, 6)):
            failed.append(f"the layout check missed: {label}")
            print("FAIL", failed[-1])
with tempfile.TemporaryDirectory() as out:
    for name in RUNS:
        script = (HERE / name).resolve()
        args = {"verify.py": [], "netlist.py": [], "procedure_diagram.py": [f"{out}/procedure.svg"], "overview_diagram.py": [f"{out}/overview.svg"],
                "build_hong_1t1r.py": ["--out", f"{out}/hong", "--styles", "flat-vector"]}.get(script.name, [out])
        run = subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True, cwd=script.parent,
                             env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        print(f"{'ok  ' if run.returncode == 0 else 'FAIL'} {name}")
        if run.returncode:
            failed.append(name)
            print("     " + (run.stderr.strip().splitlines() or ["no message"])[-1])
print("all examples build" if not failed else f"{len(failed)} failed")
sys.exit(1 if failed else 0)
