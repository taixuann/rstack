# Rules for registering and updating `index.yaml`

Contract for `skills/data-profile-template/references/profiles/index.yaml`. Every rule below is checked by `scripts/validate_profile.py check-index` and tested by `evals/index-evals.yaml` (`validate_profile.py eval-index`).

## Registration rules

| # | Rule | Enforced by |
|---|---|---|
| R1 | **`equipment_id` format:** `<model>--<loc>`, lowercase `[a-z0-9-]+--[a-z0-9-]+` (ASCII `--` only; no `_`, no `.`, no spaces). | `validate_index` |
| R2 | **Required equipment fields:** `provider`, `model`, `location`, `status`, non-empty `application_modes`, non-empty `profiles`. | `validate_index` |
| R3 | **Distinct `equipment_id`:** never duplicate an `equipment_id`. | `validate_index` |
| R4 | **Two identical boxes in one room:** if two entries share `(model, location)` (case-insensitive), both must set a unique `serial`. Otherwise omit `serial`. | `validate_index` |
| R5 | **Status & `software_version`:** `status` must be `active`, `external-access`, `external-service`, or `retired`. `active` and `external-access` require `profiles[].software_version` (non-empty string; use `TODO: unknown version` only if truly unknown). `external-service` receives files only, so `software_version` may be omitted. | `validate_index` |
| R6 | **Short, unique `application_modes`:** non-empty list of unique lowercase kebab-case strings (`[a-z0-9-]+`). Do not encode waveform lists or prose inside mode names. | `validate_index` |
| R7 | **No retired/redundant fields:** reject `gives`, `config_axes`, `unit`, and `source_url` in `index.yaml`. | `validate_index` |
| R8 | **Profile ID & filename match:** `profiles[].id` must match `<namespace>/<equipment_id>_v<N>` and `profiles[].file` must match `<equipment_id>_v<N>.yaml`. | `validate_index` |
| R9 | **Upgrade lineage (`supersedes`):** when a software upgrade changes file format, keep `vN` in `index.yaml` and add `v(N+1)` with `supersedes: <earlier-id>`. `supersedes` must point to a different profile ID under the **same** `equipment_id` (no dangling or cross-equipment links). | `validate_index` |
| R10 | **Index ↔ profile sync:** linked profile's `id` and `equipment_id` must match `index.yaml`, profile must not duplicate `index.yaml` keys (`instrument`, `software_version`, `valid_from`, `valid_to`, `supersedes`, `filename`, `revision`), and every `variants.*.application_mode` must appear in `equipment.application_modes`. | `validate_index` |
| R11 | **Unique match across the whole catalog:** every `--sample` file must match **exactly one `(profile, variant)`** (`rc=0`; `rc=2` = collision; `rc=3` = unmatched). | `validate_index` |

## Decision table: when editing `index.yaml`

| Situation | Action |
|---|---|
| New instrument at a lab | Add new `equipment_id` (`<model>--<loc>`), set `status`, short `application_modes`, and `profiles[0]` (`_v1.yaml`). |
| Same model, different lab | Add a **new** `equipment_id` with the new `<loc>`. Never merge two labs' exports. |
| Same model, same room, second box | Add a **new** `equipment_id` and set distinct `serial` on **both** entries (R4). |
| Software/firmware upgrade changed export | Keep `_v1.yaml` untouched. Add `_v2.yaml` with `supersedes: <v1-id>`, `valid_from`, and new `software_version` (R9). |
| New mode on an existing instrument (same software) | Add the short mode name to `application_modes` and add a variant to the existing profile YAML. |
| External lab only emails files | Set `status: external-service` and omit `software_version` (R5). |
| Never delete an archived profile | Mark `valid_to` or `status: retired`; keep old YAML so historical raw files still resolve. |

## Run checks

```bash
python3 scripts/validate_profile.py check-index references/profiles/index.yaml --sample <file>...
python3 scripts/validate_profile.py eval-index evals/index-evals.yaml
```
