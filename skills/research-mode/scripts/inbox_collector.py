#!/usr/bin/env python3
"""Shared collector for project items needing user input or approval.

Used by rstack_dashboard.py (Overview "Needs your input / approval") and
sync_readme_tasks.py (docs/rstack/README.md <!-- inbox:start --> ... <!-- inbox:end -->).
Stdlib-only with an optional PyYAML import fallback.

Usage: inbox_collector.py --selftest | inbox_collector.py PROJECT_DIR
"""
import csv
import json
import re
import sys
import tempfile
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

LEGACY_PHASE = {"progressing": "analysis", "ready-for-publish": "write"}

_TODO_UNKNOWN_RE = re.compile(r"TODO\s*:\s*unknown\b", re.I)
_PENDING_DECISION_RE = re.compile(
    r"\b(?:open|pending|awaiting\s+(?:user|approval|review|ok)|not\s+(?:yet\s+)?ticked|unconfirmed)\b|TODO\s*:\s*unknown",
    re.I,
)
_NOT_TICKED_RE = re.compile(r"\bnot\s+(?:yet\s+)?ticked\b", re.I)
_HARD_GATE_RE = re.compile(
    r"(?:\braw[- ]intake\b|data/raw/|\.intake\.log|\bquarantine\b|"
    r"\bphase[- ]gate\b|\bexit[- ]gate\b|\bexit[- ]review\b|\bphase[- ]change\b|\bstate[- ]change\b|"
    r"\breport-approved\b|\bdraft-ready\b|\bcritique-passed\b)",
    re.I,
)
_HIGH_SIGNAL_GATE_RE = re.compile(
    r"(?:\braw[- ]intake\b|data/raw/|\.intake\.log|\bquarantine\b|"
    r"\bphase[- ]gate\b|\bexit[- ]gate\b|\bexit[- ]review\b|\bphase[- ]change\b|\bstate[- ]change\b|"
    r"\breport-approved\b|\bdraft-ready\b|\bcritique-passed\b|\breconciled\b|\bpackaged\b|"
    r"\bplan\s+approval\b|\bapprove\s+plan\b|\bchallenge\s+review\b|"
    r"\bcited\s*[:=]\s*true\b|\bcited\s+(?:result|figure|claim|for\s+manuscript)\b|\bmanuscript\b|\bfinal\s+report\b)",
    re.I,
)
_ROUTINE_CHECK_RE = re.compile(
    r"(?:scripts/check/|--stage\s+check\b|\bstage\s*[:=]\s*check\b|"
    r"\b(?:fit|data|qc|quality|sanity|diagnostic|routine|exploratory)[-\s]+check\b|"
    r"\b(?:analysis[-\s]+check|check[-\s]+stage|check\s+task|check\s+run|diagnostic\s+run|exploratory\s+run)\b|"
    r"\bexploratory\b)",
    re.I,
)


def normalize_phase(phase: str) -> str:
    return LEGACY_PHASE.get(phase, phase)


def _load_yaml(path: Path) -> dict:
    if not path.is_file():
        return {}
    text = path.read_text(errors="ignore")
    if yaml is not None:
        loaded = yaml.safe_load(text)
        return loaded if isinstance(loaded, dict) else {}
    return _parse_flat_yaml(text)


def _parse_flat_yaml(text: str) -> dict:
    data = {}
    for line in text.splitlines():
        if ":" in line and not line.lstrip().startswith("#") and not line.startswith(" "):
            k, v = line.split(":", 1)
            data[k.strip()] = v.strip().strip("'\"")
    return data


def _front(path: Path) -> dict:
    """YAML front matter of a markdown file; {} when absent or unparseable."""
    try:
        m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n?", path.read_text(errors="ignore"), re.S)
        if not m:
            return {}
        if yaml is not None:
            d = yaml.safe_load(m.group(1))
            return d if isinstance(d, dict) else {}
        return _parse_flat_yaml(m.group(1))
    except Exception:
        return {}


def _strip_front_matter(text: str) -> str:
    return re.sub(r"^---\r?\n[\s\S]*?\r?\n---\r?\n?", "", text)


def _clean_md(text: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"__([^_]+)__", r"\1", s)
    s = re.sub(r"(?<!\w)\*([^*]+)\*(?!\w)", r"\1", s)
    s = s.replace("`", "")
    return " ".join(s.split())


