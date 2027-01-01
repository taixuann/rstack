# Analysis layout contract (`analysis-control`, draft)

Two-tier layout separating **atomic per-sample extraction** from **cross-analysis synthesis**:

```text
decision-frames/F<NN>-<slug>/
├── frame.md                       # question, PSPP pillar, hypotheses, method, qualitative judgement
├── log.md                         # as-run experimental events & observations (replaces standalone experiment-log)
└── results/<slug>/
    ├── README.md                  # evidence card
    └── figures/                   # made by `draft.py link`: one relative symlink per figure PDF, never a copy
        ├── <name>.pdf -> ../../../../../analysis/<pillar>/<metric>/figures/<name>.pdf
        └── <sample-id>__<name>.pdf -> ../../../../../analysis/<pillar>/<metric>/samples/<sample-id>/figures/<name>.pdf

analysis/
├── processing/                    # optional: in-situ P monitoring (e.g. cv-deposition, ca-protonation)
├── structure/                     # B1 atomic extractors
│   ├── afm-step-height/
│   │   ├── figures.yaml             # one entry per figure: name, what it shows
│   │   ├── lock.yaml                # written by draft.py lock; review.md beside it
│   │   ├── scripts/               # ONE shared extractor + check script for all samples
│   │   └── samples/
│   │       ├── pda.q12-ito.2/     # inputs.yaml, tables/, figures/, run provenance
│   │       ├── pda.q13-ito.2/
│   │       └── pda.q14-ito.2/
│   └── afm-roughness/
│       ├── scripts/
│       └── samples/
│           ├── pda.q12-ito.2/
│           └── ...
├── properties/                    # B2 atomic extractors (e.g. eis-impedance, cv-redox, conduction)
├── performance/                   # B3 atomic extractors (e.g. dc-endurance, transient-dynamics)
├── cross-analysis/                # combines VERIFIED atomic tables + run IDs across samples or pillars
│   ├── thickness-vs-cycles/       # processing/cv-deposition + structure/afm-step-height
│   ├── thickness-vs-roughness/    # structure/afm-step-height + structure/afm-roughness
│   └── thickness-vs-vth/          # structure/afm-step-height + performance/dc-switching
├── lib/
└── colors.yaml
```

## Boundaries enforced by `scripts/check_analysis_inputs.py`

| Field | `kind: atomic` | `kind: cross-analysis` |
|---|---|---|
| `pillar` | required: `processing`, `structure`, `properties`, or `performance` | omitted (spans pillars/samples) |
| `sample_id` | required (matches `samples/<sample-id>/`) | omitted |
| `frame` | required (owning `F<NN>-<slug>`) | required |
| `raw_files` | required: non-empty list under `data/raw/` | **forbidden** (never touch `data/raw/` directly) |
| `sources` | optional (if referencing another atomic table) | required: non-empty list of `{path, run_id}` pointing under `analysis/<pillar>/<metric>/samples/.../tables/` |

**Where `inputs.yaml` goes.** Every folder that holds a figure names the raw files it reads, in its own `inputs.yaml` with at least one hashed path (`raw_files:`, or `sources:` for a cross-analysis):

- an analysis **with** `samples/` has one `inputs.yaml` in each `samples/<id>/` that holds a figure. The one beside `figures.yaml` does not stand in for them;
- an analysis **without** `samples/` (a single measurement, or a cross-analysis) has one `inputs.yaml` in the analysis folder, next to its `figures/`. This is the only case where an `inputs.yaml` without `samples/` is allowed, and it is required there;
- a figure outside `samples/` in an analysis that also has `samples/` needs the analysis folder's own `inputs.yaml` too.

Each path is written plainly, relative to the project, under `data/raw/` (or `analysis/` for a table of another analysis): no `..`, no leading `/`, no other folder. `draft.py lock` refuses a path outside those, a malformed file, and a folder with a figure and no hashed path. `--raw-waiver "<the user's reason>"` waives the last one for the whole analysis (it reads no raw file); nothing waives the first two.

*(No `docs/` subfolder inside any `analysis/` folder — keep `analysis/` strictly to `README.md`, `log.md` (run/status log: `draft`, `locked`, `rerun`, `superseded`, `waiver`), `inputs.yaml`, `scripts/`, `figures/`, `tables/`, and locked provenance. Experimental bench observations stay in `decision-frames/F<NN>-<slug>/log.md`; substantive thinking stays in `docs/inputs/`.)*

*(This draft layout is intentionally simple so `cross-analysis/` and `samples/` can be refined after running one real frame end-to-end.)*

**Drafts.** The tree above, in the main folder, is the locked state. Work happens in the worktree `<project>.drafts/<pillar>-<metric>/` on branch `draft/<pillar>-<metric>` ([lock-and-record.md](lock-and-record.md)). A draft holds its own `analysis/<pillar>/<metric>/` and its result cards (`results/<card>/`, a file at least one folder deep); the frame's `analysis.md`, `log.md`, deck and `docs/rstack/decisions.tsv` change on the main branch after the lock. Figures are PDF and are tracked in git.
