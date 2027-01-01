#!/usr/bin/env python3
"""Goal and Overview of a frame, as one diagram. Content: overview_diagram.yaml (copy both: fig.py new).

  overview_diagram.py [out]

One question, then one row per value: technique -> raw data -> processed value -> quantitative analysis
(the value joined with the shared one at a +) -> comparison (which samples, statistics, literature).
`todo: true` on a technique or a row draws what is not obtained yet as dashed.
The layout, the colours and the legend are fixed here; edit only the YAML. The build stops on text that
does not fit its box: shorten the line in the YAML.
"""
import sys
import textwrap
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, *(q / "scientific-illustration" / "scripts" for q in HERE.parents)) if p.exists()]
import fig  # noqa: E402

INK, SOFT, MUTED, LINE = "#1F2937", "#374151", "#6B7280", "#5F5E5A"
PANEL = "#D1D5DB"
RAW, STEP = ("#E1F5EE", "#0F6E56"), ("#FFFFFF", "#9CA3AF")  # characterization, raw data
VALUE, ANALYSIS = ("#E6F1FB", "#185FA5"), ("#FAEEDA", "#854F0B")  # processed data, quantitative analysis
COMPARE, QUESTION = ("#F3F0FA", "#5B4B8A"), (INK, INK)

PITCH, BOX, GAP = 150, 130, 75  # row pitch, box height, extra space before the next layer
QW, TECH, DATA, VAL = (15, 260), (325, 130), (500, 270), (815, 310)  # (x, width) of each column
PLOT, SAMPLES, STATS, LIT = (1215, 260), (1520, 330), (1865, 280), (2160, 225)
BUS, WIDTH = 1170, 2400
COMPARE_KEYS = ("samples", "statistics", "literature")


def text(x, y, s, size=26, fill=INK, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>'


def rect(x, y, w, h, colors, dashed=False, width=2, rx=14):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{colors[0]}" stroke="{colors[1]}" stroke-width="{width}"'
            + (' stroke-dasharray="10 7"' if dashed else "") + "/>")


def box(col, y, h, colors, lines, dashed=False, title=True):
    x, w = col
    top = y + h / 2 - 34 * (len(lines) - 1) / 2 + 9
    return rect(x, y, w, h, colors, dashed) + "".join(
        text(x + w / 2, top + 34 * i, s, 28 if title and i == 0 else 24, INK if i == 0 or not title else SOFT,
             700 if title and i == 0 else 400, "middle") for i, s in enumerate(lines))


def line(d, dashed=False, head=False):
    return (f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="2.5"' + (' marker-end="url(#a)"' if head else "")
            + (' stroke-dasharray="10 7"' if dashed else "") + "/>")


def arrow(d, dashed=False):
    return line(d, dashed, True)


def plus(x, y):
    return f'<circle cx="{x}" cy="{y}" r="19" fill="#FFFFFF" stroke="{LINE}" stroke-width="2.5"/>' + text(x, y + 10, "+", 30, INK, 700, "middle")


def legend(x, y, shared):
    """`shared` is the name of the value every analysis joins, or None when no row is analysed (then no such item)."""
    out = []
    items = [("Characterization", RAW, False), ("Raw data", STEP, False), ("Processed (secondary) data", VALUE, False),
             ("Quantitative analysis", ANALYSIS, False), ("Comparison", COMPARE, False), ("Not done yet", STEP, True)]
    if shared:
        items.append((f"{shared} joins a value", None, False))
    for label, colors, dashed in items:
        out.append(plus(x + 18, y - 8) if colors is None else rect(x, y - 21, 36, 26, colors, dashed, 3, 4))
        out.append(text(x + 48, y, label, 24))
        x += 48 + 12.2 * len(label) + 55
    return "".join(out)


