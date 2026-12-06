# rstack site

The landing page and the docs, built with Astro and Starlight. The docs pages are generated from the plugin's own files, so the site cannot drift from the plugin.

```sh
npm ci
npm run dev       # validate config, write tokens and content, serve
npm run build     # the same, then build dist/
npm run check     # build, then python3 ../scripts/check_site.py
```

Set `SITE_BASE=/rstack` to build for the GitHub Pages path.

## What to edit

| To change | Edit |
| --- | --- |
| A colour, light or dark, a state tint, the figure palette, a font, a page width, the docs type scale | `config/theme.json` |
| Any word on the landing page, including the figures, their script messages and the theme toggle | `config/copy.json` |
| The docs sidebar (`grouped` splits a section by its index groups), table of contents, index leads, group labels and row facts, diagram captions, Related labels, tools page, margin labels | `config/docs.json` |
| Figure parameters: drawers, travel, start state, gate lift, animation timing, the words that mark a step as a checkpoint | `config/figures.json` |
| Docs page content | the plugin's own files (`skills/`, `docs/`, `agents/`), never the site |

`scripts/validate-config.mjs` checks all four files on every build; `astro.config.mjs` reads the generated model for the grouped sidebar. A missing or unknown key stops the build and names the file and key. `check_site.py` fails on a raw colour, a font family or literal text anywhere under `src/`.

## Folders

- `config/` holds data only. Every key is read by code.
- `scripts/validate-config.mjs` loads and checks the config. Node scripts and `astro.config.mjs` import it.
- `scripts/build-tokens.mjs` writes `src/styles/generated/tokens.css` from `theme.json`. It holds the light tokens, one dark map under both dark selectors, the font face and the Starlight mapping.
- `scripts/collect.mjs` writes `src/content/docs/` and `src/generated/model.json` from the repo. Each module in `scripts/collect/` reads one source: plugin counts and install commands, playbooks (states, steps), principles (groups), skills (workflow or domain), guide, agents (modes), tools, the files a run keeps. `refs.mjs` finds which page names which, `indexes.mjs` groups the index rows, `model.mjs` assembles the landing page's model and `writer.mjs` writes the files. Section indexes are `.mdx`; every other page is `.md`.
- `scripts/links.mjs` checks every internal link and anchor in a built `dist/`.
- `src/pages/index.astro` lists the landing page's sections in order.
- `src/layouts/Landing.astro` is the page shell: head, theme bootstrap, header and footer.
- `src/components/landing/` holds the text sections: header, hero, install bar, ledger, claims, section intros, state notes and footer.
- `src/components/figures/` holds the cabinet, the trace and the state track.
- `src/components/docs/` holds the docs parts: `overrides/` (Starlight's PageTitle, PageSidebar and Footer slots), `diagrams/` (phase strip, step track, where it is used, state line), `index/` (the index rows) and the provenance margin.
- `src/components/ui/` holds parts both surfaces could use: the theme toggle.
- `src/lib/figures/` draws the isometric figures at build time with the vendored kit in `src/vendor/anatomy/`.
- `src/lib/url.mjs` prefixes the deploy base. `src/lib/text.mjs` fills `{name}` placeholders and renders inline `code` and `[links](path)` from copy.
- `src/scripts/` holds the browser scripts (figures, copy, theme toggle). Components inline them, so nothing loads from another file.
- `src/styles/base.css` holds the landing reset, type and shared utilities. Each component imports its own stylesheet next to it. `src/styles/docs.css` adjusts Starlight.

These are generated and ignored by git: `src/content/docs/`, `src/generated/`, `src/styles/generated/`, `dist/`.

## Rules

- Colour and type come from `var(--token)`. To add a colour, give it a light and a dark value in `theme.json`.
- Words come from config. Use `{name}` placeholders for values filled in at build or run time.
- Nothing loads from another host. `check_site.py` checks the built pages.
