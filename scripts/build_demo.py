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
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import demo_content

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site/public/demo"
CAPTURE = ROOT / "video/src/config/capture.json"
DEFAULT_VENV = ROOT / "video/.capture/tools/figrecipe/.venv"
# The capture also walks the `write` stage (a paper workspace). The demo stops at `analysis`: the write state needs an exit
# review and a referee pass that nobody ran on this example, so the stage is left out rather than faked.
SKIP_STAGES = {"write"}


# A rebuild must not change the committed files, so every script sees the same clock (see demo_clock.py), matplotlib
# stamps its files with the same time (SOURCE_DATE_EPOCH) and salts the svg ids with a fixed string.
PIN = datetime.datetime(2026, 10, 1, 9, 0, 0)
ENV = {}


def run(cmd, cwd):
    return subprocess.run(["sh", "-c", cmd], cwd=cwd, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **ENV))


def check(step_id, cmd, cwd):
    r = run(cmd, cwd)
    print(f"{step_id}: exit {r.returncode}")
    if r.returncode:
        sys.exit(f"step failed: {cmd}\n{r.stdout}{r.stderr}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--keep", help="also copy the scratch project to this folder (for looking at it)")
    ap.add_argument("--venv", default=os.environ.get("RSTACK_FIGRECIPE_VENV", str(DEFAULT_VENV)))
    args = ap.parse_args()
    venv = Path(args.venv).expanduser().resolve()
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
        (tmp / "clock").mkdir()
        shutil.copy(Path(__file__).with_name("demo_clock.py"), tmp / "clock/sitecustomize.py")
        (tmp / "mpl").mkdir()
        (tmp / "mpl/matplotlibrc").write_text("svg.hashsalt: rstack-demo\n")  # else the svg's element ids are random
        ENV.update(RSTACK_DEMO_PIN=PIN.isoformat(), MPLCONFIGDIR=str(tmp / "mpl"), PYTHONPATH=str(tmp / "clock"), SOURCE_DATE_EPOCH=str(int(PIN.replace(tzinfo=datetime.timezone.utc).timestamp())))
        project = work / cfg["project"]
        sh = f"python3 skills/research-mode/scripts/{{}}"
        for stage in cfg["stages"]:
            if stage["id"] in SKIP_STAGES:
                continue
            for beat in stage["beats"]:
                for step in beat["steps"]:
                    if step["id"] == "dashboard":
                        continue
                    check(step["id"], step["cmd"], work)
                    if step["id"] == "example-scripts":
                        demo_content.before_run(project)  # the plan is written before any run
        # Real commands the capture does not run: the user's approval of the run, the task mirror in the README, the
        # analysis's provenance page (it runs nothing), and the layout check, which must pass at this state.
        check("tick", sh.format(f"rstack_run.py tick {cfg['project']}/analysis/iv-example --figure iv-curve --approved-by-user"), work)
        run_id = sorted(p.name for p in (project / ".rstack/provenance/iv-example_iv-curve").iterdir())[-1]
        demo_content.after_tick(project, PIN.date().isoformat(), run_id)
        # the run's environment note names the machine and the scratch folder; the public page keeps the Python version only
        for env in (project / ".rstack/provenance").glob("*/*/env.txt"):
            text = env.read_text()
            for path in (str(tmp), str(tmp).removeprefix("/private")):
                text = text.replace(path + "/work/", "")
            env.write_text("".join("platform: not shown in the demo\n" if l.startswith("platform:") else l for l in text.splitlines(True)))
        check("sync-tasks", sh.format(f"sync_readme_tasks.py {cfg['project']}"), work)
        check("show", sh.format(f"rstack_run.py show {cfg['project']}/analysis/iv-example"), work)
        check("layout", sh.format(f"check_layout.py {cfg['project']}"), work)
        if args.keep:
            shutil.rmtree(args.keep, ignore_errors=True)
            shutil.copytree(work / cfg["project"], args.keep, symlinks=False)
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
