---
kind: log
report: <question>              # the report folder name
procedure_ids: []               # procedure/<id>.md files of this report that were run
device_ids: []                  # ids under devices in docs/reports/samples.yaml, all sessions
instrument_ids: []              # ids in docs/reports/resources.yaml, all sessions
raw_folders: []                 # data/raw/<date> folders sealed by Raw intake
---
<!-- The lists above are an index of the sessions below. Add to them when a session adds a new id; the session text is the record. -->

# Log

What was done, as run, against the frozen procedure (`procedure/<slug>.md`) or setup design (`method/design.md`). One section per session, newest first. Never fill a value from the design; a value not recorded is `TODO: unknown`. Observations are the user's words, labelled `[user]`; a cause is never stated as fact.

## Index (optional)

One row per sample or device, linking to its sessions. The sections below hold the detail.

| Sample / device | Sessions | Raw data |
|---|---|---|
| TODO: label | [<YYYY-MM-DD>](#<anchor>) | `data/raw/<date>/` |

## <YYYY-MM-DD> E1, <operator>

- **Operator / run ID:** TODO: unknown
- **Units:** TODO: samples or devices, and junctions or positions, in the order run
- **Steps as run:** TODO: step, value, unit, instrument. Draft values come from `scripts/log_from_headers.py data/raw/<date>`; keep its "read from file" marks
- **Consumables and solutions:** TODO: name, batch, prepared on (date), age at use
- **Deviations:** none. Each one line: what changed, why, may affect
- **Observations:** none. `[user]` words, dated, no asserted cause
- **Raw data:** TODO: `data/raw/<date>/` once the intake has sealed it
