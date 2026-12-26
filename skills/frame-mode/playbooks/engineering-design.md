### Engineering design (frame-mode)

Sourcing: rung 2 (installed elsewhere). The drawing is done by the external `text-to-cad` plugin (`earthtojake/text-to-cad`, MIT); this playbook only says which of its two skills to call and where the files go. Without the plugin, say so and stop.

Specific principles: `principle-ask-do-not-fill`, `principle-prove-it-works`.

## Which skill

| The user needs | Skill | Output |
|---|---|---|
| A part, a 3D model or a laser cut file | `text-to-cad:cad` | `.py` source, `.dxf` / `.step` / `.stl` |
| A technical drawing (dimensions, notes, title block) | `text-to-cad:engineering-drawing` | `.pdf`, projected from the same `.py` |

A drawing needs the part first: `cad`, then `engineering-drawing`.

## Steps

1. Read the frame's `procedure/` and `design.md`, and the shared `decision-frames/resources.md`. Ask only what they do not answer, one question at a time: which part and for which step, how it is made, its sizes and what it mates with, and which output.
2. Call the skill. Follow its own instructions; they own the commands.
3. Put each part in `decision-frames/FXX-<name>/design/<part>/`. A later frame links to it, and copies it only to change it.
4. Render every sheet and look at it. A dimension can fall outside the sheet with no warning.
5. Add or update the part's row in the frame's `design.md` (`Item | Status | Files | Open`), append to `log.md`, run `frames.py build <project>`.

Sizes come from the user; mark a proposed one `proposed`. Never invent a material or a tolerance.

## Done when

- The part's files are in `design/<part>/` and every drawing sheet has been looked at.
- `design.md` lists them.
