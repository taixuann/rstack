#!/usr/bin/env python3
"""Generate (and optionally serve) a multi-file interactive Device & Crossbar Dashboard.

Usage:
  device_browser.py PROJECT_DIR [--out DIR] [--no-preview] [--include-all] [--serve] [--port 8765] [--open]
  device_browser.py --selftest

Reads (never modifies) <PROJECT_DIR>/data/raw/YYYY-MM-DD/ and <PROJECT_DIR>/data/metadata/*.yaml.
With --serve, runs a local HTTP server with POST /api/metadata to save junction flags & notes directly
into <PROJECT_DIR>/data/metadata/<device>.yaml.
"""
import argparse
import html as html_lib
import http.server
import json
import math
import re
import socketserver
import subprocess
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

DATE_DIR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FNAME_RE = re.compile(
    r"^(?P<date>\d{8})-(?P<time>\d{6})_"
    r"(?P<inst>[a-z0-9-]+(?:\.[a-z0-9-]+)?)_"
    r"\[(?P<device>[^\]]+)\]_"
    r"(?P<study>[a-z0-9-]+(?:\.[a-z0-9-]+)?)"
    r"(?:_r\.\[(?P<remarks>[^\]]*)\])?"
    r"(?:_f\.\[(?P<flags>[^\]]*)\])?"
    r"(?:_(?P<idx>\d{3}))?"
    r"\.(?P<ext>[A-Za-z0-9]+)$"
)
CROSSBAR_RE = re.compile(r"^(?P<chip>.+?)_r(?P<row>\d+)-c(?P<col>\d+)$")
SERIAL_TAG_RE = re.compile(r"\.(?P<lot>[a-z]+)(?P<num>\d+)(?:-(?P<sub>[a-z0-9.]+))?$")
ARTIFACT_RE = re.compile(r"^(backup.*|.*\.tmp|~.*)$")
IGNORE_FILES = {".DS_Store", ".intake.log"}


def parse_filename(name):
    m = FNAME_RE.match(name)
    if not m:
        return None
    d = m.groupdict()
    cb = CROSSBAR_RE.match(d["device"])
    if cb:
        d["chip_id"] = cb.group("chip")
        d["row"] = int(cb.group("row"))
        d["col"] = int(cb.group("col"))
    else:
        d["chip_id"] = d["device"]
        d["row"] = None
        d["col"] = None
    return d


def is_real_device(chip_id, is_crossbar, samples_cfg):
    dev_meta = (samples_cfg.get("devices") or {}).get(chip_id) or {}
    kind = dev_meta.get("kind")
    if kind in ("electrode", "coupon", "benchmark"):
        return False
    if kind == "device" or is_crossbar:
        return True
    return bool(SERIAL_TAG_RE.search(chip_id))


def canonical_device_key(chip_id):
    m = SERIAL_TAG_RE.search(chip_id)
    if m:
        lot = f"{m.group('lot')}{m.group('num')}"
        sub = m.group("sub")
        key = f"{lot}-{sub}" if sub else lot
        return key, lot, m.group("lot"), int(m.group("num"))
    return chip_id, chip_id, "z", 0


def fmt_si_current(val):
    a = abs(val)
    if a == 0:
        return "0 A"
    if a >= 1e-3:
        return f"{val * 1e3:.3g} mA"
    if a >= 1e-6:
        return f"{val * 1e6:.3g} µA"
    if a >= 1e-9:
        return f"{val * 1e9:.3g} nA"
    return f"{val:.2e} A"


def fmt_si_voltage(val):
    if abs(val) < 1 and val != 0:
        return f"{val * 1e3:.3g} mV"
    return f"{val:.3g} V"


def summarize_voltage_sweep(vs):
    if len(vs) < 2:
        return None, None, None
    diffs = [round(vs[i + 1] - vs[i], 6) for i in range(len(vs) - 1) if abs(vs[i + 1] - vs[i]) > 1e-9]
    step = min((abs(d) for d in diffs), default=None)
    step_str = fmt_si_voltage(step) if step is not None else None

    v_min, v_max = min(vs), max(vs)
    if abs(v_min + v_max) < 1e-6 and v_max > 0:
        v_range = f"±{v_max:g} V"
    else:
        v_range = f"{v_min:g} .. {v_max:g} V"

    pts = [vs[0]]
    prev_dir = 0
    for i in range(len(vs) - 1):
        d = vs[i + 1] - vs[i]
        cur_dir = 1 if d > 1e-9 else (-1 if d < -1e-9 else 0)
        if cur_dir != 0:
            if prev_dir != 0 and cur_dir != prev_dir:
                pts.append(vs[i])
            prev_dir = cur_dir
    pts.append(vs[-1])
    clean = []
    for p in pts:
        if not clean or abs(p - clean[-1]) > 1e-6:
            clean.append(p)
    if len(clean) > 8:
        sweep_str = v_range
    else:
        fmt_pts = [f"{p:+.2f}".rstrip("0").rstrip(".") if abs(p) > 1e-6 else "0" for p in clean]
        sweep_str = " → ".join(fmt_pts) + " V"
    return sweep_str, step_str, v_range


def parse_keithley_comment(comment_str):
    sweep_str, step_str, comp_str, v_range = None, None, None, None
    if not comment_str:
        return sweep_str, step_str, comp_str, v_range
    m_v = re.search(r"Voltage list:\s*([0-9eE.+\-; ]+)", comment_str)
    if m_v:
        try:
            vs = [float(x) for x in m_v.group(1).strip().split(";") if x.strip()]
            sweep_str, step_str, v_range = summarize_voltage_sweep(vs)
        except ValueError:
            pass
    m_c = re.search(r"Compliance level:\s*([0-9eE.+\-]+)", comment_str)
    if m_c:
        try:
            comp_str = fmt_si_current(float(m_c.group(1)))
        except ValueError:
            pass
    return sweep_str, step_str, comp_str, v_range


def downsample(xs, ys, max_pts=600):
    n = len(xs)
    if n <= max_pts:
        return [round(v, 6) for v in xs], [float(f"{v:.4g}") for v in ys]
    step = (n - 1) / (max_pts - 1)
    idx = [round(i * step) for i in range(max_pts)]
    return [round(xs[i], 6) for i in idx], [float(f"{ys[i]:.4g}") for i in idx]


def extract_preview(path, study):
    if path.suffix.lower() != ".txt":
        return None
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = [f.readline() for _ in range(15000)]
    except OSError:
        return None
    lines = [l.rstrip("\r\n") for l in lines if l]
    if not lines:
        return None

    if lines[0].startswith("LabVIEW Measurement"):
        hdr_end = -1
        for i, l in enumerate(lines[:60]):
            if l.startswith("***End_of_Header***"):
                hdr_end = i
        if hdr_end == -1 or hdr_end + 2 >= len(lines):
            return None
        comment_str = ""
        first_data = lines[hdr_end + 2].split("\t")
        if len(first_data) >= 5:
            comment_str = first_data[4]
        sweep_str, step_str, comp_str, v_range = parse_keithley_comment(comment_str)

        xs, ys = [], []
        for l in lines[hdr_end + 2:]:
            parts = l.split("\t")
            if len(parts) < 3:
                continue
            try:
                v = float(parts[1])
                c = float(parts[2])
            except ValueError:
                continue
            if math.isfinite(v) and math.isfinite(c):
                xs.append(v)
                ys.append(c)
        if not xs:
            return None
        if not sweep_str:
            sweep_str, step_str, v_range = summarize_voltage_sweep(xs)
        dxs, dys = downsample(xs, ys)
        abs_y = [abs(y) for y in ys]
        return {
            "kind": "iv",
            "xLabel": "Voltage (V)",
            "yLabel": "Current (A)",
            "nPts": len(xs),
            "vRange": v_range or "",
            "sweep": sweep_str or "",
            "step": step_str or "",
            "compliance": comp_str or "",
            "iMax": float(f"{max(abs_y):.3e}"),
            "x": dxs,
            "y": dys,
        }

    if ";" in lines[0]:
        cols = [c.strip() for c in lines[0].split(";")]
        col_idx = {c: i for i, c in enumerate(cols)}
        is_ca = study.startswith("ca.")
        x_col = "Time (s)" if is_ca else "Potential applied (V)"
        y_col = "WE(1).Current (A)"
        if x_col not in col_idx or y_col not in col_idx:
            return None
        xi, yi = col_idx[x_col], col_idx[y_col]
        xs, ys = [], []
        for l in lines[1:]:
            parts = l.split(";")
            if len(parts) <= max(xi, yi):
                continue
            try:
                xv = float(parts[xi])
                yv = float(parts[yi])
            except ValueError:
                continue
            if math.isfinite(xv) and math.isfinite(yv):
                xs.append(xv)
                ys.append(yv)
        if not xs:
            return None
        dxs, dys = downsample(xs, ys)
        return {
            "kind": "ca" if is_ca else "cv",
            "xLabel": x_col,
            "yLabel": "Current (A)",
            "nPts": len(xs),
            "vRange": "",
            "sweep": "",
            "step": "",
            "compliance": "",
            "iMax": float(f"{max(abs(y) for y in ys):.3e}"),
            "x": dxs,
            "y": dys,
        }
    return None


def load_samples_yaml(project):
    p = project / "docs/reports/samples.yaml"
    if not p.exists() or yaml is None:
        return {}
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    except Exception:
        return {}


def load_metadata(project):
    """Load per-device junction flags & notes from <project>/data/metadata/*.yaml."""
    meta_dir = project / "data/metadata"
    out = {}
    if not meta_dir.is_dir() or yaml is None:
        return out
    for p in sorted(meta_dir.glob("*.yaml")):
        try:
            doc = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            dev_id = doc.get("device") or p.stem
            out[dev_id] = {"device": dev_id, "junctions": doc.get("junctions") or {}}
        except Exception:
            continue
    return out


def save_device_metadata(project, device_id, junctions_dict):
    """Write <project>/data/metadata/<device_id>.yaml cleanly."""
    meta_dir = project / "data/metadata"
    meta_dir.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^a-zA-Z0-9._-]", "_", device_id)
    out_path = meta_dir / f"{safe_name}.yaml"
    payload = {
        "device": device_id,
        "updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "junctions": junctions_dict,
    }
    if yaml is not None:
        out_path.write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True), encoding="utf-8")
    else:
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out_path


