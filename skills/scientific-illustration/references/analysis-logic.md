# Analysis logic diagrams

How raw data becomes the final information. It starts where the procedure diagram ends (`procedure-logic.md`), and follows the plan in `analysis.md`.

In order, left to right:

1. **Raw data in**, one box per data kind a starred procedure step saved, with the same short name (`reference`, `QC`, `result`).
2. **Processing** steps, including what is rejected and why.
3. **Model or fit**, with its check (residual, known answer).
4. **The number**, with unit and error.
5. **Comparison**: internal (own samples, reference) and external (literature).

A missing step is `TODO: unknown`; never invent a model, threshold or number. Same style, colour and edit rules as procedure diagrams. No measured values drawn as data: plots come from `figures`.