def _truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: max(1, limit - 3)].rstrip() + "..."


def _is_unconfirmed(val) -> bool:
    """True when an input front-matter `confirmed` value indicates pending user confirmation."""
    if val is False:
        return True
    if val is None:
        return False
    return str(val).strip().lower() in ("no", "false", "pending", "unconfirmed")


def _is_truthy(val) -> bool:
    if isinstance(val, bool):
        return val
    if val is None:
        return False
    return str(val).strip().lower() in ("true", "yes", "1")


def _is_approved(val) -> bool:
    if val is None or val is False:
        return False
    if val is True:
        return True
    return str(val).strip().lower() not in ("", "null", "none", "~", "false", "no", "0")


def _parse_shortlist(body: str) -> list[dict]:
    """Extract numbered/bulleted shortlist ideas and concise experiment/kill details from ## Shortlist."""
    m = re.search(r"^##\s+Shortlist\b[^\n]*\n([\s\S]*?)(?=^##\s+|\Z)", body, re.M | re.I)
    if not m:
        return []
    items, cur, details = [], None, []

    def _flush():
        if cur is not None:
            detail = " · ".join(details)
            items.append({"title": cur, "detail": _truncate(detail, 260) if detail else ""})

    for line in m.group(1).splitlines():
        top = re.match(r"^(?:\d+\.|[-*])\s+(.+)$", line)
        if top:
            _flush()
            raw = top.group(1).strip()
            bold = re.match(r"^\*\*([^*]+)\*\*\s*(?:[—–:-]\s*(.+))?$", raw)
            if bold:
                cur = _clean_md(bold.group(1))
                details = [_truncate(_clean_md(bold.group(2)), 130)] if bold.group(2) else []
            else:
                cur = _clean_md(raw)
                details = []
        elif cur is not None:
            sub = re.match(r"^\s+[-*]\s+(.+)$", line)
            if sub:
                txt = _clean_md(sub.group(1))
                if re.match(r"^(?:first experiment|killed if)\s*:", txt, re.I) or not details:
                    details.append(_truncate(txt, 130))
    _flush()
    return items


def _extract_input_summary(body: str) -> str:
    lines = []
    for ln in body.splitlines():
        s = ln.strip()
        if not s or s.startswith("#") or re.match(r"^[-*_]{3,}$", s) or s.startswith("|") or s.startswith("```"):
            if lines:
                break
            continue
        lines.append(re.sub(r"^(?:[-*+]|\d+\.)\s+", "", s))
        if len(" ".join(lines)) >= 160:
            break
    return _truncate(_clean_md(" ".join(lines)), 160)


def _excerpt_todo(raw_line: str, limit: int = 140) -> str:
    s = raw_line.strip()
    if s.startswith("|") and s.endswith("|"):
        s = " | ".join(c.strip() for c in s.strip("|").split("|") if c.strip())
    else:
        s = re.sub(r"^(?:[-*+]|\d+\.)\s+", "", s)
    s = _clean_md(s)
    if len(s) <= limit:
        return s
    m = _TODO_UNKNOWN_RE.search(s)
    if not m or m.end() <= limit - 3:
        return _truncate(s, limit)
    head = s[:42].rstrip()
    tail_start = max(len(head) + 5, m.start() - 36)
    tail = s[tail_start : tail_start + (limit - len(head) - 5)].strip()
    return _truncate(f"{head} ... {tail}", limit)


_AIM_HEADINGS = (
    "aim",
    "aim & milestones",
    "context & objective",
    "goal & context",
)


def _extract_readme_aim(text: str) -> str:
    """Extract concise prose (up to ~420 chars) from ## Aim or fallback headings."""
    body = _strip_front_matter(text)
    sections = re.split(r"^##\s+", body, flags=re.M)
    by_heading: dict[str, str] = {}
    for chunk in sections[1:]:
        nl = chunk.find("\n")
        heading = (chunk if nl < 0 else chunk[:nl]).strip()
        sec_body = "" if nl < 0 else chunk[nl + 1:]
        key = _clean_md(heading).lower()
        if key and key not in by_heading:
            by_heading[key] = re.sub(r"<!--[\s\S]*?-->", "", sec_body)

    chosen = ""
    for candidate in _AIM_HEADINGS:
        if candidate in by_heading and by_heading[candidate].strip():
            chosen = by_heading[candidate]
            break
    if not chosen:
        return ""

    in_code = False
    lines = []
    for raw in chosen.splitlines():
        s = raw.strip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code or not s:
            continue
        if s.startswith("#") or s.startswith("|"):
            if lines:
                break
            continue
        if s.startswith(">") or re.match(r"^[-*_]{3,}$", s):
            continue
        cleaned_line = re.sub(r"^(?:[-*+]|\d+\.)\s+", "", s)
        if cleaned_line:
            lines.append(cleaned_line)
        if len(" ".join(lines)) >= 450:
            break
    return _truncate(_clean_md(" ".join(lines)), 420) if lines else ""


