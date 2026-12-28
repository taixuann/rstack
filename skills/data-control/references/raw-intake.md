### Raw intake (`data-control`)

Sourcing: rung 4 (`data-control`, bundled; preserves the full `research-mode/playbooks/raw-intake.md` contract alongside project-owned `schema_version: 1` profiles under `data/profiles/`).

`data/raw/YYYY-MM-DD/` is the only folder this playbook may change, and only by renaming, moving, or quarantining. File contents never change. A folder holding `.intake.log` is sealed.

Filename: `YYYYMMDD-HHMMSS_<model>[--<loc>].<mode>_[<device-id>]_<library>.<study>[_r.[<remarks>]][_f.[<flags>]][_<NNN>].ext` (the dashboard filename parser also supports legacy 6-digit `DDMMYY-HHMMSS` prefixes). The optional `--<loc>` (e.g. `keithley-2400--usth-amsn.dual-sweep`) identifies the physical unit/lab without breaking `_` field splitting or legacy sealed files. Keep software versions (`v1`/`v2`) inside the profile, not in filenames. The date folder only keeps a day's files together.

Specific principles: `principle-raw-data-is-read-only`, `principle-prove-it-works`, `principle-ask-do-not-fill`. Skills: `data-control`, `liteparse` (local offline parsing of PDF/DOCX/XLSX/exported instrument docs without cloud upload).

## Which tool

| The user needs | Skill / script | Output |
|---|---|---|
| A new instrument, file format, or filename grammar (no `raw-viewer`) | `data-control` (`references/profile-creator.md`) | `data/profiles/<instrument>.yaml`, `data/profiles/grammar.yaml` |
| Intake dry-run, hash-checked moves, and `.intake.log` seal | `../research-mode/scripts/raw_intake.py` | sealed `data/raw/YYYY-MM-DD/` |

## Rules the script follows (`../research-mode/scripts/raw_intake.py`)

- Date and time come from the file's own header: tries project-owned `data/profiles/*.yaml` (`schema_version: 1`) via `validate_profile.py:extract_stamp` first, then falls back to `raw-viewer files inspect`. Without a matching profile, the filename's `YYYYMMDD-HHMMSS` stays. A missing `HHMMSS` becomes `000000`. A missing `YYYYMMDD` comes from the folder name. A filename time is never overwritten by a missing header.
- `r.x` and `f.x` get brackets. The file moves to the folder of its final date.
- Files matching a glob in `data/profiles/intake.json` (`{"skip": ["*.ibw", "*_keysight-b1500a.*"]}`) are left exactly as they are, with no checks. The file is optional.
- `backup*`, `*.tmp`, `~*` and empty (0-byte) files go to `.quarantine/`, untouched, with no log inside.
- A date more than 31 days from its folder, an unreadable name, a name collision, or a sealed destination: the file stays and is listed for the user.
- A folder with `.intake.log` is sealed and skipped. Delete the log to re-open a folder.

## Steps

1. **Ensure a profile matches.** Check `skills/data-control/references/profiles/index.yaml` with `validate_profile.py check-index` and copy the matching profile YAML into `<project>/data/profiles/`. If an instrument is new, at a different location, or upgraded, run `references/profile-creator.md` first.
2. **Explore / Dry run.** Read header timestamps with `validate_profile.py stamp <profile> <file>` or run `python3 ../research-mode/scripts/raw_intake.py data/raw/<YYYY-MM-DD>` (or `data/raw` for every unsealed folder) without `--apply`. Nothing changes on disk.
3. **Show your work and wait for approval.** Report counts per kind (rename, move, quarantine, skipped, left for user), 1 or 2 typical old → new names per change, every file left for the user, every header/filename date mismatch, and any ambiguous device/layer label. Do not paste the full list. Wait for explicit user approval of that folder; a new instrument or a new kind of change needs fresh approval.
4. **Apply and seal.** Same command with `--apply`. Each move is SHA-256 checked before and after; any mismatch rolls every move back. `.intake.log` is written last.
5. **Verify.** Check `header date/time read for N of M files` (`N` far below `M` means a profile is missing). Re-run without `--apply` and confirm the folder reports sealed. Count `.quarantine/` and moved files against `.intake.log`.
6. **Link and record.** Append the sealed `data/raw/` folder, counts, profile ID, and any bench observations straight into the owning frame log (`decision-frames/F<NN>-<slug>/log.md` in `frame-mode`) or `docs/reports/<question>/log.md` (**Experiment log**). Log one row in `docs/rstack/decisions.tsv` citing that `log.md` (no separate `docs/inputs/` note is needed for routine intake approvals or *"nothing weird observed"* — reserve `docs/inputs/` for substantive research thoughts/supervisor feedback). Update `docs/rstack/tasks.md` if needed, and run `frames.py build <project>` (for `decision-frames/`) or refresh `<project>/dashboard/` with `rstack_dashboard.py <project>`. Post-intake curation (use / reference / discard verdicts, condition/file flags, junction statuses) happens in `data/metadata/<device>.yaml`, never by mutating sealed `data/raw/`.

**Reply:** folder, counts (renamed, moved, quarantined, left for you), and what needs the user.

## Done when

- `data/profiles/<instrument>.yaml` passes `validate_profile.py check` (or `data/profiles/intake.json` intentionally skips the files).
- `data/raw/YYYY-MM-DD/.intake.log` seals the folder and passes a second dry run.
- The owning `log.md` (and `decisions.tsv` where tracked) records the intake.
