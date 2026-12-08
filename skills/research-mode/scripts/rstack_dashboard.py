#!/usr/bin/env python3
"""Generate (and optionally serve) a read-only rstack Project Dashboard.

Usage:
  rstack_dashboard.py PROJECT_DIR [--out PATH] [--serve] [--port 8785] [--open] [--demo [HOME_URL]]
  rstack_dashboard.py --selftest

Reads (never modifies data/raw/): README.md, docs/rstack/, .rstack/provenance/,
analysis/**/provenance.html, analysis/**/figures/, docs/figures/, and dashboard/views/.
With --serve, POST /api/flags saves figure flags & notes to docs/rstack/flags.yaml.
With --demo the page says it is a demo on example data and keeps changes in the browser, and the
project's absolute path is replaced by DEMO_ROOT, so the page can be published.
"""
import argparse
import csv
import http.server
import json
import os
import re
import shutil
import socketserver
import subprocess
import sys
import tempfile
import webbrowser
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

TPL = Path(__file__).resolve().parent.parent / "templates/dashboard.html"


def _rel_href(target: Path, base_dir: Path) -> str:
    return os.path.relpath(target, base_dir).replace(os.sep, "/")


ASSET_DIR = "rstack-assets"
DEMO_ROOT = "/path/to/example-project"


def _asset(project: Path, out_dir: Path, src: Path) -> str:
    """Copy a project file into <dashboard>/rstack-assets/ so the page works from any static root."""
    rel = src.relative_to(project).as_posix()
    if rel.startswith(".rstack/provenance/"):
        rel = "prov/" + rel[len(".rstack/provenance/"):]
    dest = out_dir / ASSET_DIR / rel
    if not dest.exists() or dest.stat().st_mtime < src.stat().st_mtime:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
    return f"{ASSET_DIR}/{rel}"


def _load_yaml(path: Path) -> dict:
    if not path.is_file():
        return {}
    text = path.read_text(errors="ignore")
    if yaml is not None:
        return yaml.safe_load(text) or {}
    # Minimal stdlib fallback for flat key: value YAML
    data = {}
    for line in text.splitlines():
        if ":" in line and not line.lstrip().startswith("#") and not line.startswith(" "):
            k, v = line.split(":", 1)
            data[k.strip()] = v.strip().strip("'\"")
    return data


def _dump_flags_yaml(flags: dict) -> str:
    if yaml is not None:
        return yaml.safe_dump({"figures": flags}, sort_keys=True, allow_unicode=True)
    lines = ["# Figure flags & review notes", "figures:"]
    for k in sorted(flags):
        v = flags[k] or {}
        lines.append(f"  {json.dumps(k)}:")
        for fk in ("status", "tag", "note", "updated"):
            if v.get(fk):
                lines.append(f"    {fk}: {json.dumps(v[fk])}")
    return "\n".join(lines) + "\n"


def _read_readme(project: Path) -> tuple[str, str]:
    p = project / "README.md"
    if not p.is_file():
        return project.name, "unknown"
    text = p.read_text(errors="ignore")
    title = project.name
    state = "unknown"
    for line in text.splitlines():
        if line.startswith("# ") and title == project.name:
            title = line[2:].strip()
        m = re.match(r"^(?:-\s*)?state:\s*([A-Za-z0-9_-]+)", line.strip())
        if m:
            state = m.group(1)
    return title, state


def _read_exit_gate(project: Path) -> list[dict]:
    p = project / "docs/rstack/README.md"
    if not p.is_file():
        return []
    out = []
    for line in p.read_text(errors="ignore").splitlines():
        if re.match(r"^##\s+Tasks\b", line):  # the task block mirrors tasks.md, not the gate
            break
        m = re.match(r"^\s*-\s*\[([ xX])\]\s+(.+)$", line)
        if m:
            out.append({"done": m.group(1).lower() == "x", "text": m.group(2).strip()})
    return out


def _read_tasks(project: Path) -> list[dict]:
    p = project / "docs/rstack/tasks.md"
    if not p.is_file():
        return []
    groups = []
    phase = "general"
    cur = None
    for line in p.read_text(errors="ignore").splitlines():
        if line.startswith("## Phase:"):
            phase = line.split(":", 1)[1].strip()
        elif line.startswith("### Goal:"):
            cur = {"phase": phase, "goal": line.split(":", 1)[1].strip(), "items": []}
            groups.append(cur)
        else:
            m = re.match(r"^\s*-\s*\[([ xX])\]\s+(.+)$", line)
            if m:
                if cur is None:
                    cur = {"phase": phase, "goal": "Tasks", "items": []}
                    groups.append(cur)
                cur["items"].append({"done": m.group(1).lower() == "x", "text": m.group(2).strip()})
    return groups


