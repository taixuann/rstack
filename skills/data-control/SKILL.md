---
name: data-control
description: "Control plane for raw measurement data in rstack: equipment index (R1–R11), versioned data profiles (schema_version: 1), filename grammar, read-only raw intake with SHA-256 sealing (.intake.log), header timestamp extraction (stamp), and protocol-adaptive visible summaries (display/summarize) without requiring raw-viewer. Use in frame-mode for profile creation, upgrades, raw intake, and raw-file metadata/summary inspection."
license: MIT
compatibility: "validate_profile.py needs Python 3.11+ and PyYAML. No external viewer binary is required."
metadata:
  sourcing: "rung 4 (consolidates data-profile-template + frame-mode profile-creator + canonical raw-intake; replaces raw-viewer dependency)"
---

# Data control

Single owning skill for everything between raw instrument exports and trusted, summarized datasets — with **zero scientific interpretation** (interpretation and mechanism belong to `analysis-control` and `decision-frames/`).

Nothing here guesses a file format; the raw file itself is the rule.

## Sub-workflows

| The user needs | Read | Primary script |
|---|---|---|
| Register an instrument, add a new lab location, or upgrade a software version | [references/profile-creator.md](references/profile-creator.md) | `scripts/validate_profile.py` |
| Check, rename, relocate, quarantine, and SHA-256 seal `data/raw/YYYY-MM-DD/` | [references/raw-intake.md](references/raw-intake.md) | `../research-mode/scripts/raw_intake.py` |
| Field contract for `index.yaml`, profiles, `display:`, and optional `plots:` | [references/schema.md](references/schema.md) | `scripts/validate_profile.py check` |
| Registration & upgrade-lineage rules (R1–R11) | [references/index-rules.md](references/index-rules.md) | `scripts/validate_profile.py check-index` |

## The ground-truth rule

1. Inspect **all distinct export shapes** for the instrument (headers, delimiters, decimal locales, quoted TSV/CSV, binary note keys such as Igor IBW v5).
2. Confirm ambiguous provider/location labels, software versions, application modes, units, and progression behavior with the user.
3. Mark any fact not found in the file or confirmed by the user as `TODO: unknown`. Never copy from memory or another lab's unit of the same vendor.
4. Keep `data/raw/` strictly read-only. Never overwrite an old profile version matching archived raw files; add `_v<N+1>.yaml` with `valid_from` and `supersedes`.

## Two-layer storage

```text
skills/data-control/references/profiles/            # MASTER CATALOG (shared across projects)
├── index.yaml                                      # equipment, location, version lineage, modes
├── keithley-2400--usth-amsn_v1.yaml
├── keithley-2400--usth-amsn_v2.yaml
├── autolab--usth_v1.yaml
├── horiba-labram--usth_v1.yaml
├── v770st--iop-vast_v1.yaml
└── oxford-mfp3d--usth-amsn_v1.yaml

<project>/data/profiles/                            # PROJECT COPY (plain YAML, frozen snapshot)
├── grammar.yaml                                    # starter: assets/grammar-template.yaml
├── <model>--<loc>_v<N>.yaml                        # copied from references/profiles/
└── intake.json                                     # optional: {"skip": [...]} globs for raw_intake.py
```

## Profile contract (summary)

- **`index.yaml`** owns `equipment_id` (`<model>--<loc>`), `provider`, `model`, `location`, optional `serial`, `status`, `application_modes`, and ordered `profiles` (`software_version`, `valid_from`, `valid_to`, `supersedes`).
- **`<equipment_id>_v<N>.yaml`** holds only `schema_version: 1`, `id`, `equipment_id`, and `variants` (no duplicated index keys).
- Each variant holds:
  - `application_mode`, optional `config`, `when`, `format` (+ `rows` or `binary`)
  - `metadata:` typed extractors (`number | string | time`, optional `format` and `unit`)
  - `columns:` typed map (`channel`, `progression` with `discrete | continuous`, or `skip`)
  - `display:` optional `{summary, flags?, groups?}` — protocol-adaptive visible info (`sweep_path`, `step`, `range`, `duration`, `max_abs`, `count_distinct`, `median`, `n_rows`, `pair`) for dashboards and inspection
  - `plots:` optional `{primary, secondary?}` (omit when preset plots are not needed, e.g. AFM)
  - `intake:` optional `{date_key, time_key}` (reads `format` straight from `metadata`)

Full contract: [references/schema.md](references/schema.md).

## Commands

```bash
python3 scripts/validate_profile.py inspect <sample-file>
python3 scripts/validate_profile.py check data/profiles/<profile>.yaml --sample <raw-file>
python3 scripts/validate_profile.py check-index references/profiles/index.yaml --sample <file1> --sample <file2>
python3 scripts/validate_profile.py eval-index evals/index-evals.yaml
python3 scripts/validate_profile.py eval-display evals/display-evals.yaml
python3 scripts/validate_profile.py grammar data/profiles/grammar.yaml --filename "<name1>" --filename "<name2>"
python3 scripts/validate_profile.py stamp data/profiles/<profile>.yaml <raw-file>
python3 scripts/validate_profile.py summarize data/profiles/<profile>.yaml <raw-file>
python3 scripts/validate_profile.py --selftest
```

`../research-mode/scripts/raw_intake.py` reads `data/profiles/*.yaml` (`schema_version: 1`) directly via `validate_profile.py:extract_stamp` (falling back to `raw-viewer` only if no v1 profile matches).

Exit codes: `0` = valid single match, `1` = schema error, `2` = ambiguous multi-variant or cross-profile collision, `3` = no match.

## Migrating from `raw-viewer` (Schema v3/v4)

Existing `.raw-viewer/profiles/*.yaml` files remain readable via `--allow-v4`. Map `schema_version: 4` → `1`, move equipment/lineage fields into `index.yaml`, add `application_mode`, `source`/`unit` on `metadata`, `display:`, optional `plots: {primary, secondary?}`, and replace `.raw-viewer/config.yaml` grammar with `data/profiles/grammar.yaml`.
