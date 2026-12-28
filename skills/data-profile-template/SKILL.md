---
name: data-profile-template
description: "Record and validate project-owned equipment indexes and raw-data profiles (provider, location, software version/upgrade lineage, application modes, filename grammar, header metadata, typed columns with default x/y and discrete/continuous progression, and default plot type) in references/profiles/ and data/profiles/ without requiring raw-viewer. Use in frame-mode profile-creator and raw-intake, or when migrating legacy .raw-viewer/profiles/ YAML files."
license: MIT
compatibility: "validate_profile.py needs Python 3.11+ and PyYAML. No external viewer binary is required."
metadata:
  sourcing: "rung 4 (new bundled skill replacing raw-viewer's setup-rawviewer / set-profile / set-grammar dependency)"
---

# Data profile template

One vendor can appear in two labs with different export layouts, and one instrument can change its raw format after a software upgrade. Nothing in this skill guesses a file format; the raw file itself is the rule. This skill records an equipment index and versioned profiles in `data/profiles/`, validates them, and keeps `frame-mode` independent of `raw-viewer`.

## The ground-truth rule

Before writing any provider, location, software version, delimiter, decimal separator, row index, column header, unit, or metadata key into `data/profiles/`:

1. Inspect a real sample file from the instrument (text header lines, or binary note keys such as Igor IBW v5).
2. Confirm any ambiguous provider/location label, software version, application mode, axis default, unit, or progression behavior with the user.
3. Mark any fact not found in the file or confirmed by the user as `TODO: unknown`. Never copy it from memory or from another lab's unit of the same vendor.
4. Keep `data/raw/` strictly read-only. Never overwrite an old profile version that matches archived raw files; add a new file with `valid_from` and `supersedes`.

## Two-layer storage

Just like `venue-templates` stores shared journal rules in `references/specs/`, this skill stores the **master equipment catalog** in `references/profiles/`, while each project keeps only a **frozen copy** of the profiles it actually uses:

```text
skills/data-profile-template/references/profiles/   # MASTER CATALOG (shared across projects)
├── index.yaml                                      # every known equipment, location, version lineage, modes
├── keithley-2400--usth-amsn_v1.yaml
├── keithley-2400--usth-amsn_v2.yaml
├── autolab--usth_v1.yaml
├── horiba-labram--usth_v1.yaml
├── v770st--iop-vast_v1.yaml
└── oxford-mfp3d--usth-amsn_v1.yaml

<project>/data/profiles/                            # PROJECT COPY (plain YAML, never symlinks)
├── grammar.yaml                                    # project filename grammar (starter: assets/grammar-template.yaml)
├── <model>--<loc>_v<N>.yaml                        # copied from references/profiles/ (frozen for reproducibility)
└── intake.json                                     # optional: {"skip": [...]} globs skipped by raw_intake.py
```

Full field contract and enum values: [references/schema.md](references/schema.md). Registration rules for `index.yaml` (R1–R11): [references/index-rules.md](references/index-rules.md); executable eval cases: [evals/index-evals.yaml](evals/index-evals.yaml).

## Anatomy of the index and profile