def _read_decisions(project: Path) -> list[dict]:
    p = project / "docs/rstack/decisions.tsv"
    if not p.is_file():
        return []
    with p.open(newline="", encoding="utf-8", errors="ignore") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    return list(reversed(rows))


def _read_runs(project: Path, out_dir: Path) -> list[dict]:
    prov = project / ".rstack/provenance"
    if not prov.is_dir():
        return []
    runs = []
    for ry in prov.glob("*/*/run.yaml"):
        d = _load_yaml(ry)
        if not isinstance(d, dict):
            continue
        rd = ry.parent
        files = [n for n in ("run.yaml", "command.txt", "checks.txt", "log.txt", "inputs.yaml") if (rd / n).is_file()]
        for n in files:
            run_dir = _asset(project, out_dir, rd / n).rsplit("/", 1)[0]
        ana_dir = project / "analysis" / str(d.get("analysis_rel") or d.get("analysis") or "")
        def _out(k):
            f = ana_dir / k
            return _asset(project, out_dir, f) if f.is_file() and f.suffix in (".png", ".svg", ".pdf", ".csv", ".yaml") else ""
        def _txt(name, n):
            f = rd / name
            return f.read_text(errors="ignore").strip().replace(str(project) + "/", "")[:n] if f.is_file() else ""
        runs.append({
            "dir": run_dir if files else "",
            "files": files,
            "command": re.sub(r"(?:(?<=\s)|^)/\S*/([^\s/]+)", r"\1", _txt("command.txt", 600)),
            "checks": _txt("checks.txt", 1500),
            "outputs": [[k, str(v)[:12], _out(k)] for k, v in (d.get("outputs") or {}).items() if "_data/" not in k],
            "run_id": str(d.get("run_id") or ry.parent.name),
            "analysis": str(d.get("analysis") or ""),
            "analysis_rel": str(d.get("analysis_rel") or d.get("analysis") or ""),
            "figure": str(d.get("figure") or ""),
            "stage": str(d.get("stage") or ""),
            "status": str(d.get("status") or "unknown"),
            "started": str(d.get("started") or ""),
            "selected_ids": d.get("selected_ids") if isinstance(d.get("selected_ids"), list) else [],
            "ended": str(d.get("ended") or ""),
            "approved": bool(d.get("approved_by_user")),
            "n_problems": len(d.get("problems") or []),
            "n_out": len(d.get("outputs") or {}),
            "inputs": [{"path": str(i.get("path", "")), "sha": str(i.get("sha256", ""))[:12], "use": str(i.get("use", ""))}
                       for i in (_load_yaml(ry.parent / "inputs.yaml").get("inputs") or []) if isinstance(i, dict)],
        })
    runs.sort(key=lambda r: (r["started"], r["run_id"]), reverse=True)
    return runs


def _read_provenance_pages(project: Path, out_dir: Path) -> tuple[list[dict], dict[str, str]]:
    pages = []
    by_analysis = {}
    ana_root = project / "analysis"
    if not ana_root.is_dir():
        return pages, by_analysis
    for p in sorted(ana_root.rglob("provenance.html")):
        rel_ana = p.parent.relative_to(ana_root).as_posix()
        href = _asset(project, out_dir, p)
        pages.append({"name": p.parent.name, "rel": f"analysis/{rel_ana}", "href": href})
        by_analysis[rel_ana] = href
        by_analysis[p.parent.name] = href
    return pages, by_analysis


