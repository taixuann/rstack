### Profile creator (frame-mode)

Sourcing: rung 4 (`data-profile-template`, bundled; replaces `raw-viewer` profile creation with project-owned YAML under `references/profiles/` and `data/profiles/`).

Specific principles: `principle-raw-data-is-read-only`, `principle-prove-it-works`, `principle-ask-do-not-fill`.

Use this playbook when an instrument is **new**, when the **same provider/model exists at a different location**, or when a **software/firmware upgrade changed the raw file format**. For daily intake against existing profiles, use `playbooks/raw-intake.md`.

## Which skill

| The user needs | Skill | Output |
|---|---|---|
| Equipment index, new profile, upgraded profile version, or filename grammar | `data-profile-template` | `skills/data-profile-template/references/profiles/index.yaml`, `<model>--<loc>_v<N>.yaml`, `<project>/data/profiles/` copy |

## Rules

- **Master catalog vs project copy:** reusable profiles and `index.yaml` live in `skills/data-profile-template/references/profiles/`. Each project copies only the profile YAML(s) it uses into `<project>/data/profiles/` as a frozen snapshot.
- **Same provider/model, different location** -> add a **new `equipment_id`** (`<model>--<loc>`, e.g. `keithley-2400--usth-amsn`) with its own `location` and profile file. Omit `serial` unless one room has two identical boxes of the same model. Never merge two labs' exports into one profile.
- **Same equipment, software/firmware upgrade** -> keep the old profile immutable so historical raw files still parse. Add `<model>--<loc>_v2.yaml` with `software_version`, `valid_from`, and `supersedes: <old-profile-id>`. Tighten `when` (`content_contains_any`, `filename_regex`, or `note_equals`) so old files hit `v1` and new files hit `v2`. Software version stays in the profile, never in the filename.
- **Keep mode names short and flat** — e.g. `fv-mi-2p`, `fi-mv-4p`, `fi-mv-2p`, `cv`, `ca`, `eis`, `raman`, `uv-vis`, `contact-afm`, `force-curve`. Put study-level interpretations (such as step-height vs roughness) in the project library, not in equipment profiles, and do not duplicate what columns or a file's `Comment` / header column already record.
- **Sweep every real export shape, not one sample.** One instrument often emits several layouts (for example semicolon vs quoted-TSV exports, optional `Overload`/`User events` columns, or LabSpec `#`-comment decimal-comma TSV vs `raman-shift;intensity`). Give each incompatible layout its own variant under the same `application_mode`.

## Steps

1. **Check the master catalog first.** Inspect `skills/data-profile-template/references/profiles/index.yaml`. If a profile already matches every real file cleanly, copy it to `<project>/data/profiles/` and skip to `playbooks/raw-intake.md`.
2. **Sweep all real raw files for that instrument.** Group distinct first-line headers (or binary note keys) across `data/raw/` and any prior project, then run `python3 ../data-profile-template/scripts/validate_profile.py inspect <file>` on one representative file per distinct layout.
3. **Carefully define metadata, columns, `display`, and optional `plots`.** This is the core value of the profile — ask the user one focused batch for what the files cannot tell you:
   - provider/location (`serial` only if two identical boxes sit in one room), `software_version`, and short `application_mode`
   - **metadata:** every header/comment/note parameter worth tracking (`type: number | string | time`, optional `format` and `unit`)
   - **columns:** mark every physically useful column as `channel` (do **not** mark columns like `Time`, `Q+`/`Q-`, `|Z|`, or `Phase` as `skip` just because they are not the default view), and mark stepping/cycle columns as `progression` with `discrete` or `continuous`
   - **`display`:** define the protocol-adaptive dashboard row (`summary:`) using metadata keys or generic ops (`sweep_path`, `step`, `range`, `duration`, `max_abs`, `count_distinct`, `median`, `n_rows`, `pair`), optional warning `flags:`, and `groups:` for the detail drawer
   - **`plots` (optional):** set `primary` + optional `secondary` views when standard plots exist (e.g. EIS: `primary: nyquist`, `secondary: {bode_magnitude, bode_phase}`; CV: `primary: cyclic`, `secondary: {charge_vs_scan, charge_vs_time}`); omit `plots:` when preset plots are not needed (e.g. AFM)
4. **Update `skills/data-profile-template/references/profiles/index.yaml` and write the profile YAML** from `skills/data-profile-template/assets/index-template.yaml` and `skills/data-profile-template/assets/profile-template.yaml`, then copy the active profile into `<project>/data/profiles/`. Never overwrite an old profile that matches archived raw files. Mark unknown facts `TODO: unknown`.
5. **Validate the whole catalog against every distinct real header.** Run (rules R1–R11 in `skills/data-profile-template/references/index-rules.md`):
   ```bash
   python3 ../data-profile-template/scripts/validate_profile.py check-index ../data-profile-template/references/profiles/index.yaml --sample <file1> --sample <file2> ...
   python3 ../data-profile-template/scripts/validate_profile.py eval-index ../data-profile-template/evals/index-evals.yaml
   python3 ../data-profile-template/scripts/validate_profile.py eval-display ../data-profile-template/evals/display-evals.yaml
   ```
   Pass only when **every** file matches **exactly one `(profile, variant)`** across the entire catalog (`rc=0`; `rc=2` = cross-profile or multi-variant collision; `rc=3` = unmatched file).
6. **Test timestamp and summary extraction** with `validate_profile.py stamp <profile> <file>` and `validate_profile.py summarize <profile> <file>`; confirm `Date`/`Time` (including locale formats such as `DD.MM.YYYY HH:MM:SS` or `12-hour AM/PM`), summary chips, and flags match the raw file.
7. **Record in the frame log** (`decision-frames/log.md` or owning frame `log.md`) and run `python3 ../research-mode/scripts/frames.py build <project>`.

## Done when

- `skills/data-profile-template/references/profiles/index.yaml` lists the equipment (`provider`, `location`, `software_version`, `application_modes`, profile files) and the project has a frozen copy in `<project>/data/profiles/`.
- `validate_profile.py check-index` passes with exit code `0` on **every distinct export header/layout** found on disk.
- `validate_profile.py eval-index` and `eval-display` pass.
- `validate_profile.py stamp` and `summarize` return the expected header date/time, summary chips, and flags for each format that carries them.
