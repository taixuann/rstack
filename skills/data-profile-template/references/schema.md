# Data profile schema (`schema_version: 1`)

Single-source-of-truth contract: `index.yaml` owns **equipment & lineage**; `<profile>.yaml` owns **file parsing, metadata, columns, and `plots` (`primary` + optional `secondary`)**. No `raw-viewer` dependency.

## Equipment index (`references/profiles/index.yaml`)

Registration rules R1–R11: [index-rules.md](index-rules.md).

| Key | Required | Meaning |
|---|---|---|
| `equipment_id` | yes | `<model>--<loc>` (lowercase ASCII, `--` separator) |
| `provider`, `model`, `location` | yes | Vendor, hardware model, physical lab/department |
| `serial` | no | Omit unless two identical boxes share `(model, location)` |
| `status` | yes | `active`, `external-access`, `external-service` (files only; `software_version` optional), or `retired` |
| `application_modes` | yes | Non-empty list of short kebab-case mode names |
| `profiles` | yes | List of `{id, file, software_version?, valid_from?, valid_to?, supersedes?}` |

## Profile file (`<equipment_id>_v<N>.yaml`)

Only 3 top-level keys (do **not** repeat `instrument`, `software_version`, `valid_from`, `valid_to`, `supersedes`, `filename`, or `revision` — those live in `index.yaml`):

| Key | Required | Meaning |
|---|---|---|
| `schema_version` | yes | `1` (legacy `raw-viewer` v4 accepted only with `--allow-v4`) |
| `id` | yes | Must match `index.yaml` `profiles[].id` (`<namespace>/<equipment_id>_v<N>`) |
| `equipment_id` | yes | Must match `index.yaml` `equipment[].equipment_id` |
| `variants` | yes | Map of export format / mode variants |

## Variant keys

| Key | Required | Meaning |
|---|---|---|
| `application_mode` | yes | Mode name present in `index.yaml` `equipment[].application_modes` |
| `config` | no | Optional short hardware settings (e.g. `{wiring: 2-probe, signal: dc, sense: force-v-measure-i}`) |
| `when` | yes | Match rules: `extensions`, `filename_contains_all`, `filename_regex`, `content_contains_any`, `content_not_contains_any`, `note_equals` |
| `format` | yes | `kind` (`first-row-header`, `prefix-header`, `tabular`, `binary`), `extensions`, plus `delimiter`, `decimal` (`"."`, `","`, or `[".", ","]` when historical files mix locales), `encoding` for tabular |
| `rows` / `binary` | per kind | Tabular `rows` (`header`, `data_start`, `names_prefix`, `data_prefix`, `comment_prefix`) or binary `binary` (`container`, `channels`, `note_format`) |
| `metadata` | yes (may be `[]`) | List of extractors (see below) |
| `columns` | yes | Map of `<col_key>` -> column definition (`channel`, `progression`, `skip`) |
| `plots` | no | Optional `{primary: <plot_spec>, secondary?: {<name>: <plot_spec>}}` (omit when plots are not needed, e.g. AFM). Each `<plot_spec>`: `{type, x, y: [...], group_by?, scale?}` (`type`: `xy`, `cyclic`, `nyquist`, `bode`, `spectrum`, `image`, `time-series`, `histogram`; `scale`: `linear`, `log`, `symlog`). Never mark a plottable column `skip`. |
| `display` | no | `{summary: [...], flags?: [...], groups?: {<section>: [<meta_key>, ...]}}` — tells dashboards what to show on the file row, which badges to raise, and how to group `metadata` keys in the detail drawer (see below). |
| `intake` | no | `{date_key, time_key}` (reads `format` straight from the matching `metadata` entry; optional override allowed) |

### `display` entries (optional)

Universal identity fields (`equipment_id`, `application_mode`, `Date`, `Time` from `intake`) are always implied. `display` adds protocol-adaptive visible info without hardcoding instrument names in the dashboard:

- **`summary`**: ordered list of row items. Each entry is either:
  - `{key, label?}` — reads a `metadata` key (reuses its `unit`), or
  - `{op, source?, sources?, group_by?, unit?, mode?, sep?, label?}` where `op` is one of:
    - `sweep_path` — turning-point sequence (`0 → 1 → -1 → 0 V`); `mode: exact` for programmed lists (e.g. `Voltage_List`), `mode: smooth` (default on columns) with relative prominence filtering for noisy/clamped measured traces; optional `group_by` inspects the first group (`scan`)
    - `step` — median non-zero increment of a drive list or column
    - `range` — `[min, max]` of a column
    - `duration` — `max - min` of a time column
    - `max_abs` — peak absolute value of a response column
    - `count_distinct` — number of unique values in a column (e.g. CV scans)
    - `median` — median value of a column (e.g. held CA potential)
    - `n_rows` — data row count (no `source`)
    - `pair` — combines two `metadata` keys with `sep` (default `"×"`, e.g. `50×50 µm`, `512×512`)
- **`flags`**: optional list of `{key, when: present | equals, value?, label}` warning badges (e.g. `Base_Fit_Sub` present, `IsTriggered == "0"`).
- **`groups`**: optional mapping of `<Section label>: [<meta_key>, ...]` for the detail drawer; any `metadata` key omitted from `groups` stays recoverable under a collapsed "All metadata" fold.

### `metadata` entries

| Field | Required | Allowed values |
|---|---|---|
| `key` | yes | Parameter name (e.g. `Date`, `Compliance_A`, `IntegralGain`) |
| `type` | yes | **`number`**, **`string`**, or **`time`** |
| `format` | no | For `number`: `integer`, `float`, `scientific`. For `time`: strptime format (e.g. `%Y/%m/%d`, `%H:%M:%S`, `%I:%M:%S %p`, `%d.%m.%Y %H:%M:%S`). For `string`: optional note (e.g. `semicolon-list`) |
| `unit` | no | Physical unit (e.g. `A`, `V`, `m`, `N`, `Hz`, `s`) |
| `source` | no | `row` (with `row`, `col?`), `regex` (with `pattern` group 1), or `note-key` (with optional `note_key`) |

### `columns` roles

| Role | Required fields | Optional fields |
|---|---|---|
| `channel` | `role`, `quantity`, `unit`, `label`, plus `header`, `channel_name`, or `column_index` | `aliases`, `required` |
| `progression` | `role`, `type` (`time`, `index`, `custom`), `behavior` (`discrete`, `continuous`), `quantity`, `unit`, `label`, plus `header`, `channel_name`, or `column_index` | `aliases`, `required` |
| `skip` | `role`, plus `header`, `channel_name`, or `column_index` | `aliases`, `reason` |
