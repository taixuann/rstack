# Figure rules

## Every figure

| Do | Do not |
|---|---|
| Draw what is known; mark the rest `to confirm` or `illustrative` | Invent a part, value, step, curve or micrograph |
| Keep one look across one document: font, palette, line widths | Mix fonts or give one colour two meanings |
| Put values in the theme (look) or the figure YAML (content); compute positions from the objects | Type colours, sizes or labels into a script |
| Keep parts aligned and touching | Type coordinates by hand until it looks right |
| Label a thing where it first appears, leader from its own point, name in white space | Let a leader cross another, a label or a part |
| Separate items with a comma or a new line | Use a middle dot or bullet as a separator, in any figure or slide (write units with a space: `mA cm^-2`) |
| Put explanations in the caption | Write sentences or notes under or inside the figure |
| Set `target_width_mm` and keep the build's checks passing | Judge it at screen zoom |
| Say `not to scale` when sizes are not in proportion | Put a scale bar on a conceptual drawing |
| Change only what was asked in an existing figure | Redraw or restyle it, or replace it with a simpler one |
| Keep unpublished designs out of public repositories and outside services | Send a figure or its description to an image generator |

No AI-generated raster images: a figure must be rebuildable and editable from its script.

## Structure: material

| Do | Do not |
|---|---|
| 2D skeletal formula first, ACS 1996 settings, black | Draw atoms or bonds by hand |
| Pass `verify.py` before drawing: database record, or monomers | Trust a structure because it looks right |
| Say where 3D coordinates and lattice data come from | Present a computed conformer or ideal slab as measured |

## Structure: device

| Do | Do not |
|---|---|
| 3D first; assembled for connection, exploded for layers, top view for layout, cross-section for one contact | Mix two views without saying which is which |
| Draw each thing by its nature: film as slab, lattice as atoms, filament as particles | Draw a discontinuous or unknown film as a solid one without saying so |
| Keep layer order and alignment in an exploded view | Leave an electrode, trace or pad floating |

## Circuit: block diagram, schematic, wiring

| Do | Do not |
|---|---|
| Block: black and white, one text size, grey outside the board, straight one-way arrows into box centres | Run a wire through a box, or decorate blocks |
| Schematic: standard symbols, one resistor style | Put fitted values on a model circuit before the fit |
| Wiring: draw boards from their datasheet or photo, one colour per signal, hole to hole | Route a wire across a board |
| Check the netlist and the code's pins first, and name the source | Draw a connection from memory |

## Step illustration (processing, fabrication, assembly)

| Do | Do not |
|---|---|
| Build on `examples/steps.py`: base centres on one axis, equal arrows and gaps | Place panels or arrows by eye |
| One change per step, title `1. Name` in bold | Put two actions in one step |
| End with a step that shows the finished result: every part in place, the working faces and contacts visible (`finished=True`) | Stop on the last operation, with a part still held or floating |
| Show the new object arriving, and name it once | Repeat every label in every step |
| Cut real openings in masks and films, so what lies below shows | Paint a hole white |
| Keep the same camera, scale and colours in all steps | Change the view between steps |

## Logic diagrams (procedure, analysis)

| Do | Do not |
|---|---|
| Procedure: Pre / Main / Post, settings under each step, environment, ★ measurement and ☆ check data | Put analysis in a procedure diagram |
| Analysis: check data apart from measurement data; model, check of fit, number with error, comparison | Invent a model or threshold, or write the user's judgement |
| Show what happens when a check fails | Highlight a box nobody asked to highlight |
