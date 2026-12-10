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

What was done, as run, against the frozen procedure (`procedure/<slug>.md`) or setup design (`method/design.md`). One section per session. Never fill a value from the design; a value not recorded is `TODO: unknown`. A deviation is one line: what changed, why, and what it may affect.

## <YYYY-MM-DD> E1, <operator>

- **Samples used:** TODO: labels as run
- **Steps as run:** TODO: step, value, unit, instrument
- **Deviations:** none
- **Raw data:** TODO: `data/raw/<date>/` once the intake has sealed it
