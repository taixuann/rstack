#!/usr/bin/env python3
"""Result-card checks for draft.py: which run a card cites, and whether each measured value is inside its range.

  card.py check CARD/README.md ...   the Verification gate table of each card: Measured inside Accepted range, Pass? says pass
  card.py --selftest

A card cites its run on one line, `- **Provenance:** locked (<run_id>)` (or `draft`). Its Verification gate is the table
`| Metric | Measured | Accepted range | Pass? |`. Accepted range is `[lo, hi]` (`(` or `)` for an open end), `lo..hi`,
`lo to hi`, `>= x`, `> x`, `<= x`, `< x`, or one value `x` (a count: `= 593`); Measured is its first number. Units after a number are ignored.
A minus may be `-` or `−` (U+2212). `1,200` is twelve hundred (groups of three); `1,5` is refused, write `1.5`; inside `[lo, hi]` a comma separates.
A check that is a word, not a number (`units`: Measured `match`, Accepted range `match`) passes when the two are the same word and Pass? says pass.
A row outside its range (or a word check that does not match) is accepted only when Pass? says `fail: <reason>` (non-empty reason); `failed()` returns those rows.
Every table whose header starts with `Metric` is read, not only the first. A card's `**Your reading:**` is the user's, written after the lock: `digest()`
hashes the card without what follows that marker on its line and on the lines after it, up to the next heading or table row.
"""
from __future__ import annotations

import hashlib
import math
import os
import re
import sys
from pathlib import Path

NUM = r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?"
NUMG = r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?"  # NUM, and `1,200`
MORE = r"(?![,.\-]?\d)"  # a number is not cut short: `1,5`, `0-2`, `1.2.3` are not read as 1, 0, 1.2
MINUS = dict.fromkeys(map(ord, "\u2212\u2012\u2013\u2014\u2010\u2011\ufe63\uff0d"), "-")  # the minus and dashes a table may hold
READING = re.compile(r"(\*\*Your reading:?\*\*)")
PROVENANCE = re.compile(r"\*\*Provenance:\*\*\s*`?(draft|locked \(([^)\s]+)\))`?")
ACK_FAIL = re.compile(r"^fail:\s*(.+)$", re.I)
PLACEHOLDERS = ("", "todo", "(yours)", "(fill)", "pending")
WORD = re.compile(r"[a-z][a-z0-9_ -]*")


def _ack_reason(verdict: str) -> str | None:
    """The reason in `fail: <reason>`, or None for bare `fail`, empty reason, or anything else."""
    m = ACK_FAIL.fullmatch(verdict.strip("` ").strip())
    return m.group(1).strip() if m and m.group(1).strip() else None


def _is_word(cell: str) -> bool:
    return bool(WORD.fullmatch(cell)) and not any(p in cell for p in PLACEHOLDERS[1:])


def provenance(text: str) -> tuple[str, str | None] | None:
    """('locked', run_id), ('draft', None), or None when the card has no Provenance line."""
    m = PROVENANCE.search(text)
    return None if not m else ("locked", m.group(2)) if m.group(2) else ("draft", None)


def number(cell: str) -> float | None:
    """The first number of a Measured cell; None when it has none, or the number is cut short (`1,5`, `1.2.3`)."""
    cell = cell.translate(MINUS)
    m = re.search(NUMG, cell)
    if not m or re.match(r"[,.]?\d", cell[m.end():]):
        return None
    return float(m[0].replace(",", ""))


def in_range(value: float, accepted: str) -> bool | None:
    """True or False; None when `accepted` is not one of the forms in the module docstring."""
    a = accepted.translate(MINUS).strip().strip("`")
    if m := re.match(rf"([\[(])\s*({NUM})\s*[,;]\s*({NUM})\s*([\])])", a):
        lo, hi = float(m[2]), float(m[3])
        return (value > lo if m[1] == "(" else value >= lo) and (value < hi if m[4] == ")" else value <= hi)
    if m := re.fullmatch(rf"({NUMG})\s*(?:\.\.|to)\s*({NUMG}){MORE}\b.*", a):
        return float(m[1].replace(",", "")) <= value <= float(m[2].replace(",", ""))
    if m := re.fullmatch(rf"(>=|≥|>|<=|≤|<)\s*({NUMG}){MORE}\b.*", a):
        x = float(m[2].replace(",", ""))
        return {">=": value >= x, "≥": value >= x, ">": value > x, "<=": value <= x, "≤": value <= x, "<": value < x}[m[1]]
    if m := re.fullmatch(rf"=?=?\s*({NUMG}){MORE}\b.*", a):  # a count, or any one exact value
        return math.isclose(value, float(m[1].replace(",", "")), rel_tol=1e-9, abs_tol=1e-12)
    return None


