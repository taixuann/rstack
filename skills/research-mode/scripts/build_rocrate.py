#!/usr/bin/env python3
"""Build and verify RO-Crate 1.1 packages for individual figures and paper submissions.

Subcommands:
  figure      Build a per-figure RO-Crate 1.1 (data/raw, scripts, reproduce.py, figure).
  submission  Assemble a submission RO-Crate 1.1 containing manuscript + per-figure crates.
  check       Verify RO-Crate 1.1 schema, file presence, and sha256 hashes recursively.
  --selftest  Run synthetic pass/fail verification tests.
"""
import argparse
import datetime
import hashlib
import json
import mimetypes
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RO_CRATE_CONTEXT = "https://w3id.org/ro/crate/1.1/context"
RO_CRATE_PROFILE = "https://w3id.org/ro/crate/1.1"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_into(src: Path, dst: Path) -> Path:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return dst


def make_file_entity(rel_id: str, path: Path) -> dict:
    mime, _ = mimetypes.guess_type(path.name)
    return {
        "@id": rel_id,
        "@type": "File",
        "name": path.name,
        "encodingFormat": mime or "application/octet-stream",
        "contentSize": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def write_crate_json(crate_dir: Path, root_entity: dict, entities: list[dict]) -> Path:
    descriptor = {
        "@id": "ro-crate-metadata.json",
        "@type": "CreativeWork",
        "conformsTo": {"@id": RO_CRATE_PROFILE},
        "about": {"@id": "./"},
    }
    doc = {
        "@context": RO_CRATE_CONTEXT,
        "@graph": [descriptor, root_entity, *entities],
    }
    out = crate_dir / "ro-crate-metadata.json"
    out.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return out


def build_figure_crate(
    name: str,
    out_dir: Path,
    figures: list[Path],
    raws: list[Path],
    scripts: list[Path],
    reproduce: Path | None,
    run_id: str,
    claim: str,
    exclude_raw: set[str],
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    has_part: list[dict] = []
    entities: list[dict] = []
    raw_refs: list[dict] = []
    script_refs: list[dict] = []
    fig_refs: list[dict] = []

    for fig in figures:
        rel = f"figure/{fig.name}"
        copied = copy_into(fig, out_dir / rel)
        has_part.append({"@id": rel})
        fig_refs.append({"@id": rel})
        entities.append(make_file_entity(rel, copied))

    for raw in raws:
        if raw.name in exclude_raw or str(raw) in exclude_raw:
            continue
        rel = f"data/raw/{raw.name}"
        copied = copy_into(raw, out_dir / rel)
        has_part.append({"@id": rel})
        raw_refs.append({"@id": rel})
        entities.append(make_file_entity(rel, copied))

    for sc in scripts:
        rel = f"scripts/{sc.name}"
        copied = copy_into(sc, out_dir / rel)
        has_part.append({"@id": rel})
        script_refs.append({"@id": rel})
        entities.append(make_file_entity(rel, copied))

    if reproduce is not None:
        rel = reproduce.name
        copied = copy_into(reproduce, out_dir / rel)
        has_part.append({"@id": rel})
        script_refs.append({"@id": rel})
        entities.append(make_file_entity(rel, copied))

    if run_id or raw_refs or script_refs or fig_refs:
        action: dict = {
            "@id": f"#run-{run_id or name}",
            "@type": "CreateAction",
            "name": f"Generate {name}",
        }
        if run_id:
            action["identifier"] = run_id
        if raw_refs:
            action["object"] = raw_refs
        if script_refs:
            action["instrument"] = script_refs
        if fig_refs:
            action["result"] = fig_refs
        entities.append(action)

    root = {
        "@id": "./",
        "@type": "Dataset",
        "name": name,
        "description": claim or f"Reproducible figure crate for {name}",
        "datePublished": datetime.date.today().isoformat(),
        "hasPart": has_part,
    }
    return write_crate_json(out_dir, root, entities)


def build_submission_crate(
    title: str,
    out_dir: Path,
    manuscripts: list[Path],
    bib: Path | None,
    disclosure: Path | None,
    sources_lock: Path | None,
    figure_crates: list[Path],
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    has_part: list[dict] = []
    entities: list[dict] = []

    for ms in manuscripts:
        rel = f"manuscript/{ms.name}"
        copied = copy_into(ms, out_dir / rel)
        has_part.append({"@id": rel})
        entities.append(make_file_entity(rel, copied))

    if bib is not None:
        rel = f"manuscript/{bib.name}"
        copied = copy_into(bib, out_dir / rel)
        has_part.append({"@id": rel})
        entities.append(make_file_entity(rel, copied))

    if disclosure is not None:
        rel = f"manuscript/{disclosure.name}"
        copied = copy_into(disclosure, out_dir / rel)
        has_part.append({"@id": rel})
        entities.append(make_file_entity(rel, copied))

    if sources_lock is not None:
        rel = f"media/{sources_lock.name}"
        copied = copy_into(sources_lock, out_dir / rel)
        has_part.append({"@id": rel})
        entities.append(make_file_entity(rel, copied))

    for fc in figure_crates:
        rel = f"figures/{fc.name}/"
        dst = out_dir / "figures" / fc.name
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(fc, dst)
        has_part.append({"@id": rel})
        entities.append({
            "@id": rel,
            "@type": "Dataset",
            "name": fc.name,
            "description": f"Per-figure RO-Crate 1.1 for {fc.name}",
        })

    root = {
        "@id": "./",
        "@type": "Dataset",
        "name": title,
        "description": f"Submission RO-Crate 1.1 for {title}",
        "datePublished": datetime.date.today().isoformat(),
        "hasPart": has_part,
    }
    return write_crate_json(out_dir, root, entities)


def check_crate(crate_dir: Path, prefix: str = "") -> list[str]:
    bad: list[str] = []
    meta_path = crate_dir / "ro-crate-metadata.json"
    tag = f"{prefix}: " if prefix else ""
    if not meta_path.is_file():
        return [f"{tag}missing {meta_path}"]

    try:
        doc = json.loads(meta_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{tag}invalid JSON in {meta_path}: {exc}"]

    if doc.get("@context") != RO_CRATE_CONTEXT:
        bad.append(f"{tag}@context is {doc.get('@context')!r}, expected {RO_CRATE_CONTEXT!r}")

    graph = doc.get("@graph")
    if not isinstance(graph, list):
        return bad + [f"{tag}@graph is missing or not a list"]

    by_id = {e.get("@id"): e for e in graph if isinstance(e, dict) and "@id" in e}

    desc = by_id.get("ro-crate-metadata.json")
    if not desc or desc.get("@type") != "CreativeWork":
        bad.append(f"{tag}missing CreativeWork descriptor 'ro-crate-metadata.json'")
    else:
        conforms = desc.get("conformsTo", {})
        cid = conforms.get("@id") if isinstance(conforms, dict) else None
        if cid != RO_CRATE_PROFILE:
            bad.append(f"{tag}conformsTo is {cid!r}, expected {RO_CRATE_PROFILE!r}")
        about = desc.get("about", {})
        if not isinstance(about, dict) or about.get("@id") != "./":
            bad.append(f"{tag}descriptor about must reference './'")

    root = by_id.get("./")
    if not root or root.get("@type") != "Dataset":
        bad.append(f"{tag}missing root Dataset './'")
        return bad

    parts = root.get("hasPart", [])
    if not isinstance(parts, list) or not parts:
        bad.append(f"{tag}root Dataset hasPart is empty")
        return bad

    for part in parts:
        pid = part.get("@id") if isinstance(part, dict) else None
        if not pid:
            bad.append(f"{tag}invalid hasPart entry {part!r}")
            continue
        ent = by_id.get(pid)
        if not ent:
            bad.append(f"{tag}hasPart '{pid}' missing from @graph")
            continue
        etype = ent.get("@type")
        target = crate_dir / pid
        if etype == "File":
            if not target.is_file():
                bad.append(f"{tag}missing File '{pid}'")
                continue
            expected_hash = ent.get("sha256")
            if not expected_hash:
                bad.append(f"{tag}File '{pid}' missing sha256")
            else:
                got_hash = sha256_file(target)
                if got_hash != expected_hash:
                    bad.append(f"{tag}sha256 mismatch on '{pid}' (expected {expected_hash[:12]}..., got {got_hash[:12]}...)")
        elif etype == "Dataset":
            if not target.is_dir():
                bad.append(f"{tag}missing sub-crate directory '{pid}'")
            else:
                bad.extend(check_crate(target, prefix=f"{prefix}{pid}"))
        else:
            bad.append(f"{tag}unsupported hasPart @type {etype!r} for '{pid}'")

    return bad


def run_selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src = root / "src"
        src.mkdir()
        fig_file = src / "Fig1.png"
        fig_file.write_bytes(b"PNG-DATA-12345")
        raw_file = src / "raw_01.txt"
        raw_file.write_text("t,i\n0,1.0\n", encoding="utf-8")
        script_file = src / "plot_fig1.py"
        script_file.write_text("print('fig1')\n", encoding="utf-8")
        repro_file = src / "reproduce.py"
        repro_file.write_text("print('reproduced')\n", encoding="utf-8")
        ms_file = src / "paper.pdf"
        ms_file.write_bytes(b"%PDF-1.4 synthetic")
        bib_file = src / "references.bib"
        bib_file.write_text("@article{test2026, title={Test}}\n", encoding="utf-8")
        disc_file = src / "ai-disclosure.md"
        disc_file.write_text("No AI prose.\n", encoding="utf-8")
        lock_file = src / "sources.lock.yaml"
        lock_file.write_text("Fig1: ok\n", encoding="utf-8")

        fig_crate = root / "Fig1"
        build_figure_crate(
            name="Fig1",
            out_dir=fig_crate,
            figures=[fig_file],
            raws=[raw_file],
            scripts=[script_file],
            reproduce=repro_file,
            run_id="20261203-120000",
            claim="Synthetic test claim",
            exclude_raw=set(),
        )
        assert check_crate(fig_crate) == [], f"figure crate failed: {check_crate(fig_crate)}"

        sub_crate = root / "submission-crate"
        build_submission_crate(
            title="Synthetic Paper",
            out_dir=sub_crate,
            manuscripts=[ms_file],
            bib=bib_file,
            disclosure=disc_file,
            sources_lock=lock_file,
            figure_crates=[fig_crate],
        )
        assert check_crate(sub_crate) == [], f"submission crate failed: {check_crate(sub_crate)}"

        # Tamper a byte in Fig1 inside submission crate -> must fail sha256
        tampered = sub_crate / "figures" / "Fig1" / "figure" / "Fig1.png"
        tampered.write_bytes(b"PNG-DATA-TAMPERED")
        errs = check_crate(sub_crate)
        assert any("sha256 mismatch" in e for e in errs), f"expected sha256 mismatch, got {errs}"

        # Delete a file -> must fail missing File
        tampered.unlink()
        errs = check_crate(sub_crate)
        assert any("missing File" in e for e in errs), f"expected missing File, got {errs}"

        # Corrupt conformsTo -> must fail schema check
        meta = sub_crate / "ro-crate-metadata.json"
        doc = json.loads(meta.read_text(encoding="utf-8"))
        doc["@graph"][0]["conformsTo"]["@id"] = "https://example.org/wrong"
        meta.write_text(json.dumps(doc), encoding="utf-8")
        errs = check_crate(sub_crate)
        assert any("conformsTo" in e for e in errs), f"expected conformsTo failure, got {errs}"

    print("selftest ok")
    return 0


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        return run_selftest()

    ap = argparse.ArgumentParser(description="Build and check RO-Crate 1.1 packages.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_fig = sub.add_parser("figure", help="Build a per-figure RO-Crate 1.1")
    p_fig.add_argument("--name", required=True)
    p_fig.add_argument("--out", required=True, type=Path)
    p_fig.add_argument("--figure", required=True, action="append", type=Path)
    p_fig.add_argument("--raw", action="append", default=[], type=Path)
    p_fig.add_argument("--script", action="append", default=[], type=Path)
    p_fig.add_argument("--reproduce", type=Path, default=None)
    p_fig.add_argument("--run-id", default="")
    p_fig.add_argument("--claim", default="")
    p_fig.add_argument("--exclude-raw", action="append", default=[])

    p_sub = sub.add_parser("submission", help="Build a submission RO-Crate 1.1")
    p_sub.add_argument("--title", required=True)
    p_sub.add_argument("--out", required=True, type=Path)
    p_sub.add_argument("--manuscript", required=True, action="append", type=Path)
    p_sub.add_argument("--bib", type=Path, default=None)
    p_sub.add_argument("--disclosure", type=Path, default=None)
    p_sub.add_argument("--sources-lock", type=Path, default=None)
    p_sub.add_argument("--figure-crate", action="append", default=[], type=Path)

    p_chk = sub.add_parser("check", help="Check a RO-Crate 1.1 directory")
    p_chk.add_argument("crate_dir", type=Path)

    args = ap.parse_args()
    if args.cmd == "figure":
        out = build_figure_crate(
            args.name,
            args.out,
            args.figure,
            args.raw,
            args.script,
            args.reproduce,
            args.run_id,
            args.claim,
            set(args.exclude_raw),
        )
        print(f"wrote {out}")
        return 0
    if args.cmd == "submission":
        out = build_submission_crate(
            args.title,
            args.out,
            args.manuscript,
            args.bib,
            args.disclosure,
            args.sources_lock,
            args.figure_crate,
        )
        print(f"wrote {out}")
        return 0
    if args.cmd == "check":
        errs = check_crate(args.crate_dir)
        for e in errs:
            print("FAIL", e)
        print("ok" if not errs else f"{len(errs)} problem(s)")
        return 1 if errs else 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
