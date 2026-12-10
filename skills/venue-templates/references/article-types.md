# Article types

Venues name their manuscript types differently, and the limits, sections and evidence a manuscript needs depend on the type. Settle the type before any venue rule is recorded: a limit read for "Article" does not hold for "Letter".

Two fields go in `target.md`:

- `article_type`: the venue's exact label, copied from its page ("Article", "Letter", "Communication").
- `article_family`: one of the five families below. The family says what kind of evidence the manuscript rests on and which parts of the checklist apply.

The family list is rstack's own grouping. It is not a source for any journal. Whether a journal offers a type, and what it calls it, comes only from the journal's own page (the currency rule in `SKILL.md`).

## Ask first

Before opening a venue page, ask the user what they are writing. Use a closed list: the five families, plus "not sure, describe it". One question, one answer, recorded as `[user]`. Then ask the venue's exact label for it.

If the user's family and the journal's labels do not match (a journal has no type of that family), say so and stop. Do not move the manuscript to the nearest type.

## Families

| Family | Generic labels (not sources) | Reports the author's own data | Evidence it rests on | What to settle before drafting |
|---|---|---|---|---|
| `research` | Article, Full Paper, Original Research, Letter, Communication, Methods, Data Descriptor | yes | the project report: claims, figures, methods | the full checklist; for a Letter or Communication, which items the venue drops; for Methods or Data Descriptor, the sections the venue requires |
| `review` | Review, Critical Review, Perspective, Viewpoint, Minireview | no | the cited literature | scope and what is excluded; how the literature was found; whether the venue takes it uninvited; every number quoted from a source is checked against that source |
| `proposal` | Proposal, Pre-submission enquiry | no | an outline and the authors' related work | what the venue asks the proposal to hold (length, outline, related papers); what the editor's reply gates |
| `post-pub` | Comment, Letter to the Editor, Correspondence, Erratum, Corrigendum, Additions and Corrections | no | one already published paper | the DOI of that paper; for a correction, the published text and the corrected text side by side; the venue's deadline after publication |
| `other` | Highlight, Spotlight, News & Views, Editorial | no | usually invited | who invited it; the venue's brief. No further structure is recorded here |

A `proposal` is its own piece and comes before the manuscript it proposes. Record the link in both `target.md` files.

## Types recorded per venue

Only types already read from an official page appear here, with the access date of `specs/`. Every other type is `TODO: unknown (not read)`. When you read a journal's page for a new type, add the row, its URL and the date.

| Venue | Types recorded | Family | Where the values are |
|---|---|---|---|
| JACS | Article, Communication | `research` | `specs/acs.md`, Part 2 |
| ACS Nano | Article | `research` | `specs/acs.md`, Part 2 |
| ACS Applied Materials & Interfaces | Article | `research` | `specs/acs.md`, Part 2 |
| Nano Letters | Letter | `research` | `specs/acs.md`, Part 2 |
| Chemistry of Materials | Article | `research` | `specs/acs.md`, Part 2 |
| ACS Applied Electronic Materials | Article, Letter | `research` | `specs/acs.md`, Part 2 |
| Langmuir | Article | `research` | `specs/acs.md`, Part 2 |
| Nature | Article | `research` | `specs/nature.md`, Part 2 |
| Nature Communications | Article | `research` | `specs/nature.md`, Part 2 |
| Nature Materials | Article | `research` | `specs/nature.md`, Part 2 |
| Nature Nanotechnology | Article | `research` | `specs/nature.md`, Part 2 |
| Nature Electronics | Article | `research` | `specs/nature.md`, Part 2 |
| Scientific Reports | not labelled in the spec | `research` | `specs/nature.md`, Part 2 |

Not read for any venue above: review, perspective, proposal, comment, correction and other types. For ACS Nano in particular the spec does not say whether it takes a Review, Perspective or Proposal, or how it labels a letter to the editor or a correction.
