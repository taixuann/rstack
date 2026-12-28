### Lock, rerun, package & record (`analysis-control`)

Focused playbook for the three post-run lifecycle actions — keeping provenance lean and `analysis.md`, `log.md`, and `docs/rstack/decisions.tsv` cleanly in sync.

## 1. `lock` (promote `draft` → immutable provenance)

Run **only after** the user reviews the `draft` outputs and explicitly approves locking the result:

1. **Write one immutable snapshot** inside `analysis/` (`run_id`, SHA-256 of selected inputs, scripts, `lib/`, environment, verification/check output, figure/table hashes).
   - **Compact input recording:** for large batches (e.g. `screening-dc-switching` with hundreds of sweeps), summarize by group + count + manifest hash (`q19: 593 files, sha256:<...>`) in readable tables — never paste 500 comma-separated IDs into a markdown table.
2. **Append to `analysis/.../log.md`** (from [assets/analysis-log-template.md](../assets/analysis-log-template.md)): record the timestamp, `lock`, sample/batch scope, `run_id`, status `locked`, and one-line note.
3. **Update `decision-frames/F<NN>-<slug>/analysis.md`:** set the row's **`Provenance`** cell to `locked (<run_id>)` and **`Status`** to `pass` / `accepted` (or `caveat`).
4. **Update `results/<slug>/README.md`:** set `Provenance: locked (<run_id>)`, fill the quantitative table, verification gate, and `log.md` check; leave `Your reading: (yours)` untouched.
5. **Append one row to `docs/rstack/decisions.tsv`** (only for real human gates: Gate 0 approval on major changes, `lock`, deviations/exclusions, or waivers — cite `analysis/.../log.md` or frame `log.md` directly; reserve `docs/inputs/` for substantive thinking/supervisor notes, **never** routine `draft` tweaks or *"nothing weird observed"*).

## 2. `rerun` (when data, script, or model changes)

Never overwrite a `locked` snapshot:

1. Complete a quick Gate 0 delta (what changed, which files/params, why).
2. Run the new attempt in **`draft`** mode; compare key numbers/figures against the previous `locked` snapshot (`diff`).
3. Show the user what moved and why (or flag any unexplained shift).
4. Only on user approval: `lock` a **new** `run_id`, mark the previous one `superseded` in `analysis/.../log.md`, `results/<slug>/README.md`, and `analysis.md`, and log the decision row in `docs/rstack/decisions.tsv`.

## 3. `package` (hand off to slides, paper, or supervisor)

Before handing a frame's results to `scientific-slides` or `paper-writing`:

1. Confirm every cited card in `analysis.md` has `Provenance: locked (<run_id>)` (zero `draft` rows cited).
2. Confirm no open blocking verification failure lacks a user-written `waiver:`.
3. Confirm every `log.md` caveat tied to a cited card is noted in its `results/<slug>/README.md`.
4. Export/link the locked figures and tables (tagged with `<run_id>`) so the slide deck or draft cannot silently drift on a later re-run.