def scan_project(project, preview=True, include_all=False):
    project = Path(project).resolve()
    raw_root = project / "data/raw"
    samples_cfg = load_samples_yaml(project)
    metadata = load_metadata(project)

    raw_records = []
    unparsed = []

    if raw_root.is_dir():
        for d in sorted(raw_root.iterdir()):
            if not d.is_dir() or not DATE_DIR_RE.match(d.name):
                continue
            for f in sorted(d.iterdir()):
                if not f.is_file() or f.name in IGNORE_FILES or ARTIFACT_RE.match(f.name):
                    continue
                parsed = parse_filename(f.name)
                rel = str(f.relative_to(project))
                size = f.stat().st_size
                if not parsed:
                    unparsed.append({"date": d.name, "name": f.name, "path": rel, "size": size})
                    continue
                is_cb = parsed["row"] is not None and parsed["col"] is not None
                if not include_all and not is_real_device(parsed["chip_id"], is_cb, samples_cfg):
                    continue
                dev_key, lot_label, series_char, lot_num = canonical_device_key(parsed["chip_id"])
                scope = "junction" if is_cb else "device"
                raw_records.append({
                    "id": len(raw_records),
                    "date": d.name,
                    "timestamp": f"{parsed['date'][:4]}-{parsed['date'][4:6]}-{parsed['date'][6:8]} {parsed['time'][:2]}:{parsed['time'][2:4]}:{parsed['time'][4:6]}",
                    "instrument": parsed["inst"],
                    "raw_device": parsed["device"],
                    "chip_id": parsed["chip_id"],
                    "device_key": dev_key,
                    "lot": lot_label,
                    "series": series_char,
                    "lot_num": lot_num,
                    "scope": scope,
                    "row": parsed["row"],
                    "col": parsed["col"],
                    "study": parsed["study"],
                    "remarks": parsed["remarks"] or "",
                    "flags": parsed["flags"] or "",
                    "idx": parsed["idx"] or "",
                    "ext": parsed["ext"],
                    "name": f.name,
                    "path": rel,
                    "size": size,
                    "preview": extract_preview(f, parsed["study"]) if preview else None,
                })

    devices = {}
    for r in raw_records:
        dk = r["device_key"]
        if dk not in devices:
            dev_meta = (samples_cfg.get("devices") or {}).get(r["chip_id"]) or (samples_cfg.get("devices") or {}).get(dk) or {}
            cb_meta = dev_meta.get("crossbar") or {}
            devices[dk] = {
                "id": dk,
                "lot": r["lot"],
                "series": r["series"],
                "lot_num": r["lot_num"],
                "chip_ids": set(),
                "name": dev_meta.get("name", dk),
                "film": dev_meta.get("film"),
                "rows": int(cb_meta.get("rows", 6)),
                "cols": int(cb_meta.get("cols", 6)),
                "dates": set(),
                "studies": set(),
                "file_count": 0,
                "device_wide_count": 0,
                "junction_count": 0,
                "cells": defaultdict(int),
                "cell_first_ts": {},
                "stages": {},
            }
        d = devices[dk]
        d["chip_ids"].add(r["chip_id"])
        d["dates"].add(r["date"])
        d["studies"].add(r["study"])
        d["file_count"] += 1
        st_key = (r["date"], r["scope"], r["study"])
        d["stages"][st_key] = d["stages"].get(st_key, 0) + 1
        if r["scope"] == "junction":
            d["junction_count"] += 1
            d["rows"] = max(d["rows"], r["row"])
            d["cols"] = max(d["cols"], r["col"])
            ck = f"r{r['row']}-c{r['col']}"
            d["cells"][ck] += 1
            if ck not in d["cell_first_ts"] or r["timestamp"] < d["cell_first_ts"][ck]:
                d["cell_first_ts"][ck] = r["timestamp"]
        else:
            d["device_wide_count"] += 1

    series_order = {"q": 0, "n": 1, "c": 2}
    sorted_keys = sorted(
        devices.keys(),
        key=lambda k: (series_order.get(devices[k]["series"], 9), -devices[k]["lot_num"], k),
    )

    device_list = []
    for dk in sorted_keys:
        d = devices[dk]
        stages = [
            {"date": k[0], "scope": k[1], "study": k[2], "count": v}
            for k, v in sorted(d["stages"].items())
        ]
        ordered_cells = [k for k, _ in sorted(d["cell_first_ts"].items(), key=lambda kv: (kv[1], kv[0]))]
        cell_order = {k: i + 1 for i, k in enumerate(ordered_cells)}
        device_list.append({
            "id": d["id"],
            "lot": d["lot"],
            "series": d["series"],
            "lot_num": d["lot_num"],
            "chip_ids": sorted(d["chip_ids"]),
            "name": d["name"],
            "film": d["film"],
            "rows": d["rows"],
            "cols": d["cols"],
            "dates": sorted(d["dates"]),
            "studies": sorted(d["studies"]),
            "file_count": d["file_count"],
            "device_wide_count": d["device_wide_count"],
            "junction_count": d["junction_count"],
            "cells": dict(d["cells"]),
            "cell_order": cell_order,
            "stages": stages,
        })

    return {
        "project": project.name,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "devices": device_list,
        "records": raw_records,
        "metadata": metadata,
        "unparsed": unparsed,
    }


INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__ — Device Dashboard</title>
<link rel="stylesheet" href="styles.css">
</head>
<body>
<div class="app">
  <header class="topbar">
    <div class="brand"><span class="brand-mark"></span><span id="projName">Device Dashboard</span></div>
    <div class="search-wrap">
      <svg class="search-ico" width="12" height="12" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="7" cy="7" r="5"/><path d="M11 11l3.5 3.5"/></svg>
      <input id="searchInput" type="search" placeholder="Filter device, junction, remark... (/)" aria-label="Filter devices">
    </div>
    <span id="serverBadge" class="srv-badge">static</span>
    <div id="summaryStats" class="meta-right"></div>
  </header>

  <div id="panes" class="panes">
    <aside class="pane-left">
      <div class="pane-sec-head">
        <span>Devices</span>
        <span id="deviceCount">0</span>
      </div>
      <div id="deviceList" class="dev-scroll"></div>
      <div class="resizer-h" data-resize="dock" title="Drag to resize Device List / Crossbar height (double-click to reset)"></div>
      <div id="crossbarDock" class="crossbar-dock"></div>
    </aside>

    <div class="resizer" data-resize="left" title="Drag to resize left column (double-click to reset)"></div>
    <section id="centerPane" class="pane-center"></section>
    <div class="resizer" data-resize="right" title="Drag to resize right column (double-click to reset)"></div>
    <aside id="rightPane" class="pane-right"></aside>
  </div>
</div>

<script src="data.js"></script>
<script src="app.js"></script>
</body>
</html>
"""

STYLES_CSS = """\
:root {
  --bg: #f8fafc;
  --surface: #ffffff;
  --sidebar: #f1f5f9;
  --border: #e2e8f0;
  --border-strong: #cbd5e1;
  --ink: #0f172a;
  --ink-2: #475569;
  --ink-3: #526071;
  --ito: #0f766e;
  --ito-soft: #f0fdfa;
  --cu: #c2410c;
  --accent: #1e40af;
  --accent-soft: #eff6ff;
  --ok: #059669;
  --mono: "SF Mono", "JetBrains Mono", ui-monospace, Menlo, Consolas, monospace;
  --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --left-w: 296px;
  --right-w: 460px;
  --dock-h: 340px;
}
* { box-sizing: border-box; }
::selection { background: var(--accent-soft); color: var(--ink); }
html, body { height: 100%; margin: 0; font-family: var(--sans); background: var(--bg); color: var(--ink); font-size: 13px; line-height: 1.45; -webkit-font-smoothing: antialiased; }
button, input, select, textarea { font: inherit; color: inherit; }
button { cursor: pointer; }
button:focus-visible, input:focus-visible, select:focus-visible, textarea:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } }

