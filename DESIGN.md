---
name: rstack
description: A white, ruled protocol sheet for a research plugin. Near-black ink, one blue, hairlines instead of boxes.
colors:
  ink: "#1b1c1f"
  mute: "#5b5e66"
  rule: "#e4e4e7"
  paper: "#ffffff"
  link: "#2a4fd6"
  link-soft: "#dfe5fb"
  link-deep: "#1c3aa8"
  ink-night: "#ececee"
  mute-night: "#a1a4ad"
  rule-night: "#2d2e33"
  paper-night: "#16171a"
  link-night: "#93abff"
  link-night-deep: "#aebcff"
  link-night-low: "#1d2a5c"
typography:
  display:
    fontFamily: "Hanken Grotesk, ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
    fontSize: "clamp(2rem, 5.4vw, 3rem)"
    fontWeight: 650
    lineHeight: 1.08
    letterSpacing: "-0.02em"
  headline:
    fontFamily: "Hanken Grotesk, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.4rem"
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Hanken Grotesk, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.6
  lead:
    fontFamily: "Hanken Grotesk, ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.125rem"
    fontWeight: 400
    lineHeight: 1.6
  code:
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.5
rounded:
  sm: "4px"
spacing:
  xs: "0.25rem"
  sm: "0.75rem"
  md: "1rem"
  lg: "1.5rem"
  xl: "3.5rem"
  measure: "44rem"
components:
  button-copy:
    backgroundColor: "transparent"
    textColor: "{colors.link}"
    typography: "{typography.body}"
    rounded: "{rounded.sm}"
    padding: "0.3rem 0.7rem"
    height: "2.75rem"
  button-copy-hover:
    textColor: "{colors.link}"
  state-row:
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    padding: "0.75rem 0"
  install-row:
    textColor: "{colors.ink}"
    typography: "{typography.code}"
    padding: "0.75rem 0"
---

# Design System: rstack

## Overview

**Creative North Star: "The Protocol Sheet"**

The site reads like a lab protocol: numbered steps on a white page, separated by hairlines, with the commands set apart in monospace. The landing page is the research state machine read top to bottom (five numbered states, each listing its playbooks and gates). The docs section carries the same ink, the same blue, and the same hairlines into a documentation layout.

The system is quiet on purpose. There is one accent, one typeface family for prose, no cards, no shadows, and no animation; the only filled pills are state chips, tinted by their state. Structure comes from rules and spacing. Monospace is reserved for things a person types or checks: commands, gates, state numbers, and evidence labels such as `[generated]`.

**Key Characteristics:**
- White ground, near-black ink, one blue for links and focus.
- Hairline rules instead of boxes, borders only as 1px dividers.
- Monospace only for commands, gates, numbers, and provenance labels.
- Single column at a 44rem measure on the landing page; a centred group in the docs (sidebar, 48rem article, contents rail).
- Light and dark are both first-class and follow the system, with a stored override that the landing toggle and the docs select share.

## Colors

A neutral grey-and-ink palette with one saturated blue. Dark mode is a counterpart palette, not an inversion of one hue.