def read_readme_meta(project: Path) -> dict:
    p = project / "README.md"
    if not p.is_file():
        return {"title": project.name, "state": "unknown", "aim": ""}
    text = p.read_text(errors="ignore")
    title = project.name
    state = "unknown"
    for line in text.splitlines():
        if line.startswith("# ") and title == project.name:
            title = line[2:].strip()
        m = re.match(r"^(?:-\s*)?state:\s*([A-Za-z0-9_-]+)", line.strip())
        if m:
            state = m.group(1)
    return {"title": title, "state": state, "aim": _extract_readme_aim(text)}


def read_readme(project: Path) -> tuple[str, str]:
    meta = read_readme_meta(project)
    return meta["title"], meta["state"]


def read_inputs(project: Path) -> tuple[list[dict], dict[str, str]]:
    """Parse docs/inputs/*.md front matter, summaries, and brainstorm shortlists. Newest first."""
    root = project / "docs/inputs"
    if not root.is_dir():
        return [], {}
    items, docs = [], {}
    for p in sorted(root.glob("*.md")):
        if not p.is_file() or p.name.startswith("."):
            continue
        text = p.read_text(errors="ignore")
        fm = _front(p)
        body = _strip_front_matter(text)
        h1 = re.search(r"^#\s+(.+)$", body, re.M)
        title = h1.group(1).replace("`", "").strip() if h1 else p.stem
        rel = p.relative_to(project).as_posix()
        kind = str(fm.get("kind") or "").strip()
        rep_raw = str(fm.get("report") or "").strip()
        report = "" if rep_raw.lower() in ("", "none") else rep_raw
        unconfirmed = ("confirmed" in fm) and _is_unconfirmed(fm.get("confirmed"))
        confirmed = "no" if unconfirmed else str(fm.get("confirmed") or "").strip()
        is_brainstorm = kind == "brainstorm" or "_brainstorm_" in p.name
        items.append({
            "rel": rel,
            "name": p.name,
            "title": title,
            "kind": kind,
            "topic": str(fm.get("topic") or "").strip(),
            "report": report,
            "created": str(fm.get("created") or "").strip(),
            "confirmed": confirmed,
            "unconfirmed": unconfirmed,
            "summary": _extract_input_summary(body),
            "shortlist": _parse_shortlist(body) if is_brainstorm else [],
        })
        docs[rel] = text[:150000]
    items.sort(key=lambda x: (x["created"], x["rel"]), reverse=True)
    return items, docs


