#!/usr/bin/env python3
"""Validate analysis-control inputs.yaml contracts (atomic vs cross-analysis).

Usage:
  check_analysis_inputs.py INPUTS.yaml
  check_analysis_inputs.py --eval EVALS.yaml
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    sys.exit(f"PyYAML is required: {exc}")

PILLARS = {"processing", "structure", "properties", "performance"}


def validate_inputs(doc: dict) -> list[str]:
    errs: list[str] = []
    if not isinstance(doc, dict):
        return ["inputs.yaml must be a YAML mapping"]
    kind = doc.get("kind")
    if kind not in ("atomic", "cross-analysis"):
        return [f"kind must be 'atomic' or 'cross-analysis' (got {kind!r})"]
    if not doc.get("frame"):
        errs.append("frame is required (owning decision frame, e.g. F03-pda-thickness)")

    if kind == "atomic":
        if doc.get("pillar") not in PILLARS:
            errs.append(f"atomic.pillar must be one of {sorted(PILLARS)} (got {doc.get('pillar')!r})")
        if not doc.get("sample_id"):
            errs.append("atomic.sample_id is required")
        raw_files = doc.get("raw_files")
        if not isinstance(raw_files, list) or not raw_files:
            errs.append("atomic.raw_files must be a non-empty list under data/raw/")
        else:
            for rf in raw_files:
                if not isinstance(rf, str) or not rf.startswith("data/raw/"):
                    errs.append(f"atomic.raw_files entry must start with 'data/raw/': {rf!r}")
    else:
        if doc.get("raw_files"):
            errs.append("cross-analysis must not reference raw_files directly; consume verified atomic tables via 'sources'")
        sources = doc.get("sources")
        if not isinstance(sources, list) or not sources:
            errs.append("cross-analysis.sources must be a non-empty list of {path, run_id}")
        else:
            for i, src in enumerate(sources):
                if not isinstance(src, dict):
                    errs.append(f"sources[{i}] must be a mapping")
                    continue
                p = src.get("path", "")
                if not isinstance(p, str) or p.startswith("data/raw/") or "/tables/" not in p or not p.startswith("analysis/"):
                    errs.append(f"sources[{i}].path must point to a verified table under analysis/.../tables/ (got {p!r})")
                if not src.get("run_id"):
                    errs.append(f"sources[{i}].run_id is required")
    return errs


def run_evals(path: Path) -> tuple[bool, list[dict]]:
    data = yaml.safe_load(path.read_text())
    results = []
    for case in data.get("cases", []):
        errs = validate_inputs(case["inputs"])
        want = bool(case["expect_valid"])
        subs = case.get("expect_error_contains", [])
        ok = (not errs) if want else (bool(errs) and all(any(s in e for e in errs) for s in subs))
        results.append({"id": case["id"], "passed": ok, "errors": errs})
    return all(r["passed"] for r in results), results


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "--eval":
        ok, res = run_evals(Path(argv[1]))
        print(json.dumps({"ok": ok, "passed": sum(r["passed"] for r in res), "total": len(res), "cases": res}, indent=2))
        return 0 if ok else 1
    if len(argv) == 1:
        errs = validate_inputs(yaml.safe_load(Path(argv[0]).read_text()))
        print(json.dumps({"ok": not errs, "errors": errs}, indent=2))
        return 0 if not errs else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
