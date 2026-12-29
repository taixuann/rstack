# Plots and figures on a slide

A slide figure is read in seconds from a distance; it is not the paper figure.

- One comparison per figure. Split a many-panel figure across pages.
- For **3 panels side by side** in Quarto `.pptx`, pre-compose the 3 panels into one wide image with `(A)`, `(B)`, `(C)` headers: Pandoc's `pptx` writer only outputs 2 columns (`Two Content`) and silently drops a 3rd `::: {.column}`.
- Export a new figure from `analysis/` for the screen: larger labels, thicker lines, fewer elements. Read it in place by relative path; never copy or hand-edit it.
- Label lines and bars directly rather than through a legend where possible. At most 4-5 lines on one plot.
- Say what the reader needs: axis labels with units (keep unit casing), `n`, what the error bars are (SD, SEM or CI), the reference or baseline.
- Do not distort: bars start at zero; say when an axis is cut or logarithmic; same scales for things compared; no 3D, no dual y-axis without a reason said aloud.
- Colour means one thing across the deck. Colour-blind safe (blue and orange, not red and green) and readable in grayscale; add line style or marker where colour carries meaning.
- Sequential data: a uniform scale such as viridis. Data around a midpoint: diverging with a neutral middle. No rainbow.
- A complex figure may be built up over several pages, one element added at a time.
- A borrowed figure carries its citation in the `Ref:` footer and needs reuse permission.