def layout(spec):
    """Flatten the YAML into rows with a y each, plus the span of every layer, technique and raw-data box."""
    rows, layers, techs, raws, y = [], [], [], [], 150
    for layer in spec["layers"]:
        top = y
        for tech in layer["measure"]:
            first = len(rows)
            for row in tech["rows"]:
                missing = {"value", "compare"} - set(row)
                missing |= set(COMPARE_KEYS) - set(row.get("compare") or {})
                if missing:
                    raise SystemExit(f"overview_diagram.yaml: a row of {tech['name']} has no {', '.join(sorted(missing))}")
                todo = bool(row.get("todo") or tech.get("todo"))
                if "raw" in row:
                    raws.append({"lines": row["raw"], "rows": [len(rows)], "todo": bool(tech.get("todo"))})
                elif len(rows) == first:
                    raise SystemExit(f"overview_diagram.yaml: the first row of {tech['name']} needs `raw`")
                else:
                    raws[-1]["rows"].append(len(rows))
                rows.append({**row, "y": y, "mid": y + BOX / 2, "todo": todo})
                y += PITCH
            techs.append({"name": tech["name"], "rows": range(first, len(rows)), "todo": bool(tech.get("todo"))})
        layers.append({"name": layer["name"], "top": top - 55, "bottom": y - (PITCH - BOX) + 10})
        y += GAP
    return rows, layers, techs, raws


def build(spec, font):
    rows, layers, techs, raws = layout(spec)
    shared = [i for i, r in enumerate(rows) if r.get("shared")]
    analysed = [i for i, r in enumerate(rows) if r.get("analysis")]
    if analysed and (len(shared) != 1 or shared[0] in analysed):
        raise SystemExit("overview_diagram.yaml: mark exactly one row `shared: true`; it has no `analysis` of its own")
    b = [text(SAMPLES[0] + SAMPLES[1] / 2, 74, "which samples", 24, MUTED, 700, "middle"),
         text(STATS[0] + STATS[1] / 2, 74, "statistics", 24, MUTED, 700, "middle"),
         text(LIT[0] + LIT[1] / 2, 74, "literature (to read)", 23, MUTED, 700, "middle")]
    for layer in layers:
        b.append(f'<rect x="305" y="{layer["top"]}" width="{WIDTH - 310}" height="{layer["bottom"] - layer["top"]}" rx="14" fill="none" stroke="{PANEL}" stroke-width="2"/>')
        b.append(text(325, layer["top"] + 34, layer["name"], 28, INK, 700))

    questions = spec["question"] if isinstance(spec["question"], list) else [spec["question"]]
    if len(questions) > 2:
        raise SystemExit("overview_diagram.yaml: one main question, at most two")
    lines = [s for q in questions for s in textwrap.wrap(q, 19) + [""]][:-1]
    height = max(190, 34 * len(lines) + 90)
    centre = (rows[0]["y"] + rows[-1]["y"] + BOX) / 2
    b.append(rect(QW[0], centre - height / 2, QW[1], height, QUESTION))
    b += [text(QW[0] + QW[1] / 2, centre - 17 * (len(lines) - 1) + 9 + 34 * i, s, 26, "#FFFFFF", 700, "middle") for i, s in enumerate(lines)]
    if spec.get("note"):
        b.append(text(QW[0] + QW[1] / 2, centre + height / 2 + 38, spec["note"], 21, MUTED, anchor="middle"))

    for tech in techs:
        top, bottom = rows[tech["rows"][0]]["y"], rows[tech["rows"][-1]]["y"] + BOX
        name = tech["name"] if isinstance(tech["name"], list) else [tech["name"]]
        b.append(box(TECH, top, bottom - top, RAW, name, tech["todo"]))
        b.append(arrow(f"M{QW[0] + QW[1]} {centre} H{TECH[0] - 30} V{(top + bottom) / 2} H{TECH[0] - 4}", tech["todo"]))
    for raw in raws:
        top, bottom = rows[raw["rows"][0]]["y"], rows[raw["rows"][-1]]["y"] + BOX
        b.append(box(DATA, top, bottom - top, STEP, raw["lines"], raw["todo"]))
        b.append(arrow(f"M{TECH[0] + TECH[1]} {(top + bottom) / 2} H{DATA[0] - 4}", raw["todo"]))

    for row in rows:
        y, mid, todo = row["y"], row["mid"], row["todo"]
        b.append(box(VAL, y, BOX, VALUE, row["value"], todo))
        b.append(arrow(f"M{DATA[0] + DATA[1]} {mid} H{VAL[0] - 4}", todo))
        for col, key in zip((SAMPLES, STATS, LIT), COMPARE_KEYS):
            b.append(box(col, y, BOX, COMPARE, row["compare"][key], todo, title=False))

    end = VAL[0] + VAL[1]
    for row in rows:
        y, mid, todo = row["y"], row["mid"], row["todo"]
        if row.get("analysis"):
            b.append(box(PLOT, y, BOX, ANALYSIS, row["analysis"], todo))
            b += [line(f"M{end} {mid} H{BUS - 19}"), plus(BUS, mid), arrow(f"M{BUS + 19} {mid} H{PLOT[0] - 4}", todo),
                  arrow(f"M{PLOT[0] + PLOT[1]} {mid} H{SAMPLES[0] - 4}", todo)]
        else:  # read on its own: straight to the comparison
            b.append(arrow(f"M{end} {mid} H{SAMPLES[0] - 4}", todo))
    if analysed:  # the shared value runs down (or up) one line and joins each analysed value
        points = sorted(shared + analysed)
        b.append(line(f"M{end} {rows[shared[0]]['mid']} H{BUS}"))
        for a, z in zip(points, points[1:]):
            start = rows[a]["mid"] + (19 if a in analysed else 0)
            stop = rows[z]["mid"] - (19 if z in analysed else 0)
            b.append(line(f"M{BUS} {start} V{stop}"))

    y = layers[-1]["bottom"] + 43
    b.append(legend(330, y, spec.get("shared_name", "Shared") if analysed else None))
    y += 47
    for note in spec.get("footnotes") or []:
        bold = isinstance(note, dict)
        b.append(text(330, y, note["bold"] if bold else note, 23, INK if bold else MUTED, 700 if bold else 400))
        y += 32
    height = y + 13 - 45
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" height="{height}" font-family="{font}">'
            f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto">'
            f'<path d="M0 0L10 5L0 10" fill="none" stroke="{LINE}" stroke-width="1.8"/></marker></defs>'
            f'<rect width="{WIDTH}" height="{height}" fill="#FFFFFF"/><g transform="translate(0,-45)">' + "".join(b) + "</g></svg>")


