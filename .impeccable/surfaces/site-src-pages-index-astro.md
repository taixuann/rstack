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
Constraints: white quiet page, no cream plus terracotta, no emoji, no network calls, light and dark, 390px without sideways scroll.
Open: hosting. Type face is Hanken Grotesk, self-hosted.

## Direction contract

THESIS: the page is the research state machine read top to bottom, a numbered sheet and not a hero with cards. It refuses the split hero and the row of equal feature cards.
OWN-WORLD: white ground, near-black ink, one blue for links and focus, hairline rules instead of boxes, monospace only for commands, gates and numbers. Recognizable with the words removed by the ruled rows and the five numbered states.
STORY: the visitor learns that rstack checks every number against a file, sees the five states and the playbooks inside each, and copies one install command.
FIRST VIEWPORT: a three-line headline, a two-line lead, the counts as links, then the Claude Code install command between two rules with a link to the other hosts, all inside 844px at 390 wide. The state sheet starts directly below.
FORM: protocol sheet (state sheet), position 3 of the grounded list, assigned by the roll, seed: seed:5effab65e80a9c3b. Raise from teletext: every page reachable by name from the section indexes in two clicks.
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

AMENDMENT (2026-12-06): the user found the first build too plain. Figures are exempt from the no-boxes rule: tinted stage, window frame, wider than the text measure, one tint per state. The headline is centred and larger. The state sheet became the state track. Text sections keep the hairline look.

AMENDMENT 2 (2026-12-06): the state track was replaced by a state rail drawn from how states really change (exit review and the user's approval between each, moving back allowed; the named gates are checkpoints inside the write state). The counts sentence became a ledger of four numerals, the host list became tabs on the install bar, and the three claims got line diagrams. The separate Other hosts section is gone.

AMENDMENT 3 (2026-12-06): the user found the drawn figures flat and the gradient stage ugly. The hero figure is now the run cabinet (isometric, interactive, slate palette, flat panel behind it). The run window, the three claim diagrams and the evidence trail were removed; the claims are text, the trail became a pick-a-number trace. Colour in figures: slate plus the link blue for the selected item, and state tints only for states.

AMENDMENT 4 (2026-12-06): the state rail was redrawn as the state line (isometric track, five tinted stations, gates, a cart carrying the README) with each playbook listed with its one-line use and a small move-the-project simulation. The cabinet and the state line share one slate palette (`.isoscope`).
