#!/usr/bin/env python3
"""Validate project-owned equipment indexes, data profiles (schema_version: 1), and filename grammars without raw-viewer.

Usage:
  validate_profile.py check PROFILE.yaml [--sample FILE ...] [--allow-v4]
  validate_profile.py check-index INDEX.yaml [--sample FILE ...]
  validate_profile.py eval-index EVALS.yaml
  validate_profile.py eval-display EVALS.yaml
  validate_profile.py grammar GRAMMAR.yaml --filename NAME [--filename NAME ...]
  validate_profile.py inspect FILE
  validate_profile.py stamp PROFILE.yaml FILE
  validate_profile.py summarize PROFILE.yaml FILE
  validate_profile.py --selftest
"""
from __future__ import annotations

import csv
import json
import re
import struct
import sys
import tempfile
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    sys.exit(f"PyYAML is required: {exc}")

FORMAT_KINDS = {"first-row-header", "prefix-header", "tabular", "binary"}
ROLES = {"channel", "progression", "skip"}
PROG_TYPES = {"time", "index", "custom"}
PROG_BEHAVIORS = {"discrete", "continuous"}
PLOT_KINDS = {"xy", "cyclic", "nyquist", "bode", "spectrum", "image", "time-series", "histogram"}
SCALES = {"linear", "log", "symlog"}
META_TYPES = {"number", "string", "time"}
DISPLAY_OPS = {"sweep_path", "step", "range", "duration", "max_abs", "count_distinct", "median", "n_rows", "pair"}
FLAG_CONDITIONS = {"present", "equals"}
FIELD_TYPES = {"datetime", "string", "number"}
BANNED_PROFILE_KEYS = {"instrument", "software_version", "valid_from", "valid_to", "supersedes", "filename", "revision"}
EQUIP_STATUSES = {"active", "external-access", "external-service", "retired"}
EQUIP_ID_RE = re.compile(r"^[a-z0-9-]+--[a-z0-9-]+$")
MODE_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PROFILE_ID_RE = re.compile(r"^[a-z0-9-]+/([a-z0-9-]+--[a-z0-9-]+_v[1-9]\d*)$")
BANNED_INDEX_KEYS = {"gives", "config_axes", "unit", "source_url"}
IBW_CHANNELS = (
    "HeightRetrace", "ZSensorRetrace", "DeflectionRetrace", "LateralRetrace",
    "PhaseRetrace", "AmplitudeRetrace", "HeightTrace", "ZSensorTrace",
    "DeflectionTrace", "LateralTrace", "PhaseTrace", "AmplitudeTrace",
)


def read_ibw_note(path: Path) -> tuple[dict[str, str], list[str], list[int]]:
    """Read Igor IBW v5 little-endian dimensions, channel labels, and note key:value pairs."""
    b = path.read_bytes()
    if len(b) < 384 or struct.unpack_from("<h", b, 0)[0] != 5:
        raise ValueError(f"{path.name}: not an Igor IBW v5 little-endian file")
    typ = struct.unpack_from("<h", b, 64 + 16)[0]
    dims = [d for d in struct.unpack_from("<4i", b, 64 + 68) if d]
    item_bytes = {2: 4, 4: 8}.get(typ)
    if not item_bytes or not dims:
        raise ValueError(f"{path.name}: unsupported IBW wave type {typ} or dims {dims}")
    data_count = 1
    for d in dims:
        data_count *= d
    note_bytes = b[64 + 320 + data_count * item_bytes :]
    note_text = note_bytes.decode("latin1", errors="ignore")
    full_text = b.decode("latin1", errors="ignore")
    channels = sorted(
        {(full_text.find(name), name) for name in IBW_CHANNELS if full_text.find(name) >= 0}
    )
    kv: dict[str, str] = {}
    for line in re.split(r"[\r\n]+", note_text):
        if ":" in line:
            k, v = line.split(":", 1)
            k = k.strip()
            if re.match(r"^[A-Za-z][A-Za-z0-9_ .()/-]*$", k):
                kv[k] = v.strip()
    return kv, [name for _, name in channels], dims


def read_text_head(path: Path, encodings: list[str] | None = None, max_lines: int = 80) -> list[str]:
    raw = path.read_bytes()
    for enc in (encodings or ["utf-8", "windows-1252", "iso-8859-1"]):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", errors="replace")
    return text.splitlines()[:max_lines]


