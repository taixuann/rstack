# Dashboard style

The look of `dashboard/rstack.html` and of every custom view in `dashboard/views/`. The look is a quiet document workspace: a white page, a grey sidebar, flat hairline blocks, black ink. The canonical tokens live in `templates/dashboard.html` (`:root` and `@media (prefers-color-scheme:dark)`); `templates/custom-view.html` mirrors them token-for-token. A custom view that copies `templates/custom-view.html` and uses only its tokens looks like a native page of the dashboard.

## Rules

| Area | Rule |
|---|---|
| Page | White (`--bg`) page. Grey (`--side`) only for the sidebar and sticky table headers. `<meta name="color-scheme" content="light dark">` and paired dark variant under `@media (prefers-color-scheme:dark)`. |
| Typography | System sans (`--sans`) for text, system mono (`--mono`) for numbers, paths, and times. No web fonts and no Instrument Serif. Scale: `h1` 38 px / weight 800 / line-height 1.15 / tracking `-0.022em` (`h1.small` 24 px), `h2` 21 px / 750 / 1.3 / `-0.01em`, `h3` 15 px / 700, `.lead` 16 px (`max-width:68ch`), body 15 px / 1.55, `.meta` 13 px in `--ink2`, `.mono` 12.5 px, `code` 13 px. Never light grey for text that matters. |
| Layout | `main` `max-width:960px`, padding `30px 48px 140px`. Under `1000px`: padding `22px 18px 80px`, `h1` `30px`. Under `1000px` or `pointer:coarse`, interactive controls keep `min-height:44px`. Respect `prefers-reduced-motion`. Headings do not skip a level: one `h1`, sections are `h2`. |
| Surfaces | Flat hairline surfaces only. `.card`: `var(--bg)`, `6px` radius, `box-shadow:var(--ring)`. Tables: sticky `th` in `var(--side)` with `1px solid var(--line2)` bottom border, `td` with `1px solid var(--line)` row dividers (`tr:last-child td` borderless), `tbody tr:hover td` in `var(--row)`. `.callout`: flat `var(--callout)`, `6px` radius. |
| Single-accent rule | `--ink` (black light / white dark) is the only interactive accent (focus outlines, `.btn.on` solid `--ink`/`--bg`, active tabs, hover rings). `.chip` (`26px`, `6px` radius, `var(--line)` border) marks active state with `var(--sel)` and weight `650`. Status `.tag` (`4px` radius) uses only muted status tokens (`--gray`, `--green`, `--yellow`, `--red`, `--blue`, `--purple`, `--orange`, `--pink`, `--brown`) with `--ink` text and `.dot` indicators (`--ok`, `--warn`, `--bad`). |
| Forbidden | Ad-hoc bright pill palettes, secondary brand accents, hardcoded CSS or inline `style=""` colors, web fonts, Instrument Serif, gradients (`linear-gradient`, `radial-gradient`, `conic-gradient`), drop `box-shadow`s, `backdrop-filter` / blur, or mismatched card styles. |
| Icons | Monochrome inline SVG line icons (`stroke 1.7`). No emoji. |
| Plots | Follow the `nature-single` preset (`figures` skill) inside `.plot svg`: Arial, closed box 1.06 px, outward ticks, no grid, 1.3 px lines, palette `#0040FF #E12600 #009E73 #E69F00 #7B2CBF #666666 #000000`. Real axis labels with units (`Voltage (V)`), never raw column names. |
| Interaction | Everything that names something else is clickable (breadcrumbs, tags, rows, lineage). Visible focus (`2px solid var(--ink)`) on every control. Click targets are real links or buttons with tab stops, never bare `span` or table rows. |

## Token inventory

Every custom view must define the exact 27 light tokens in `:root` and 25 dark counterparts in `@media (prefers-color-scheme:dark){:root{...}}` from `templates/dashboard.html`:

- **Surfaces & ink:** `--bg`, `--side`, `--ink`, `--ink2`, `--ink3`, `--line`, `--line2`, `--hover`, `--sel`, `--row`, `--callout`, `--ring`, `--shade`
- **Muted status fills:** `--gray`, `--green`, `--yellow`, `--red`, `--blue`, `--purple`, `--orange`, `--pink`, `--brown`
- **Status dot accents:** `--ok`, `--warn`, `--bad`
- **Typography (light `:root`):** `--sans`, `--mono`

## Hard limits

- Self-contained. No network, no CDN, no web fonts. Assets sit beside the view. The dashboard is often opened from a static file viewer with no server.
- Read only. A view reads the project's files at build time and never writes to `data/raw/`.
- Real names. Words come from the project's data, never from the code (`Voltage (V)`, not `Untitled 1`).

`scripts/check_view.py <view.html>` enforces the mechanical rules: title, viewport, `color-scheme`, no network/`@import`, exact light and dark `:root` tokens matching `templates/dashboard.html`, no extra ad-hoc color tokens, no hardcoded colors in CSS or inline `style=""` (excluding `.plot svg` plot-paper rules, `<script>`, and `<svg>`), no gradients/blur/drop shadows, no foreign `font-family`, `prefers-reduced-motion`, and no emoji. It cannot judge the layout: inspect the page at 1280 px and 390 px.

`rstack_dashboard.py --demo [HOME_URL]` writes a page that says it is a demo on example data and keeps changes in the browser, and replaces the absolute project path, so the page can be published. `scripts/build_demo.py` uses it for the site's `/demo/`.

## Always-current dashboard

`rstack_dashboard.py <project> --serve [--open] [--port 8785]` serves `http://127.0.0.1:8785/`. Every load of the main page rebuilds it and first re-runs every `dashboard/views/<name>.py` that has a `<name>.html` (cwd = project, 60 s timeout, nothing outside that folder); a view page reloads its own script. A view that fails keeps its last good page and shows a red banner (also the `X-Rstack-Errors` header). Nothing else is written except `docs/rstack/flags.yaml` through the page's own controls.

To keep it running, bookmark the URL and save this as `~/Library/LaunchAgents/rstack.dashboard.plist` (not installed by rstack; replace the two paths), then `launchctl load ~/Library/LaunchAgents/rstack.dashboard.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
  <key>Label</key><string>rstack.dashboard</string>
  <key>ProgramArguments</key><array><string>/usr/bin/python3</string><string>/ABS/PATH/rstack/skills/research-mode/scripts/rstack_dashboard.py</string><string>/ABS/PATH/projects/NAME</string><string>--serve</string></array>
  <key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
</dict></plist>
```

On-demand use, no background service: `--serve --open --idle 30` starts the server for one session and stops it after 30 minutes without a request. Served pages carry an Update button (a reload rebuilds from the current files). A project can keep two double-click launchers: one runs that command, the other rebuilds once and opens the file, with no button.
