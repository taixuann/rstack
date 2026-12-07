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
| A colour, light or dark, a state tint, the figure palette, a font, a page width, the docs frame (`layout`: sidebar, article and rail widths), the docs type scale | `config/theme.json` |
| Any word on the landing page, including the figures, their script messages and the theme toggle | `config/copy.json` |
| The docs sidebar (`grouped` splits a section by its index groups, `overview` names each section's index), table of contents, the breadcrumb, the copy button, the answer card's labels and the words that make a skill optional, the folded lead's label, the source line, the state line's separator and note, index leads, group labels and row facts, step and used-by captions, Related labels, tools page | `config/docs.json` |
| Figure parameters: drawers, travel, start state, gate lift, animation timing, the words that mark a step as a checkpoint | `config/figures.json` |
| Docs page content | the plugin's own files (`skills/`, `docs/`, `agents/`), never the site |

`scripts/validate-config.mjs` checks all four files on every build; `astro.config.mjs` reads the generated model for the grouped sidebar. A missing or unknown key stops the build and names the file and key. `check_site.py` fails on a raw colour, a font family or literal text anywhere under `src/` except the generated, vendor and `content/` folders: literal text in markup, in an `aria-label`, `title`, `alt` or `placeholder`, in a CSS `content` string, or assigned to `textContent`, `innerText`, `innerHTML` or `aria-label` in a script, and a literal length in a `width`, `min-width`, `max-width` or grid column declaration. Media-query breakpoints are exempt (a breakpoint cannot be a variable); a width is a token in `config/theme.json` (`layout`).

## Folders

- `config/` holds data only. Every key is read by code.
- `scripts/validate-config.mjs` loads and checks the config. Node scripts and `astro.config.mjs` import it.
- `scripts/build-tokens.mjs` writes `src/styles/generated/tokens.css` from `theme.json`. It holds the light tokens, one dark map under both dark selectors, the font face and the Starlight mapping.
- `scripts/collect.mjs` writes `src/content/docs/` and `src/generated/model.json` from the repo. Each module in `scripts/collect/` reads one source: plugin counts and install commands, playbooks (states, steps), `card.mjs` (each playbook's answer card, parsed from the page's own lines: states, skills and principles with the ones the source makes conditional marked optional, the "Done when" check list as written, the Reply; it never reads the files a playbook writes, which are free prose; it prints how many playbooks have each part and fails the build for a playbook with none), principles (groups), skills (workflow or domain), guide, agents (modes), tools, the files a run keeps. `refs.mjs` finds which page names which, `indexes.mjs` groups the index rows, `model.mjs` assembles the landing page's model and `writer.mjs` writes the files: it links skill and principle names in `code`, folds a playbook's lead, Reply and Done when into one `details` element and sets each section index's sidebar label. Section indexes are `.mdx`; every other page is `.md`.
- `scripts/links.mjs` checks every internal link and anchor in a built `dist/`.
- `scripts/verify-cards.mjs` checks every built playbook card against its source file (names, optional marks, check lines, Reply; no Writes row) and then breaks a card on purpose to prove the check can fail. Run it after a build.
- `src/pages/index.astro` lists the landing page's sections in order.
- `src/layouts/Landing.astro` is the page shell: head, theme bootstrap, header and footer.
- `src/components/landing/` holds the text sections: header, hero, install bar, ledger, claims, section intros, state notes and footer.
- `src/components/figures/` holds the cabinet, the trace and the state track.
- `src/components/docs/` holds the docs parts: `overrides/` (Starlight's PageTitle, Footer and ThemeSelect slots), `Card` (the answer card at the top of a playbook), `PageHead.css` (breadcrumb and copy button), `Source` (the source line at the foot), `diagrams/` (step grid, where it is used, state line) and `index/` (the index rows).
- `src/components/ui/` holds parts both surfaces use: the theme toggle. In the docs it replaces Starlight's select.
- `src/lib/figures/` draws the isometric figures at build time with the vendored kit in `src/vendor/anatomy/`.
- `src/lib/url.mjs` prefixes the deploy base. `src/lib/text.mjs` fills `{name}` placeholders and renders inline `code` and `[links](path)` from copy.
- `src/scripts/` holds the browser scripts (figures, copy, theme toggle, the docs copy-source button, the sidebar state labels). Components inline them, so nothing loads from another file.
- `src/styles/base.css` holds the landing reset, type and shared utilities. Each component imports its own stylesheet next to it. `src/styles/docs-frame.css` places the docs group (sidebar, article, rail, header) from the `layout` tokens. `src/styles/docs.css` sets the reading surface and removes Starlight's rules and boxes.

`public/video/` holds the tutorial's init walkthrough (the MP4 and its poster). They are the output of `npm run render` in `../video/` and are committed, because CI has no headless Chrome. To refresh them, run that command, then copy `video/out/init-walkthrough.mp4` and `video/out/init-walkthrough-poster.png` over the files here. `check_site.py` leaves this folder out of its source size budget. The same folder holds the whole-path walkthrough (`full-walkthrough.mp4` and its poster). It is the output of `npm run render:full` in `../video/`, which first reruns the real plugin scripts with `npm run capture:stages` and checks them with `npm run check:stages`.

These are generated and ignored by git: `src/content/docs/`, `src/generated/`, `src/styles/generated/`, `dist/`.

## Rules

- Colour and type come from `var(--token)`. To add a colour, give it a light and a dark value in `theme.json`.
- Words come from config. Use `{name}` placeholders for values filled in at build or run time.
- Nothing loads from another host. `check_site.py` checks the built pages.
