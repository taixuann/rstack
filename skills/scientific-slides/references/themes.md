# Change the look

Every size, colour, font and position is in `../assets/quarto-slides/themes/<name>.yaml`. No number is repeated in the skill or the scripts: `postprocess.py` builds from the theme and `check_slides.py` checks against it. Never fix the look by hand in the `.pptx`. The background is always white.

| You want | Do |
|---|---|
| Use a theme | `slide-theme: <name>` in `slides.qmd` (none means `default`) |
| See the themes | `python3 assets/quarto-slides/theme.py` |
| Change one deck only | edit that deck's copied `themes/<name>.yaml`, then render |
| Change every new deck | edit the file in the rstack repository, not an installed copy (an update overwrites it) |
| Add an appearance | add `themes/<name>.yaml` with `extends: default`, a `description:` and only what differs |
| A new layout or page element | a theme cannot do it: change `postprocess.py`, and `check_slides.py` if it must be checked |

The file in `themes/` is the registration; there is no other list to update. After adding one, run `theme.py` (it rejects a misspelt setting or a missing description), render a deck with it, run `check_slides.py` and look at the pages.

A deck that already has its own `themes/` folder uses only that folder: copy a new theme into it. Figures are pictures and keep their own colours.