def validate_profile(doc: dict, *, allow_v4: bool = False) -> list[str]:
    errs: list[str] = []
    if not isinstance(doc, dict):
        return ["profile root must be a YAML mapping"]
    ver = doc.get("schema_version")
    if ver == 4 and allow_v4:
        is_v4 = True
    elif ver == 1:
        is_v4 = False
    else:
        return [f"schema_version must be 1 (got {ver!r}; pass --allow-v4 for legacy raw-viewer profiles)"]

    if is_v4:
        for key in ("id", "revision", "instrument", "variants"):
            if key not in doc:
                errs.append(f"missing top-level key: {key}")
    else:
        for key in ("id", "equipment_id", "variants"):
            if not doc.get(key):
                errs.append(f"missing top-level key: {key}")
        for dup in sorted(BANNED_PROFILE_KEYS & set(doc.keys())):
            errs.append(f"profile must not duplicate index.yaml key '{dup}'")

    variants = doc.get("variants")
    if not isinstance(variants, dict) or not variants:
        return errs + ["variants must be a non-empty mapping"]

    for vname, var in variants.items():
        if not isinstance(var, dict):
            errs.append(f"variants.{vname} must be a mapping")
            continue
        if not is_v4:
            if not var.get("application_mode"):
                errs.append(f"variants.{vname}.application_mode is required")
        when = var.get("when")
        if not isinstance(when, dict) or not when:
            errs.append(f"variants.{vname}.when must be a non-empty mapping")

        fmt = var.get("format")
        if not isinstance(fmt, dict):
            errs.append(f"variants.{vname}.format is required")
            fmt = {}
        fkind = fmt.get("kind")
        if fkind not in FORMAT_KINDS:
            errs.append(f"variants.{vname}.format.kind must be one of {sorted(FORMAT_KINDS)} (got {fkind!r})")
        exts = fmt.get("extensions")
        if not isinstance(exts, list) or not exts or not all(isinstance(e, str) and e.startswith(".") for e in exts):
            errs.append(f"variants.{vname}.format.extensions must be a non-empty list of '.ext' strings")
        if fkind != "binary":
            if "delimiter" not in fmt:
                errs.append(f"variants.{vname}.format.delimiter is required for kind={fkind!r}")
        elif not is_v4 and not isinstance(var.get("binary"), dict):
            errs.append(f"variants.{vname}.binary is required when format.kind is 'binary'")

        meta = var.get("metadata", [])
        if not isinstance(meta, list):
            errs.append(f"variants.{vname}.metadata must be a list")
        else:
            for idx, m in enumerate(meta):
                if not isinstance(m, dict) or not m.get("key"):
                    errs.append(f"variants.{vname}.metadata[{idx}].key is required")
                    continue
                mtype = m.get("type")
                if mtype is not None and mtype not in META_TYPES:
                    errs.append(f"variants.{vname}.metadata[{idx}].type must be one of {sorted(META_TYPES)} (got {mtype!r})")

        cols = var.get("columns")
        if not isinstance(cols, dict) or not cols:
            errs.append(f"variants.{vname}.columns must be a non-empty mapping")
            cols = {}
        for cname, col in cols.items():
            if not isinstance(col, dict):
                errs.append(f"variants.{vname}.columns.{cname} must be a mapping")
                continue
            role = col.get("role")
            if role not in ROLES:
                errs.append(f"variants.{vname}.columns.{cname}.role must be one of {sorted(ROLES)} (got {role!r})")
                continue
            if role in ("channel", "progression"):
                for req in ("quantity", "unit", "label"):
                    if not col.get(req):
                        errs.append(f"variants.{vname}.columns.{cname}.{req} is required for role={role}")
                if not (col.get("header") or col.get("channel_name") or col.get("column_index") is not None):
                    errs.append(f"variants.{vname}.columns.{cname} needs header, channel_name, or column_index")
            if role == "progression":
                if col.get("type") not in PROG_TYPES:
                    errs.append(f"variants.{vname}.columns.{cname}.type must be one of {sorted(PROG_TYPES)} (got {col.get('type')!r})")
                if col.get("behavior") not in PROG_BEHAVIORS:
                    errs.append(f"variants.{vname}.columns.{cname}.behavior must be one of {sorted(PROG_BEHAVIORS)} (got {col.get('behavior')!r})")

        def _check_plot_spec(ps: object, label: str) -> None:
            if not isinstance(ps, dict):
                errs.append(f"{label} must be a mapping")
                return
            if not is_v4:
                pt = ps.get("type")
                if pt not in PLOT_KINDS:
                    errs.append(f"{label}.type must be one of {sorted(PLOT_KINDS)} (got {pt!r})")
            px = ps.get("x")
            if px not in cols:
                errs.append(f"{label}.x ({px!r}) is not a key in columns")
            elif cols.get(px, {}).get("role") == "skip":
                errs.append(f"{label}.x ({px!r}) cannot have role=skip")
            py = ps.get("y")
            if not isinstance(py, list) or not py:
                errs.append(f"{label}.y must be a non-empty list of column keys")
            else:
                for yk in py:
                    if yk not in cols:
                        errs.append(f"{label}.y entry ({yk!r}) is not a key in columns")
                    elif cols.get(yk, {}).get("role") == "skip":
                        errs.append(f"{label}.y entry ({yk!r}) cannot have role=skip")
            gb = ps.get("group_by")
            if gb is not None:
                if gb not in cols:
                    errs.append(f"{label}.group_by ({gb!r}) is not a key in columns")
                elif cols.get(gb, {}).get("role") != "progression":
                    errs.append(f"{label}.group_by ({gb!r}) must reference a progression column")
            sc = ps.get("scale")
            if isinstance(sc, dict):
                for ax, sv in sc.items():
                    if sv not in SCALES:
                        errs.append(f"{label}.scale.{ax} must be one of {sorted(SCALES)} (got {sv!r})")

        if is_v4:
            _check_plot_spec(var.get("plot"), f"variants.{vname}.plot")
        else:
            plots = var.get("plots")
            if plots is not None:
                if not isinstance(plots, dict) or "primary" not in plots:
                    errs.append(f"variants.{vname}.plots.primary is required when plots is present")
                else:
                    _check_plot_spec(plots.get("primary"), f"variants.{vname}.plots.primary")
                    secondary = plots.get("secondary")
                    if secondary is not None:
                        if not isinstance(secondary, dict) or not secondary:
                            errs.append(f"variants.{vname}.plots.secondary must be a non-empty mapping")
                        else:
                            for sname, sspec in secondary.items():
                                _check_plot_spec(sspec, f"variants.{vname}.plots.secondary.{sname}")

        disp = var.get("display")
        if disp is not None:
            meta_keys = {m["key"] for m in (meta if isinstance(meta, list) else []) if isinstance(m, dict) and m.get("key")}
            if not isinstance(disp, dict):
                errs.append(f"variants.{vname}.display must be a mapping")
            else:
                summ = disp.get("summary")
                if summ is not None:
                    if not isinstance(summ, list) or not summ:
                        errs.append(f"variants.{vname}.display.summary must be a non-empty list")
                    else:
                        for i, item in enumerate(summ):
                            lbl = f"variants.{vname}.display.summary[{i}]"
                            if not isinstance(item, dict):
                                errs.append(f"{lbl} must be a mapping")
                                continue
                            has_key = "key" in item
                            has_op = "op" in item
                            if has_key == has_op:
                                errs.append(f"{lbl} must set exactly one of 'key' or 'op'")
                            elif has_key:
                                if item["key"] not in meta_keys:
                                    errs.append(f"{lbl}.key ({item['key']!r}) is not declared in metadata")
                            else:
                                op = item["op"]
                                if op not in DISPLAY_OPS:
                                    errs.append(f"{lbl}.op must be one of {sorted(DISPLAY_OPS)} (got {op!r})")
                                elif op == "pair":
                                    srcs = item.get("sources")
                                    if not isinstance(srcs, list) or len(srcs) != 2 or not all(s in meta_keys for s in srcs):
                                        errs.append(f"{lbl}.sources must be 2 metadata keys for op=pair")
                                elif op != "n_rows":
                                    src = item.get("source")
                                    if src not in cols and src not in meta_keys:
                                        errs.append(f"{lbl}.source ({src!r}) must be a key in columns or metadata")
                                gb = item.get("group_by")
                                if gb is not None and gb not in cols:
                                    errs.append(f"{lbl}.group_by ({gb!r}) is not a key in columns")
                                md = item.get("mode")
                                if md is not None and md not in ("exact", "smooth"):
                                    errs.append(f"{lbl}.mode must be 'exact' or 'smooth' (got {md!r})")
                flags = disp.get("flags")
                if flags is not None:
                    if not isinstance(flags, list):
                        errs.append(f"variants.{vname}.display.flags must be a list")
                    else:
                        for i, fl in enumerate(flags):
                            lbl = f"variants.{vname}.display.flags[{i}]"
                            if not isinstance(fl, dict) or not fl.get("label"):
                                errs.append(f"{lbl} requires a label")
                                continue
                            if fl.get("key") not in meta_keys:
                                errs.append(f"{lbl}.key ({fl.get('key')!r}) is not declared in metadata")
                            cond = fl.get("when")
                            if cond not in FLAG_CONDITIONS:
                                errs.append(f"{lbl}.when must be one of {sorted(FLAG_CONDITIONS)} (got {cond!r})")
                            elif cond == "equals" and "value" not in fl:
                                errs.append(f"{lbl}.value is required when when='equals'")
                groups = disp.get("groups")
                if groups is not None:
                    if not isinstance(groups, dict):
                        errs.append(f"variants.{vname}.display.groups must be a mapping")
                    else:
                        for gname, gkeys in groups.items():
                            if not isinstance(gkeys, list) or not gkeys:
                                errs.append(f"variants.{vname}.display.groups.{gname} must be a non-empty list")
                            else:
                                for gk in gkeys:
                                    if gk not in meta_keys:
                                        errs.append(f"variants.{vname}.display.groups.{gname} references unknown metadata key {gk!r}")
    return errs