def gate_rows(text: str) -> list[list[str]]:
    """The rows of every Verification gate table: a table whose header starts with `Metric`."""
    rows, table = [], False
    for line in text.splitlines():
        s = line.strip()
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", s.strip("|"))] if s.startswith("|") else []
        if cells and cells[0].lower() == "metric" and len(cells) >= 4:
            table = True
        elif table and cells:
            if not set("".join(cells)) <= set("-: "):
                rows.append(cells)
        else:
            table = False
    return rows


def _inspect_gate(text: str) -> tuple[list[str], list[dict[str, str]]]:
    """(problems, acknowledged_failed_rows) for every Verification gate table in the card."""
    rows = gate_rows(text)
    if not rows:
        return ["no Verification gate table (`| Metric | Measured | Accepted range | Pass? |`) with rows"], []
    bad, acked = [], []
    for metric, measured, accepted, verdict, *_ in (r + [""] * 4 for r in rows):
        value = number(measured)
        meas, acc = measured.strip("` ").lower(), accepted.strip("` ").lower()
        if value is None:
            if _ack_reason(verdict) and meas not in PLACEHOLDERS and not re.search(r"\d", meas) and (in_range(0, accepted) is not None or _is_word(acc)):
                inside = False  # `no fit`, `nan`: nothing to compare with the range, and the user accepted that
            elif meas == acc and acc not in PLACEHOLDERS:
                inside = True
            elif _is_word(meas) and _is_word(acc):
                inside = False
            else:
                bad.append(f"{metric}: Measured `{measured}` holds no number I can read, and is not the same word as the accepted range "
                           "(a comma decimal `1,5` is refused: write 1.5)")
                continue
        else:
            inside = in_range(value, accepted)
        if inside is None:
            bad.append(f"{metric}: Accepted range `{accepted}` is not [lo, hi], lo..hi, or >=, >, <=, < a number")
        elif not inside:
            if reason := _ack_reason(verdict):
                acked.append({"metric": metric, "measured": measured, "accepted": accepted, "reason": reason})
            elif value is None:
                bad.append(f"{metric}: measured `{measured}` does not match `{accepted}`")
            else:
                bad.append(f"{metric}: measured {value:g} is outside {accepted}")
        elif verdict.strip("` ").lower() != "pass":
            bad.append(f"{metric}: inside {accepted} but Pass? says `{verdict}`")
    return bad, acked


def problems(text: str) -> list[str]:
    """What is wrong with the card's Verification gate tables: no rows, an unreadable range, a value outside it without `fail: <reason>`, or a row not passed."""
    return _inspect_gate(text)[0]


def failed(text: str) -> list[dict[str, str]]:
    """Rows that fail their range or word check and are acknowledged with `fail: <reason>`."""
    return _inspect_gate(text)[1]


def comparisons_problems(text: str) -> list[str]:
    """No `## 4. Comparisons` (or `## Comparisons`) section, or a line in it that still says TODO."""
    bad, inside, found = [], False, False
    for raw in text.splitlines():
        s = raw.strip()
        if re.match(r"^##\s+(?:\d+\.\s+)?Comparisons\b", s, re.I):
            inside = found = True
            continue
        if inside and s.startswith("## "):
            inside = False
        if inside and re.search(r"\bTODO\b", s):
            bad.append(f"Comparisons line still says TODO: {s}")
    return bad if found else ["no `## 4. Comparisons` section"]


def digest(text: str) -> str:
    """SHA-256 of the card as locked: without the user's reading, which is written after the lock. The marker itself stays in."""
    kept, skipping = [], False
    for line in text.splitlines(keepends=True):
        if skipping and line.lstrip().startswith(("#", "|")):
            skipping = False
        if skipping and not READING.search(line):
            continue
        if m := READING.search(line):
            line, skipping = line[:m.end()] + ("\n" if line.endswith("\n") else ""), True
        kept.append(line)
    return hashlib.sha256("".join(kept).encode("utf-8")).hexdigest()


def links_of(card_md: Path) -> list[Path]:
    """Where the card's figure links point, resolved: the figures folder when it is one link, else each file link in it."""
    figures = card_md.parent / "figures"
    found = [figures] if figures.is_symlink() else [p for p in figures.rglob("*") if p.is_symlink()] if figures.is_dir() else []
    return [p.resolve() for p in found]