### Primary
- **Link Blue** (`colors.link`, #2a4fd6): links, focus rings, the copy button text. In dark mode it becomes Night Link (`colors.link-night`, #93abff). The docs theme uses a pale tint (`colors.link-soft`) and a deeper step (`colors.link-deep`) for accent surfaces and the current sidebar page.

### Neutral
- **Ink** (`colors.ink`, #1b1c1f): body text and headings. Night counterpart `colors.ink-night`.
- **Muted Slate** (`colors.mute`, #5b5e66): header links, counts, labels, state numbers, footer. Night counterpart `colors.mute-night`.
- **Hairline** (`colors.rule`, #e4e4e7): every divider and the copy button border. Night counterpart `colors.rule-night`.
- **Paper** (`colors.paper`, #ffffff): page ground. Night counterpart `colors.paper-night` (#16171a).

### Named Rules
**The One Blue Rule.** Blue marks only what can be clicked or focused. It is never decoration and never a background fill on the landing page.

**The Paired Palette Rule.** Every light value has a dark value defined in the same place. A new color is added to both.

## Typography

**Display and Body Font:** Hanken Grotesk (self-hosted variable woff2, weights 100-900, Latin subset, `font-display: swap`), falling back to the system sans stack.
**Mono Font:** the system monospace stack, not self-hosted.

**Character:** A plain, slightly warm grotesque set at tight display size and a comfortable reading size. Weight 650 does the work of emphasis; there is no italic and no second display face.

### Hierarchy
- **Display** (650, clamp(2rem, 5.4vw, 3rem), 1.08, -0.02em): the landing h1 only, balanced wrapping.
- **Headline** (650, 1.4rem, 1.25, -0.01em): section titles, with 3.5rem space above.
- **Lead** (400, 1.125rem): the single line of context under the h1.
- **Body** (400, 1rem, 1.6): paragraphs, capped near 38rem with pretty wrapping.
- **Code** (400, 0.875rem, 1.5, mono): commands, wrapped rather than scrolled.
- **Label** (400, 0.8125rem, 1.5, mono, muted): gates, provenance tags, copy status.

### Named Rules
**The Typed-Things Rule.** Monospace is for text a person types, a gate, a number, or an evidence label. Prose and navigation stay in Hanken Grotesk.

## Layout

A single centered column. The landing `.wrap` is 44rem wide with 1rem side padding; the main region opens with `clamp(2.5rem, 9vh, 5.5rem)` of top space. Vertical rhythm is built from a few steps: 0.25, 0.75, 1, 1.5 and 3.5rem. Rows (states, hosts) are grids separated by hairlines with 0.75rem of vertical padding.

The state row is a three-column grid (1.75rem number, 5.5rem state name, flexible playbook list), with the gate line placed under the playbooks in column 3. The host row is a 7.5rem label column plus the command. Below 30rem both collapse: the state row to number plus content, the host row to a single column, and the header brand takes a full line.

The first viewport is held to a three-line headline, a two-line lead, the counts as links, and one install command between two rules, within 844px at 390px wide. Nothing scrolls sideways at 390px.

The docs use Starlight's shell, but the sidebar, the article and the contents rail are one centred group with equal outer margins (`theme.json` `layout`: `docs-sidebar` 18rem, `docs-measure` 48rem, `docs-rail` 16rem; the article's text is about 75 characters wide at the 1.0625rem body size). The group stays put at every width: above 72rem the rail shows, below it the article takes the room. The header sits on the same group, the brand over the sidebar's left edge, the search pill and tools at the rail's right edge. Docs headings step 2.75rem (title), 1.5rem (h2, with space above and no rule), 1.1875rem (h3) at a 1.7 body leading; the scale lives in `theme.json` under `type`.

## Elevation & Depth

Flat. There are no shadows, no blur, and no layered surfaces. Depth is conveyed only by 1px hairlines and whitespace. The docs theme removes the borders, fills and shadow from Starlight's menu button and table-of-contents toggle so they sit as plain text on the page, and draws the search as a pill with a hairline outline.

### Named Rules
**The Hairline Rule.** A boundary is a 1px `rule`-colored line on one or two sides of a row. Never a box, never a filled panel.

## Shapes

Square by default. The copy button, the docs copy-source button, the search pill and the theme toggle are rounded; the keyboard focus ring carries a 2px radius. Rows, rules, and the skip link are rectilinear. A state is a small dot in its tint and its name, the same everywhere (the card, the index rows, where a page is used, the sidebar); "any state" has a neutral dot. There are no state pills.

## Components

### Buttons
- **Shape:** 8px radius, solid ink fill with paper text, minimum height 2.75rem for touch.
- **Copy (the only filled button):** 0.875rem at weight 650 with a copy glyph, sits right of the command inside the install bar.
- **Theme toggle:** a quiet text button, muted like the header links (see Theme Toggle below).
- **Hover:** a slight fade. **Focus:** 2px blue outline with 3px offset.
- **Status:** a polite live region under the command announces "Copied" for 2.5s in the label style.

### Links
Blue, underline at 1px with 0.18em offset, 2px on hover. Header links are muted, un-underlined, and turn to ink on hover.

### Navigation
A wrapping row of text links in a header: brand in 650 weight at left, links muted in a 1.25rem gap, 0.65rem vertical padding for tap size. No background, no border. In the docs, the current sidebar page is blue-deep at weight 650 with no pill.

### Signature: Install Bar
A segmented control of the four hosts (native radio inputs, so arrow keys work and no script switches them), above one bordered bar holding a `$` prompt, the selected host's command in monospace and the Copy button. Below it, a ledger of four large tabular numerals (playbooks, principles, critic agent, domain skills), each a link, split by hairlines.

### Signature: Figures
The one place the page uses tint, frames and depth. Text stays on plain white with hairlines; a figure may sit on a flat tinted panel (no gradient mesh) and break out of the text measure (up to 74rem). Figures are drawn as real objects, not boxes and arrows, and each one can be clicked where the click shows something true. The run cabinet (hero) is an isometric filing cabinet drawn at build time with the vendored anatomy kit (MIT, `site/src/vendor/anatomy/`): each drawer is a run, each tab a file from the analysis-run playbook, with the same files in a button list beside it for keyboard and touch. Opening a drawer closes the others; Run again fills a new drawer and leaves the old ones alone. Slate neutrals, with the link blue only on the selected file. The three claims are plain text. The evidence trace is a sentence whose numbers are radio inputs; picking one shows its path through the report and a run to the raw files. The state line is an isometric track with five stations (one per state, tinted by state), a gate between each pair and a cart that carries the README, so the project's state is the cart's position. Picking a station (or a tab, which is a native radio so it works without script) shows what runs in it: each playbook with its one-line use from `docs/references/playbooks.md`, and the checkpoints inside write. A small simulation lets you move the project: forward asks for an exit review (project-admin) and your approval, then the gate lifts and the cart rolls through; going back needs a reason, which goes in the state log. It is captioned as a simplified example. Each state has one tint with a light and a dark pair (`site/config/theme.json`, `states`); colour there means the state and nothing else, and the same tints mark a playbook's states on its docs page. Figures are HTML and CSS, with SVG only for the plots, diagrams and connectors, and an "Example" label wherever the values are made up. File names, state names, focus lines and checkpoint names come from the repo through `collect.mjs`, so a figure cannot drift from it.

### Docs surface
Read mode: comprehension first. Everything here is built from the repo by `scripts/collect`, so it cannot drift.
- **Section indexes.** One h2 per group, so the right table of contents lists the groups: playbooks by project state (in the order `research-mode` runs them, plus "any state"), skills as workflow or domain, principles under the groups `research-mode` lists, the critic agent by mode. Each row is the name in 650 with the one-line use under it, and facts at the right (a dot and name per state, step count, gate, how many playbooks name it), with spacing between rows and no rule. No cards, no grid of equal boxes.
- **Lines.** The docs keep one line, the header's bottom edge, plus the outline of controls (search pill, copy button) and the hairlines inside data tables. Nothing else is ruled: no line over a heading, no rail line, no sidebar border, no guide lines in the sidebar, no divider before the page footer, no connectors between steps. Spacing and weight carry the structure.
- **State line.** On the playbooks index, the states as one line of text, a dot in the state's tint, its name and a count, linking to its group, with "any state" last and a one-line note that a playbook that runs in two states is counted in both (`docs.json` `stateLine`). No boxes, no outlines.
- **Answer card.** Under a playbook's title, a quiet two-column list read from the playbook's own text (`site/scripts/collect/card.mjs`): Runs in (states), Skills and Principles (one row each, names as links to their pages when the site has them; a name the source makes conditional, with "optional", "only if" or "when", carries a muted "optional"), Done when (the lines of the playbook's check list as written, in mono, as text; the prose is shown only when there is no list), Reply. The card has two left edges, a label column and a value column. A part the source does not have is not drawn, and nothing the source does not say is claimed: the files a playbook writes are free prose, so there is no Writes row (the page's own "Where files go" section says it). No sentence is reworded. Labels and the condition words are in `docs.json` under `card`.
- **Steps.** Under the card, the playbook's numbered steps in three equal columns (two on a phone), a number and a name each linking to its step, with a note on a step that waits for the user or a gate (words in `figures.json`, `steps.checkpoint`). Nothing is drawn between them. In the body the step numbers hang in a gutter.
- **Full rules.** A playbook's lead (the Phase, principles and skills lines and the notes before its first section or step) is folded into a `details` element labelled in `docs.json` (`lead`), with the page's Reply and Done when, which the card already shows, so the page opens on the card and the steps and no text is shown twice. Skill and principle names in `code` link to their pages.
- **Where it is used.** At the foot of a skill's or principle's page, a flat wrapped list of the playbooks that name it, each once, with a dot per state it runs in (the state's name is there for a screen reader). It sits at the foot so the page's own text starts under its title. The closing "Related" section lists the same links as text.
- **Table of contents.** Levels 2 to 3. A small capital label with a list mark, muted links, the current section in ink and bold; no rail line and no dot. Pages whose source has fewer than two h2s get one from each short bold label that opens a line.
- **Sidebar.** The sidebar has no inner padding, so its labels and rows start on the same left edge as the brand. Section labels are small capitals with a single chevron; only the current section is open, and each section's first entry is its index, named "Overview" (`docs.json` `overview`). Playbooks, skills and principles are split by their index groups; a playbook sits under the first state it runs in, with a dot in that state's ink. Subgroup labels are mono, always open, with no chevron, and are not controls: a small script takes them out of the tab order and ignores Enter and Space on them. Items are muted, the current page is ink and bold, and there is no border or guide line.
- **Page head and foot.** Above the title a breadcrumb (Home, then the section) and, on every page with one source file (not the generated section indexes), where the browser has a clipboard, a button that copies the page's source link. The label is a live region; if the copy is refused the link is shown, selected, to copy by hand. At the foot one line in the body font: Source, the file as an accent link, and the commit.

### Signature: Theme Toggle
One button at the end of the landing header (and at the end of the docs header, where it replaces Starlight's select): an icon and the current mode's name (icon only below 34rem; on the landing page below 30rem it sits top right of the brand line, so the header keeps its height at every width). It cycles Auto, Light, Dark and stores the choice under Starlight's `starlight-theme` key, so the docs' own select and the landing page share it. The button keeps one name, "Colour theme" (`copy.json` `theme.label`); the current mode is its own text in a polite live region. In the docs' mobile menu it stays in the flow of the menu, with the label and the mode written out.

### Signature: Source Line
The docs' provenance is one small line at the foot of a page in the body font, with the file as an accent-coloured link and the commit that last changed it. It replaces the old margin of mono labels in the right rail.

## Do's and Don'ts

### Do:
- **Do** separate content with 1px `rule` hairlines and spacing, not containers.
- **Do** keep blue for interactive things and focus rings only.
- **Do** define every new color for both light and dark.
- **Do** set commands, gates and evidence labels in monospace and wrap long ones.
- **Do** keep touch targets at least 2.75rem tall and keep 390px free of sideways scroll.
- **Do** point claims at their source file with the source line.

### Don't:
- **Don't** wrap rows in cards or use equal-width feature grids; the landing is a sheet, not a card row.
- **Don't** add shadows, gradients, blur, or animation; the system has none.
- **Don't** add a second accent color or a cream-and-terracotta palette.
- **Don't** use emoji or icon glyphs as decoration.
- **Don't** hardcode counts; they come from the plugin data at build time.
- **Don't** describe or name another product to explain a look; use plain words.