def variant_matches(var: dict, path: Path) -> bool:
    when = var.get("when") or {}
    fmt = var.get("format") or {}
    exts = when.get("extensions") or fmt.get("extensions") or []
    if exts and path.suffix.lower() not in {e.lower() for e in exts}:
        return False
    name = path.name
    for tok in when.get("filename_contains_all", []):
        if tok not in name:
            return False
    fregex = when.get("filename_regex")
    if fregex and not re.search(fregex, name):
        return False
    note_eq = when.get("note_equals") or {}
    kv_cache: dict[str, str] | None = None
    ch_cache: list[str] = []
    if fmt.get("kind") == "binary" and (note_eq or when.get("content_contains_any")):
        try:
            kv_cache, ch_cache, _ = read_ibw_note(path)
        except Exception:
            return False
    for k, want in note_eq.items():
        if kv_cache is None or kv_cache.get(k) != str(want):
            return False
    needles = when.get("content_contains_any", [])
    not_needles = when.get("content_not_contains_any", [])
    if needles or not_needles:
        if fmt.get("kind") == "binary":
            hay = "\n".join([*ch_cache, *(f"{k}: {v}" for k, v in (kv_cache or {}).items())])
        else:
            hay = "\n".join(read_text_head(path, fmt.get("encoding")))
        if needles and not any(n in hay for n in needles):
            return False
        if not_needles and any(n in hay for n in not_needles):
            return False
    return True


def validate_index(index_path: Path, samples: list[Path]) -> tuple[list[str], dict[str, list[str]], int]:
    """Validate index.yaml against rules R1-R11, every linked profile, and cross-profile match uniqueness."""
    doc = yaml.safe_load(index_path.read_text())
    errs: list[str] = []
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        return [f"index schema_version must be 1 (got {doc.get('schema_version') if isinstance(doc, dict) else type(doc).__name__})"], {}, 1
    equip_list = doc.get("equipment")
    if not isinstance(equip_list, list) or not equip_list:
        return ["index.equipment must be a non-empty list"], {}, 1
    seen_eq: set[str] = set()
    seen_pid: set[str] = set()
    by_model_loc: dict[tuple[str, str], list[dict]] = {}
    loaded: list[tuple[str, dict]] = []
    base = index_path.parent
    for idx, eq in enumerate(equip_list):
        if not isinstance(eq, dict):
            errs.append(f"R2: equipment[{idx}] must be a mapping")
            continue
        eid = eq.get("equipment_id")
        if not eid:
            errs.append(f"R2: equipment[{idx}].equipment_id is required")
            continue
        if not EQUIP_ID_RE.match(str(eid)):
            errs.append(f"R1: equipment[{eid}].equipment_id must match '<model>--<loc>' (lowercase ASCII, '--' separator, no '_' or '.')")
        if eid in seen_eq:
            errs.append(f"R3: duplicate equipment_id: {eid}")
        seen_eq.add(eid)
        for bad in sorted(BANNED_INDEX_KEYS & set(eq.keys())):
            errs.append(f"R7: equipment[{eid}] contains prohibited key '{bad}'")
        for req in ("provider", "model", "location", "status"):
            if not eq.get(req):
                errs.append(f"R2: equipment[{eid}].{req} is required")
        status = eq.get("status")
        if status not in EQUIP_STATUSES:
            errs.append(f"R5: equipment[{eid}].status must be one of {sorted(EQUIP_STATUSES)}")
        if eq.get("model") and eq.get("location"):
            key = (str(eq["model"]).strip().lower(), str(eq["location"]).strip().lower())
            by_model_loc.setdefault(key, []).append(eq)
        modes = eq.get("application_modes")
        declared_modes: set[str] = set()
        if not isinstance(modes, list) or not modes:
            errs.append(f"R2: equipment[{eid}].application_modes must be a non-empty list")
        else:
            for m in modes:
                if not isinstance(m, str) or not MODE_RE.match(m):
                    errs.append(f"R6: equipment[{eid}].application_modes entry {m!r} must be short kebab-case [a-z0-9-]+")
                elif m in declared_modes:
                    errs.append(f"R6: equipment[{eid}].application_modes duplicates {m!r}")
                else:
                    declared_modes.add(m)
        profs = eq.get("profiles")
        if not isinstance(profs, list) or not profs:
            errs.append(f"R2: equipment[{eid}].profiles must be a non-empty list")
            continue
        eq_pids: set[str] = set()
        for pr in profs:
            pid = pr.get("id")
            pfile = pr.get("file")
            if not pid or not pfile:
                errs.append(f"R2: equipment[{eid}].profiles entry needs id and file")
                continue
            for bad in sorted(BANNED_INDEX_KEYS & set(pr.keys())):
                errs.append(f"R7: profile[{pid}] contains prohibited key '{bad}'")
            pm = PROFILE_ID_RE.match(str(pid))
            if not pm:
                errs.append(f"R8: profile id {pid!r} must match '<namespace>/<equipment_id>_v<N>'")
            else:
                expected_stem = pm.group(1)
                if not expected_stem.startswith(f"{eid}_v"):
                    errs.append(f"R8: profile id {pid!r} does not match equipment_id {eid!r}")
                if Path(pfile).name != f"{expected_stem}.yaml":
                    errs.append(f"R8: profile file {pfile!r} must be named '{expected_stem}.yaml'")
            if pid in seen_pid:
                errs.append(f"R3: duplicate profile id in index: {pid}")
            seen_pid.add(pid)
            eq_pids.add(pid)
            sw = pr.get("software_version")
            if status in ("active", "external-access") and (not isinstance(sw, str) or not sw.strip()):
                errs.append(f"R5: profile {pid} requires software_version for status={status}")
            resolved = (base / Path(pfile).name) if not Path(pfile).exists() else Path(pfile)
            if not resolved.exists():
                resolved = index_path.parent.parent.parent / pfile
            if not resolved.exists():
                errs.append(f"R10: equipment[{eid}] profile file not found: {pfile}")
                continue
            pdoc = yaml.safe_load(resolved.read_text())
            perrs = validate_profile(pdoc)
            errs.extend(f"{pid}: {e}" for e in perrs)
            if not perrs:
                if pdoc.get("id") != pid:
                    errs.append(f"R10: {pid}: profile id {pdoc.get('id')!r} differs from index id")
                if pdoc.get("equipment_id") != eid:
                    errs.append(f"R10: {pid}: profile equipment_id {pdoc.get('equipment_id')!r} differs from index {eid!r}")
                for vn, vc in pdoc.get("variants", {}).items():
                    am = vc.get("application_mode")
                    if declared_modes and am not in declared_modes:
                        errs.append(f"R10: {pid}.{vn}: application_mode {am!r} not declared in equipment[{eid}].application_modes")
                loaded.append((pid, pdoc))
        ver_by_id: dict[str, int] = {}
        for pr in profs:
            pid = pr.get("id")
            pm = PROFILE_ID_RE.match(str(pid or ""))
            if pm:
                vm = re.search(r"_v([1-9]\d*)$", pm.group(1))
                if vm:
                    ver_by_id[pid] = int(vm.group(1))
        for pr in profs:
            sup = pr.get("supersedes")
            pid = pr.get("id")
            if sup is not None:
                if sup == pid or sup not in eq_pids:
                    errs.append(f"R9: profile {pid} supersedes {sup!r}, which is not an earlier profile under equipment[{eid}]")
                elif pid in ver_by_id and sup in ver_by_id and ver_by_id[sup] >= ver_by_id[pid]:
                    errs.append(f"R9: profile {pid} supersedes {sup!r}, which is not an earlier version (v{ver_by_id[sup]} >= v{ver_by_id[pid]})")
        # Detect any supersedes cycle even when version numbers are malformed/unparsed.
        sup_map = {pr.get("id"): pr.get("supersedes") for pr in profs if pr.get("id") and pr.get("supersedes")}
        for start in sup_map:
            seen_chain: set[str] = set()
            cur: str | None = start
            while cur in sup_map:
                if cur in seen_chain:
                    errs.append(f"R9: cyclic supersedes chain involving {cur!r} under equipment[{eid}]")
                    break
                seen_chain.add(cur)
                cur = sup_map[cur]
    for (model, loc), group in by_model_loc.items():
        if len(group) > 1:
            serials = [str(g.get("serial") or "").strip() for g in group]
            if any(not s for s in serials) or len(set(serials)) != len(serials):
                errs.append(f"R4: multiple entries for ({model}, {loc}) require distinct non-empty 'serial' fields")
    if errs:
        return errs, {}, 1
    matches: dict[str, list[str]] = {}
    rc = 0
    for s in samples:
        hits = [f"{pid}:{vn}" for pid, pdoc in loaded for vn, vc in pdoc["variants"].items() if variant_matches(vc, s)]
        matches[str(s)] = hits
        if len(hits) == 0:
            rc = max(rc, 3)
        elif len(hits) > 1:
            rc = max(rc, 2)
    return [], matches, rc