.app { display: grid; grid-template-rows: 46px 1fr; height: 100vh; overflow: hidden; }
.topbar {
  display: flex; align-items: center; gap: 12px; padding: 0 16px;
  background: var(--surface); border-bottom: 1px solid var(--border);
}
.brand { font-weight: 700; font-size: 13.5px; letter-spacing: -0.01em; display: flex; align-items: center; gap: 8px; white-space: nowrap; }
.brand-mark { width: 10px; height: 10px; border-radius: 2.5px; background: linear-gradient(135deg, var(--ito) 50%, var(--cu) 50%); }
.search-wrap { position: relative; flex: 0 1 260px; }
.search-wrap input {
  width: 100%; padding: 5px 10px 5px 28px; border: 1px solid var(--border); border-radius: 6px;
  background: var(--bg); font-size: 12px; transition: border-color 150ms, background 150ms;
}
.search-wrap input:focus { border-color: var(--accent); background: var(--surface); }
.search-ico { position: absolute; left: 9px; top: 50%; transform: translateY(-50%); color: var(--ink-3); pointer-events: none; }
.srv-badge { font-size: 11px; padding: 2px 8px; border-radius: 999px; background: var(--sidebar); color: var(--ink-3); font-family: var(--mono); border: 1px solid var(--border); }
.srv-badge.live { background: #ecfdf5; border-color: #a7f3d0; color: #065f46; }
.meta-right { margin-left: auto; font-size: 12px; color: var(--ink-3); font-variant-numeric: tabular-nums; white-space: nowrap; }

.panes {
  display: grid;
  grid-template-columns: var(--left-w) 5px minmax(280px, 1fr) 5px var(--right-w);
  min-height: 0; overflow: hidden;
}
.resizer { background: var(--border); cursor: col-resize; transition: background 150ms; z-index: 5; }
.resizer:hover, .resizer.dragging { background: var(--accent); }
.resizer-h { height: 5px; background: var(--border); cursor: row-resize; transition: background 150ms; flex-shrink: 0; }
.resizer-h:hover, .resizer-h.dragging { background: var(--accent); }

.pane-left { background: var(--sidebar); display: flex; flex-direction: column; min-height: 0; min-width: 0; }
.pane-sec-head {
  padding: 9px 14px; font-size: 11px; font-weight: 700; color: var(--ink-2);
  border-bottom: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between;
  text-transform: uppercase; letter-spacing: 0.04em;
}
.dev-scroll { flex: 1; overflow-y: auto; padding: 8px; min-height: 80px; }
.series-label {
  padding: 6px 8px 3px; font-size: 11px; font-weight: 700; color: var(--ink-3);
  text-transform: uppercase; letter-spacing: 0.04em;
}
.dev-item {
  width: 100%; text-align: left; border: 1px solid transparent; background: transparent;
  padding: 6px 10px; border-radius: 6px;
  display: flex; align-items: center; justify-content: space-between; gap: 6px;
  transition: background 140ms, border-color 140ms;
}
.dev-item:hover { background: rgba(255,255,255,0.75); }
.dev-item.active { background: var(--surface); border-color: var(--border-strong); box-shadow: 0 1px 2px rgba(15,23,42,0.06); }
.dev-name { display: flex; align-items: baseline; gap: 6px; min-width: 0; }
.dev-lot { font-family: var(--mono); font-size: 12.5px; font-weight: 700; color: var(--ink); }
.dev-subid { font-family: var(--mono); font-size: 11px; color: var(--ink-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.dev-right { font-size: 11.5px; color: var(--ink-3); font-variant-numeric: tabular-nums; white-space: nowrap; }
.cb-dot { display: inline-block; width: 7px; height: 7px; border-radius: 2px; background: var(--ito); margin-right: 4px; flex-shrink: 0; }
.cb-dot.unmeasured { background: #cbd5e1; }

.crossbar-dock {
  background: var(--surface); padding: 10px 12px;
  display: flex; flex-direction: column; gap: 8px; flex-shrink: 0;
  height: var(--dock-h); min-height: 120px; overflow-y: auto;
}
.dock-scope-row { display: flex; gap: 3px; background: var(--sidebar); padding: 3px; border-radius: 7px; border: 1px solid var(--border); }
.scope-btn {
  flex: 1; padding: 4px 6px; border-radius: 5px; border: 1px solid transparent; background: transparent;
  font-size: 11px; font-weight: 600; color: var(--ink-2); text-align: center; transition: background 140ms, color 140ms;
}
.scope-btn:hover { color: var(--ink); }
.scope-btn.active { background: var(--surface); border-color: var(--border-strong); color: var(--ink); box-shadow: 0 1px 2px rgba(15,23,42,0.05); }
.cb-svg { width: 100%; height: auto; display: block; user-select: none; }
.cb-node { cursor: pointer; }
.cb-node:hover rect.pad { stroke: var(--ink); stroke-width: 1.8; }
.cb-node.selected rect.pad { stroke: var(--accent); stroke-width: 2.4; }
.stack-bar { display: flex; border-radius: 5px; overflow: hidden; border: 1px solid var(--border); font-size: 11px; font-weight: 600; flex-shrink: 0; }
.stack-layer { flex: 1; text-align: center; padding: 3px 2px; color: #fff; white-space: nowrap; }

.pane-center { background: var(--surface); display: flex; flex-direction: column; min-height: 0; min-width: 0; }
.center-head { padding: 10px 14px; border-bottom: 1px solid var(--border); display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.center-title { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; }
.center-title h1 { margin: 0; font-size: 15px; font-weight: 700; font-family: var(--mono); }
.center-title span { font-size: 12px; color: var(--ink-3); }
.center-actions { display: flex; align-items: center; gap: 10px; margin-left: auto; }
.scope-pill { padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 700; }
.scope-pill.whole { background: #fef3c7; color: #92400e; }
.scope-pill.cell { background: var(--ito-soft); color: #164e58; }
.sel-sm { padding: 3px 7px; border-radius: 5px; border: 1px solid var(--border); background: var(--surface); font-size: 11.5px; color: var(--ink); }
.btn-xs { padding: 2px 7px; border-radius: 4px; border: 1px solid var(--border); background: var(--surface); font-size: 11px; cursor: pointer; color: var(--ink-2); }
.btn-xs:hover { background: var(--sidebar); color: var(--ink); }
.btn-xs.active { background: var(--ink); border-color: var(--ink); color: #fff; }

.table-scroll {
  flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 14px;
  padding: 12px 14px; background: var(--bg);
}
.sec-block {
  background: var(--surface); border: 1px solid var(--border-strong);
  border-radius: 8px; overflow: hidden; flex-shrink: 0;
  box-shadow: 0 1px 2px rgba(15,23,42,0.04);
}
.sec-block-head {
  padding: 9px 14px; background: var(--surface); border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  font-size: 12px; font-weight: 700; color: var(--ink); letter-spacing: 0.01em;
}
.sec-block-head .sec-left { display: flex; align-items: center; gap: 8px; cursor: pointer; }
.dc-cards { display: flex; flex-direction: column; gap: 10px; }
.j-card {
  background: var(--surface); border: 1px solid var(--border-strong);
  border-radius: 8px; overflow: hidden; box-shadow: 0 1px 2px rgba(15,23,42,0.03);
}
.j-card-head {
  padding: 8px 12px; background: #f8fafc; border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
}
.j-card-left { display: flex; align-items: center; gap: 8px; cursor: pointer; min-width: 0; }
.j-badge {
  font-family: var(--mono); font-size: 12px; font-weight: 700;
  padding: 2px 7px; border-radius: 5px; background: var(--ink); color: #fff;
}
.batch-head {
  padding: 6px 12px; background: #f1f5f9; border-bottom: 1px solid var(--border);
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  font-size: 11.5px; font-weight: 600; color: var(--ink);
}
.chk-cell { display: flex; align-items: center; gap: 6px; }
table { width: 100%; border-collapse: collapse; font-size: 12px; font-variant-numeric: tabular-nums; }
thead th {
  position: sticky; top: 0; background: var(--surface); z-index: 2;
  text-align: left; font-weight: 700; color: var(--ink-2); padding: 7px 10px;
  border-bottom: 1px solid var(--border); font-size: 11px; white-space: nowrap;
}
td { padding: 6px 10px; border-bottom: 1px solid var(--border); vertical-align: middle; }
tr.group-header { font-size: 11.5px; }
tr.group-l1 { background: #e2e8f0; font-weight: 700; color: var(--ink); }
tr.group-l1:hover { background: #d6dee8; }
tr.group-l2 { background: #f1f5f9; font-weight: 600; color: var(--ink); }
tr.group-l2:hover { background: #e6ecf4; }
tr.group-l3 { background: #f8fafc; font-weight: 600; color: var(--ink-2); }
tr.group-l3:hover { background: #eff3f8; }
.grp-cell { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.grp-left { display: flex; align-items: center; gap: 6px; cursor: pointer; flex: 1; min-width: 0; }
.grp-caret { display: inline-block; width: 12px; text-align: center; color: var(--ink-3); font-size: 10px; }
.grp-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.grp-cnt { font-size: 10.5px; font-weight: 600; color: var(--ink-3); }
.grp-time { font-family: var(--mono); font-size: 11px; font-weight: 500; color: var(--ink-3); margin-left: 6px; }
.seq-strip {
  display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
  padding: 8px 12px; background: var(--surface); border-bottom: 1px solid var(--border);
  font-size: 11.5px;
}
.seq-lbl { font-weight: 700; color: var(--ink-2); font-size: 11px; text-transform: uppercase; letter-spacing: 0.03em; margin-right: 2px; }
.seq-step {
  display: inline-flex; align-items: center; gap: 5px; padding: 3px 8px; border-radius: 5px;
  border: 1px solid var(--border); background: var(--bg); font-size: 11.5px; color: var(--ink);
  transition: border-color 140ms, background 140ms;
}
.seq-step:hover { border-color: var(--accent); background: var(--accent-soft); }
.seq-arrow { color: var(--ink-3); font-size: 11px; }
tr.data-row { cursor: pointer; }
tr.data-row:hover { background: var(--bg); }
tr.data-row.selected { background: var(--accent-soft); }
.color-swatch { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 5px; vertical-align: middle; }
.mono { font-family: var(--mono); font-size: 11.5px; }
.tag { display: inline-block; padding: 1px 6px; border-radius: 4px; font-size: 10.5px; background: var(--sidebar); color: var(--ink-2); white-space: nowrap; }
.tag.study { background: var(--ito-soft); color: #195965; }
.tag.whole { background: #fef3c7; color: #92400e; }
.tag.remark { background: #f3e8ff; color: #6b21a8; }

.pane-right {
  background: var(--bg); display: flex; flex-direction: column; min-height: 0; min-width: 0;
  overflow-y: auto; padding: 12px 14px; gap: 10px;
}
.plot-card, .kv-grid, .flag-card, .file-box {
  background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 10px 12px;
}
.plot-card { display: flex; flex-direction: column; gap: 8px; }
.plot-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.plot-head h2 { margin: 0; font-size: 12.5px; font-weight: 700; }
canvas.trace { width: 100%; height: 300px; display: block; background: #ffffff; }
.kv-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.kv-item { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
.kv-k { font-size: 10.5px; color: var(--ink-3); }
.kv-v { font-family: var(--mono); font-size: 11.5px; color: var(--ink); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.flag-card { display: flex; flex-direction: column; gap: 8px; }
.flag-head { display: flex; align-items: center; justify-content: space-between; font-size: 11.5px; font-weight: 700; color: var(--ink-2); }
.status-row { display: flex; gap: 4px; flex-wrap: wrap; }
.st-btn {
  padding: 3px 8px; border-radius: 5px; border: 1px solid var(--border); background: var(--bg);
  font-size: 11px; font-weight: 600; cursor: pointer; color: var(--ink-2);
}
.st-btn.active[data-st="ok"] { background: #ecfdf5; border-color: #059669; color: #065f46; }
.st-btn.active[data-st="short"] { background: #fef2f2; border-color: #dc2626; color: #991b1b; }
.st-btn.active[data-st="open"] { background: #f1f5f9; border-color: #64748b; color: #334155; }
.st-btn.active[data-st="noisy"] { background: #fffbeb; border-color: #d97706; color: #92400e; }
.st-btn.active[data-st="forming-only"] { background: #f3e8ff; border-color: #7c3aed; color: #5b21b6; }
.st-btn.active[data-st="untested"] { background: var(--surface); border-color: var(--ink-3); color: var(--ink); }
.flag-input, .note-input {
  width: 100%; padding: 5px 8px; border: 1px solid var(--border); border-radius: 5px;
  background: var(--bg); font-size: 12px;
}
.note-input { resize: vertical; min-height: 48px; }
.file-box { display: flex; flex-direction: column; gap: 5px; }
.file-path { font-family: var(--mono); font-size: 11px; color: var(--ink-2); word-break: break-all; }
.empty { padding: 24px 12px; text-align: center; color: var(--ink-3); font-size: 12px; }

@media (max-width: 920px) {
  .panes { grid-template-columns: 1fr !important; grid-template-rows: auto auto auto; overflow-y: auto; }
  .resizer { display: none; }
}
"""

APP_JS = """\
(() => {
  const DATA = window.__DASHBOARD_DATA__;
  const devMap = new Map(DATA.devices.map(d => [d.id, d]));
  const recMap = new Map(DATA.records.map(r => [r.id, r]));
  const NATURE_PALETTE = ["#0040FF", "#E12600", "#009E73", "#E69F00", "#7B2CBF", "#666666", "#000000"];
  const STATUS_COLORS = {
    ok: { fill: "#059669", text: "#ffffff" },
    short: { fill: "#dc2626", text: "#ffffff" },
    open: { fill: "#94a3b8", text: "#ffffff" },
    noisy: { fill: "#d97706", text: "#ffffff" },
    "forming-only": { fill: "#7c3aed", text: "#ffffff" },
    untested: { fill: "#e5e7eb", text: "#9ca3af" }
  };

  const state = {
    search: "",
    selectedDeviceId: null,
    scopeFilter: "ALL",
    studyFilter: "ALL",
    selectedCell: null,
    selectedIds: [],
    hoveredRecId: null,
    groupPreset: "scope>vRange>step_icc",
    collapsedGroups: new Set(),
    mapMode: "status", // "status" | "activity"
    logScale: true,
    showMarkers: false,
    isServer: location.protocol.startsWith("http")
  };

  // Merge disk metadata with any localStorage edits (when in static file:// mode)
  const META = JSON.parse(JSON.stringify(DATA.metadata || {}));
  try {
    const localMeta = JSON.parse(localStorage.getItem("rstack_meta_" + DATA.project) || "{}");
    for (const [devId, doc] of Object.entries(localMeta)) {
      if (!META[devId]) META[devId] = { device: devId, junctions: {} };
      Object.assign(META[devId].junctions, doc.junctions || {});
    }
  } catch {}

  const defaultDev = DATA.devices.find(d => d.junction_count > 0 && d.device_wide_count > 0)
    || DATA.devices.find(d => d.junction_count > 0)
    || DATA.devices[0]
    || null;
  if (defaultDev) state.selectedDeviceId = defaultDev.id;

  const el = {
    projName: document.getElementById("projName"),
    search: document.getElementById("searchInput"),
    serverBadge: document.getElementById("serverBadge"),
    summaryStats: document.getElementById("summaryStats"),
    deviceCount: document.getElementById("deviceCount"),
    deviceList: document.getElementById("deviceList"),
    crossbarDock: document.getElementById("crossbarDock"),
    centerPane: document.getElementById("centerPane"),
    rightPane: document.getElementById("rightPane")
  };

  el.projName.textContent = DATA.project;
  el.summaryStats.textContent = `${DATA.devices.length} devices · ${DATA.records.length} files`;
  if (state.isServer) {
    el.serverBadge.textContent = "live-save";
    el.serverBadge.classList.add("live");
  }

  const savedL = localStorage.getItem("rstack_dash_left");
  const savedR = localStorage.getItem("rstack_dash_right");
  const savedD = localStorage.getItem("rstack_dash_dock");
  if (savedL) document.documentElement.style.setProperty("--left-w", savedL + "px");
  if (savedR) document.documentElement.style.setProperty("--right-w", savedR + "px");
  if (savedD) document.documentElement.style.setProperty("--dock-h", savedD + "px");

  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, m => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
  }

  function fmtCurrentSI(a) {
    if (!a || !isFinite(a)) return "—";
    const abs = Math.abs(a);
    if (abs >= 1e-3) return (a * 1e3).toPrecision(3) + " mA";
    if (abs >= 1e-6) return (a * 1e6).toPrecision(3) + " µA";
    if (abs >= 1e-9) return (a * 1e9).toPrecision(3) + " nA";
    return (a * 1e12).toPrecision(3) + " pA";
  }
  function fmtBytes(b) {
    if (b < 1024) return b + " B";
    if (b < 1048576) return (b / 1024).toFixed(1) + " KB";
    return (b / 1048576).toFixed(2) + " MB";
  }

  function getJunctionMeta(devId, cellKey) {
    const j = META[devId]?.junctions?.[cellKey];
    return j || { status: "untested", flags: [], note: "" };
  }

  async function saveJunctionMeta(devId, cellKey, patch) {
    if (!META[devId]) META[devId] = { device: devId, junctions: {} };
    const cur = getJunctionMeta(devId, cellKey);
    META[devId].junctions[cellKey] = { ...cur, ...patch };

    if (state.isServer) {
      try {
        await fetch("/api/metadata", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ device: devId, junctions: META[devId].junctions })
        });
      } catch {}
    } else {
      try {
        const lsKey = "rstack_meta_" + DATA.project;
        const all = JSON.parse(localStorage.getItem(lsKey) || "{}");
        all[devId] = META[devId];
        localStorage.setItem(lsKey, JSON.stringify(all));
      } catch {}
    }
  }

  function exportDeviceYaml(devId) {
    const junc = META[devId]?.junctions || {};
    const lines = [`device: ${devId}`, `junctions:`];
    for (const [k, v] of Object.entries(junc)) {
      if (v.status === "untested" && (!v.flags || !v.flags.length) && !v.note) continue;
      lines.push(`  ${k}:`);
      lines.push(`    status: ${v.status || "untested"}`);
      lines.push(`    flags: [${(v.flags || []).map(x => `"${x}"`).join(", ")}]`);
      lines.push(`    note: ${JSON.stringify(v.note || "")}`);
    }
    return lines.join("\\n") + "\\n";
  }

  function matchesFilters(dev) {
    if (!state.search) return true;
    const q = state.search.toLowerCase();
    return [dev.id, dev.lot, dev.name, ...dev.chip_ids, ...dev.studies].join(" ").toLowerCase().includes(q);
  }

  function renderSidebar() {
    const visible = DATA.devices.filter(matchesFilters);
    el.deviceCount.textContent = visible.length;
    const groups = new Map();
    for (const d of visible) {
      const s = (d.series || "other").toUpperCase() + "-series";
      if (!groups.has(s)) groups.set(s, []);
      groups.get(s).push(d);
    }
    let html = "";
    for (const [label, list] of groups.entries()) {
      html += `<div class="series-label">${esc(label)}</div>`;
      for (const d of list) {
        const active = state.selectedDeviceId === d.id ? "active" : "";
        const cbDot = `<span class="cb-dot ${d.junction_count === 0 ? "unmeasured" : ""}"></span>`;
        html += `
          <button class="dev-item ${active}" data-device="${esc(d.id)}">
            <span class="dev-name">${cbDot}<span class="dev-lot">${esc(d.lot)}</span><span class="dev-subid">${esc(d.id)}</span></span>
            <span class="dev-right">${d.file_count}</span>
          </button>`;
      }
    }
    el.deviceList.innerHTML = html || `<div class="empty">No devices match.</div>`;
  }

  function activeOverlayColorMap() {
    const map = new Map();
    state.selectedIds.slice(0, 12).forEach((id, idx) => {
      const r = recMap.get(id);
      if (r && r.row !== null) {
        const key = `r${r.row}-c${r.col}`;
        if (!map.has(key)) map.set(key, NATURE_PALETTE[idx % NATURE_PALETTE.length]);
      }
    });
    return map;
  }

  function renderCrossbarDock(dev) {
    if (!dev) { el.crossbarDock.innerHTML = ""; return; }
    const rows = dev.rows || 6;
    const cols = dev.cols || 6;
    const padL = 26, padT = 20, step = 36;
    const w = padL + cols * step + 10;
    const h = padT + rows * step + 10;
    const maxCount = Math.max(1, ...Object.values(dev.cells));
    const activeCells = Object.keys(dev.cells).length;
    const overlayColors = activeOverlayColorMap();

    let svg = `<svg class="cb-svg" viewBox="0 0 ${w} ${h}" role="img" aria-label="Crossbar ${rows}x${cols}">`;
    for (let c = 1; c <= cols; c++) {
      const x = padL + (c - 1) * step + step / 2;
      svg += `<rect x="${x - 3.5}" y="${padT - 6}" width="7" height="${rows * step + 12}" rx="1.5" fill="#0f766e" opacity="0.65"/>`;
      svg += `<text x="${x}" y="${padT - 10}" text-anchor="middle" font-size="9.5" font-family="var(--mono)" fill="#475569">C${c}</text>`;
    }
    for (let r = 1; r <= rows; r++) {
      const y = padT + (r - 1) * step + step / 2;
      svg += `<rect x="${padL - 6}" y="${y - 2.5}" width="${cols * step + 12}" height="5" rx="1.5" fill="#c2410c" opacity="0.68"/>`;
      svg += `<text x="${padL - 10}" y="${y + 3}" text-anchor="end" font-size="9.5" font-family="var(--mono)" fill="#475569">R${r}</text>`;
    }
    for (let r = 1; r <= rows; r++) {
      for (let c = 1; c <= cols; c++) {
        const key = `r${r}-c${c}`;
        const n = dev.cells[key] || 0;
        const ord = (dev.cell_order || {})[key] || 0;
        const jMeta = getJunctionMeta(dev.id, key);
        const x = padL + (c - 1) * step + step / 2;
        const y = padT + (r - 1) * step + step / 2;
        const sel = state.selectedCell === key ? "selected" : "";
        let fill, textCol, cellText;
        if (state.mapMode === "order") {
          fill = ord === 0 ? "#f1f5f9" : "#1e40af";
          textCol = ord === 0 ? "#94a3b8" : "#ffffff";
          cellText = ord > 0 ? String(ord) : "—";
        } else if (state.mapMode === "status" && jMeta.status && jMeta.status !== "untested") {
          fill = (STATUS_COLORS[jMeta.status] || STATUS_COLORS.untested).fill;
          textCol = (STATUS_COLORS[jMeta.status] || STATUS_COLORS.untested).text;
          cellText = n > 0 ? String(n) : "—";
        } else {
          fill = n === 0 ? "#f1f5f9" : (n >= maxCount * 0.7 ? "#0f766e" : "#14b8a6");
          textCol = n === 0 ? "#94a3b8" : "#ffffff";
          cellText = n > 0 ? String(n) : "—";
        }
        const traceRing = overlayColors.get(key);
        const strokeCol = traceRing || (n === 0 ? "#cbd5e1" : "#ffffff");
        const strokeW = traceRing ? 2.4 : 1.1;
        svg += `
          <g class="cb-node ${sel}" data-cell="${key}">
            <title>${esc(dev.id)} ${key} (${jMeta.status}): ${n} files${ord ? ", probe #" + ord : ""}</title>
            <rect class="pad" x="${x - 10.5}" y="${y - 10.5}" width="21" height="21" rx="3.5" fill="${fill}" stroke="${strokeCol}" stroke-width="${strokeW}"/>
            <text x="${x}" y="${y + 3}" text-anchor="middle" font-size="9" font-weight="700" font-family="var(--mono)" fill="${textCol}">${cellText}</text>
          </g>`;
      }
    }
    svg += `</svg>`;

    el.crossbarDock.innerHTML = `
      <div class="dock-scope-row">
        <button class="scope-btn ${state.scopeFilter === "device" ? "active" : ""}" data-scope="device">Fabrication (${dev.device_wide_count})</button>
        <button class="scope-btn ${state.scopeFilter === "junction" ? "active" : ""}" data-scope="junction">Crossbar DC (${dev.junction_count})</button>
      </div>
      <div style="display:flex;align-items:center;justify-content:space-between;font-size:11px;font-weight:700;color:var(--ink-2)">
        <span>Crossbar ${rows}×${cols} (${activeCells}/${rows * cols})</span>
        <div style="display:flex;gap:4px">
          <button class="btn-xs" id="toggleMapMode" title="Cycle Status / Count / Order">${state.mapMode === "status" ? "Map: Status" : (state.mapMode === "order" ? "Map: Order" : "Map: Count")}</button>
          ${state.selectedCell ? `<button class="btn-xs" id="clearCell">All</button>` : ""}
        </div>
      </div>
      ${svg}
      <div class="stack-bar">
        <div class="stack-layer" style="background:#d96b27">Cu</div>
        <div class="stack-layer" style="background:#6d28d9">eC</div>
        <div class="stack-layer" style="background:#3b271c">PDA</div>
        <div class="stack-layer" style="background:#2a7f8e">ITO</div>
      </div>`;
  }

  function niceTicks(minV, maxV, count = 4) {
    const span = maxV - minV || 1;
    const rawStep = span / (count - 1);
    const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
    const norm = rawStep / mag;
    const step = (norm <= 1.5 ? 1 : norm <= 3 ? 2 : norm <= 7 ? 5 : 10) * mag;
    const start = Math.ceil(minV / step) * step;
    const ticks = [];
    for (let v = start; v <= maxV + step * 1e-6; v += step) {
      ticks.push(Number(v.toPrecision(6)));
      if (ticks.length >= 6) break;
    }
    return ticks.length >= 2 ? ticks : [minV, (minV + maxV) / 2, maxV];
  }

  function logTicks(minExp, maxExp) {
    const lo = Math.floor(minExp), hi = Math.ceil(maxExp);
    const step = (hi - lo) <= 5 ? 1 : ((hi - lo) <= 10 ? 2 : 3);
    const ticks = [];
    for (let e = lo; e <= hi; e += step) ticks.push(e);
    return ticks;
  }

  function fmtSup(n) {
    const map = { "-": "⁻", "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹" };
    return String(n).split("").map(c => map[c] || c).join("");
  }

  function siScaleCurrent(maxAbs) {
    if (!maxAbs || maxAbs >= 1) return { factor: 1, unit: "A" };
    if (maxAbs >= 1e-3) return { factor: 1e3, unit: "mA" };
    if (maxAbs >= 1e-6) return { factor: 1e6, unit: "µA" };
    if (maxAbs >= 1e-9) return { factor: 1e9, unit: "nA" };
    return { factor: 1e12, unit: "pA" };
  }

  function fmtDecimalTick(v) {
    return Math.abs(v) < 1e-12 ? "0" : Number(v.toPrecision(3)).toString();
  }

  function drawNaturePlot(canvas, recs) {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const W = Math.max(260, rect.width);
    const H = 300;
    canvas.width = W * dpr;
    canvas.height = H * dpr;
    const ctx = canvas.getContext("2d");
    ctx.scale(dpr, dpr);
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, W, H);

    const valid = recs.filter(r => r && r.preview && r.preview.x.length);
    if (!valid.length) {
      ctx.fillStyle = "#666666";
      ctx.font = "11px Arial, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("No trace data for this selection", W / 2, H / 2);
      return;
    }

    const firstKind = valid[0].preview.kind;
    const sameKind = valid.filter(r => r.preview.kind === firstKind);
    const useLog = firstKind === "iv" && state.logScale;
    const isOpenFrame = firstKind === "ca";

    let rawMaxAbsY = 0;
    if (!useLog) {
      for (const r of sameKind.slice(0, 12)) {
        for (const y of r.preview.y) {
          const ay = Math.abs(y);
          if (ay > rawMaxAbsY) rawMaxAbsY = ay;
        }
      }
    }
    const si = useLog ? { factor: 1, unit: "A" } : siScaleCurrent(rawMaxAbsY);

    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    const series = sameKind.slice(0, 12).map(r => {
      const p = r.preview;
      const xs = p.x;
      const ys = useLog ? p.y.map(v => Math.log10(Math.max(Math.abs(v), 1e-12))) : p.y.map(v => v * si.factor);
      for (const x of xs) { if (x < minX) minX = x; if (x > maxX) maxX = x; }
      for (const y of ys) { if (y < minY) minY = y; if (y > maxY) maxY = y; }
      return { rec: r, xs, ys };
    });

    let yTicks;
    if (useLog) {
      minY = Math.floor(minY);
      maxY = Math.ceil(maxY);
      if (maxY === minY) maxY = minY + 1;
      yTicks = logTicks(minY, maxY);
    } else {
      const padY = (maxY - minY || 1) * 0.06;
      minY -= padY; maxY += padY;
      yTicks = niceTicks(minY, maxY, 4);
    }
    const spanX = maxX - minX || 1;
    const spanY = maxY - minY || 1;

    const m = { l: 56, r: 14, t: 14, b: 38 };
    const pw = W - m.l - m.r;
    const ph = H - m.t - m.b;
    const tx = x => m.l + ((x - minX) / spanX) * pw;
    const ty = y => m.t + ph - ((y - minY) / spanY) * ph;

    const dashes = [[], [6, 3], [2, 2]];
    ctx.save();
    ctx.beginPath();
    ctx.rect(m.l, m.t, pw, ph);
    ctx.clip();
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    series.forEach((s, idx) => {
      const col = NATURE_PALETTE[idx % NATURE_PALETTE.length];
      const isDim = state.hoveredRecId !== null && state.hoveredRecId !== s.rec.id;
      ctx.globalAlpha = isDim ? 0.18 : 1.0;
      ctx.strokeStyle = col;
      ctx.lineWidth = state.hoveredRecId === s.rec.id ? 2.1 : 1.35;
      ctx.setLineDash(dashes[Math.floor(idx / NATURE_PALETTE.length) % dashes.length]);
      ctx.beginPath();
      for (let i = 0; i < s.xs.length; i++) {
        const cx = tx(s.xs[i]), cy = ty(s.ys[i]);
        if (i === 0) ctx.moveTo(cx, cy);
        else ctx.lineTo(cx, cy);
      }
      ctx.stroke();
      if (state.showMarkers) {
        ctx.setLineDash([]);
        ctx.fillStyle = col;
        for (let i = 0; i < s.xs.length; i++) {
          ctx.beginPath();
          ctx.arc(tx(s.xs[i]), ty(s.ys[i]), 1.8, 0, Math.PI * 2);
          ctx.fill();
        }
      }
    });
    ctx.restore();
    ctx.globalAlpha = 1.0;

    ctx.strokeStyle = "#000000";
    ctx.lineWidth = 1.1;
    ctx.setLineDash([]);
    if (isOpenFrame) {
      ctx.beginPath(); ctx.moveTo(m.l, m.t); ctx.lineTo(m.l, m.t + ph); ctx.lineTo(m.l + pw, m.t + ph); ctx.stroke();
    } else {
      ctx.strokeRect(m.l, m.t, pw, ph);
    }

    ctx.fillStyle = "#000000";
    ctx.font = "10px Arial, sans-serif";
    niceTicks(minX, maxX, 5).forEach(xv => {
      const xp = tx(xv);
      ctx.beginPath(); ctx.moveTo(xp, m.t + ph); ctx.lineTo(xp, m.t + ph + 4.5); ctx.stroke();
      ctx.textAlign = "center";
      ctx.fillText(fmtDecimalTick(xv), xp, m.t + ph + 15);
    });
    yTicks.forEach(yv => {
      const yp = ty(yv);
      ctx.beginPath(); ctx.moveTo(m.l, yp); ctx.lineTo(m.l - 4.5, yp); ctx.stroke();
      ctx.textAlign = "right";
      ctx.fillText(useLog ? `10${fmtSup(yv)}` : fmtDecimalTick(yv), m.l - 7, yp + 3.5);
    });

    ctx.font = "11px Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(valid[0].preview.xLabel, m.l + pw / 2, H - 6);
    ctx.save();
    ctx.translate(13, m.t + ph / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(useLog ? "|Current| (A)" : `Current (${si.unit})`, 0, 0);
    ctx.restore();

    if (series.length > 1) {
      ctx.font = "9.5px Arial, sans-serif";
      ctx.textAlign = "left";
      series.slice(0, 6).forEach((s, i) => {
        const ly = m.t + 12 + i * 13;
        ctx.strokeStyle = NATURE_PALETTE[i % NATURE_PALETTE.length];
        ctx.lineWidth = 1.6;
        ctx.beginPath(); ctx.moveTo(m.l + 8, ly - 3); ctx.lineTo(m.l + 20, ly - 3); ctx.stroke();
        ctx.fillStyle = "#000000";
        const label = `${s.rec.row !== null ? "r" + s.rec.row + "-c" + s.rec.col : s.rec.study}${s.rec.idx ? " #" + s.rec.idx : ""}`;
        ctx.fillText(label, m.l + 24, ly);
      });
    }
  }

  function dimValue(r, dim) {
    const p = r.preview || {};
    if (dim === "scope") return r.scope === "device" ? "Fabrication (CV / CA)" : `Junction r${r.row}-c${r.col}`;
    if (dim === "vRange") return r.scope === "device" ? r.study : (p.vRange || p.sweep || r.study);
    if (dim === "step_icc") {
      if (r.scope === "device") return r.remarks || r.date;
      const parts = [p.compliance ? `Icc ${p.compliance}` : "", p.step ? `step ${p.step}` : ""].filter(Boolean);
      return parts.length ? parts.join(" · ") : "(default)";
    }
    if (dim === "study") return r.study;
    if (dim === "remark") return r.remarks || "(no remark)";
    return "All";
  }

  function buildGroupTree(records, dims) {
    if (!dims.length) return { items: records, children: null };
    const [head, ...tail] = dims;
    const buckets = new Map();
    for (const r of records) {
      const k = dimValue(r, head);
      if (!buckets.has(k)) buckets.set(k, []);
      buckets.get(k).push(r);
    }
    const children = new Map();
    for (const [k, recs] of buckets.entries()) {
      children.set(k, buildGroupTree(recs, tail));
    }
    return { items: records, children };
  }

  function condLabel(r) {
    const p = r.preview || {};
    return [p.vRange || r.study, p.compliance, p.step ? `step ${p.step}` : ""].filter(Boolean).join(" · ");
  }

  function renderSequenceStrip(dcRecords) {
    if (!state.selectedCell || !dcRecords.length) return "";
    const batches = [];
    for (const r of dcRecords) {
      const cond = condLabel(r);
      const last = batches[batches.length - 1];
      if (last && last.cond === cond) {
        last.items.push(r);
      } else {
        batches.push({ cond, start: r.timestamp.slice(11, 16), items: [r] });
      }
    }
    const pills = batches.map((b, i) => {
      const arrow = i > 0 ? `<span class="seq-arrow">→</span>` : "";
      const ids = b.items.slice(0, 12).map(x => x.id).join(",");
      return `${arrow}<button class="seq-step" data-group-ids="${ids}" title="Click to overlay this batch"><span class="mono" style="color:var(--ink-3)">${esc(b.start)}</span><span>${esc(b.cond)}</span><span class="grp-cnt">×${b.items.length}</span></button>`;
    }).join("");
    return `<div class="seq-strip" style="border:1px solid var(--border-strong);border-radius:8px;margin-bottom:10px"><span class="seq-lbl">Run Sequence</span>${pills}</div>`;
  }

  function renderFabSection(fabRecords, devId) {
    if (!fabRecords.length || state.scopeFilter === "junction" || state.selectedCell) return "";
    const fabKey = `${devId}|__fab__`;
    const isCol = state.collapsedGroups.has(fabKey);
    const rows = fabRecords.map(r => {
      const selIdx = state.selectedIds.indexOf(r.id);
      const isSel = selIdx !== -1;
      const swatch = isSel
        ? `<span class="color-swatch" style="background:${NATURE_PALETTE[selIdx % NATURE_PALETTE.length]}"></span>`
        : "";
      return `
        <tr class="data-row ${isSel ? "selected" : ""}" data-rec="${r.id}">
          <td style="width:48px"><div class="chk-cell"><input type="checkbox" data-chk="${r.id}" ${isSel ? "checked" : ""} aria-label="Select trace">${swatch}</div></td>
          <td><span class="tag study">${esc(r.study)}</span></td>
          <td class="mono">${esc(r.timestamp)}</td>
          <td>${r.remarks ? `<span class="tag remark">${esc(r.remarks)}</span>` : "—"}</td>
        </tr>`;
    }).join("");

    return `
      <div class="sec-block">
        <div class="sec-block-head">
          <div class="sec-left" data-toggle-group="${esc(fabKey)}">
            <span class="grp-caret">${isCol ? "▸" : "▾"}</span>
            <span>Fabrication</span>
            <span class="grp-cnt">(${fabRecords.length})</span>
          </div>
          <button class="btn-xs" data-group-ids="${fabRecords.slice(0, 12).map(x => x.id).join(",")}">Overlay</button>
        </div>
        ${isCol ? "" : `
          <table>
            <thead><tr><th style="width:48px"></th><th>Study</th><th>Timestamp</th><th>Remarks</th></tr></thead>
            <tbody>${rows}</tbody>
          </table>`}
      </div>`;
  }

  function renderDcRowsCompact(items, showJunction) {
    return items.map(r => {
      const selIdx = state.selectedIds.indexOf(r.id);
      const isSel = selIdx !== -1;
      const swatch = isSel
        ? `<span class="color-swatch" style="background:${NATURE_PALETTE[selIdx % NATURE_PALETTE.length]}"></span>`
        : "";
      const p = r.preview || {};
      const runTag = r.idx ? `#${r.idx}` : r.timestamp.slice(11);
      const iMaxStr = p.iMax ? fmtCurrentSI(p.iMax) : "—";
      return `
        <tr class="data-row ${isSel ? "selected" : ""}" data-rec="${r.id}">
          <td style="width:48px"><div class="chk-cell"><input type="checkbox" data-chk="${r.id}" ${isSel ? "checked" : ""} aria-label="Overlay trace">${swatch}</div></td>
          ${showJunction ? `<td class="mono">R${r.row}-C${r.col}</td>` : ""}
          <td class="mono">${esc(runTag)}</td>
          <td class="mono">${esc(r.timestamp.slice(11))}</td>
          <td class="mono">${esc(iMaxStr)}</td>
          <td>${r.remarks ? `<span class="tag remark">${esc(r.remarks)}</span>` : "—"}</td>
        </tr>`;
    }).join("");
  }

  function renderDcCards(dcRecords, devId) {
    if (!dcRecords.length) {
      const msg = state.selectedCell
        ? `No DC measurements recorded for junction ${state.selectedCell.toUpperCase()}.`
        : "No DC characterization sweeps recorded yet.";
      return `<div class="sec-block"><div class="empty">${esc(msg)}</div></div>`;
    }

    if (state.groupPreset === "none") {
      return `
        <div class="sec-block">
          <table>
            <thead><tr><th style="width:48px"></th><th>Junction</th><th>Run</th><th>Time</th><th>|I| max</th><th>Remark</th></tr></thead>
            <tbody>${renderDcRowsCompact(dcRecords.slice(0, 350), true)}</tbody>
          </table>
        </div>`;
    }

    if (state.groupPreset === "vRange>step_icc>scope") {
      // Group by Condition first, then list junctions inside
      const byCond = new Map();
      for (const r of dcRecords.slice(0, 350)) {
        const ck = condLabel(r);
        if (!byCond.has(ck)) byCond.set(ck, []);
        byCond.get(ck).push(r);
      }
      let html = `<div class="dc-cards">`;
      for (const [ck, items] of byCond.entries()) {
        const key = `${devId}|cond:${ck}`;
        const isCol = state.collapsedGroups.has(key);
        const t0 = items[0].timestamp.slice(11, 16);
        const t1 = items[items.length - 1].timestamp.slice(11, 16);
        const tSpan = t0 === t1 ? t0 : `${t0}–${t1}`;
        html += `
          <div class="j-card">
            <div class="j-card-head">
              <div class="j-card-left" data-toggle-group="${esc(key)}">
                <span class="grp-caret">${isCol ? "▸" : "▾"}</span>
                <span>${esc(ck)}</span>
                <span class="grp-cnt">(${items.length})</span>
                <span class="grp-time">${esc(tSpan)}</span>
              </div>
              <button class="btn-xs" data-group-ids="${items.slice(0, 12).map(x => x.id).join(",")}">Overlay</button>
            </div>
            ${isCol ? "" : `
              <table>
                <thead><tr><th style="width:48px"></th><th>Junction</th><th>Run</th><th>Time</th><th>|I| max</th><th>Remark</th></tr></thead>
                <tbody>${renderDcRowsCompact(items, true)}</tbody>
              </table>`}
          </div>`;
      }
      return html + `</div>`;
    }

    // Default: One distinct Card per Junction, with Condition batches inside!
    const byCell = new Map();
    for (const r of dcRecords.slice(0, 350)) {
      const cellKey = `r${r.row}-c${r.col}`;
      if (!byCell.has(cellKey)) byCell.set(cellKey, []);
      byCell.get(cellKey).push(r);
    }

    let html = `<div class="dc-cards">`;
    for (const [cellKey, cellItems] of byCell.entries()) {
      const cardKey = `${devId}|cell:${cellKey}`;
      const isCol = state.collapsedGroups.has(cardKey);
      const t0 = cellItems[0].timestamp.slice(11, 16);
      const t1 = cellItems[cellItems.length - 1].timestamp.slice(11, 16);
      const tSpan = t0 === t1 ? t0 : `${t0}–${t1}`;
      const jMeta = getJunctionMeta(devId, cellKey);
      const stPill = jMeta.status && jMeta.status !== "untested"
        ? `<span class="tag">${esc(jMeta.status)}</span>` : "";

      let bodyHtml = "";
      if (!isCol) {
        const subKeyFn = state.groupPreset === "scope>remark"
          ? (r => r.remarks || "(no remark)")
          : condLabel;
        const batches = new Map();
        for (const r of cellItems) {
          const bk = subKeyFn(r);
          if (!batches.has(bk)) batches.set(bk, []);
          batches.get(bk).push(r);
        }
        for (const [bk, bItems] of batches.entries()) {
          const bt0 = bItems[0].timestamp.slice(11, 16);
          const bt1 = bItems[bItems.length - 1].timestamp.slice(11, 16);
          const btSpan = bt0 === bt1 ? bt0 : `${bt0}–${bt1}`;
          bodyHtml += `
            <div class="batch-head">
              <div><span>${esc(bk)}</span> <span class="grp-cnt">(${bItems.length})</span> <span class="grp-time">${esc(btSpan)}</span></div>
              <button class="btn-xs" data-group-ids="${bItems.slice(0, 12).map(x => x.id).join(",")}">Overlay</button>
            </div>
            <table>
              <thead><tr><th style="width:48px"></th><th>Run</th><th>Time</th><th>|I| max</th><th>Remark</th></tr></thead>
              <tbody>${renderDcRowsCompact(bItems, false)}</tbody>
            </table>`;
        }
      }

      html += `
        <div class="j-card">
          <div class="j-card-head">
            <div class="j-card-left" data-toggle-group="${esc(cardKey)}">
              <span class="grp-caret">${isCol ? "▸" : "▾"}</span>
              <span class="j-badge">${esc(cellKey.toUpperCase())}</span>
              ${stPill}
              <span class="grp-cnt">${cellItems.length} runs</span>
              <span class="grp-time">${esc(tSpan)}</span>
            </div>
            <button class="btn-xs" data-group-ids="${cellItems.slice(0, 12).map(x => x.id).join(",")}">Overlay</button>
          </div>
          ${bodyHtml}
        </div>`;
    }
    return html + `</div>`;
  }

  function renderCenterAndRight() {
    const dev = devMap.get(state.selectedDeviceId);
    renderCrossbarDock(dev);
    if (!dev) {
      el.centerPane.innerHTML = `<div class="empty">Select a device on the left.</div>`;
      el.rightPane.innerHTML = "";
      return;
    }

    let devRecords = DATA.records.filter(r => r.device_key === dev.id);
    if (state.scopeFilter !== "ALL") devRecords = devRecords.filter(r => r.scope === state.scopeFilter);
    if (state.studyFilter !== "ALL") devRecords = devRecords.filter(r => r.study === state.studyFilter);
    const filteredRecords = state.selectedCell
      ? devRecords.filter(r => `r${r.row}-c${r.col}` === state.selectedCell)
      : devRecords;

    const validIds = new Set(filteredRecords.map(r => r.id));
    state.selectedIds = state.selectedIds.filter(id => validIds.has(id));
    if (!state.selectedIds.length && filteredRecords.length) {
      state.selectedIds = [filteredRecords[0].id];
    }
    const activeRecs = state.selectedIds.map(id => recMap.get(id)).filter(Boolean);
    const primary = activeRecs[0] || null;

    let scopeBadge = "";
    if (state.selectedCell) scopeBadge = `<span class="scope-pill cell">Junction ${esc(state.selectedCell.toUpperCase())}</span>`;
    else if (state.scopeFilter === "device") scopeBadge = `<span class="scope-pill whole">Fabrication</span>`;

    let dims = state.groupPreset === "none" ? [] : state.groupPreset.split(">");
    if (state.selectedCell) dims = dims.filter(d => d !== "scope");

    const fabRecords = filteredRecords.filter(r => r.scope === "device").sort((a, b) => a.timestamp.localeCompare(b.timestamp));
    const dcRecords = filteredRecords.filter(r => r.scope === "junction").sort((a, b) => a.timestamp.localeCompare(b.timestamp) || a.id - b.id);
    const fabHtml = renderFabSection(fabRecords, dev.id);
    const seqStripHtml = renderSequenceStrip(dcRecords);

    const showDc = state.scopeFilter !== "device";
    const dcHtml = showDc ? `
      <div class="sec-block" style="background:transparent;border:none;box-shadow:none">
        <div class="sec-block-head" style="border:1px solid var(--border-strong);border-radius:8px;margin-bottom:10px">
          <div class="sec-left">
            <span>DC Characterization</span>
            <span class="grp-cnt">(${dcRecords.length})</span>
          </div>
        </div>
        ${seqStripHtml}
        ${renderDcCards(dcRecords, dev.id)}
      </div>` : "";

    el.centerPane.innerHTML = `
      <div class="center-head">
        <div class="center-title">
          <h1>${esc(dev.lot)}</h1>
          <span class="mono">${esc(dev.id)}</span>
          ${scopeBadge}
        </div>
        <div class="center-actions">
          <select id="groupBySel" class="sel-sm" aria-label="Multi-level grouping">
            <option value="scope>vRange>step_icc" ${state.groupPreset === "scope>vRange>step_icc" ? "selected" : ""}>Group: Junction → Voltage → Icc·Step</option>
            <option value="vRange>step_icc>scope" ${state.groupPreset === "vRange>step_icc>scope" ? "selected" : ""}>Group: Voltage → Icc·Step → Junction</option>
            <option value="scope>remark" ${state.groupPreset === "scope>remark" ? "selected" : ""}>Group: Junction → Remark</option>
            <option value="none" ${state.groupPreset === "none" ? "selected" : ""}>No grouping</option>
          </select>
          <span style="font-size:11.5px;color:var(--ink-3);font-variant-numeric:tabular-nums">${filteredRecords.length} files</span>
        </div>
      </div>
      <div class="table-scroll">
        ${fabHtml}
        ${dcHtml}
      </div>
    `;

    const p = primary && primary.preview ? primary.preview : null;
    const frameName = p && p.kind === "ca" ? "nature-open" : "nature-single";
    const activeCell = state.selectedCell || (primary && primary.row !== null ? `r${primary.row}-c${primary.col}` : null);
    const jMeta = activeCell ? getJunctionMeta(dev.id, activeCell) : null;

    const kvHtml = primary ? (primary.scope === "device" ? `
      <div class="kv-grid">
        <div class="kv-item"><span class="kv-k">Stage</span><span class="kv-v">Fabrication (${esc(primary.study)})</span></div>
        <div class="kv-item"><span class="kv-k">Timestamp</span><span class="kv-v">${esc(primary.timestamp)}</span></div>
        <div class="kv-item"><span class="kv-k">Remarks</span><span class="kv-v">${esc(primary.remarks || "—")}</span></div>
        <div class="kv-item"><span class="kv-k">Points / Size</span><span class="kv-v">${p ? p.nPts + " pts" : "—"} · ${fmtBytes(primary.size)}</span></div>
      </div>` : `
      <div class="kv-grid">
        <div class="kv-item"><span class="kv-k">Junction</span><span class="kv-v">r${primary.row}-c${primary.col}</span></div>
        <div class="kv-item"><span class="kv-k">Sweep</span><span class="kv-v">${esc(p && p.sweep ? p.sweep : "—")}</span></div>
        <div class="kv-item"><span class="kv-k">Icc · Step</span><span class="kv-v">${esc(p && p.compliance ? p.compliance : "—")}${p && p.step ? " · " + esc(p.step) : ""}</span></div>
        <div class="kv-item"><span class="kv-k">|I| max</span><span class="kv-v">${p && p.iMax ? p.iMax.toExponential(2) + " A" : "—"}</span></div>
      </div>`) : "";

    const flagCardHtml = activeCell && jMeta ? `
      <div class="flag-card">
        <div class="flag-head">
          <span>Junction ${esc(activeCell.toUpperCase())} Flag &amp; Note</span>
          ${!state.isServer ? `<button class="btn-xs" id="exportYamlBtn">Copy YAML</button>` : `<span style="font-size:10.5px;color:var(--ok)">auto-saved</span>`}
        </div>
        <div class="status-row">
          ${["ok", "short", "open", "noisy", "forming-only", "untested"].map(st =>
            `<button class="st-btn ${jMeta.status === st ? "active" : ""}" data-set-status="${st}" data-jcell="${esc(activeCell)}">${st}</button>`
          ).join("")}
        </div>
        <input id="jFlagsInput" class="flag-input" data-jcell="${esc(activeCell)}" value="${esc((jMeta.flags || []).join(", "))}" placeholder="Tags (comma-separated, e.g. volatile, skim-pass)">
        <textarea id="jNoteInput" class="note-input" data-jcell="${esc(activeCell)}" placeholder="Lab note for ${esc(activeCell)}...">${esc(jMeta.note || "")}</textarea>
      </div>` : "";

    el.rightPane.innerHTML = `
      <div class="plot-card">
        <div class="plot-head">
          <h2>${frameName} ${activeRecs.length > 1 ? `(${activeRecs.length} overlaid)` : ""}</h2>
          <div style="display:flex;gap:6px">
            <button class="btn-xs ${state.showMarkers ? "active" : ""}" id="toggleMarkers">Points</button>
            ${p && p.kind === "iv" ? `<button class="btn-xs ${state.logScale ? "active" : ""}" id="toggleLog">log |I|</button>` : ""}
          </div>
        </div>
        <canvas id="traceCanvas" class="trace"></canvas>
      </div>
      ${kvHtml}
      ${flagCardHtml}
      ${primary ? `
        <div class="file-box">
          <div style="display:flex;align-items:center;justify-content:space-between">
            <span style="font-size:11px;font-weight:700;color:var(--ink-2)">Raw File</span>
            <button class="btn-xs" data-copy="${esc(primary.path)}">Copy path</button>
          </div>
          <div class="file-path">${esc(primary.path)}</div>
        </div>` : ""}
    `;

    const canvas = document.getElementById("traceCanvas");
    if (canvas) drawNaturePlot(canvas, activeRecs);
  }

  function renderAll() {
    renderSidebar();
    renderCenterAndRight();
  }

  let dragMode = null;
  document.querySelectorAll(".resizer, .resizer-h").forEach(rz => {
    rz.addEventListener("mousedown", e => {
      dragMode = rz.dataset.resize;
      rz.classList.add("dragging");
      e.preventDefault();
    });
    rz.addEventListener("dblclick", () => {
      if (rz.dataset.resize === "left") {
        document.documentElement.style.setProperty("--left-w", "296px");
        localStorage.removeItem("rstack_dash_left");
      } else if (rz.dataset.resize === "right") {
        document.documentElement.style.setProperty("--right-w", "460px");
        localStorage.removeItem("rstack_dash_right");
      } else if (rz.dataset.resize === "dock") {
        document.documentElement.style.setProperty("--dock-h", "340px");
        localStorage.removeItem("rstack_dash_dock");
      }
      const canvas = document.getElementById("traceCanvas");
      if (canvas) drawNaturePlot(canvas, state.selectedIds.map(id => recMap.get(id)).filter(Boolean));
    });
  });

  window.addEventListener("mousemove", e => {
    if (!dragMode) return;
    if (dragMode === "left") {
      const w = Math.max(210, Math.min(520, e.clientX));
      document.documentElement.style.setProperty("--left-w", w + "px");
      localStorage.setItem("rstack_dash_left", w);
    } else if (dragMode === "right") {
      const w = Math.max(300, Math.min(720, window.innerWidth - e.clientX));
      document.documentElement.style.setProperty("--right-w", w + "px");
      localStorage.setItem("rstack_dash_right", w);
    } else if (dragMode === "dock") {
      const h = Math.max(140, Math.min(window.innerHeight - 180, window.innerHeight - e.clientY));
      document.documentElement.style.setProperty("--dock-h", h + "px");
      localStorage.setItem("rstack_dash_dock", h);
    }
    const canvas = document.getElementById("traceCanvas");
    if (canvas) drawNaturePlot(canvas, state.selectedIds.map(id => recMap.get(id)).filter(Boolean));
  });

  window.addEventListener("mouseup", () => {
    if (!dragMode) return;
    dragMode = null;
    document.querySelectorAll(".resizer.dragging").forEach(x => x.classList.remove("dragging"));
  });

  el.search.addEventListener("input", e => {
    state.search = e.target.value.trim();
    renderSidebar();
  });

  document.addEventListener("keydown", e => {
    if (e.key === "/" && document.activeElement !== el.search && !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
      e.preventDefault();
      el.search.focus();
    }
  });

  el.centerPane.addEventListener("mouseover", e => {
    const tr = e.target.closest("tr[data-rec]");
    const id = tr ? Number(tr.dataset.rec) : null;
    if (id !== state.hoveredRecId && state.selectedIds.length > 1) {
      state.hoveredRecId = state.selectedIds.includes(id) ? id : null;
      const canvas = document.getElementById("traceCanvas");
      if (canvas) drawNaturePlot(canvas, state.selectedIds.map(x => recMap.get(x)).filter(Boolean));
    }
  });
  el.centerPane.addEventListener("mouseleave", () => {
    if (state.hoveredRecId !== null) {
      state.hoveredRecId = null;
      const canvas = document.getElementById("traceCanvas");
      if (canvas) drawNaturePlot(canvas, state.selectedIds.map(x => recMap.get(x)).filter(Boolean));
    }
  });

  document.body.addEventListener("change", e => {
    if (e.target.id === "groupBySel") {
      state.groupPreset = e.target.value;
      state.collapsedGroups.clear();
      renderCenterAndRight();
      return;
    }
    if (e.target.id === "jFlagsInput") {
      const tags = e.target.value.split(",").map(s => s.trim()).filter(Boolean);
      saveJunctionMeta(state.selectedDeviceId, e.target.dataset.jcell, { flags: tags });
      return;
    }
    if (e.target.id === "jNoteInput") {
      saveJunctionMeta(state.selectedDeviceId, e.target.dataset.jcell, { note: e.target.value });
      return;
    }
    const chk = e.target.closest("[data-chk]");
    if (chk) {
      const id = Number(chk.dataset.chk);
      if (chk.checked) {
        if (!state.selectedIds.includes(id)) state.selectedIds.push(id);
      } else {
        state.selectedIds = state.selectedIds.filter(x => x !== id);
      }
      renderCenterAndRight();
    }
  });

  document.body.addEventListener("click", async e => {
    if (e.target.closest("[data-chk]")) return;
    const devBtn = e.target.closest("[data-device]");
    if (devBtn) {
      state.selectedDeviceId = devBtn.dataset.device;
      state.selectedCell = null;
      state.scopeFilter = "ALL";
      state.studyFilter = "ALL";
      state.selectedIds = [];
      renderSidebar();
      renderCenterAndRight();
      return;
    }
    const scopeBtn = e.target.closest("[data-scope]");
    if (scopeBtn) {
      const sc = scopeBtn.dataset.scope;
      state.scopeFilter = state.scopeFilter === sc ? "ALL" : sc;
      if (state.scopeFilter === "device") state.selectedCell = null;
      state.studyFilter = "ALL";
      state.selectedIds = [];
      renderCenterAndRight();
      return;
    }
    if (e.target.closest("[data-stage-reset]")) {
      state.studyFilter = "ALL";
      state.scopeFilter = "ALL";
      state.selectedCell = null;
      state.selectedIds = [];
      renderCenterAndRight();
      return;
    }
    const stBtn = e.target.closest("[data-stage-study]");
    if (stBtn) {
      state.studyFilter = stBtn.dataset.stageStudy;
      state.scopeFilter = stBtn.dataset.stageScope;
      if (state.scopeFilter === "device") state.selectedCell = null;
      state.selectedIds = [];
      renderCenterAndRight();
      return;
    }
    const cellNode = e.target.closest("[data-cell]");
    if (cellNode) {
      const c = cellNode.dataset.cell;
      state.selectedCell = state.selectedCell === c ? null : c;
      state.scopeFilter = state.selectedCell ? "junction" : "ALL";
      state.studyFilter = "ALL";
      state.selectedIds = [];
      renderCenterAndRight();
      return;
    }
    if (e.target.id === "clearCell") {
      state.selectedCell = null;
      state.scopeFilter = "ALL";
      renderCenterAndRight();
      return;
    }
    if (e.target.id === "toggleMapMode") {
      const modes = ["status", "count", "order"];
      state.mapMode = modes[(modes.indexOf(state.mapMode) + 1) % modes.length];
      renderCrossbarDock(devMap.get(state.selectedDeviceId));
      return;
    }
    if (e.target.id === "toggleLog") {
      state.logScale = !state.logScale;
      renderCenterAndRight();
      return;
    }
    if (e.target.id === "toggleMarkers") {
      state.showMarkers = !state.showMarkers;
      renderCenterAndRight();
      return;
    }
    const jStBtn = e.target.closest("[data-set-status]");
    if (jStBtn) {
      await saveJunctionMeta(state.selectedDeviceId, jStBtn.dataset.jcell, { status: jStBtn.dataset.setStatus });
      renderCenterAndRight();
      return;
    }
    if (e.target.id === "exportYamlBtn") {
      const yml = exportDeviceYaml(state.selectedDeviceId);
      navigator.clipboard?.writeText(yml);
      e.target.textContent = "Copied YAML";
      setTimeout(() => { e.target.textContent = "Copy YAML"; }, 1200);
      return;
    }
    const tgl = e.target.closest("[data-toggle-group]");
    if (tgl) {
      const k = tgl.dataset.toggleGroup;
      if (state.collapsedGroups.has(k)) state.collapsedGroups.delete(k);
      else state.collapsedGroups.add(k);
      renderCenterAndRight();
      return;
    }
    const grp = e.target.closest("[data-group-ids]");
    if (grp) {
      state.selectedIds = grp.dataset.groupIds.split(",").map(Number).filter(n => !isNaN(n)).slice(0, 12);
      renderCenterAndRight();
      return;
    }
    const copyBtn = e.target.closest("[data-copy]");
    if (copyBtn) {
      e.stopPropagation();
      navigator.clipboard?.writeText(copyBtn.dataset.copy);
      copyBtn.textContent = "Copied";
      setTimeout(() => { copyBtn.textContent = "Copy path"; }, 1000);
      return;
    }
    const tr = e.target.closest("tr[data-rec]");
    if (tr) {
      state.selectedIds = [Number(tr.dataset.rec)];
      renderCenterAndRight();
    }
  });

  window.addEventListener("resize", () => {
    const canvas = document.getElementById("traceCanvas");
    if (canvas) drawNaturePlot(canvas, state.selectedIds.map(id => recMap.get(id)).filter(Boolean));
  });

  renderAll();
})();
"""


def write_dashboard(out_dir, data):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(
        INDEX_HTML.replace("__TITLE__", html_lib.escape(data["project"])),
        encoding="utf-8",
    )
    (out_dir / "styles.css").write_text(STYLES_CSS, encoding="utf-8")
    (out_dir / "app.js").write_text(APP_JS, encoding="utf-8")
    payload = json.dumps(data, separators=(",", ":"))
    (out_dir / "data.js").write_text(f"window.__DASHBOARD_DATA__={payload};\n", encoding="utf-8")


def serve_dashboard(project, out_dir, port):
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(out_dir), **kwargs)

        def do_POST(self):
            if self.path != "/api/metadata":
                self.send_error(404)
                return
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            dev_id = body.get("device")
            junctions = body.get("junctions") or {}
            if not dev_id:
                self.send_error(400, "Missing device")
                return
            path = save_device_metadata(project, dev_id, junctions)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "path": str(path)}).encode("utf-8"))

        def log_message(self, fmt, *args):
            pass

    with socketserver.TCPServer(("127.0.0.1", port), Handler) as httpd:
        print(f"Serving dashboard at http://127.0.0.1:{port}/ (Ctrl+C to stop)")
        httpd.serve_forever()


def selftest():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        d1 = p / "data/raw/2026-12-01"
        d2 = p / "data/raw/2026-12-02"
        d1.mkdir(parents=True)
        d2.mkdir(parents=True)
        (d1 / "20261201-133500_autolab-usth.cv_[pda.q16-ito.2]_cv.deposition.txt").write_text(
            "Potential applied (V);Time (s);WE(1).Current (A)\n0.0;0.1;1e-7\n0.5;0.2;2e-7\n"
        )
        (d2 / "20261202-133700_keithley-2400.dual-sweep_[cu-ec-pda.q16-ito.2_r2-c3]_iv.dual-sweep_r.[skim]_001.txt").write_text(
            "LabVIEW Measurement\n***End_of_Header***\nX_Value\tUntitled\tUntitled 1\tUntitled 2\tComment\n"
            "\t0.00\t1e-9\t0\tVoltage list: 0.00;0.05;1.00;0.00;-1.00;0.00 | Compliance level: 0.000100\n"
            "\t0.05\t1e-6\t1\n"
        )
        save_device_metadata(p, "q16-ito.2", {"r2-c3": {"status": "ok", "flags": ["volatile"], "note": "good"}})
        data = scan_project(p, preview=True)
        assert data["metadata"]["q16-ito.2"]["junctions"]["r2-c3"]["status"] == "ok"
        iv_rec = [r for r in data["records"] if r["study"] == "iv.dual-sweep"][0]
        assert iv_rec["preview"]["vRange"] == "±1 V"
        out_dir = p / "dashboard"
        write_dashboard(out_dir, data)
        for fn in ("index.html", "styles.css", "app.js", "data.js"):
            assert (out_dir / fn).exists(), fn
    print("selftest passed")


def main():
    ap = argparse.ArgumentParser(description="Generate interactive multi-file Device & Crossbar Dashboard.")
    ap.add_argument("project", nargs="?", help="Project directory")
    ap.add_argument("--out", help="Output dashboard directory (default: <project>/dashboard)")
    ap.add_argument("--no-preview", action="store_true", help="Skip trace preview extraction")
    ap.add_argument("--include-all", action="store_true", help="Include non-device electrodes/coupons")
    ap.add_argument("--serve", action="store_true", help="Run local server with live metadata saving")
    ap.add_argument("--port", type=int, default=8765, help="Port for --serve (default: 8765)")
    ap.add_argument("--open", action="store_true", help="Open dashboard in default browser")
    ap.add_argument("--selftest", action="store_true", help="Run self-tests")
    args = ap.parse_args()

    if args.selftest:
        selftest()
        return
    if not args.project:
        ap.error("PROJECT_DIR is required unless --selftest is given")

    project = Path(args.project).resolve()
    out_dir = Path(args.out).resolve() if args.out else project / "dashboard"
    data = scan_project(project, preview=not args.no_preview, include_all=args.include_all)
    write_dashboard(out_dir, data)
    print(f"Wrote {out_dir}/ ({len(data['devices'])} devices, {len(data['records'])} files)")
    if args.open:
        target = f"http://127.0.0.1:{args.port}/" if args.serve else str(out_dir / "index.html")
        subprocess.run(["open", target], check=False)
    if args.serve:
        serve_dashboard(project, out_dir, args.port)


if __name__ == "__main__":
    main()