1. **Equipment index (`references/profiles/index.yaml`)** — lists each physical unit under a unique `equipment_id` (`<model>--<loc>`), its `provider`, `model`, `location`, optional `serial` (only when a room has two identical boxes), `status` (`active`, `external-access`, `external-service`, `retired`), `application_modes` (short list of mode names), and ordered `profiles` (`software_version` for `active`/`external-access`, optional for `external-service` where only files arrive, plus `valid_from`, `valid_to`, `supersedes`).
2. **Profile file (`<equipment_id>_v<N>.yaml`)** — **no duplicated index info** (never repeat `instrument`, `software_version`, `valid_from`, `valid_to`, `supersedes`, or `filename`). Contains only `schema_version: 1`, `id`, `equipment_id`, and `variants`.
3. **Filename grammar** — shared in `data/profiles/grammar.yaml` (or `assets/grammar-template.yaml`). Instrument token uses optional double-hyphen location: `<model>--<loc>.<mode>` (e.g. `keithley-2400--usth-amsn.fv-mi-2p`, `oxford-mfp3d--usth-amsn.contact-afm`), keeping legacy `<model>.<mode>` valid without renaming sealed files. Never use `_` inside the instrument token and keep software version inside `index.yaml`.
4. **Variants (one per export format / application mode)** — each variant specifies:
   - `application_mode`, optional `config` (`wiring`, `signal`, `sense`, `cell`)
   - `when:` matching rules (`extensions`, `filename_contains_all`, `filename_regex`, `content_contains_any`, `note_equals`)
   - `format:` `kind` (`first-row-header`, `prefix-header`, `tabular`, `binary`), `extensions`, `delimiter`, `decimal`, `encoding`, plus `rows` or `binary`
   - `metadata:` list of extractors with **`type: number | string | time`**, optional **`format`** (e.g. `integer`, `float`, `scientific`, `%Y/%m/%d`, `%H:%M:%S`), and optional **`unit`**
   - `columns:` typed map with `role`: `channel`, `progression` (`type` + `behavior: discrete | continuous`), or `skip`. **Promote every physically meaningful column to `channel`** (never mark `time`, `Q+`/`Q-`, `|Z|`, or `phase` as `skip` just because it is not on the primary plot).
   - `plots:` optional `{primary: {type, x, y: [...], group_by?, scale?}, secondary?: {<name>: ...}}` — omit when preset plots are not needed (e.g. AFM). When present, holds primary and secondary views (e.g. EIS `primary: nyquist`, `secondary: {bode_magnitude, bode_phase}`; CV `primary: cyclic`, `secondary: {charge_vs_scan, charge_vs_time, current_vs_time}`).
   - `display:` optional `{summary: [...], flags?: [...], groups?: {<section>: [<meta_key>, ...]}}` — tells dashboards which protocol-adaptive chips to show (`sweep_path`, `step`, `range`, `duration`, `max_abs`, `count_distinct`, `median`, `n_rows`, `pair`), which warning badges to raise, and how to group `metadata` keys in the detail drawer.
   - `intake:` optional `{date_key, time_key}` (reads `format` straight from `metadata`)

## Workflow

Use `frame-mode/playbooks/profile-creator.md` to create or upgrade profiles, and `frame-mode/playbooks/raw-intake.md` to run intake:

```bash
python3 scripts/validate_profile.py inspect <sample-file>
python3 scripts/validate_profile.py check data/profiles/<profile>.yaml --sample <raw-file>
python3 scripts/validate_profile.py check-index data/profiles/index.yaml --sample <file1> --sample <file2>
python3 scripts/validate_profile.py eval-index evals/index-evals.yaml
python3 scripts/validate_profile.py eval-display evals/display-evals.yaml
python3 scripts/validate_profile.py grammar data/profiles/grammar.yaml --filename "<name1>" --filename "<name2>"
python3 scripts/validate_profile.py stamp data/profiles/<profile>.yaml <raw-file>
python3 scripts/validate_profile.py summarize data/profiles/<profile>.yaml <raw-file>
```

Exit codes: `0` = valid single match, `1` = schema error, `2` = ambiguous multi-variant or cross-profile collision, `3` = no match.

## Migrating from `raw-viewer` (Schema v3/v4)

Existing `.raw-viewer/profiles/*.yaml` files remain readable via `--allow-v4`. When migrating to `schema_version: 1`:

| `raw-viewer` v4 | `data-profile-template` v1 |
|---|---|
| `schema_version: 4` | `schema_version: 1` |
| implicit single lab / single version | `index.yaml` + `equipment_id`, `provider`, `location`, `software_version`, `valid_from`, `supersedes` |
| `variants.<mode>` | adds `application_mode:`, optional `config:`, and `when.note_equals:` |
| `variants.<mode>.format` | adds `binary` for `.ibw`, etc. |
| `variants.<mode>.metadata` | adds `source: row \| regex \| note-key` and `unit` |
| `variants.<mode>.plot: {x, y}` | adds `kind:`, optional `group_by:`, and `scale:` |
| `.raw-viewer/config.yaml` `grammar:` | `data/profiles/grammar.yaml` |
| `raw-viewer files inspect` | `scripts/validate_profile.py inspect` / `stamp` |

## Validation command

```bash
python3 scripts/validate_profile.py --selftest
```