def _read_figures(project: Path, out_dir: Path, prov_map: dict[str, str]) -> list[dict]:
    by_stem: dict[str, dict] = {}
    roots = [project / "analysis", project / "docs/figures"]
    for root in roots:
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in (".png", ".svg"):
                continue
            rel = p.relative_to(project).as_posix()
            if "/.rstack/" in f"/{rel}" or "/package/" in f"/{rel}":
                continue
            if root.name == "analysis" and "/figures/" not in f"/{rel}":
                continue
            stem_key = rel.rsplit(".", 1)[0]
            entry = by_stem.setdefault(stem_key, {
                "key": rel,
                "name": p.stem,
                "analysis": p.relative_to(root).parts[0] if root.name == "analysis" else "docs/figures",
                "href": "",
                "svg_href": "",
                "prov_href": "",
            })
            href = _asset(project, out_dir, p)
            entry.setdefault("files", {})[p.suffix.lower()[1:]] = {"rel": rel, "abs": str(p.resolve()), "href": href}
            if p.suffix.lower() == ".png":
                entry["key"] = rel
                entry["href"] = href
            else:
                entry["svg_href"] = href
                if not entry["href"]:
                    entry["key"] = rel
                    entry["href"] = href
            if root.name == "analysis":
                ana_rel = rel.split("/figures/", 1)[0].removeprefix("analysis/")
                entry["analysis"] = ana_rel.split("/figures/", 1)[0]
                entry["fig"] = p.parent.name
                if p.with_suffix(".pdf").is_file():
                    entry["pdf_href"] = _asset(project, out_dir, p.with_suffix(".pdf"))
                    pdf = p.with_suffix(".pdf")
                    entry["files"]["pdf"] = {"rel": pdf.relative_to(project).as_posix(), "abs": str(pdf.resolve()), "href": entry["pdf_href"]}
                entry["prov_href"] = prov_map.get(ana_rel) or prov_map.get(Path(ana_rel).name, "")
    return list(by_stem.values())


def _read_custom_views(project: Path, out_file: Path, out_dir: Path) -> list[dict]:
    views = []
    seen = set()
    legacy = project / "dashboard/index.html"
    if legacy.is_file() and legacy.resolve() != out_file.resolve():
        views.append({"name": "Device Dashboard", "rel": "dashboard/index.html", "href": _rel_href(legacy, out_dir)})
        seen.add(legacy.resolve())
    vdir = project / "dashboard/views"
    if vdir.is_dir():
        for p in sorted(vdir.iterdir()):
            target = p if (p.is_file() and p.suffix == ".html") else (p / "index.html" if (p.is_dir() and (p / "index.html").is_file()) else None)
            if target and target.resolve() not in seen and target.resolve() != out_file.resolve():
                seen.add(target.resolve())
                views.append({
                    "name": p.stem.replace("-", " ").replace("_", " ").title(),
                    "rel": target.relative_to(project).as_posix(),
                    "href": _rel_href(target, out_dir),
                })
    return views


JSTATUS = ("untested", "ok", "short", "open", "noisy", "forming-only")