def read_yaml_todos(path: Path, rel: str, label: str, kind: str, report: str = "") -> dict | None:
    """Scan list-item YAML (resources.yaml) and mapping YAML (samples.yaml) for TODO: unknown."""
    if not path.is_file():
        return None
    excerpts = []
    section, cur_id = "", ""
    id_indent: int | None = None
    in_list = False
    for lineno, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
        stripped = line.lstrip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(stripped)

        if stripped.startswith("-"):
            id_m = re.match(r"^\s*-\s*id:\s*([^\s#]+)", line) or re.match(r"^\s*-\s*\{[^}]*\bid:\s*([^,}\s]+)", line)
            if id_m:
                in_list = True
                cur_id = id_m.group(1).strip("'\"")
                id_indent = indent
            elif in_list or id_indent is None or indent <= id_indent:
                in_list = True
                cur_id = ""
                id_indent = indent
        elif indent == 0:
            in_list = False
            sec_m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(?:#.*)?$", line)
            if sec_m:
                section = sec_m.group(1)
                cur_id = ""
                id_indent = None
                continue
            section = ""
            cur_id = ""
            id_indent = None
        else:
            if in_list:
                if id_indent is not None and indent < id_indent:
                    in_list = False
                    cur_id = ""
                    id_indent = None
                else:
                    id_m = re.match(r"^\s*id:\s*([^\s#]+)", line)
                    if id_m:
                        cur_id = id_m.group(1).strip("'\"")
            if not in_list:
                map_m = re.match(r"^\s*([A-Za-z0-9_.-]+):\s*(?:#.*)?$", line)
                if map_m:
                    if id_indent is None or indent <= id_indent:
                        cur_id = map_m.group(1).strip("'\"")
                        id_indent = indent
                elif id_indent is not None and indent <= id_indent:
                    cur_id = ""
                    id_indent = None

        if not _TODO_UNKNOWN_RE.search(line):
            continue
        kv = re.match(r"^\s*(?:-\s*)?([A-Za-z0-9_.-]+)\s*:\s*(.+)$", line)
        if kv:
            k, v = kv.group(1), kv.group(2).strip().strip("'\"")
            txt = f"{cur_id} · {k}: {v}" if cur_id else (f"{section}: {k}: {v}" if section else f"{k}: {v}")
        else:
            li = re.match(r"^\s*-\s+(.+)$", line)
            v = (li.group(1) if li else stripped).strip().strip("'\"")
            txt = f"{cur_id} · {v}" if cur_id else (f"{section}: {v}" if section else v)
        excerpts.append({"line": lineno, "text": _truncate(_clean_md(txt), 140)})
    if not excerpts:
        return None
    return {
        "rel": rel,
        "label": label,
        "report": report,
        "kind": kind,
        "count": len(excerpts),
        "excerpts": excerpts,
    }


def _scan_md_todos(path: Path, rel: str, label: str, kind: str, report: str) -> dict | None:
    if not path.is_file() or path.name.startswith("."):
        return None
    excerpts = [
        {"line": lineno, "text": _excerpt_todo(line, 140)}
        for lineno, line in enumerate(path.read_text(errors="ignore").splitlines(), 1)
        if _TODO_UNKNOWN_RE.search(line)
    ]
    if not excerpts:
        return None
    return {
        "rel": rel,
        "label": label,
        "report": report,
        "kind": kind,
        "count": len(excerpts),
        "excerpts": excerpts,
    }


def _discover_reports(project: Path) -> list[dict]:
    root = project / "docs/reports"
    if not root.is_dir():
        return []
    out = []
    for d in sorted(x for x in root.iterdir() if x.is_dir() and not x.name.startswith(".")):
        readme = d / "README.md"
        state = ""
        if readme.is_file():
            m = re.search(r"^state:\s*(\S+)", readme.read_text(errors="ignore"), re.M)
            if m:
                state = m.group(1)
        out.append({"name": d.name, "state": state})
    return out


def read_open_todos(project: Path, reports: list[dict] | None = None) -> list[dict]:
    """Collect TODO: unknown entries from shared YAML and active (non-closed) report docs."""
    out = []
    for rel, label, kind in (
        ("docs/reports/resources.yaml", "resources.yaml", "resources"),
        ("docs/reports/samples.yaml", "samples.yaml", "samples"),
    ):
        entry = read_yaml_todos(project / rel, rel, label, kind)
        if entry:
            out.append(entry)

    if reports is None:
        reports = _discover_reports(project)

    for rep in reports:
        if (rep.get("state") or "").lower() == "closed":
            continue
        rname = rep["name"]
        rdir = project / "docs/reports" / rname
        readme_entry = _scan_md_todos(
            rdir / "README.md", f"docs/reports/{rname}/README.md", f"{rname}/README.md", "readme", rname
        )
        if readme_entry:
            out.append(readme_entry)
        samples_entry = read_yaml_todos(
            rdir / "samples.yaml", f"docs/reports/{rname}/samples.yaml", f"{rname}/samples.yaml", "samples", rname
        )
        if samples_entry:
            out.append(samples_entry)
        if (rdir / "procedure").is_dir():
            for p in sorted((rdir / "procedure").glob("*.md")):
                proc_entry = _scan_md_todos(
                    p, p.relative_to(project).as_posix(), p.relative_to(project / "docs/reports").as_posix(), "procedure", rname
                )
                if proc_entry:
                    out.append(proc_entry)
        log_entry = _scan_md_todos(
            rdir / "log.md", f"docs/reports/{rname}/log.md", f"{rname}/log.md", "log", rname
        )
        if log_entry:
            out.append(log_entry)
    return out


def _read_result_docs(project: Path) -> dict[tuple[str, str], dict]:
    """Read analysis/**/docs/results/*.md front matter keyed by (analysis_rel, figure)."""
    ana_root = project / "analysis"
    if not ana_root.is_dir():
        return {}
    out: dict[tuple[str, str], dict] = {}
    for p in sorted(ana_root.rglob("docs/results/*.md")):
        if not p.is_file() or p.name.startswith("."):
            continue
        rel_parts = p.relative_to(ana_root).parts
        if ".rstack" in rel_parts or "package" in rel_parts:
            continue
        if len(rel_parts) < 4 or rel_parts[-3] != "docs" or rel_parts[-2] != "results":
            continue
        ana_rel = "/".join(rel_parts[:-3])
        fm = _front(p)
        out[(ana_rel, p.stem)] = {
            "cited": _is_truthy(fm.get("cited")),
            "run": str(fm.get("run") or ""),
            "accepted": fm.get("accepted"),
            "rel": p.relative_to(project).as_posix(),
        }
    return out


def read_unticked_runs(project: Path, runs: list[dict] | None = None) -> list[dict]:
    """Latest verified, unapproved runs for final report/manuscript `cited: true` figures.

    Diagnostic `--stage check` runs and uncited/exploratory runs are omitted so routine
    analysis checks do not clutter Needs Your Input / Approval.
    """
    if runs is None:
        prov = project / ".rstack/provenance"
        if not prov.is_dir():
            return []
        parsed = []
        for ry in prov.glob("*/*/run.yaml"):
            d = _load_yaml(ry)
            if not isinstance(d, dict) or not d:
                continue
            ana_rel = str(d.get("analysis_rel") or d.get("analysis") or "")
            parsed.append({
                "run_id": str(d.get("run_id") or ry.parent.name),
                "analysis": str(d.get("analysis") or ""),
                "analysis_rel": ana_rel,
                "figure": str(d.get("figure") or ""),
                "stage": str(d.get("stage") or ""),
                "status": str(d.get("status") or "unknown"),
                "started": str(d.get("started") or ""),
                "approved": _is_approved(d.get("approved_by_user")),
            })
        runs = parsed

    sorted_runs = sorted(runs, key=lambda r: (str(r.get("started") or ""), str(r.get("run_id") or "")), reverse=True)
    latest: dict[tuple[str, str], dict] = {}
    for r in sorted_runs:
        pair = (str(r.get("analysis_rel") or ""), str(r.get("figure") or ""))
        if pair not in latest:
            latest[pair] = r

    result_docs = _read_result_docs(project)
    out = []
    for r in latest.values():
        stage = str(r.get("stage") or "").strip().lower()
        if stage == "check":
            continue
        approved = r["approved"] if "approved" in r else _is_approved(r.get("approved_by_user"))
        if str(r.get("status") or "") != "verified" or approved:
            continue
        ana_rel = str(r.get("analysis_rel") or "")
        fig = str(r.get("figure") or "")
        res = result_docs.get((ana_rel, fig)) or result_docs.get((str(r.get("analysis") or ""), fig)) or {}
        cited = _is_truthy(r.get("cited")) or bool(res.get("cited"))
        if not cited:
            continue
        rid = str(r.get("run_id") or "")
        out.append({
            "run_id": rid,
            "analysis": str(r.get("analysis") or ""),
            "analysis_rel": ana_rel,
            "figure": fig,
            "stage": str(r.get("stage") or ""),
            "status": str(r.get("status") or ""),
            "started": str(r.get("started") or ""),
            "cited": True,
            "key": f"{ana_rel}|{fig}|{rid}",
        })
    return out


def read_tasks(project: Path) -> list[dict]:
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


def read_open_tasks(project: Path, state: str, tasks: list[dict] | None = None) -> list[dict]:
    norm_state = normalize_phase(state)
    if tasks is None:
        tasks = read_tasks(project)
    out = []
    for g in tasks:
        g_phase = normalize_phase(str(g.get("phase") or ""))
        goal = str(g.get("goal") or "")
        for it in g.get("items") or []:
            if not it.get("done"):
                out.append({
                    "phase": g_phase,
                    "goal": goal,
                    "text": str(it.get("text") or ""),
                    "is_current_phase": g_phase == norm_state,
                })
    return out


def read_exit_gate(project: Path) -> list[dict]:
    p = project / "docs/rstack/README.md"
    if not p.is_file():
        return []
    out = []
    in_inbox = False
    for line in p.read_text(errors="ignore").splitlines():
        if "<!-- inbox:start -->" in line:
            in_inbox = True
            continue
        if "<!-- inbox:end -->" in line:
            in_inbox = False
            continue
        if in_inbox:
            continue
        if re.match(r"^##\s+Tasks\b", line):  # the task block mirrors tasks.md, not the gate
            break
        m = re.match(r"^\s*-\s*\[([ xX])\]\s+(.+)$", line)
        if m:
            out.append({"done": m.group(1).lower() == "x", "text": m.group(2).strip()})
    return out


def is_pending_decision(row: dict) -> bool:
    """True when a decisions.tsv row represents a high-signal human blocker.

    Suppresses routine/exploratory `open` analysis-check rows and `not yet ticked`
    diagnostic rows unless they carry `TODO: unknown`, a pending raw-intake/phase gate,
    or a `cited: true` / final report acceptance.
    """
    result = str(row.get("result") or "").strip()
    if not result:
        return False
    if _TODO_UNKNOWN_RE.search(result):
        return True
    if not _PENDING_DECISION_RE.search(result):
        return False
    phase = normalize_phase(str(row.get("phase") or "").strip().lower())
    hay = " ".join(str(row.get(k) or "") for k in ("decision", "why", "evidence", "result"))
    if _HARD_GATE_RE.search(hay):
        return True
    if _ROUTINE_CHECK_RE.search(hay):
        return False
    if _HIGH_SIGNAL_GATE_RE.search(hay):
        return True
    if _NOT_TICKED_RE.search(result):
        return False
    if phase == "analysis":
        return False
    return True


def read_decisions(project: Path) -> list[dict]:
    p = project / "docs/rstack/decisions.tsv"
    if not p.is_file():
        return []
    with p.open(newline="", encoding="utf-8", errors="ignore") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    return list(reversed(rows))


def collect_inbox(
    project: Path,
    *,
    state: str | None = None,
    reports: list[dict] | None = None,
    inputs: list[dict] | None = None,
    tasks: list[dict] | None = None,
    runs: list[dict] | None = None,
    decisions: list[dict] | None = None,
    exit_gate: list[dict] | None = None,
) -> dict:
    if state is None:
        _, state = read_readme(project)
    norm_state = normalize_phase(state)
    if inputs is None:
        inputs, _ = read_inputs(project)
    unconfirmed_inputs = [x for x in inputs if x.get("unconfirmed")]
    unticked_runs = read_unticked_runs(project, runs=runs)
    open_todos = read_open_todos(project, reports=reports)
    if decisions is None:
        decisions = read_decisions(project)
    pending_decisions = [d for d in decisions if is_pending_decision(d)]
    if exit_gate is None:
        exit_gate = read_exit_gate(project)
    open_exit_gate = [g for g in exit_gate if not g.get("done")]
    open_tasks = read_open_tasks(project, norm_state, tasks=tasks)
    todo_count = sum(x["count"] for x in open_todos)
    action_count = (
        len(unconfirmed_inputs)
        + len(unticked_runs)
        + len(pending_decisions)
        + todo_count
        + len(open_exit_gate)
    )
    total = action_count + len(open_tasks)
    return {
        "state": norm_state,
        "unconfirmed_inputs": unconfirmed_inputs,
        "unticked_runs": unticked_runs,
        "open_todos": open_todos,
        "pending_decisions": pending_decisions,
        "open_exit_gate": open_exit_gate,
        "open_tasks": open_tasks,
        "action_count": action_count,
        "todo_count": todo_count,
        "total": total,
    }


def selftest() -> None:
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        (p / "docs/rstack").mkdir(parents=True)
        (p / "docs/inputs").mkdir(parents=True)
        (p / "docs/reports/q1/procedure").mkdir(parents=True)
        (p / "docs/reports/q2").mkdir(parents=True)
        (p / "analysis/a1/docs/results").mkdir(parents=True)
        (p / ".rstack/provenance/a1_chk1/r0").mkdir(parents=True)
        (p / ".rstack/provenance/a1_fig1/r1").mkdir(parents=True)
        (p / ".rstack/provenance/a1_fig1/r2").mkdir(parents=True)
        (p / ".rstack/provenance/a1_fig_exp/r2b").mkdir(parents=True)
        (p / ".rstack/provenance/a1_fig2/r3").mkdir(parents=True)

        (p / "README.md").write_text(
            "---\nstate: progressing\n---\n# Demo\n\n"
            "## Context & Objective\nFallback context.\n\n"
            "## Aim\n> Note ignored.\n\nQuantify **proton transport** in `PDA` junctions.\n\n"
            "| Milestone | Target |\n|---|---|\n| M1 | Done |\n"
        )
        meta = read_readme_meta(p)
        assert meta == {
            "title": "Demo",
            "state": "progressing",
            "aim": "Quantify proton transport in PDA junctions.",
        }, meta
        assert read_readme(p) == ("Demo", "progressing")
        (p / "README.md").write_text(
            "---\nstate: design\n---\n# Demo 2\n\n## Goal & Context\n"
            + ("Long aim prose sentence. " * 25)
        )
        meta2 = read_readme_meta(p)
        assert meta2["title"] == "Demo 2" and meta2["state"] == "design"
        assert len(meta2["aim"]) <= 420 and meta2["aim"].endswith("..."), len(meta2["aim"])
        (p / "README.md").write_text("---\nstate: progressing\n---\n# Demo\n")
        (p / "docs/rstack/README.md").write_text("- [x] Done gate\n- [ ] Open gate\n\n## Tasks\n- [ ] Mirror\n")
        (p / "docs/rstack/tasks.md").write_text(
            "## Phase: progressing\n### Goal: Run\n- [x] Done\n- [ ] Open cur\n"
            "## Phase: ready-for-publish\n### Goal: Draft\n- [ ] Open next\n"
        )
        (p / "docs/rstack/decisions.tsv").write_text(
            "ts\tphase\tdecision\twhy\tevidence\tresult\n"
            "2026-12-01\tanalysis\tD1\tW\tE\tverified\n"
            "2026-12-02\tanalysis\tFit check\tDiagnostic check\tanalysis/a1/scripts/check/chk1.py\topen\n"
            "2026-12-02\tanalysis\tExploratory plot\tCheck trend\tanalysis/a1/figures/fig_exp\tverified; not yet ticked\n"
            "2026-12-02\tanalysis\tD2\tRaw intake seal\tdata/raw/2026-12-02\tawaiting user ok\n"
        )
        (p / "docs/inputs/2026-12-01_brainstorm_ext.md").write_text(
            "---\ncreated: 2026-12-01\nkind: brainstorm\ntopic: t\nreport: q1\nconfirmed: no\n---\n# Ext\n\nIdea\n"
        )
        (p / "docs/reports/resources.yaml").write_text(
            "instruments:\n  - id: keithley-2400\n    software: \"TODO: unknown\"\nsafety:\n  - \"TODO: unknown\"\n"
        )
        (p / "docs/reports/samples.yaml").write_text(
            "devices:\n  gce-pda:\n    thickness: \"TODO: unknown\"\nlibrary_studies:\n  lit-1:\n    doi: \"TODO: unknown\"\n"
        )
        (p / "docs/reports/q1/README.md").write_text("---\nstate: analysis\n---\n# Q1\n\nGoal: TODO: unknown\n")
        (p / "docs/reports/q1/samples.yaml").write_text("remarks:\n  sweep:\n    rate: \"TODO: unknown\"\n")
        (p / "docs/reports/q1/procedure/p1.md").write_text("# P1\n\n- Temp: `TODO: unknown`\n")
        (p / "docs/reports/q1/log.md").write_text("# Log\n\n- Lot: TODO: unknown\n")
        (p / "docs/reports/q2/README.md").write_text("---\nstate: closed\n---\n# Q2\n\nIgnored TODO: unknown\n")
        (p / "docs/reports/q2/samples.yaml").write_text("devices:\n  x:\n    field: \"TODO: unknown\"\n")

        # chk1: stage check verified & unticked -> NOT surfaced (auto-verified)
        (p / ".rstack/provenance/a1_chk1/r0/run.yaml").write_text(
            "run_id: r0\nanalysis: a1\nanalysis_rel: a1\nfigure: chk1\nstage: check\nstatus: verified\nstarted: '2026-12-01T09:00:00'\napproved_by_user: null\n"
        )
        # fig1: r1 unticked, r2 (newer) ticked, cited: true -> NOT unticked
        (p / ".rstack/provenance/a1_fig1/r1/run.yaml").write_text(
            "run_id: r1\nanalysis: a1\nanalysis_rel: a1\nfigure: fig1\nstage: main\nstatus: verified\nstarted: '2026-12-01T10:00:00'\napproved_by_user: null\n"
        )
        (p / ".rstack/provenance/a1_fig1/r2/run.yaml").write_text(
            "run_id: r2\nanalysis: a1\nanalysis_rel: a1\nfigure: fig1\nstage: main\nstatus: verified\nstarted: '2026-12-02T10:00:00'\napproved_by_user: '2026-12-02T11:00:00'\n"
        )
        (p / "analysis/a1/docs/results/fig1.md").write_text("---\nfigure: fig1\nrun: r2\ncited: true\n---\n\nClaim.\n")
        # fig_exp: uncited exploratory run -> NOT surfaced
        (p / ".rstack/provenance/a1_fig_exp/r2b/run.yaml").write_text(
            "run_id: r2b\nanalysis: a1\nanalysis_rel: a1\nfigure: fig_exp\nstage: main\nstatus: verified\nstarted: '2026-12-02T12:00:00'\napproved_by_user: null\n"
        )
        (p / "analysis/a1/docs/results/fig_exp.md").write_text("---\nfigure: fig_exp\nrun: r2b\ncited: false\n---\n\nExploratory.\n")
        # fig2: cited: true and latest verified run r3 is unapproved -> surfaced!
        (p / ".rstack/provenance/a1_fig2/r3/run.yaml").write_text(
            "run_id: r3\nanalysis: a1\nanalysis_rel: a1\nfigure: fig2\nstage: verify\nstatus: verified\nstarted: '2026-12-03T10:00:00'\napproved_by_user: null\n"
        )
        (p / "analysis/a1/docs/results/fig2.md").write_text("---\nfigure: fig2\nrun: r3\ncited: true\n---\n\nCited claim.\n")

        ib = collect_inbox(p)
        assert ib["state"] == "analysis", ib
        assert len(ib["unconfirmed_inputs"]) == 1
        assert [r["key"] for r in ib["unticked_runs"]] == ["a1|fig2|r3"], ib["unticked_runs"]
        by_rel = {x["rel"]: x for x in ib["open_todos"]}
        assert set(by_rel) == {
            "docs/reports/resources.yaml",
            "docs/reports/samples.yaml",
            "docs/reports/q1/README.md",
            "docs/reports/q1/samples.yaml",
            "docs/reports/q1/procedure/p1.md",
            "docs/reports/q1/log.md",
        }, by_rel
        assert by_rel["docs/reports/resources.yaml"]["excerpts"][0]["text"] == "keithley-2400 · software: TODO: unknown"
        assert by_rel["docs/reports/resources.yaml"]["excerpts"][1]["text"] == "safety: TODO: unknown"
        assert by_rel["docs/reports/samples.yaml"]["excerpts"][0]["text"] == "gce-pda · thickness: TODO: unknown"
        assert by_rel["docs/reports/samples.yaml"]["excerpts"][1]["text"] == "lit-1 · doi: TODO: unknown"
        assert by_rel["docs/reports/q1/samples.yaml"]["excerpts"][0]["text"] == "sweep · rate: TODO: unknown"
        assert ib["todo_count"] == 8, ib["todo_count"]
        assert len(ib["pending_decisions"]) == 1 and ib["pending_decisions"][0]["decision"] == "D2"
        assert len(ib["open_exit_gate"]) == 1 and ib["open_exit_gate"][0]["text"] == "Open gate"
        assert len(ib["open_tasks"]) == 2
        assert sum(1 for t in ib["open_tasks"] if t["is_current_phase"]) == 1
        assert ib["action_count"] == 1 + 1 + 1 + 8 + 1 == 12
        assert ib["total"] == 14
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    elif len(sys.argv) == 2:
        print(json.dumps(collect_inbox(Path(sys.argv[1])), indent=2, ensure_ascii=False))
    else:
        sys.exit(__doc__)
