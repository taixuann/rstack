---
version: 1
slug: "site-src-pages-index-astro"
primary_target: "site/src/pages/index.astro"
related_targets: []
---

# Surface brief: landing page

Scope: site/src/pages/index.astro, its components under site/src/components/landing/ and figures/, and site/config/copy.json. Visitor mode: Persuade (the docs under it are Read).
Audience: researchers who use an AI coding assistant and are deciding whether to adopt rstack. Job: understand it, install it, find the right playbook. Action: copy the install command.
Proof: counts computed from plugin.json, the state sheet generated from docs/references/playbooks.md. No testimonials or invented figures.
Constraints: no cream plus terracotta, no emoji, no network calls, light and dark, 390px without sideways scroll. Quiet white applies to the docs; the landing page is soft gradient and rounded (see Amendment 5).
Hosting: GitHub Pages. Type faces: Hanken Grotesk, with one Instrument Serif Italic accent word per heading, both self-hosted.

## Direction contract

THESIS: the page is the research state machine read top to bottom, opened by a soft gradient hero and carried by rounded cards and isometric figures on one centred column. It refuses the split hero and a wall of equal feature cards: each card is a figure or a tile that shows something true.
OWN-WORLD: a mint, sky and lilac gradient field with grain, a floating white pill nav, Hanken Grotesk with one Instrument Serif Italic accent word per heading, one deep green accent, soft tinted rounded cards, mint/teal/lavender isometric figures, centred section headers with an eyebrow pill. Monospace only for commands, file names, gates and numbers. The docs stay quiet and ruled.
STORY: the visitor learns that rstack checks every number against a file, sees the five states and the playbooks inside each, and copies one install command.
FIRST VIEWPORT: the floating nav, a centred headline with one accent word, a one-line lead, two pill buttons (Follow the tutorial, Try the demo dashboard) and the install command with its host tabs, over the gradient field. The four counts follow as tiles; the run cabinet starts below.
FORM: protocol sheet (state sheet), position 3 of the grounded list, assigned by the roll, seed: seed:5effab65e80a9c3b. Raise from teletext: every page reachable by name from the section indexes in two clicks. Superseded in look by Amendment 5; the section order and the two-click rule hold.
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

AMENDMENT (2026-12-06): the user found the first build too plain. Figures are exempt from the no-boxes rule: tinted stage, window frame, wider than the text measure, one tint per state. The headline is centred and larger. The state sheet became the state track. Text sections keep the hairline look.

AMENDMENT 2 (2026-12-06): the state track was replaced by a state rail drawn from how states really change (exit review and the user's approval between each, moving back allowed; the named gates are checkpoints inside the write state). The counts sentence became a ledger of four numerals, the host list became tabs on the install bar, and the three claims got line diagrams. The separate Other hosts section is gone.

AMENDMENT 3 (2026-12-06): the user found the drawn figures flat and the gradient stage ugly. The hero figure is now the run cabinet (isometric, interactive, slate palette, flat panel behind it). The run window, the three claim diagrams and the evidence trail were removed; the claims are text, the trail became a pick-a-number trace. Colour in figures: slate plus the link blue for the selected item, and state tints only for states.

AMENDMENT 4 (2026-12-06): the state rail was redrawn as the state line (isometric track, five tinted stations, gates, a cart carrying the README) with each playbook listed with its one-line use and a small move-the-project simulation. The cabinet and the state line share one slate palette (`.isoscope`).

AMENDMENT 5 (2026-12-08, supersedes Amendments 1 to 4 where they differ): the user found the below-hero figures out of step with the new hero (PRs #3, #5, #7). The landing page is no longer a ruled sheet; THESIS, OWN-WORLD and FIRST VIEWPORT above are updated to match. The hero is a pure-CSS gradient field (sky, mint, lilac, with grain; the drift stops under reduced motion) behind a floating white pill nav and a centred headline with one Instrument Serif Italic accent word. Every section opens with a centred header (eyebrow pill, headline with one accent word, lead) over soft tinted rounded cards or tiles on one 74rem column: the cabinet and track figures recoloured mint, teal and lavender with the accent green for the selected item, counts as tiles, claims as tiles with line icons, a numbered Next steps list, and a closing band in the hero's colours above the footer. Scroll-in fades are off under reduced motion. One accent: deep green (`link` #175a47, dark #93e6c8) for links, chips, selection and focus; the docs share it. The hero has two buttons, Follow the tutorial and Try the demo dashboard, the latter to `/demo/`, a separate generated dashboard with its own flat style. Why: the old rules (one blue, hairlines, no cards, no gradients, no animation) now describe only the docs. The unchanged parts of the contract are the story, the first-viewport content (headline, lead, install command), the proof rules, "Example" labels and the no-emoji, no-network rules. Rules now live in DESIGN.md.