def _read_devices(project: Path) -> tuple[list, list, dict]:
    """Devices, per-file junction records and per-junction metadata (data/metadata/<device>.yaml). Read only."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import device_browser
        d = device_browser.scan_project(project, preview=True)
    except Exception:
        return [], [], {}
    keys = ("id", "name", "film", "rows", "cols", "dates", "studies", "file_count", "device_wide_count", "junction_count", "cells", "cell_order", "stages")
    devs = [{k: x.get(k) for k in keys} for x in d.get("devices", [])]
    recs = []
    for r in d.get("records", []):
        p = r.get("preview") or {}
        recs.append([r["path"], r["device_key"], r["scope"], r.get("row"), r.get("col"), r["study"], r["date"],
                     r.get("remarks", ""), r.get("flags", ""), r.get("idx", ""), r["timestamp"][11:],
                     p.get("vRange", ""), p.get("step", ""), p.get("compliance", "")])
    meta = {k: (v.get("junctions") or {}) for k, v in (d.get("metadata") or {}).items()}
    return devs, recs, meta


def _save_metadata(project: Path, device: str, junctions) -> str:
    """Write data/metadata/<device>.yaml from the dashboard. Returns an error text, or '' on success."""
    import re as _re
    if not isinstance(junctions, dict) or not device or len(device) > 80:
        return "bad payload"
    clean = {}
    for k, v in junctions.items():
        if not _re.fullmatch(r"r\d{1,2}-c\d{1,2}", str(k)) or not isinstance(v, dict):
            return f"bad junction {k!r}"
        st = v.get("status", "untested")
        fl = v.get("flags", [])
        if st not in JSTATUS or not isinstance(fl, list) or not all(isinstance(x, str) and len(x) < 60 for x in fl):
            return f"bad value for {k}"
        note = str(v.get("note", ""))[:2000]
        if st != "untested" or fl or note:
            clean[k] = {"status": st, "flags": fl, "note": note}
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import device_browser
    device_browser.save_device_metadata(project, device, clean)
    return ""


def _read_reports(project: Path, out_dir: Path) -> tuple[list, dict]:
    """docs/reports/<name>/: markdown docs (text embedded), presentations, result figures. Read only."""
    root = project / "docs/reports"
    reports, texts = [], {}
    for d in sorted(x for x in root.iterdir() if x.is_dir() and not x.name.startswith(".")) if root.is_dir() else []:
        docs = []
        for f in sorted(d.rglob("*.md")):
            parts = f.relative_to(d).parts
            if "presentation" in parts or any(x.startswith(".") for x in parts):
                continue
            rel, text = f.relative_to(project).as_posix(), f.read_text(errors="ignore")[:150000]
            texts[rel] = text
            h1 = re.search(r"^#\s+(.+)$", text, re.M)
            docs.append({"rel": rel, "group": parts[0] if len(parts) > 1 else "index", "title": h1.group(1).replace("`", "").strip() if h1 else f.stem})
        readme = texts.get((d / "README.md").relative_to(project).as_posix(), "")
        st = re.search(r"^state:\s*(\S+)", readme, re.M)
        up = re.search(r"^updated:\s*(\S+)", readme, re.M)
        h1 = re.search(r"^#\s+(.+)$", readme, re.M)
        pres = []
        for f in sorted((d / "presentation").rglob("*")) if (d / "presentation").is_dir() else []:
            if f.is_file() and f.suffix in (".pptx", ".pdf", ".qmd") and not f.name.startswith("."):
                big = f.stat().st_size > 30_000_000
                pres.append({"name": f.name, "rel": f.relative_to(project).as_posix(), "abs": str(f.resolve()), "size": f.stat().st_size, "href": "" if big else _asset(project, out_dir, f)})
        figs = []
        for f in sorted((d / "results/figures").glob("*.png")) if (d / "results/figures").is_dir() else []:
            if f.is_file():
                tgt = f.resolve()
                figs.append({"name": f.stem, "key": tgt.relative_to(project.resolve()).as_posix() if project.resolve() in tgt.parents else "", "href": _asset(project, out_dir, f)})
        reports.append({"name": d.name, "title": h1.group(1).replace("`", "").strip() if h1 else d.name, "state": st.group(1) if st else "", "updated": up.group(1) if up else "", "docs": docs, "presentations": pres, "figures": figs})
    return reports, texts


def _set_task(project: Path, kind: str, phase: str, goal: str, text: str, done: bool) -> str:
    """Tick or untick one checkbox in tasks.md (kind "t") or the README exit gate (kind "g"). Returns "" or an error."""
    path = project / ("docs/rstack/tasks.md" if kind == "t" else "docs/rstack/README.md")
    if kind not in ("t", "g") or not path.is_file():
        return "task file not found"
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    cur_phase, cur_goal, hit = "general", None, False
    for i, ln in enumerate(lines):
        row = ln.rstrip("\r\n")
        if kind == "g" and re.match(r"^##\s+Tasks\b", row):
            break
        if kind == "t" and row.startswith("## Phase:"):
            cur_phase = row.split(":", 1)[1].strip()
            continue
        if kind == "t" and row.startswith("### Goal:"):
            cur_goal = row.split(":", 1)[1].strip()
            continue
        m = re.match(r"^(\s*-\s*\[)[ xX](\]\s+)(.+)$", row)
        if m and m[3].strip() == text and (kind == "g" or (cur_phase == phase and (cur_goal or "Tasks") == goal)):
            lines[i] = f"{m[1]}{'x' if done else ' '}{m[2]}{m[3]}" + ln[len(row):]
            hit = True
            break
    if not hit:
        return "task not found, the file may have changed"
    path.write_text("".join(lines), encoding="utf-8")
    if kind == "t":  # keep the README task mirror in step with tasks.md
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        try:
            import sync_readme_tasks
            sync_readme_tasks.sync(project)
        except SystemExit:
            pass
    return ""


# raw-intake.md: YYYYMMDD-HHMMSS_instrument.mode_[device]_library.study[_r.[remarks]][_f.[flags]][_NNN].ext
RAW_RE = re.compile(r"^(\d{8})-(\d{6})_([^_.]+)\.([^_]+)_\[(.*?)\]_(.+?)(?:_r\.\[(.*?)\])?(?:_f\.\[.*?\])?(?:_\d+)?\.\w+$")


def _read_analyses(project: Path, out_dir: Path) -> list[dict]:
    """An analysis sits directly under analysis/<name>/ or in a group, analysis/<group>/<name>/ (see analysis-run)."""
    root = project / "analysis"
    out = []
    tops = sorted(d for d in root.iterdir() if d.is_dir() and d.name != "lib") if root.is_dir() else []
    found = []
    for top in tops:  # an analysis holds scripts/, figures/, inputs.yaml or provenance.html; any other folder is a group of analyses
        if any((top / m).exists() for m in ("scripts", "figures", "inputs.yaml", "provenance.html")):
            found.append(("", top))  # a flat analysis has no group
        else:
            found += [(top.name, d) for d in sorted(top.iterdir()) if d.is_dir()]
    for group, d in found:
        def link(rel):
            return _asset(project, out_dir, d / rel) if (d / rel).is_file() else ""
        tables = [{"name": t.name, "rel": t.relative_to(project).as_posix()} for t in sorted((d / "tables").glob("*.csv"))] if (d / "tables").is_dir() else []
        out.append({"id": d.relative_to(root).as_posix(), "group": group, "name": d.name,
                    "readme": link("README.md"), "method": link("docs/method.md"), "prov": link("provenance.html"), "tables": tables})
    return out


def _read_raw(project: Path) -> list[dict]:
    root = project / "data/raw"
    out = []
    for d in sorted((x for x in root.iterdir() if x.is_dir()), reverse=True) if root.is_dir() else []:
        files = []
        for f in sorted(d.iterdir()):
            if not f.is_file() or f.name.startswith("."):
                continue
            m = RAW_RE.match(f.name)
            rec = {"n": f.name, "s": f.stat().st_size}
            if m:
                rec.update(t=m[4], sm=m[5], st=m[6], c=m[7] or "", ts=f"{m[1]}-{m[2]}")
            files.append(rec)
        out.append({"date": d.name, "files": files, "sealed": (d / ".intake.log").is_file()})
    return out


def _num(x):
    try:
        return float(x.replace(",", ".") if x.count(",") == 1 and ";" not in x and "." not in x else x)
    except ValueError:
        return None


def preview_file(project: Path, rel: str, max_pts: int = 250, max_cols: int = 5) -> dict:
    """Parse a delimited text file into a downsampled column preview. Read only."""
    p = (project / rel).resolve()
    if project.resolve() not in p.parents or not p.is_file():
        return {"error": "path not allowed"}
    if p.suffix.lower() not in (".txt", ".csv", ".tsv", ".dat"):
        return {"error": "No preview for this file type."}
    with p.open(encoding="utf-8-sig", errors="ignore") as f:
        lines = [ln.rstrip("\r\n") for _, ln in zip(range(300000), f)]
    lines = [ln for ln in lines if ln.strip()]
    ends = [i for i, ln in enumerate(lines) if ln.startswith("***End_of_Header***")] if lines and lines[0].startswith("LabVIEW Measurement") else []
    if ends:  # LabVIEW: data starts after the last header block; first column is an empty X_Value
        grid = [ln.split("\t") for ln in lines[ends[-1] + 1:]]
        if grid:
            w = len(grid[0])
            grid = [(r + [""] * w)[:w] for r in grid]
            if all(not r[0].strip() for r in grid[1:]):
                grid = [r[1:] for r in grid]
            lines = ["\t".join(r) for r in grid]
    if not lines:
        return {"error": "empty file"}
    delim = max((";", "\t", ","), key=lambda d: lines[0].count(d))
    if lines[0].count(delim) == 0:
        return {"text": lines[:40], "n_rows": len(lines), "size": p.stat().st_size}
    rows = [ln.split(delim) for ln in lines]
    width = len(rows[0])
    has_header = any(_num(c.strip()) is None for c in rows[0])
    header = [c.strip() or f"col{i+1}" for i, c in enumerate(rows[0])] if has_header else [f"col{i+1}" for i in range(width)]
    body = [r for r in rows[1 if has_header else 0:] if len(r) == width]
    cols = [[_num(r[i].strip()) for r in body] for i in range(width)]
    numeric = [bool(c) and sum(v is not None for v in c) >= 0.9 * len(c) for c in cols]
    step = max(1, len(body) // max_pts)
    series = {header[i]: [c if c is None else float(f"{c:.6g}") for c in cols[i][::step]] for i in [j for j in range(width) if numeric[j]][:max_cols]}
    stats = {header[i]: [min(v for v in cols[i] if v is not None), max(v for v in cols[i] if v is not None)] for i in range(width) if numeric[i]}
    return {"header": header, "numeric": numeric, "n_rows": len(body), "size": p.stat().st_size,
            "head": body[:12], "series": series, "range": stats}


def _write_previews(project: Path, out_dir: Path, data: dict) -> None:
    """One JS bundle per raw date plus one for tables, rebuilt only when a source file is newer."""
    root = out_dir / ASSET_DIR / "preview"
    root.mkdir(parents=True, exist_ok=True)
    groups = {d["date"]: [f"data/raw/{d['date']}/{f['n']}" for f in d["files"]] for d in data["raw"]}
    groups["tables"] = [t["rel"] for a in data["analyses"] for t in a["tables"]]
    for key, rels in groups.items():
        js = root / f"{key}.js"
        newest = max(((project / r).stat().st_mtime for r in rels), default=0)
        if js.exists() and js.stat().st_mtime >= newest:
            continue
        body = json.dumps({r: preview_file(project, r) for r in rels}, ensure_ascii=False)
        js.write_text("window.__RSTACK_PREVIEW=Object.assign(window.__RSTACK_PREVIEW||{}," + body + ");", encoding="utf-8")


def collect(project: Path, out_file: Path) -> dict:
    out_dir = out_file.parent
    title, state = _read_readme(project)
    prov_pages, prov_map = _read_provenance_pages(project, out_dir)
    flags_raw = _load_yaml(project / "docs/rstack/flags.yaml")
    flags = flags_raw.get("figures", {}) if isinstance(flags_raw.get("figures"), dict) else {}
    reports_dir = project / "docs/reports"
    papers_dir = project / "docs/literature-review/papers"
    inputs_dir = project / "docs/inputs"
    devices, dev_records, dev_meta = _read_devices(project)
    reports, report_docs = _read_reports(project, out_dir)
    return {
        "project": project.name,
        "root": str(project.resolve()),
        "title": title,
        "state": state,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "exit_gate": _read_exit_gate(project),
        "tasks": _read_tasks(project),
        "decisions": _read_decisions(project),
        "provenance_pages": prov_pages,
        "runs": _read_runs(project, out_dir),
        "figures": _read_figures(project, out_dir, prov_map),
        "flags": flags,
        "devices": devices,
        "reports": reports,
        "report_docs": report_docs,
        "dev_records": dev_records,
        "dev_meta": dev_meta,
        "custom_views": [v for v in _read_custom_views(project, out_file, out_dir) if not (devices and v["rel"] == "dashboard/index.html")],
        "analyses": _read_analyses(project, out_dir),
        "raw": _read_raw(project),
        "artifacts": {
            "reports": sorted(p.name for p in reports_dir.iterdir() if p.is_dir()) if reports_dir.is_dir() else [],
            "papers": sum(1 for p in papers_dir.iterdir() if p.is_dir()) if papers_dir.is_dir() else 0,
            "inputs": sum(1 for p in inputs_dir.glob("*.md")) if inputs_dir.is_dir() else 0,
        },
    }


def write_dashboard(project: Path, out_file: Path, demo=None) -> Path:
    """demo: None for a normal dashboard; else the page's "back" link ("" for none)."""
    out_file.parent.mkdir(parents=True, exist_ok=True)
    data = collect(project, out_file)
    _write_previews(project, out_file.parent, data)
    payload = json.dumps(data, ensure_ascii=False)
    if demo is not None:
        root = json.dumps(data["root"], ensure_ascii=False)[1:-1]
        payload = json.dumps({**json.loads(payload.replace(root, DEMO_ROOT)), "demo": {"home": demo}}, ensure_ascii=False)
    payload = payload.replace("</", "<\\/")
    html = TPL.read_text(encoding="utf-8").replace("__DATA__", payload)
    out_file.write_text(html, encoding="utf-8")
    return out_file


