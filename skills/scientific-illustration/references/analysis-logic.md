# Analysis logic diagrams

How saved data becomes a decision. It starts where the procedure diagram ends (`procedure-logic.md`) and follows the plan in `analysis.md`.

1. **☆ Check data** in its own frame: reference and contact checks, then a pass rule. It gives no result.
2. **★ Measurement data**, after a pass, in two branches: the raw data looked at together (configurations, samples, variables), and the model or fit with its check, giving the number with unit and error.
3. **Compare:** internal (own samples, repeats) and external (literature at matched conditions).
4. **Judge**, then **decision**. The claim, rival and next question are the user's: leave them `(yours)`.
5. The run record (procedure as done, events, observations) feeds the judgement.

A failed check or fit gives no number: measure again. A missing step is `TODO: unknown`; never invent a model, threshold or number. No measured values drawn as data: plots come from `figures`. Symbols are typeset (subscripts, not `R_s`).
