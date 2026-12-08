#!/usr/bin/env python3
"""Build the try-it demo at site/public/demo/ from the plugin's own scripts.

Runs the commands in video/src/config/capture.json (init, report, design, intake, a figure run, writing
status) on the example data in video/fixtures, in a scratch folder, then renders the project dashboard
with `rstack_dashboard.py --demo`. Nothing is typed in by hand: every number and screen is script output.

  python3 scripts/build_demo.py [--venv PATH]   # PATH: a venv with figrecipe, matplotlib, pandas
                                                # (default video/.capture/tools/figrecipe/.venv or $RSTACK_FIGRECIPE_VENV)

Commit the result: CI does not run the plugin. `check_site.py` fails if the output holds a private
name, an absolute path, an email address or a network load.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site/public/demo"
CAPTURE = ROOT / "video/src/config/capture.json"
DEFAULT_VENV = ROOT / "video/.capture/tools/figrecipe/.venv"
# check_layout.py finds real problems in the example project and exits 1; the capture record shows the same.
EXPECTED_FAIL = {"layout"}
# Real commands the capture does not run: `show` writes the analysis's provenance page from the stored runs (it runs nothing).
EXTRA = [("show", "python3 skills/research-mode/scripts/rstack_run.py show {project}/analysis/iv-example")]


def run(cmd, cwd):
    return subprocess.run(["sh", "-c", cmd], cwd=cwd, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--venv", default=os.environ.get("RSTACK_FIGRECIPE_VENV", str(DEFAULT_VENV)))
    venv = Path(ap.parse_args().venv).expanduser().resolve()
    if not (venv / "bin/python").is_file():
        sys.exit(f"{venv}/bin/python is missing. Install figrecipe there (see video/README.md) or pass --venv.")
    cfg = json.loads(CAPTURE.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()
        work = tmp / "work"  # the capture commands are relative to a folder beside `fixtures/`
        (work / "tools/figrecipe").mkdir(parents=True)
        (work / "skills").symlink_to(ROOT / "skills")
        (work / "tools/figrecipe/.venv").symlink_to(venv)
        (tmp / "fixtures").symlink_to(ROOT / "video/fixtures")
        for stage in cfg["stages"]:
            for beat in stage["beats"]:
                for step in beat["steps"]:
                    if step["id"] == "dashboard":
                        continue
                    r = run(step["cmd"], work)
                    print(f"{stage['id']}/{step['id']}: exit {r.returncode}")
                    if r.returncode and step["id"] not in EXPECTED_FAIL:
                        sys.exit(f"step failed: {step['cmd']}\n{r.stdout}{r.stderr}")
        for step_id, cmd in EXTRA:
            r = run(cmd.format(project=cfg["project"]), work)
            print(f"extra/{step_id}: exit {r.returncode}")
            if r.returncode:
                sys.exit(f"step failed: {cmd}\n{r.stdout}{r.stderr}")
        shutil.rmtree(OUT, ignore_errors=True)
        r = run(f"python3 skills/research-mode/scripts/rstack_dashboard.py {cfg['project']} --demo ../ --out {OUT / 'index.html'}", work)
        if r.returncode:
            sys.exit(r.stdout + r.stderr)
        # the provenance page prints the interpreter's path (it lives in the scratch folder); stored run files are left as they are
        for page in OUT.rglob("*.html"):
            text = page.read_text()
            for path in (str(tmp), str(tmp).removeprefix("/private")):
                text = text.replace(path, "<scratch>")
            page.write_text(text)
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"{OUT.relative_to(ROOT)}: {sum(1 for f in OUT.rglob('*') if f.is_file())} files, {size} bytes")


if __name__ == "__main__":
    main()
