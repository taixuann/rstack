# Circuit figures

Pick by the question the figure answers.

| Figure | Answers | Example |
|---|---|---|
| Block diagram | which blocks does the signal pass through? | `examples/circuit-structure/block_diagram.py` |
| Schematic | what is it electrically? | `examples/circuit-structure/equivalent_circuit.py` |
| Wiring illustration | which lead goes to which pin? | *Wiring illustration* below |
| Assembly | how is it put together? | a step illustration: `examples/circuit-processing/assembly.py` |

## Block diagram

- White boxes with black borders, one text size; grey for what is outside the board or instrument; a heavier frame around each chip or board, named at its bottom.
- One-way arrows, straight where the boxes face each other, meeting each box at its middle; a two-way link is two arrows.
- No wire runs through a box (the example checks this). No notes under the figure.
- Only blocks and links the datasheet or the user states; say what is simplified.

## Schematic

- Standard symbols, drawn with `schemdraw`; IEC resistors unless the user wants ANSI, one kind per document.
- A model circuit carries symbols, not values: values come from a fit.

## Netlist before wiring

Write the connections once, with the datasheet or sketch they come from, and check them before drawing or wiring (`examples/circuit-structure/netlist.py`): supply voltage and ground, direction of every signal, no pin used twice, every required pin connected, and the pins the code reads are the pins wired. Read the wiring figure against the netlist.

## Wiring illustration

Plain vector (`flat-vector`):

- One font (`Arial`), one size per label role, neutral ink (`#0F172A` names, `#475569` notes). No coloured headings.
- No boxes or pills around annotation text: labels sit in white space, and colour belongs to hardware and wires.
- Draw a real board or instrument from its own reference: outline, mounting holes, silkscreen, IC orientation, header pitch, pin labels (rotate them vertically where pins are close).
- Route every wire hole to hole and never across a board. Check each connection against the datasheet or hookup guide, and each wire's label against the terminal it reaches. Say which source you checked.
