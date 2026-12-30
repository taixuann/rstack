---
name: scientific-slides
description: "Structure and design rules for research slides (lab-report updates and conference/seminar/defense talks): pre-build discovery, 2-line Header (H1 Topic + H2 Focus), mandatory Opening + Body + Closing architecture, journal-style Fig. N captions with A/B/C panel letters, takeaway bands (QUESTION/SUMMARY/KEY POINTS), density limits, Arial/Helvetica typography, footer attribution, and Quarto slides.qmd -> .pptx default workflow. Use with the Presentation playbook. It does not write the slide text and does not generate slide images."
license: MIT
metadata:
  adapted-from: "K-Dense-AI/claude-scientific-writer, skill scientific-slides (MIT, (c) K-Dense Inc.); Gabberflast/academic-pptx-skill; rkdud007/academic-slides"
  changes: "AI image generation and old PowerPoint tooling removed; SKILL.md rewritten for rstack Quarto -> .pptx workflow and academic slide discipline"
---

# Scientific slides

Everything about a research deck: what each page must hold, how it looks, how it is built and checked. Every title and line of text on a slide is the user's. The **Presentation** playbook owns the order of steps.

## Before drafting

Ask the user three things: the **audience** (what they know, what they must decide), the **one takeaway**, and the **story order** (situation, complication, resolution; funnel then answer; or answer first). Then pick a profile.

| Profile | Use when | Read |
|---|---|---|
| `talk` | conference, seminar, defense, journal club, pitch | `references/talk.md` |
| `lab-report` | progress update from existing results | `references/lab-report.md` |
| `proposal` | a plan or direction that someone has to approve | `references/proposal.md` |

A profile only adds to or overrides what is here.

## Deck shape

| Part | Pages |
|---|---|
| Opening | Title; then outline and goal where the profile asks |
| Body | one page type per page (below) |
| Closing | the profile's final page (conclusions, next steps or questions), never a bare "Thank you" or "Questions?" |
| After | references and `Appendix: ...` pages, in any profile |

## Page types

| Type | Shows | Must be on the page |
|---|---|---|
| **Direction** | where the work goes: overview, plan, schedule, route | the question, what will be done, what will be measured |
| **Procedure** | how the raw data is made | pre / main / post, settings at each step, environment, a star on each step that saves data |
| **Analysis** | how raw data becomes the final information | data in, processing steps, model or fit, the number with unit and error, what it is compared with |
| **Results** | what was measured | the figure; in its caption the setup, environment and number of samples, with `not logged` for what was not |

An **illustration** (structure or connection schematic) supports a page rather than being a type: parts labelled, and the caption says which step or point it supports. Draw non-data figures with `scientific-illustration`; data plots come from `figures`.

## Headings

- **H1** (one line): the part and topic. Pages on one topic share it.
- **H2** (one line, the `Subtitle:` line): what this page shows; on a results page it may be the finding.
- Read in order, the H1 and H2 lines alone must tell the story.
- Patterns for each page type: `references/headings-captions.md`.

## Captions

- Figures are captioned below, tables above, each numbered in order of appearance (`Fig. N.`, `Table N.`).
- The first sentence says what is shown, not the conclusion. Then `(A) ..., (B) ...` for panels, then the conditions needed to read it. Mark proposed values `proposed`. Define uncommon abbreviations.
- A caption does not count toward the body-text limit.

## Bands (below the caption, at most one per page)

| Band | Add it when | Default |
|---|---|---|
| `QUESTION` | someone in the room has to decide something about this page | off outside `proposal` |
| `SUMMARY` | a results or analysis page, and the user asks | off |
| `KEY POINTS` | the audience must remember something the figure does not show, and the user asks | off |

Never delete an existing band unless the user names that slide or section.

## One page, one job

- One exhibit or comparison: one figure (or pre-composed multi-panel strip), 2 panels side by side, or a figure with short bullets at its right.
- **No 2-column text slides** (never split bullets into two side-by-side text columns). Use a clean single column (at most about 40 words and 4-5 short bullets), a diagram (`Outline`, directions swimlane, workflow, roadmap), or a full-width table. Split a page rather than shrink the font.
- For **3 panels side by side** in Quarto `.pptx`, compose them into a single wide image first — Pandoc's `pptx` writer drops a 3rd `::: {.column}` block.
- Appendix pages are compact tables or raw multi-panel figures, not bullet lists.
- No internal labels, frame or question IDs, framework names, file paths or workflow terms on a visible page; keep them in the YAML and speaker notes. A real scientific term may stay. Flag a label and propose plain words; the wording stays the user's.
- Every number is in the report or a verified analysis output and passes `number-check`; state its limit beside it.

## Always build with the script

`scripts/deck.py new | update | build <dir>`. After any change to a deck, run `build`, fix each `FAIL`, and look at every page before saying it is done: the build checks the file and the rendered pages, not judgement. For the rows marked **look** in `references/format-rules.md`, dispatch a fresh `critic` (reader mode) on the rendered pages. A deck without `check_slides.py` gets `update` first.

## Where the rest is

| Question | Read |
|---|---|
| Every format requirement, and which ones the build checks | `references/format-rules.md` |
| Change the look: sizes, fonts, colours, add a theme | `references/themes.md` |
| Layout rules, symbols, tables, footer, readability | `references/design.md` |
| Heading and caption examples | `references/headings-captions.md` |
| Plots and figures on a slide | `references/figures-on-slides.md` |
| Build, render, check and look (template, `check_slides.py`, Beamer) | `references/build.md` |
| Minutes per part and pacing | `assets/timing_guidelines.md` |

## Sources

- `K-Dense-AI/claude-scientific-writer` (`scientific-slides`, MIT)
- `Gabberflast/academic-pptx-skill` (`https://github.com/Gabberflast/academic-pptx-skill`)
- `rkdud007/academic-slides` (`https://github.com/rkdud007/academic-slides`)
