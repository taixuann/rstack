# rstack video

A Remotion project that renders the rstack tutorial videos (`InitWalkthrough`, `FullWalkthrough`) to MP4 and a poster PNG. Every command and output line on screen comes from a real capture of the plugin's scripts on an example project (`src/data/stages.json`). Nothing is typed in by hand, and no assistant is run.

Run everything from this folder after `npm install`:

| Command | What it does |
| --- | --- |
| `npm run studio` | Remotion Studio on port 3123 |
| `npm run render` | `InitWalkthrough` to `out/` |
| `npm run render:full` | `FullWalkthrough` MP4 and poster to `out/` |
| `npm run capture:stages` | Re-run the plugin scripts and re-shoot the dashboards (rewrites `src/data/stages.json` and `public/stages/`; needs `raw-viewer` and a figrecipe venv in `.capture/tools/`) |
| `npm run check:stages` | Fail if anything shown is not in the capture record |
| `npm run typecheck` | `tsc --noEmit` |
| `npm run lint` | Fail on hard-coded colours, sizes and sentences in `src/` |

## Licences

- This repository is MIT-licensed. **This package is not.** Remotion is source-available and is not covered by the repository's MIT licence. Read https://www.remotion.dev/license before you use or redistribute it.
- `scripts/render.mjs` and `scripts/render-full.mjs` pass `--license-key=free-license`. That applies only to those eligible for Remotion's free licence: an individual or a team of 3 or fewer. Anyone else needs a Company License.
- The Hanken Grotesk font in `public/fonts` is under the SIL Open Font License 1.1. The licence text is in `public/fonts/OFL.txt`.