def eval_index(evals_path: Path) -> tuple[bool, list[dict]]:
    """Run synthetic registration eval cases against validate_index."""
    spec = yaml.safe_load(evals_path.read_text())
    results: list[dict] = []
    all_ok = True
    for case in spec.get("cases", []):
        cid = case["id"]
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            for eq in case.get("equipment", []):
                eid = eq["equipment_id"]
                modes = eq.get("application_modes", [])
                first_mode = modes[0] if modes and isinstance(modes[0], str) else "m"
                for pr in eq.get("profiles", []):
                    pf = d / Path(pr["file"]).name
                    pdoc = {
                        "schema_version": 1,
                        "id": pr["id"],
                        "equipment_id": eid,
                        "variants": {
                            "v": {
                                "application_mode": first_mode,
                                "when": {"extensions": [".txt"], "content_contains_any": ["X"]},
                                "format": {"kind": "first-row-header", "extensions": [".txt"], "delimiter": ";"},
                                "metadata": [],
                                "columns": {"x": {"role": "channel", "header": "X", "quantity": "voltage", "unit": "V", "label": "X"},
                                            "y": {"role": "channel", "header": "Y", "quantity": "current", "unit": "A", "label": "Y"}},
                                "plots": {"primary": {"type": "xy", "x": "x", "y": ["y"]}},
                            }
                        },
                    }
                    pf.write_text(yaml.safe_dump(pdoc))
            idx_path = d / "index.yaml"
            idx_path.write_text(yaml.safe_dump({"schema_version": 1, "equipment": case.get("equipment", [])}))
            errs, _, rc = validate_index(idx_path, [])
            ok = (not errs and rc == 0)
            want_ok = bool(case["expect_ok"])
            needle = case.get("expect_error_contains")
            passed = (ok == want_ok) and (not needle or any(needle in e for e in errs))
            if not passed:
                all_ok = False
            results.append({"id": cid, "passed": passed, "ok": ok, "rc": rc, "errors": errs})
    return all_ok, results