def selftest():
    """A frame of one layer without analysis, and one with an analysed row and the default name, both pass the layout check."""
    import tempfile
    row = {"raw": ["Raw"], "value": ["Value"], "compare": {k: ["x"] for k in COMPARE_KEYS}}
    layer = lambda **more: {"question": "Q?", "layers": [{"name": "Structure", "measure": [{"name": "T", "rows": [{**row, **more}]}]}]}
    two = layer(shared=True)
    two["layers"][0]["measure"][0]["rows"].append({**row, "analysis": ["Fit"]})
    with tempfile.TemporaryDirectory() as tmp:
        for name, spec, joins in (("one", layer(), False), ("two", two, True)):
            svg = Path(tmp) / f"{name}.svg"
            svg.write_text(build(spec, "Arial"), encoding="utf-8")
            assert ("joins a value" in svg.read_text(encoding="utf-8")) == joins, name
            assert fig.check(svg) == [], (name, fig.check(svg))
    print("overview_diagram selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
        sys.exit(0)
    SPEC = fig.config(__file__)
    T = fig.theme(SPEC, HERE)
    svg = build(SPEC, T["font"])
    ElementTree.fromstring(svg)  # fails on broken XML
    out, _ = fig.args()
    target = out if out.suffix == ".svg" else out / "overview.svg"
    fig.save(svg, target.parent, target.stem, T, SPEC, px=3600)
