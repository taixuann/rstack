# Dashboard style

The look of `dashboard/rstack.html` and of every custom view in `dashboard/views/`. The look is a quiet document workspace: a white page, a grey sidebar, flat blocks, black text. The tokens live in `templates/dashboard.html` (`:root`); `templates/custom-view.html` carries the same ones. A view that follows this file looks like part of the dashboard.

## Rules

| Area | Rule |
|---|---|
| Page | White (`--bg`) page. Grey (`--side`) only for the sidebar and table headers. Dark variant under `prefers-color-scheme`. |
| Text | Clearly black (`--ink`). Hierarchy comes from size and weight: title 32/700, section 20/650, body 15, meta 13 in `--ink2`. Never light grey for text that matters. |
| Type | System sans for text, system mono for numbers, paths and times. One family, no web fonts. Lines under 80 characters. |
| Icons | Monochrome line icons (SVG, stroke 1.7). No emoji. |
| Structure | No rules under headings or between property rows. A hairline only where two panels meet. Tables and code blocks have no outlines. Callouts are flat tinted blocks. Depth in a tree is a thin vertical guide, not heavy indent. |
| Controls | Chips 26 px, radius 6 (44 px on narrow or touch screens, like every other control); the selected chip is a soft tint with bold text, never a black fill. Secondary actions are quiet text that gains a border on hover. Menus are small popovers with a tick on the active item. |
| Colour | A colour means one thing across the view (status, series). Status tints are the pastel tokens (`--green`, `--yellow`, `--red`, `--blue`). Text on a tint stays black. |
| Plots | Follow the `nature-single` preset (`figures` skill): Arial, closed box 1.06 px, outward ticks, no grid, 1.3 px lines, palette `#0040FF #E12600 #009E73 #E69F00 #7B2CBF #666666 #000000`. Real axis labels with units (`Voltage (V)`), never raw column names. |
| Interaction | Everything that names something else is clickable (breadcrumbs, tags, rows, lineage). Show state at once. No entrance or hover animation; motion only answers an action. Visible focus on every control, including a field whose own outline is off (draw the ring on its wrapper). A click target is a real link or button with a tab stop, never a bare `span` or table row; a task row is two buttons (the box, the text). A block that scrolls gets a tab stop only while it overflows. Respect `prefers-reduced-motion`. In the page bar the parent crumbs shrink before the current one, every crumb carries its full text in `title`, and a narrow page (under 760px) keeps only the last two. |
| Layout | Works from 390 px to wide screens. A view is one page; the dashboard supplies the sidebar. Put the main thing first and details in collapsible sections. Under 1000 px the explorer starts closed so the document is on the first screen, and a link in it closes it again. Headings do not skip a level: the page title is the one `h1`, panel and section titles are `h2`. |

## Hard limits

- Self-contained. No network, no CDN, no web fonts. Assets sit beside the view. The dashboard is often opened from a static file viewer with no server.
- Read only. A view reads the project's files at build time and never writes to `data/raw/`.
- Real names. Words come from the project's data, never from the code (`Voltage (V)`, not `Untitled 1`).

`scripts/check_view.py <view.html>` checks the mechanical rules (network, title, viewport, tokens, dark variant, reduced motion, light-grey text, emoji). It cannot judge the layout: look at the page at 1280 px and 390 px.

`rstack_dashboard.py --demo [HOME_URL]` writes a page that says it is a demo on example data and keeps changes in the browser, and replaces the absolute project path, so the page can be published. `scripts/build_demo.py` uses it for the site's `/demo/`.