def extract_metadata(var: dict, path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    fmt = var.get("format") or {}
    meta_specs = var.get("metadata") or []
    if not meta_specs:
        return out
    if fmt.get("kind") == "binary":
        kv, _, _ = read_ibw_note(path)
        for spec in meta_specs:
            nk = spec.get("note_key") or spec["key"]
            if nk in kv:
                out[spec["key"]] = kv[nk]
        return out
    lines = read_text_head(path, fmt.get("encoding"), max_lines=120)
    delim = fmt.get("delimiter", "\t")
    text = "\n".join(lines)
    for spec in meta_specs:
        key = spec["key"]
        if "row" in spec:
            r_idx = int(spec["row"]) - 1
            if 0 <= r_idx < len(lines):
                parts = lines[r_idx].split(delim)
                c_idx = int(spec.get("col", 2)) - 1
                if 0 <= c_idx < len(parts):
                    out[key] = parts[c_idx].strip()
        elif spec.get("pattern"):
            m = re.search(spec["pattern"], text, re.M)
            if m:
                out[key] = m.group(1).strip()
    return out


def extract_stamp(doc: dict, path: Path) -> tuple[str | None, str | None, str | None]:
    hits = [v for v, cfg in doc.get("variants", {}).items() if variant_matches(cfg, path)]
    if len(hits) != 1:
        return None, None, None
    vname = hits[0]
    var = doc["variants"][vname]
    meta = extract_metadata(var, path)
    intake = var.get("intake") or {}
    meta_by_key = {m["key"]: m for m in (var.get("metadata") or []) if isinstance(m, dict) and m.get("key")}
    dk = intake.get("date_key", "Date")
    tk = intake.get("time_key", "Time")
    dfmt = intake.get("date_format") or meta_by_key.get(dk, {}).get("format") or "%Y-%m-%d"
    tfmt = intake.get("time_format") or meta_by_key.get(tk, {}).get("format") or "%H:%M:%S"
    dd, tt = None, None
    if dk in meta:
        raw_d = meta[dk].replace("/", "-")
        for candidate in (dfmt.replace("/", "-"), "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y %H:%M:%S"):
            try:
                dd = datetime.strptime(raw_d, candidate).strftime("%Y%m%d")
                break
            except ValueError:
                pass
    if tk in meta:
        raw_t = re.sub(r"(:\d{2})\.\d+", r"\1", meta[tk].strip())
        for candidate in (tfmt, "%H:%M:%S", "%I:%M:%S %p", "%d.%m.%Y %H:%M:%S"):
            try:
                tt = datetime.strptime(raw_t, candidate).strftime("%H%M%S")
                break
            except ValueError:
                pass
    return vname, dd, tt


def _fmt_num(val: float, unit: str = "") -> str:
    """Compact SI-prefixed value formatter for dashboard summary chips."""
    if val == 0:
        return f"0 {unit}".strip()
    if unit in ("m", "m/s", "A", "V", "N", "s", "Hz", "ohm"):
        av = abs(val)
        for scale, pfx in ((1e6, "M"), (1e3, "k"), (1.0, ""), (1e-3, "m"), (1e-6, "µ"), (1e-9, "n"), (1e-12, "p")):
            if av >= scale * 0.999 or pfx == "p":
                u = "Ω" if unit == "ohm" else unit
                return f"{val / scale:.3g} {pfx}{u}"
    return f"{val:.4g} {unit}".strip()


def _fmt_plain(val: float) -> str:
    if abs(val) < 1e-12:
        return "0"
    return f"{val:.3g}"


def _turning_points(vals: list[float], *, smooth: bool = False) -> list[float]:
    if not vals:
        return []
    span = max(vals) - min(vals)
    if span == 0:
        return [vals[0]]
    tol = span * 0.10 if smooth else 1e-9
    pts = [vals[0]]
    for v in vals[1:]:
        if abs(v - pts[-1]) > (1e-9 if not smooth else span * 0.01):
            pts.append(v)
    if not smooth:
        if len(pts) <= 2:
            return pts
        out = [pts[0]]
        for i in range(1, len(pts) - 1):
            d1, d2 = pts[i] - pts[i - 1], pts[i + 1] - pts[i]
            if (d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0):
                out.append(pts[i])
        out.append(pts[-1])
        return out
    # Prominence-filtered turning points for noisy/compliance-clamped traces
    out = [pts[0]]
    direction = 0
    extreme = pts[0]
    for v in pts[1:]:
        diff = v - extreme
        if direction == 0:
            if abs(diff) >= tol:
                direction = 1 if diff > 0 else -1
                extreme = v
        elif direction > 0:
            if v >= extreme:
                extreme = v
            elif extreme - v >= tol:
                out.append(extreme)
                direction = -1
                extreme = v
        else:
            if v <= extreme:
                extreme = v
            elif v - extreme >= tol:
                out.append(extreme)
                direction = 1
                extreme = v
    if abs(vals[-1] - out[-1]) > tol or len(out) == 1:
        if direction != 0 and abs(extreme - out[-1]) > tol and abs(extreme - vals[-1]) > tol:
            out.append(extreme)
        out.append(vals[-1])
    return out


def _split_delimited(line: str, delim: str) -> list[str]:
    """Quote-aware CSV/TSV row parser (strips surrounding quotes and preserves embedded delimiters)."""
    try:
        return [c.strip() for c in next(csv.reader([line], delimiter=delim))]
    except StopIteration:
        return []


def _read_tabular_columns(var: dict, path: Path) -> tuple[dict[str, list[str]], int]:
    fmt = var.get("format") or {}
    if fmt.get("kind") == "binary":
        return {}, 0
    raw = path.read_bytes()
    for enc in (fmt.get("encoding") or ["utf-8", "windows-1252", "iso-8859-1"]):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", errors="replace")
    lines = text.splitlines()
    delim = fmt.get("delimiter", "\t")
    rows_cfg = var.get("rows") or {}
    cols_spec = var.get("columns") or {}
    fkind = fmt.get("kind")
    hdr_fields: list[str] = []
    data_start = 0
    if fkind == "first-row-header":
        hi = int(rows_cfg.get("header", 1)) - 1
        data_start = int(rows_cfg.get("data_start", hi + 2)) - 1
        if 0 <= hi < len(lines):
            hdr_fields = _split_delimited(lines[hi], delim)
    elif fkind == "prefix-header":
        npfx = rows_cfg.get("names_prefix", "")
        for i, l in enumerate(lines):
            if npfx and l.startswith(npfx):
                hdr_fields = _split_delimited(l, delim)
                data_start = i + 1
                break
    else:
        cpfx = rows_cfg.get("comment_prefix", "#")
        for i, l in enumerate(lines):
            if l.strip() and not (cpfx and l.startswith(cpfx)):
                data_start = i
                break

    col_idx: dict[str, int] = {}
    for ckey, cspec in cols_spec.items():
        if cspec.get("role") == "skip":
            continue
        if "column_index" in cspec:
            col_idx[ckey] = int(cspec["column_index"]) - 1
        elif hdr_fields:
            candidates = [cspec.get("header", "")] + list(cspec.get("aliases") or [])
            for cand in candidates:
                if cand and cand in hdr_fields:
                    col_idx[ckey] = hdr_fields.index(cand)
                    break

    out: dict[str, list[str]] = {k: [] for k in col_idx}
    n_rows = 0
    for l in lines[data_start:]:
        if not l.strip():
            continue
        parts = _split_delimited(l, delim)
        n_rows += 1
        for k, idx in col_idx.items():
            out[k].append(parts[idx] if idx < len(parts) else "")
    return out, n_rows


def _parse_float_series(raw_vals: list[str], decimal: object) -> list[float]:
    use_comma = decimal == "," or (isinstance(decimal, list) and "," in decimal and "." not in decimal)
    allow_both = isinstance(decimal, list) and "," in decimal and "." in decimal
    out: list[float] = []
    for s in raw_vals:
        if not s:
            continue
        t = s.replace(",", ".") if (use_comma or (allow_both and "," in s and "." not in s)) else s
        try:
            out.append(float(t))
        except ValueError:
            pass
    return out


def read_series(doc: dict, path: Path) -> dict:
    """The numbers of one file through its profile, for analysis scripts: {"meta": {key: text}, "columns": {name: [float]},
    "quantity": {name: quantity}}. Exactly one variant must match; a column with a non-number in it is an error."""
    hits = [v for v, cfg in doc.get("variants", {}).items() if variant_matches(cfg, path)]
    if len(hits) != 1:
        raise ValueError(f"{path.name}: {len(hits)} variants of the profile match; exactly one is needed")
    var = doc["variants"][hits[0]]
    raw, n_rows = _read_tabular_columns(var, path)
    decimal = (var.get("format") or {}).get("decimal", ".")
    columns = {name: _parse_float_series(values, decimal) for name, values in raw.items()}
    short = [name for name, values in columns.items() if len(values) != n_rows]
    if short:
        raise ValueError(f"{path.name}: non-numbers in column(s) {short}")
    return {"meta": extract_metadata(var, path), "columns": columns,
            "quantity": {name: (var.get("columns") or {})[name].get("quantity") for name in columns}}


def summarize_file(doc: dict, path: Path) -> dict:
    hits = [v for v, cfg in doc.get("variants", {}).items() if variant_matches(cfg, path)]
    if len(hits) != 1:
        return {"ok": False, "matches": hits, "error": f"expected 1 matching variant, got {len(hits)}"}
    vname = hits[0]
    var = doc["variants"][vname]
    meta = extract_metadata(var, path)
    meta_by_key = {m["key"]: m for m in (var.get("metadata") or []) if isinstance(m, dict) and m.get("key")}
    cols_spec = var.get("columns") or {}
    _, dd, tt = extract_stamp(doc, path)
    disp = var.get("display") or {}
    raw_cols, n_rows = _read_tabular_columns(var, path) if disp.get("summary") else ({}, 0)
    decimal = (var.get("format") or {}).get("decimal", ".")

    def _series(src: str, group_by: str | None = None) -> tuple[list[float], str]:
        if src in meta_by_key:
            raw = meta.get(src, "")
            vals = _parse_float_series([x.strip() for x in raw.split(";") if x.strip()], decimal)
            return vals, meta_by_key[src].get("unit", "")
        raw_list = raw_cols.get(src, [])
        if group_by and group_by in raw_cols and raw_cols[group_by]:
            first_g = raw_cols[group_by][0]
            raw_list = [v for v, g in zip(raw_list, raw_cols[group_by]) if g == first_g]
        return _parse_float_series(raw_list, decimal), cols_spec.get(src, {}).get("unit", "")

    summary_items: list[dict] = []
    for item in disp.get("summary") or []:
        label = item.get("label")
        if "key" in item:
            k = item["key"]
            val = meta.get(k)
            if val is None or val == "":
                continue
            unit = meta_by_key.get(k, {}).get("unit", "")
            mtype = meta_by_key.get(k, {}).get("type")
            if mtype == "number" and unit:
                try:
                    rendered = _fmt_num(float(val.replace(",", ".")), unit)
                except ValueError:
                    rendered = f"{val} {unit}".strip()
            elif unit and unit not in val:
                rendered = f"{val} {unit}".strip()
            else:
                rendered = val
            summary_items.append({"label": label or k, "value": rendered})
            continue

        op = item["op"]
        if op == "n_rows":
            summary_items.append({"label": label or "Points", "value": str(n_rows)})
        elif op == "pair":
            a, b = item["sources"]
            sep = item.get("sep", "×")
            va, vb = meta.get(a), meta.get(b)
            if va is None or vb is None:
                continue
            ua = meta_by_key.get(a, {}).get("unit", "")
            ub = meta_by_key.get(b, {}).get("unit", "")
            if ua and ua == ub:
                fa, fb = _fmt_num(float(va), ua).split(), _fmt_num(float(vb), ub).split()
                rendered = f"{fa[0]}{sep}{fb[0]} {fb[1]}" if len(fa) == 2 and len(fb) == 2 and fa[1] == fb[1] else f"{_fmt_num(float(va), ua)}{sep}{_fmt_num(float(vb), ub)}"
            else:
                rendered = f"{va}{sep}{vb}"
            summary_items.append({"label": label or f"{a}{sep}{b}", "value": rendered})
        elif op == "count_distinct":
            src = item["source"]
            vals = set(v for v in raw_cols.get(src, []) if v != "")
            summary_items.append({"label": label or src, "value": str(len(vals))})
        else:
            src = item["source"]
            vals, unit = _series(src, item.get("group_by"))
            unit = item.get("unit") or unit
            if not vals:
                continue
            if op == "sweep_path":
                is_smooth = (item.get("mode") == "smooth") if "mode" in item else (src in cols_spec)
                tp = _turning_points(vals, smooth=is_smooth)
                u = ("Ω" if unit == "ohm" else unit)
                rendered = " → ".join(_fmt_plain(x) for x in tp) + (f" {u}" if u else "")
            elif op == "step":
                diffs = sorted(abs(b - a) for a, b in zip(vals, vals[1:]) if abs(b - a) > 1e-12)
                rendered = _fmt_num(diffs[len(diffs) // 2], unit) if diffs else "0"
            elif op == "range":
                rendered = f"{_fmt_num(min(vals), unit)} – {_fmt_num(max(vals), unit)}"
            elif op == "duration":
                rendered = _fmt_num(max(vals) - min(vals), unit)
            elif op == "max_abs":
                rendered = _fmt_num(max(abs(x) for x in vals), unit)
            elif op == "median":
                svals = sorted(vals)
                rendered = _fmt_num(svals[len(svals) // 2], unit)
            else:
                continue
            summary_items.append({"label": label or f"{op}({src})", "value": rendered})

    raised_flags: list[str] = []
    for fl in disp.get("flags") or []:
        k = fl["key"]
        if fl["when"] == "present":
            if k in meta and meta[k] != "":
                raised_flags.append(fl["label"])
        elif fl["when"] == "equals":
            if meta.get(k) == str(fl.get("value")):
                raised_flags.append(fl["label"])

    return {
        "ok": True,
        "id": doc["id"],
        "equipment_id": doc["equipment_id"],
        "variant": vname,
        "date": dd,
        "time": tt,
        "summary": summary_items,
        "flags": raised_flags,
        "metadata_count": len(meta),
    }


def eval_display(evals_path: Path) -> tuple[bool, list[dict]]:
    """Run synthetic known-answer eval cases for display/summarize and optional plots."""
    doc = yaml.safe_load(evals_path.read_text())
    results: list[dict] = []
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        for case in doc.get("cases", []):
            cid = case["id"]
            prof = case["profile"]
            errs = validate_profile(prof)
            if "expect_valid" in case:
                want_ok = bool(case["expect_valid"])
                want_sub = case.get("expect_error_contains", [])
                ok = (not errs) if want_ok else (bool(errs) and all(any(sub in e for e in errs) for sub in want_sub))
                results.append({"id": cid, "passed": ok, "errors": errs})
                continue
            if errs:
                results.append({"id": cid, "passed": False, "errors": errs})
                continue
            sample_p = tmp / case["filename"]
            sample_p.write_text(case["sample_text"], encoding="utf-8")
            got = summarize_file(prof, sample_p)
            got_map = {it["label"]: it["value"] for it in got.get("summary", [])}
            checks = []
            if not got.get("ok"):
                checks.append(f"summarize failed: {got}")
            for lbl, want_val in (case.get("expect_summary") or {}).items():
                if got_map.get(lbl) != want_val:
                    checks.append(f"summary[{lbl!r}]: got {got_map.get(lbl)!r}, want {want_val!r}")
            if "expect_flags" in case and got.get("flags") != case["expect_flags"]:
                checks.append(f"flags: got {got.get('flags')!r}, want {case['expect_flags']!r}")
            if "expect_date" in case and got.get("date") != case["expect_date"]:
                checks.append(f"date: got {got.get('date')!r}, want {case['expect_date']!r}")
            if "expect_time" in case and got.get("time") != case["expect_time"]:
                checks.append(f"time: got {got.get('time')!r}, want {case['expect_time']!r}")
            results.append({"id": cid, "passed": not checks, "errors": checks, "summary": got_map, "flags": got.get("flags", [])})
    return all(r["passed"] for r in results), results


def compile_grammar(doc: dict) -> re.Pattern[str]:
    fields = {f["name"]: f for f in doc.get("fields", [])}
    tmpl = doc.get("template", "")
    parts = re.split(r"(\{[a-z0-9-]+\})", tmpl)
    out = ["^"]
    i = 0
    while i < len(parts):
        tok = parts[i]
        if tok.startswith("{") and tok.endswith("}"):
            name = tok[1:-1]
            spec = fields.get(name, {})
            if spec.get("type") == "datetime":
                pat = r"\d{6,8}(?:-\d{6})?"
            elif spec.get("type") == "number":
                pat = r"\d+"
            elif name in ("remarks", "flags", "device-id"):
                pat = r"[^\]]*" if name != "device-id" else r"[^\]]+"
            else:
                pat = r"[A-Za-z0-9.-]+"
            out.append(f"(?P<{name.replace('-', '_')}>{pat})")
        else:
            if i + 1 < len(parts) and parts[i + 1].startswith("{"):
                next_name = parts[i + 1][1:-1]
                if fields.get(next_name, {}).get("optional"):
                    close = parts[i + 2] if i + 2 < len(parts) and parts[i + 2].startswith("]") else ""
                    if close:
                        inner = re.escape(tok) + f"(?P<{next_name.replace('-', '_')}>[^\\]]*)" + re.escape("]")
                        out.append(f"(?:{inner})?")
                        parts[i + 2] = parts[i + 2][1:]
                        i += 2
                        continue
                    pat = r"\d+" if fields[next_name].get("type") == "number" else r"[A-Za-z0-9.-]+"
                    out.append(f"(?:{re.escape(tok)}(?P<{next_name.replace('-', '_')}>{pat}))?")
                    i += 2
                    continue
            out.append(re.escape(tok))
        i += 1
    out.append(r"(?:\.[A-Za-z0-9]+)?$")
    return re.compile("".join(out))


def validate_grammar(doc: dict, filenames: list[str]) -> list[str]:
    errs: list[str] = []
    if doc.get("schema_version") != 1:
        errs.append(f"grammar schema_version must be 1 (got {doc.get('schema_version')!r})")
    for k in ("id", "template", "fields"):
        if not doc.get(k):
            errs.append(f"grammar.{k} is required")
    for idx, f in enumerate(doc.get("fields", [])):
        if f.get("type") not in FIELD_TYPES:
            errs.append(f"grammar.fields[{idx}].type must be one of {sorted(FIELD_TYPES)} (got {f.get('type')!r})")
    if errs:
        return errs
    rx = compile_grammar(doc)
    for fn in filenames:
        if not rx.match(fn):
            errs.append(f"filename did not match grammar: {fn!r} (regex={rx.pattern})")
    return errs


def inspect_file(path: Path) -> dict:
    if path.suffix.lower() == ".ibw":
        kv, channels, dims = read_ibw_note(path)
        keep = {k: kv[k] for k in ("Version", "Date", "Time", "ImagingMode", "ScanMode", "FastScanSize", "SlowScanSize",
                                   "ScanPoints", "ScanLines", "ScanRate", "DeflectionSetpointVolts",
                                   "DeflectionSetpointNewtons", "IntegralGain", "ProportionalGain",
                                   "FBFilterBW", "InvOLS", "SpringConstant") if k in kv}
        return {"file": str(path), "kind": "binary", "container": "igor-ibw-v5",
                "dims": dims, "channels": channels, "note_key_count": len(kv), "metadata_preview": keep}
    lines = read_text_head(path, max_lines=30)
    sample = "\n".join(lines[:15])
    counts = {d: sample.count(d) for d in ("\t", ";", ",")}
    delim = max(counts, key=counts.get)
    return {"file": str(path), "kind": "tabular", "suggested_delimiter": delim,
            "preview_rows": [{"row": i + 1, "text": l} for i, l in enumerate(lines[:25])]}


def selftest() -> None:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        def mk_prof(pid, eid, marker):
            return {
                "schema_version": 1,
                "id": pid,
                "equipment_id": eid,
                "variants": {
                    "dual-sweep": {
                        "application_mode": "dual-sweep",
                        "when": {"extensions": [".txt"], "content_contains_any": [marker]},
                        "format": {"kind": "tabular", "extensions": [".txt"], "delimiter": "\t"},
                        "metadata": [{"key": "Date", "type": "time", "format": "%Y/%m/%d", "pattern": r"^Date\t(.+)$"}],
                        "columns": {
                            "v": {"role": "channel", "header": "V", "quantity": "voltage", "unit": "V", "label": "Voltage"},
                            "i": {"role": "channel", "header": "I", "quantity": "current", "unit": "A", "label": "Current"},
                            "t": {"role": "progression", "type": "time", "behavior": "continuous", "header": "t", "quantity": "time", "unit": "s", "label": "Time"},
                            "idx": {"role": "skip", "header": "Index"},
                        },
                        "plots": {"primary": {"type": "xy", "x": "v", "y": ["i"], "group_by": "t"}},
                        "intake": {"date_key": "Date"},
                    }
                },
            }
        v1 = mk_prof("usth/k2400--usth_v1", "k2400--usth", "Writer_Version\t1")
        v2 = mk_prof("usth/k2400--usth_v2", "k2400--usth", "Writer_Version\t2")
        (p / "k2400--usth_v1.yaml").write_text(yaml.safe_dump(v1))
        (p / "k2400--usth_v2.yaml").write_text(yaml.safe_dump(v2))
        assert validate_profile(v1) == []

        # Deliberate schema failures
        bad_dup = json.loads(json.dumps(v1)); bad_dup["software_version"] = "v1"
        assert any("must not duplicate" in e for e in validate_profile(bad_dup))
        bad_mtype = json.loads(json.dumps(v1)); bad_mtype["variants"]["dual-sweep"]["metadata"][0]["type"] = "datetime"
        assert any("metadata[0].type" in e for e in validate_profile(bad_mtype))
        bad_prog = json.loads(json.dumps(v1)); del bad_prog["variants"]["dual-sweep"]["columns"]["t"]["behavior"]
        assert any("behavior" in e for e in validate_profile(bad_prog))
        bad_skip = json.loads(json.dumps(v1)); bad_skip["variants"]["dual-sweep"]["plots"]["primary"]["y"] = ["idx"]
        assert any("skip" in e for e in validate_profile(bad_skip))
        bad_grp = json.loads(json.dumps(v1)); bad_grp["variants"]["dual-sweep"]["plots"]["primary"]["group_by"] = "i"
        assert any("progression" in e for e in validate_profile(bad_grp))
        bad_type = json.loads(json.dumps(v1)); bad_type["variants"]["dual-sweep"]["plots"]["primary"]["type"] = "pie"
        assert any("primary.type" in e for e in validate_profile(bad_type))
        bad_mode = json.loads(json.dumps(v1)); del bad_mode["variants"]["dual-sweep"]["application_mode"]
        assert any("application_mode" in e for e in validate_profile(bad_mode))
        bad_plots = json.loads(json.dumps(v1))
        bad_plots["variants"]["dual-sweep"]["plots"]["secondary"] = {"bad": {"type": "xy", "x": "v", "y": ["idx"]}}
        assert any("secondary.bad.y" in e for e in validate_profile(bad_plots))
        bad_disp = json.loads(json.dumps(v1))
        bad_disp["variants"]["dual-sweep"]["display"] = {"summary": [{"op": "bogus", "source": "v"}]}
        assert any("display.summary[0].op" in e for e in validate_profile(bad_disp))
        bad_disp_k = json.loads(json.dumps(v1))
        bad_disp_k["variants"]["dual-sweep"]["display"] = {"summary": [{"key": "NoSuchKey"}]}
        assert any("display.summary[0].key" in e for e in validate_profile(bad_disp_k))
        good_disp = json.loads(json.dumps(v1))
        good_disp["variants"]["dual-sweep"]["display"] = {
            "summary": [{"op": "sweep_path", "source": "v", "mode": "exact"}, {"op": "n_rows"}],
            "flags": [{"key": "Date", "when": "present", "label": "Dated"}],
            "groups": {"Run": ["Date"]},
        }
        assert validate_profile(good_disp) == []
        # Optional plots: omitting plots passes; present plots without primary fails
        no_plots = json.loads(json.dumps(v1))
        del no_plots["variants"]["dual-sweep"]["plots"]
        assert validate_profile(no_plots) == []
        bad_empty_plots = json.loads(json.dumps(v1))
        bad_empty_plots["variants"]["dual-sweep"]["plots"] = {}
        assert any("plots.primary" in e for e in validate_profile(bad_empty_plots))

        # Upgrade disambiguation across index (v1 file hits v1, v2 file hits v2)
        idx_doc = {
            "schema_version": 1,
            "equipment": [{
                "equipment_id": "k2400--usth", "provider": "Keithley", "model": "2400", "location": "USTH Lab A",
                "status": "active",
                "application_modes": ["dual-sweep"],
                "profiles": [
                    {"id": "usth/k2400--usth_v1", "file": str(p / "k2400--usth_v1.yaml"), "software_version": "Writer_Version 1"},
                    {"id": "usth/k2400--usth_v2", "file": str(p / "k2400--usth_v2.yaml"), "software_version": "Writer_Version 2", "supersedes": "usth/k2400--usth_v1"},
                ],
            }],
        }
        (p / "index.yaml").write_text(yaml.safe_dump(idx_doc))
        f1, f2, fboth = p / "old.txt", p / "new.txt", p / "both.txt"
        f1.write_text("Writer_Version\t1\nDate\t2026/01/05\n")
        f2.write_text("Writer_Version\t2\nDate\t2026/12/28\n")
        fboth.write_text("Writer_Version\t1\nWriter_Version\t2\n")
        errs, m, rc = validate_index(p / "index.yaml", [f1, f2])
        assert not errs and rc == 0 and m[str(f1)] == ["usth/k2400--usth_v1:dual-sweep"] and m[str(f2)] == ["usth/k2400--usth_v2:dual-sweep"]
        assert extract_stamp(v2, f2) == ("dual-sweep", "20261228", None)
        # Prove content_not_contains_any cleanly separates v1 vs v2 headers
        v1_neg = json.loads(json.dumps(v1))
        v1_neg["variants"]["dual-sweep"]["when"] = {"extensions": [".txt"], "content_contains_any": ["LabVIEW"], "content_not_contains_any": ["Voltage list:"]}
        fneg_no = p / "no_vl.txt"; fneg_no.write_text("LabVIEW\n")
        fneg_yes = p / "has_vl.txt"; fneg_yes.write_text("LabVIEW\nVoltage list: 0;1\n")
        assert variant_matches(v1_neg["variants"]["dual-sweep"], fneg_no)
        assert not variant_matches(v1_neg["variants"]["dual-sweep"], fneg_yes)
        # Prove cross-profile collision returns rc=2
        _, _, rc_col = validate_index(p / "index.yaml", [fboth])
        assert rc_col == 2
        # Prove forward and cyclic supersedes links fail R9
        cyc_idx = json.loads(json.dumps(idx_doc))
        cyc_idx["equipment"][0]["profiles"][0]["supersedes"] = "usth/k2400--usth_v2"
        (p / "index_cyc.yaml").write_text(yaml.safe_dump(cyc_idx))
        cyc_errs, _, cyc_rc = validate_index(p / "index_cyc.yaml", [])
        assert cyc_rc == 1 and any("R9:" in e and "earlier version" in e for e in cyc_errs)
        assert any("R9:" in e and "cyclic" in e for e in cyc_errs)

        grammar = yaml.safe_load((Path(__file__).resolve().parent.parent / "assets/grammar-template.yaml").read_text())
        names = [
            "20261228-100000_autolab-usth.cv_[pda.q12-ito.2]_cv.deposition_r.[5cycles]_f.[ok]_001.txt",
            "20261228-100000_keithley-2400--usth-amsn.dual-sweep_[cu-ec-pda.q12-ito.2_r1-c1]_iv.dual-sweep_r.[skim]_004.txt",
            "20261228-100000_autolab-usth.cv_[pda.q12-ito.2]_cv.deposition",
            "20261228-100000_autolab-usth.cv_[pda.q12-ito.2]_cv.deposition_r.[5cycles].txt",
            "20261228-100000_autolab-usth.cv_[pda.q12-ito.2]_cv.deposition_f.[noisy].txt",
        ]
        assert validate_grammar(grammar, names) == []
        # Prove underscore inside instrument token fails (would break '_' field splitting).
        assert validate_grammar(grammar, ["20261228-100000_keithley-2400_usth-amsn.dual-sweep_[s.1]_iv.dual-sweep.txt"]) != []
        assert validate_grammar(grammar, ["bad name.txt"]) != []
    print("selftest ok")


def _parse_samples(args: list[str]) -> list[Path]:
    out: list[Path] = []
    i = 0
    while i < len(args):
        if args[i] == "--sample" and i + 1 < len(args):
            out.append(Path(args[i + 1]))
            i += 2
        else:
            i += 1
    return out


def main(argv: list[str]) -> int:
    if argv == ["--selftest"]:
        selftest()
        return 0
    if not argv:
        print(__doc__)
        return 1
    cmd = argv[0]
    if cmd == "inspect" and len(argv) == 2:
        print(json.dumps(inspect_file(Path(argv[1])), indent=2))
        return 0
    if cmd == "check":
        allow_v4 = "--allow-v4" in argv
        args = [a for a in argv[1:] if a != "--allow-v4"]
        prof_path = Path(args[0])
        samples = _parse_samples(args[1:])
        doc = yaml.safe_load(prof_path.read_text())
        errs = validate_profile(doc, allow_v4=allow_v4)
        if errs:
            print(json.dumps({"ok": False, "errors": errs}, indent=2))
            return 1
        matches = {}
        rc = 0
        for s in samples:
            hits = [v for v, cfg in doc["variants"].items() if variant_matches(cfg, s)]
            matches[str(s)] = hits
            if len(hits) == 0:
                rc = max(rc, 3)
            elif len(hits) > 1:
                rc = max(rc, 2)
        print(json.dumps({"ok": rc == 0, "schema_version": doc["schema_version"], "id": doc["id"], "matches": matches}, indent=2))
        return rc
    if cmd == "check-index":
        errs, matches, rc = validate_index(Path(argv[1]), _parse_samples(argv[2:]))
        print(json.dumps({"ok": not errs and rc == 0, "errors": errs, "matches": matches}, indent=2))
        return rc
    if cmd == "eval-index" and len(argv) == 2:
        ok, results = eval_index(Path(argv[1]))
        print(json.dumps({"ok": ok, "passed": sum(r["passed"] for r in results), "total": len(results), "cases": results}, indent=2))
        return 0 if ok else 1
    if cmd == "eval-display" and len(argv) == 2:
        ok, results = eval_display(Path(argv[1]))
        print(json.dumps({"ok": ok, "passed": sum(r["passed"] for r in results), "total": len(results), "cases": results}, indent=2))
        return 0 if ok else 1
    if cmd == "stamp" and len(argv) == 3:
        doc = yaml.safe_load(Path(argv[1]).read_text())
        vname, dd, tt = extract_stamp(doc, Path(argv[2]))
        meta = extract_metadata(doc["variants"][vname], Path(argv[2])) if vname else {}
        print(json.dumps({"variant": vname, "date": dd, "time": tt, "metadata": meta}, indent=2))
        return 0 if vname else 3
    if cmd == "summarize" and len(argv) == 3:
        doc = yaml.safe_load(Path(argv[1]).read_text())
        res = summarize_file(doc, Path(argv[2]))
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res.get("ok") else 3
    if cmd == "grammar":
        gdoc = yaml.safe_load(Path(argv[1]).read_text())
        fns = [argv[i + 1] for i in range(2, len(argv) - 1) if argv[i] == "--filename"]
        errs = validate_grammar(gdoc, fns)
        print(json.dumps({"ok": not errs, "checked": len(fns), "errors": errs}, indent=2))
        return 0 if not errs else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
