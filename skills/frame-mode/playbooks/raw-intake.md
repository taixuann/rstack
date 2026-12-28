### Raw intake (frame-mode)

Sourcing: rung 4 (`data-profile-template`, bundled; replaces `raw-viewer` as project-owned YAML under `data/profiles/`).

Specific principles: `principle-raw-data-is-read-only`, `principle-prove-it-works`, `principle-ask-do-not-fill`.

`data/raw/YYYY-MM-DD/` is the only folder this playbook may change, and only by renaming, moving, or quarantining. File contents never change. A folder holding `.intake.log` is sealed.

Filename: `YYYYMMDD-HHMMSS_<model>[--<loc>].<mode>_[<device-id>]_<library>.<study>[_r.[<remarks>]][_f.[<flags>]][_<NNN>].ext`. The optional `--<loc>` (e.g. `keithley-2400--usth-amsn.dual-sweep`) identifies the physical unit/lab without breaking `_` field splitting or legacy sealed files. Keep software versions (`v1`/`v2`) inside the profile, not in filenames.

## Which skill

| The user needs | Skill | Output |
|---|---|---|
| A new instrument, file format, or filename grammar (no `raw-viewer`) | `data-profile-template` | `data/profiles/<instrument>.yaml`, `data/profiles/grammar.yaml` |
| Intake dry-run, hash-checked moves, and `.intake.log` seal | `../research-mode/scripts/raw_intake.py` | sealed `data/raw/YYYY-MM-DD/` |

## Steps

1. **Ensure a profile matches.** Check `skills/data-profile-template/references/profiles/index.yaml` with `validate_profile.py check-index` and copy the matching profile YAML into `<project>/data/profiles/`. If an instrument is new, at a different location, or upgraded, run `playbooks/profile-creator.md` first.
2. **Dry run.** Read header timestamps with `validate_profile.py stamp <profile> <file>` (or run `python3 ../research-mode/scripts/raw_intake.py data/raw/<YYYY-MM-DD>` without `--apply`). Nothing changes on disk.
3. **Show your work and wait for approval.** Report counts (rename, move, quarantine, skipped, left for user), 1 or 2 sample old -> new names per rule, any header/filename date mismatch, and any ambiguous device/layer label. Wait for explicit user approval before writing to `data/raw/`.
4. **Apply and seal.** Move/rename into `data/raw/YYYY-MM-DD/` with SHA-256 verification before and after (`raw_intake.py --apply` rolls back on mismatch) and write `.intake.log` last.
5. **Verify.** Re-run without `--apply` and confirm the folder reports sealed. Confirm file count and hashes against `.intake.log`.
6. **Link in the frame.** Append the sealed folder, counts, and profile ID to `decision-frames/log.md` (or the owning frame's `log.md`), link it from the frame's `frame.md` or `analysis.md`, and run `python3 ../research-mode/scripts/frames.py build <project>`.

## Done when

- `data/profiles/<instrument>.yaml` passes `validate_profile.py check` (or legacy `data/profiles/intake.json` intentionally skips the files).
- `data/raw/YYYY-MM-DD/.intake.log` seals the folder and passes a second dry run.
- `log.md` records the intake and `frames.py build` passes.
