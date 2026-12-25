---
name: principle-slide-caption-and-takeaway
description: "Apply when building or reviewing research slides with figures or citations. Slide captions (14 pt, centered) identify Fig. N. (A)/(B) plus verified measurement conditions from `procedure/<slug>.md` and `log.md`; SUMMARY/KEY POINTS bands are added only when the user asks, a QUESTION band for a supervisor decision stays on its slide; right footer shows n / total and left footer is Ref: citations only."
disable-model-invocation: true
---

# Slide Caption and Takeaway

Separate what the figure shows and how it was measured from the takeaway it supports, and keep internal repository paths off visible slides.

1. **Journal-style caption below figures (`14 pt`, centered, 1–2 lines).** Identify `Fig. N. (A) ... (B) ...` (or `Scheme N.`) plus verified measurement conditions pulled from `procedure/<slug>.md` and `experiment-log` (`log.md`), preserving exact unit casing (`mV/s`, `pH`, `V`).
2. **No summary band by default.** `QUESTION` bands that put a decision to the supervisor stay. Never delete an existing Question, Summary or Key points band from a deck unless the user names that slide or section. In a band, state the finding, synthesis, or open question in the `SUMMARY` / `KEY POINTS` / `QUESTION` band (`12 pt` Bold `#1F4E8C` uppercase kicker + `16 pt` Regular `#1B2430` text), never buried inside the figure caption.
3. **Clean footer attribution (`12 pt`).** The right footer always shows the slide number (`n / total`) on every content slide. The left footer is reserved exclusively for external citations (`Ref: Author (Year), Journal`) when present.
4. **No internal paths on visible slides.** Never render `Source: data/raw/...`, `analysis/...`, or internal file paths on visible slides; keep internal provenance in `slides.qmd` YAML `source:` and speaker notes.

## Sources

- `Gabberflast/academic-pptx-skill` (`https://github.com/Gabberflast/academic-pptx-skill`)
- `rkdud007/academic-slides` (`https://github.com/rkdud007/academic-slides`)
