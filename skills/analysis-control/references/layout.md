# Analysis layout contract (`analysis-control`, draft)

Two-tier layout separating **atomic per-sample extraction** from **cross-analysis synthesis**:

```text
decision-frames/F<NN>-<slug>/
├── frame.md                       # question, PSPP pillar, hypotheses, method, qualitative judgement
└── log.md                         # as-run experimental events & observations (replaces standalone experiment-log)

analysis/
├── processing/                    # optional: in-situ P monitoring (e.g. cv-deposition, ca-protonation)
├── structure/                     # B1 atomic extractors
│   ├── afm-step-height/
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

*(No `docs/` subfolder inside any `analysis/` folder — keep `analysis/` strictly to `README.md`, `log.md` (run/status log: `draft`, `locked`, `rerun`, `superseded`, `waiver`), `inputs.yaml`, `scripts/`, `figures/`, `tables/`, and locked provenance. Experimental bench observations stay in `decision-frames/F<NN>-<slug>/log.md`; substantive thinking stays in `docs/inputs/`.)*

*(This draft layout is intentionally simple so `cross-analysis/` and `samples/` can be refined after running one real frame end-to-end.)*