def cards_of(root: Path, unit: str) -> list[Path]:
    """Result-card READMEs under decision-frames/ that link a figure of the analysis folder `unit`."""
    base = (root / unit).resolve()
    return [c for c in sorted(root.glob("decision-frames/*/results/*/README.md")) if any(t.is_relative_to(base) for t in links_of(c))]


def main() -> None:
    if sys.argv[1:] == ["--selftest"]:
        return selftest()
    if len(sys.argv) < 3 or sys.argv[1] != "check":
        sys.exit(__doc__)
    bad = [f"{c}: {p}" for c in sys.argv[2:] for p in problems(Path(c).read_text(encoding="utf-8"))]
    acked = sum(len(failed(Path(c).read_text(encoding="utf-8"))) for c in sys.argv[2:])
    note = f"every card is inside its ranges ({acked} acknowledged failed check(s))" if acked else "every card is inside its ranges"
    print("\n".join(bad) or note)
    sys.exit(1 if bad else 0)


def selftest() -> None:
    import tempfile

    assert provenance("- **Provenance:** `draft` *(x)*") == ("draft", None)
    assert provenance("- **Provenance:** locked (r1)") == ("locked", "r1") and provenance("none") is None
    for accepted, value, want in (("[0, 1]", 1.0, True), ("(0, 1]", 0.0, False), ("0..2 nm", 2.5, False), ("1 to 3", 2, True),
                                  (">= 0.95", 0.9, False), ("< 5 %", 4.9, True), ("≤ 2", 2, True), ("(yours)", 1, None), ("TODO", 1, None)):
        assert in_range(value, accepted) is want, (accepted, value)
    table = "## 2. Verification gate\n\n| Metric | Measured | Accepted range | Pass? |\n|---|---|---|---|\n"
    assert problems(table + "| rms | 0.5 nm | [0, 1] | pass |\n") == []
    assert "outside" in problems(table + "| rms | 1.5 nm | [0, 1] | pass |\n")[0]
    assert "Pass? says" in problems(table + "| rms | 0.5 | [0, 1] | pending |\n")[0]
    assert "not [lo, hi]" in problems(table + "| rms | 0.5 | TODO: confirm | pending |\n")[0]
    assert "holds no number" in problems(table + "| rms | TODO | [0, 1] | pending |\n")[0]
    assert problems(table + "| files | 593 | 593 | pass |\n| units | match | match | pass |\n| rms | 0.5 | [0, 1] nm | pass |\n") == []
    assert "outside" in problems(table + "| files | 592 | 593 | pass |\n")[0] and "does not match" in problems(table + "| units | mismatch | match | pass |\n")[0]
    assert "holds no number" in problems(table + "| units | TODO | TODO | pass |\n")[0]
    # acknowledged failures: `fail: <reason>` on out-of-range or mismatched word only
    ack_num = table + "| rms | 1.5 nm | [0, 1] | fail: film cracked |\n"
    assert problems(ack_num) == [] and failed(ack_num) == [{"metric": "rms", "measured": "1.5 nm", "accepted": "[0, 1]", "reason": "film cracked"}]
    ack_word = table + "| units | mismatch | match | fail: tip drift |\n"
    assert problems(ack_word) == [] and failed(ack_word) == [{"metric": "units", "measured": "mismatch", "accepted": "match", "reason": "tip drift"}]
    assert "outside" in problems(table + "| rms | 1.5 nm | [0, 1] | fail |\n")[0] and failed(table + "| rms | 1.5 nm | [0, 1] | fail |\n") == []
    assert "outside" in problems(table + "| rms | 1.5 nm | [0, 1] | fail:   |\n")[0]
    assert "Pass? says" in problems(table + "| rms | 0.5 nm | [0, 1] | fail: bad day |\n")[0] and failed(table + "| rms | 0.5 nm | [0, 1] | fail: bad day |\n") == []
    assert "holds no number" in problems(table + "| rms | 1,5 | [0, 2] | fail: reason |\n")[0] and failed(table + "| rms | 1,5 | [0, 2] | fail: reason |\n") == []
    assert "not [lo, hi]" in problems(table + "| rms | 1.5 | TODO: confirm | fail: reason |\n")[0] and failed(table + "| rms | 1.5 | TODO: confirm | fail: reason |\n") == []
    for word in ("no fit", "nan", "did not converge"):
        assert failed(table + f"| rms | {word} | [0, 1] | fail: reason |\n") and problems(table + f"| rms | {word} | [0, 1] | fail: reason |\n") == []
    assert "holds no number" in problems(table + "| rms | no fit | [0, 1] | fail |\n")[0]
    assert comparisons_problems("# card\n") == ["no `## 4. Comparisons` section"]
    assert "holds no number" in problems(table + "| units | TODO | match | fail: reason |\n")[0]
    assert comparisons_problems("## 4. Comparisons\n\n- **Internal comparison:** `TODO` (A vs B)\n- **External comparison:** none found (searched qmd)\n") == [
        "Comparisons line still says TODO: - **Internal comparison:** `TODO` (A vs B)"
    ]
    assert comparisons_problems("## 4. Comparisons\n\n- **Internal comparison:** ex1 vs ex2\n- **External comparison:** none found\n\n## 5. Other\n\n- TODO\n") == []
    assert "no Verification gate" in problems("# card\n")[0]
    assert "outside" in problems(table + "| rms | −0.5 nm | [0, 1] | pass |\n")[0], "a U+2212 minus is a minus"
    assert problems(table + "| rms | −0.5 nm | [−1, 1] | pass |\n") == [] and "outside" in problems(table + "| rms | −2 | [−1, 1] | pass |\n")[0]
    assert "Pass? says" in problems(table + "| units | match | match | fail |\n")[0], "a word row needs Pass? too"
    assert problems(table + "| n | 1,200 | 1200 | pass |\n| n2 | 1,200 | >= 1,200 | pass |\n| n3 | 100 | [0,100] | pass |\n") == []
    assert "outside" in problems(table + "| n | 1,200 | 1 | pass |\n")[0] and "outside" in problems(table + "| n | 150 | [0,100] | pass |\n")[0]
    assert "holds no number" in problems(table + "| n | 1,5 | [0, 2] | pass |\n")[0], "a comma decimal is not read as 1"
    assert "not [lo, hi]" in problems(table + "| n | 1 | [1,200, 1,500] | pass |\n")[0] and "not [lo" in problems(table + "| n | 0 | 0–2 nm | pass |\n")[0]
    assert "not [lo, hi]" in problems(table + "| n | 1 | >= 1,5 | pass |\n")[0]
    assert problems(table + "| n | 1300 | 1,200 to 1,500 | pass |\n| n | 1,300 | 1,200..1,500 nm | pass |\n") == []
    assert "outside" in problems(table + "| n | 1600 | 1,200 to 1,500 | pass |\n")[0] and "outside" in problems(table + "| n | 1100 | 1,200..1,500 | pass |\n")[0]
    assert len(problems(table + "| a | 0.5 | [0, 1] | pass |\n\nmore text\n\n" + table.split("\n\n", 1)[1] + "| b | 5 | [0, 1] | pass |\n")) == 1, "a second table is read"
    card = "- **Provenance:** locked (r1)\n" + table + "| rms | 0.5 nm | [0, 1] | pass |\n\n## 6. Reading\n\n- **Description:** seen\n- **Your reading:** `(yours)`\n"
    mine = card.replace("`(yours)`", "it is smooth\n\nand a second paragraph\n")
    assert digest(card) == digest(mine) and digest(card) != digest(card.replace("0.5 nm", "0.6 nm")) and digest(card) != digest(card.replace("seen", "seen twice"))
    hidden = card.replace("## 2. Verification gate", "- **Your reading:** x\n## 2. Verification gate").replace("| rms | 0.5 nm", "| rms | 0.9 nm")
    assert digest(hidden) != digest(card), "a marker put above the table does not hide it"
    assert digest(card.replace("0.5 nm", "0.6 nm")) != digest(card) and digest(card.replace("- **Your reading:** `(yours)`", "")) != digest(card), "the marker stays in the hash"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "analysis/s/m/figures").mkdir(parents=True)
        (root / "analysis/s/m/figures/f.pdf").write_text("x")
        (root / "decision-frames/F01/results/c/figures").mkdir(parents=True)
        (root / "decision-frames/F01/results/c/README.md").write_text("card")
        (root / "decision-frames/F01/results/d").mkdir()
        (root / "decision-frames/F01/results/d/README.md").write_text("card")
        assert cards_of(root, "analysis/s/m") == []
        os.symlink("../../../../../analysis/s/m/figures/f.pdf", root / "decision-frames/F01/results/c/figures/f.pdf")
        assert cards_of(root, "analysis/s/m") == [root / "decision-frames/F01/results/c/README.md"]
        assert cards_of(root, "analysis/s/other") == []
    print("card selftest ok")


if __name__ == "__main__":
    main()