def _reveal(project: Path, rel: str) -> str:
    """Show a project file in Finder. Returns an error string, or "" on success."""
    root = project.resolve()
    p = (root / rel).resolve()
    if root not in p.parents or not p.is_file():
        return "path not allowed"
    if sys.platform != "darwin":
        return "Reveal in Finder works on macOS only"
    subprocess.run(["open", "-R", str(p)], check=False)
    return ""


def serve_dashboard(project: Path, out_file: Path, port: int, open_browser: bool):
    flags_path = project / "docs/rstack/flags.yaml"

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(project), **kwargs)

        def do_GET(self):
            if self.path == "/api/flags":
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"ok":true}')
                return
            super().do_GET()

        def do_POST(self):
            if self.path not in ("/api/flags", "/api/reveal", "/api/task", "/api/metadata"):
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw.decode("utf-8"))
                if self.path == "/api/task":
                    err = _set_task(project, str(payload.get("kind", "")), str(payload.get("phase", "")), str(payload.get("goal", "")), str(payload.get("text", "")), bool(payload.get("done")))
                    self.send_response(400 if err else 200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": not err, "error": err}).encode())
                    return
                if self.path == "/api/metadata":
                    err = _save_metadata(project, str(payload.get("device", "")), payload.get("junctions"))
                    self.send_response(400 if err else 200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": not err, "error": err}).encode())
                    return
                if self.path == "/api/reveal":
                    err = _reveal(project, str(payload.get("path", "")))
                    self.send_response(400 if err else 200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": not err, "error": err}).encode())
                    return
                if not isinstance(payload, dict):
                    raise ValueError("expected JSON object")
                flags_path.parent.mkdir(parents=True, exist_ok=True)
                flags_path.write_text(_dump_flags_yaml(payload), encoding="utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"ok":true}')
            except Exception as exc:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(str(exc).encode("utf-8"))

        def log_message(self, fmt, *args):
            pass

    rel_url = _rel_href(out_file, project)
    url = f"http://127.0.0.1:{port}/{rel_url}"
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("127.0.0.1", port), Handler) as httpd:
        print(f"Serving rstack dashboard at {url} (Ctrl+C to stop)", flush=True)
        if open_browser:
            webbrowser.open(url)
        httpd.serve_forever()


def selftest():
    with tempfile.TemporaryDirectory() as d:
        proj = Path(d) / "demo-project"
        (proj / "docs/rstack").mkdir(parents=True)
        (proj / "README.md").write_text("# Demo Project\n\nstate: design\n")
        (proj / "docs/rstack/README.md").write_text("- [x] Scope checked\n- [ ] Design locked\n")
        (proj / "docs/rstack/tasks.md").write_text("## Phase: design\n\n### Goal: Setup\n- [x] First task\n- [ ] Second task\n")
        (proj / "docs/rstack/decisions.tsv").write_text("ts\tphase\tdecision\twhy\tevidence\tresult\n2026-12-05\tdesign\tUse EIS\tDirect\tlog\topen\n")
        (proj / ".rstack/provenance/eis_nyquist/20261205-120000").mkdir(parents=True)
        (proj / ".rstack/provenance/eis_nyquist/20261205-120000/run.yaml").write_text(
            "run_id: 20261205-120000\nanalysis: eis\nfigure: nyquist\nstage: main\nstatus: verified\nstarted: '2026-12-05T12:00:00'\n"
        )
        (proj / "analysis/eis/figures/nyquist").mkdir(parents=True)
        (proj / "analysis/eis/figures/nyquist/nyquist.png").write_bytes(b"PNG")
        (proj / "analysis/eis/provenance.html").write_text("<html></html>")
        (proj / "docs/rstack/flags.yaml").write_text("figures:\n  analysis/eis/figures/nyquist/nyquist.png:\n    status: approved\n    note: looks good\n")
        (proj / "dashboard/views").mkdir(parents=True)
        (proj / "dashboard/views/custom-view.html").write_text("<html><body>Custom</body></html>")

        (proj / "data/raw/2026-12-05").mkdir(parents=True)
        (proj / "data/raw/2026-12-05/20261205-120000_autolab-usth.cv_[s1]_cv.demo_r.[10 cycles].txt").write_text("E;I\n0;1\n1;2\n2;4\n")
        pv = preview_file(proj, "data/raw/2026-12-05/20261205-120000_autolab-usth.cv_[s1]_cv.demo_r.[10 cycles].txt")
        assert pv["header"] == ["E", "I"] and pv["n_rows"] == 3 and pv["series"]["I"] == [1.0, 2.0, 4.0], pv
        (proj / "docs/rstack").mkdir(parents=True, exist_ok=True)
        tk = proj / "docs/rstack/tasks.md"
        tk.write_text("## Phase: explore\n\n### Goal: G\n- [ ] one\n- [x] two\n")
        assert _set_task(proj, "t", "explore", "G", "one", True) == "" and "- [x] one" in tk.read_text() and "- [x] two" in tk.read_text()
        assert _set_task(proj, "t", "explore", "G", "two", False) == "" and "- [ ] two" in tk.read_text()
        assert _set_task(proj, "t", "explore", "G", "missing", True) and _set_task(proj, "t", "design", "G", "one", False)
        for name, cond in (("20260924-105207_keithley-2400.dual-sweep_[a.2]_iv.dual-sweep.txt", ""), ("20260924-103615_keithley-2400.dual-sweep_[a.1]_iv.dual-sweep_r.[example].txt", "example"),
                           ("20260924-111500_keithley-2400.dual-sweep_[a.3]_iv.dual-sweep_r.[x y]_f.[bad]_002.txt", "x y")):  # remarks, flags and a counter are optional
            m = RAW_RE.match(name)
            assert m and m[5].startswith("a.") and m[6] == "iv.dual-sweep" and (m[7] or "") == cond, (name, m and m.groups())
        lv = proj / "data/raw/2026-12-05/lv.txt"
        lv.write_text("LabVIEW Measurement\t\r\n***End_of_Header***\t\r\n\r\nChannels\t2\r\n***End_of_Header***\t\r\nX_Value\tU\tU1\tComment\r\n\t0.1\t5\tnote\r\n\t0.2\t6\r\n\t0.3\t7\r\n")
        pvl = preview_file(proj, "data/raw/2026-12-05/lv.txt")
        assert pvl["header"] == ["U", "U1", "Comment"] and pvl["numeric"][:2] == [True, True] and pvl["n_rows"] == 3, pvl
        assert preview_file(proj, "../etc/passwd")["error"]
        assert "No preview" in preview_file(proj, "README.md")["error"]
        assert _reveal(proj, "../outside.txt") == "path not allowed" and _reveal(proj, "missing.png") == "path not allowed"
        assert _save_metadata(proj, "s1", {"r1-c2": {"status": "ok", "flags": ["volatile"], "note": "n"}, "r1-c3": {}}) == ""
        assert "volatile" in (proj / "data/metadata/s1.yaml").read_text() and "r1-c3" not in (proj / "data/metadata/s1.yaml").read_text()
        assert _save_metadata(proj, "s1", {"../x": {}}) and _save_metadata(proj, "s1", {"r1-c1": {"status": "bad"}}) and _save_metadata(proj, "s1", [])
        out = write_dashboard(proj, proj / "dashboard/rstack.html")
        text = out.read_text()
        for expected in ("Demo Project", "nyquist.png", "approved", "Custom View", "custom-view.html", "Use EIS"):
            assert expected in text, expected
        assert str(proj.resolve()) in text
        (proj / "analysis/flat/scripts").mkdir(parents=True)  # a flat analysis is one analysis, not one per subfolder
        (proj / "analysis/grp/one/scripts").mkdir(parents=True)  # a group holds analyses
        got = {(a["id"], a["group"]) for a in _read_analyses(proj, proj / "dashboard")}
        assert got == {("eis", ""), ("flat", ""), ("grp/one", "grp")}, got
        demo = write_dashboard(proj, proj / "dashboard/demo.html", "../").read_text()
        assert str(proj.resolve()) not in demo and DEMO_ROOT in demo and '"demo": {"home": "../"}' in demo
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        ap = argparse.ArgumentParser(description="Generate (and optionally serve) a read-only rstack Project Dashboard.")
        ap.add_argument("project", help="Project root directory")
        ap.add_argument("--out", help="Output HTML file (default: <project>/dashboard/rstack.html)")
        ap.add_argument("--serve", action="store_true", help="Serve project over HTTP so flags save live to docs/rstack/flags.yaml")
        ap.add_argument("--port", type=int, default=8785, help="Port for --serve (default: 8785)")
        ap.add_argument("--open", action="store_true", help="Open dashboard in default browser")
        ap.add_argument("--demo", nargs="?", const="", metavar="HOME_URL", help="Mark the page as a demo on example data and hide the absolute project path; HOME_URL adds a link back")
        args = ap.parse_args()
        proj = Path(args.project).resolve()
        out_file = Path(args.out).resolve() if args.out else proj / "dashboard/rstack.html"
        write_dashboard(proj, out_file, args.demo)
        print(f"wrote {out_file}")
        if args.serve:
            serve_dashboard(proj, out_file, args.port, args.open)
        elif args.open:
            webbrowser.open(out_file.as_uri())
