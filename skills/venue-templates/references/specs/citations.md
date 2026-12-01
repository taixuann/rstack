# Citation and reference specs: Nature (Springer Nature) and ACS

Date read for every source: **2026-11-29**. Nothing is from memory.
`not specified` means the page does not say it. The pages looked at are named.
"Tested" means I ran pandoc 3.8.3 (`--citeproc`) with the CSL file on 8 dummy references. That shows what the CSL really outputs.
This file adds to `nature.md` and `acs.md`. Their findings are not repeated, except where a rule conflicts.

## Sources

| Key | URL |
|---|---|
| N-FMT | https://www.nature.com/nature/for-authors/formatting-guide |
| N-FIN | https://www.nature.com/nature/for-authors/final-submission |
| N-INI | https://www.nature.com/nature/for-authors/initial-submission |
| N-SI | https://www.nature.com/nature/for-authors/supp-info |
| NC-SUB | https://www.nature.com/ncomms/submit/how-to-submit |
| NC-ART | https://www.nature.com/ncomms/submit/article |
| NM-FMT | https://www.nature.com/nmat/submission-guidelines/aip-and-formatting |
| NN-FMT | https://www.nature.com/nnano/submission-guidelines/aip-and-formatting |
| NE-FMT | https://www.nature.com/natelectron/submission-guidelines/aip-and-formatting |
| SR | https://www.nature.com/srep/author-instructions/submission-guidelines |
| JACS, NANO, AMI, NL, CM, AEM, LANG | https://researcher-resources.acs.org/publish/author_guidelines?coden=<jacsat, ancac3, aamick, nalefd, cmatex, aaembp, langd5> |
| ACS-MPS | https://researcher-resources.acs.org/publish/manu_prep_sub |
| ACS-README | https://pubsapp.acs.org/paragonplus/submission/templates/acstemplate_word2010_readme.pdf |
| ACHEMSO | https://mirrors.ctan.org/macros/latex/contrib/achemso/achemso.pdf (v3.14, released 2025-09-22) |
| CSL-REPO | https://github.com/citation-style-language/styles (file tree via the GitHub API, 10,901 entries, not truncated) |
| CSL-RAW | https://raw.githubusercontent.com/citation-style-language/styles/master/<file>.csl |

**Blocked, not read:** `pubs.acs.org/doi/book/10.1021/acsguide.40303`, `doi.org/10.1021/acsguide.40303`, `pubs.acs.org/doi/full/10.1021/acsguide.40303` (the ACS Style Guide and Quick Guide). All three returned HTTP 403 "Just a moment..." (Cloudflare). No ACS Style Guide rule below comes from the guide itself. I found no public copy.
**Not downloaded:** the Word templates `acstemplate_msw2010.dotx` and `acstemplate_msw2011_mac.dotx` (links are on the JACS page). I did not fetch the files, so their page setup is unknown.

---

## Part 1. Nature (Springer Nature)

### 1.1 In-text form

| Item | Rule | Journal | Source |
|---|---|---|---|
| Form | Numbers are superscript. "Not in brackets unless they are likely to be confused with a superscript number." | Nature | N-FMT |
| Word file | Use real superscript, not "raised" format. No linked reference fields (EndNote etc.) | Nature | N-FIN |
| Order | Numbered in order of first appearance. Counting runs through text, tables, boxes, figure legends, Methods, Extended Data tables and legends | Nature | N-FMT |
| Order, Nature Communications | Text first, then tables, then figures, then boxes. A reference seen only in a table, figure or box comes last | NC | NC-SUB |
| Order, other | "Numbered sequentially": Main text, Tables, Figure legends, Box, Methods, Data Availability, Extended data | NM, NN, NE | NM-FMT, NN-FMT, NE-FMT |
| Alphabetical | Not allowed. "numbered according to the order they appear in the text (not alphabetically)". Numerical styles only | Nature | N-FIN |
| One work per number | "Only one publication can be listed for each number" | all | N-FMT, NC-SUB, NM-FMT, SR |
| Range and comma format | not specified (looked: N-FMT, N-FIN, NC-SUB, NM-FMT, NN-FMT, NE-FMT, SR) | all | |
| Position relative to punctuation | not specified (same pages). N-FIN shows an example "Water flows downhill" followed by a superscript 13 | all | N-FIN |
| In-text form, Nature Communications, Nature Materials, Nature Nanotechnology, Nature Electronics | not specified on their pages (looked: NC-SUB, NC-ART, NM-FMT, NN-FMT, NE-FMT). NC says it "uses standard Nature referencing style" (NC-SUB). The three `aip-and-formatting` pages say "numerical references only" (NM-FMT, NN-FMT, NE-FMT) | | |
| In-text form, Scientific Reports | The SR list rule says the references "Sit within square brackets". It does not say if that is in the text or in the list. See gap G3 | SR | SR |

### 1.2 Reference-list form

| Item | Rule | Source |
|---|---|---|
| Author format | Surname first, comma, initials. NC and SR add "(followed by full stops)" | N-FMT, NC-SUB, SR |
| Author count, Nature | List all "unless there are more than five", then first author + "et al." (so 6 or more gives et al.) | N-FMT |
| Author count, NC and SR | "unless there are six or more", then first author + "et al." Same threshold | NC-SUB, SR |
| Author count, NM, NN, NE | not specified (looked: NM-FMT, NN-FMT, NE-FMT) | |
| Article title | **Required** for Nature. NC, NM, NN, NE: required for Articles, Letters, Reviews, Perspectives, Progress articles. **Not included** for Commentaries and News & Views | N-FMT, NC-SUB, NM-FMT, NN-FMT, NE-FMT |
| Title style | Upright, not italic. Only the first word capitalised. Written exactly as in the work cited. Ends with a full stop | N-FMT, NC-SUB, SR |
| Journal name | Italic. "abbreviated according to common usage" (Nature). NC adds "(with full stops)". **No CASSI.** CASSI is not mentioned on any Nature page I read | N-FMT, NC-SUB, SR |
| Volume | **Bold**. NC: "Volume numbers and the subsequent comma appear in bold" | N-FMT, NC-SUB, SR |
| Pages | NC: "The full page range should be given, where appropriate." SR: "full page range (or article number)". Nature: not specified in text, but the NM and NC examples show ranges (`524-526`). Article-number rule for Nature: not specified | NC-SUB, SR, NM-FMT |
| Year | In parentheses at the end: `Nature 344, 524-526 (1990).` | NC-SUB, NM-FMT |
| DOI | Not required for ordinary journal articles on any page I read. SR "Online only" example gives `Nat. Commun. 7, 10535; 10.1038/ncomms10535 (2016)` | SR |
| Book | Title italic, all main words capitalised. Publisher and city required (Nature, NC). NM/NN/NE: publisher required. Example: `Jones, R. A. L. Soft Machines: Nanotechnology and Life Ch. 3 (Oxford Univ. Press, Oxford, 2004).` | N-FMT, NC-SUB, NM-FMT |
| Preprint | `Babichev, S. A., Ries, J. & Lvovsky, A. I. Quantum scissors: ... Preprint at http://arXiv.org/quant-ph/0208066 (2002).` Only recognised servers (arXiv, bioRxiv) | N-FMT, SR |
| Dataset | Needs a DOI. Include authors, title, publisher (repository), DOI as a URL, year in parentheses: `... GIDMaPS data sets. figshare http://dx.doi.org/10.6084/m9.figshare.853801 (2014).` | N-FMT, NC-SUB, NM-FMT, SR |
| Code | May be cited if it has a DOI: authors, title, publisher (repository), DOI as URL | NM-FMT, NN-FMT, NE-FMT |
| Website | Nature: authors if known, title of page, full URL, year of posting in parentheses. NM/NN/NE: URLs go "parenthetically in the main text, not in the reference list" | N-FMT, NM-FMT |
| Not allowed in the list | Papers in preparation, grant details, acknowledgements. Unpublished work goes in the text | N-FMT, NC-SUB, NM-FMT |
| Reference cap | Nature about 50 (guideline). NC about 70. SR 60, "not strictly enforced". NM/NN/NE about 50 (in `nature.md`) | N-FMT, NC-ART, SR |
| BibTeX | `.bib` and `\bibliography` are not accepted. Paste the `.bbl` list into the `.tex` | N-FIN, NC-SUB, NM-FMT |

Article-type notes:
- Nature N-INI: "The reference list should include article titles" at initial submission.
- The "titles not included" rule is for **News & Views and Commentaries** only. Do not apply it to Articles.
- A conflict to keep in mind: the Nature page says "more than five", the NC and SR pages say "six or more". They mean the same number.

### 1.3 SI references (Nature family)

| Journal | Rule | Source |
|---|---|---|
| Nature | "we do not encourage deposition of references within SI". If posted, "continue the numbering from the last reference listed in the print version, rather than repeating the numbering" | N-SI |
| Nature Communications | Discouraged. If posted, the SI must be self-contained: "it should not refer to the list of References in the main paper". Papers are duplicated. Supplementary References are "numbered sequentially from 1" | NC-SUB |
| Nature Materials, Nanotechnology, Electronics | not specified (looked: NM-FMT, NN-FMT, NE-FMT SI sections) | |
| Scientific Reports | not specified (looked: SR SI section) | |
| Same style as main paper | Not stated by any Nature page. NC says the SI list is its own list, numbered from 1 | NC-SUB |

The Nature rule (continue) and the NC rule (restart from 1) **conflict**. Use the target journal's rule.

### 1.4 Page size, margins, font, spacing (Nature)

| Item | Value | Source |
|---|---|---|
| Page size | not specified (looked: N-FMT, N-FIN, N-INI, NC-SUB, NM-FMT, NN-FMT, NE-FMT, SR). "A4" appears only for SI tables on NM/NN/NE ("larger than an A4 PDF page") | NM-FMT |
| Margins | not specified (same pages) | |
| Font, Word | "standard" font, "preferably 12-point Times New Roman" | N-FMT, N-FIN |
| Font, NM/NN/NE Word | "all standard fonts"; Symbol font for Greek | NM-FMT |
| Font, LaTeX | default Computer Modern | NC-SUB, NM-FMT, SR |
| Line spacing | Nature: "double-spaced". NC: "double-spaced, single-column text without justification". SR: single-column, no justification (spacing not specified). NM/NN/NE: not specified | N-FMT, NC-SUB, SR |
| Page numbers | NC: Arabic numeral in the footer. SR: same. Nature N-INI: number all lines if PDF | NC-SUB, SR, N-INI |
| Template | NC: "does not use a manuscript template for Word documents" | NC-SUB |

---

## Part 2. ACS

### 2.1 In-text form

| Item | Rule | Journal | Source |
|---|---|---|---|
| Form | "numbered with Arabic numerals in the order of their first citation ... placed ... as superscripted numerals" | JACS | JACS |
| Form | "cited by superscript number at appropriate locations in the text" | ACS Nano | NANO |
| Form | "placed in the text as a superscript arabic numeral". One consecutive series. Footnotes are combined with the references | Chem. Mater. | CM |
| Form | not specified. Says "numbered consecutively in the order in which they are first mentioned". Must be individually numbered | Langmuir | LANG |
| Form | not specified. Page says references "can be provided in any style, but they must be complete, including titles" (that is the initial-submission rule) | AMI, NL, AEM | AMI, NL, AEM |
| Range and comma format | not specified on any journal page. The ACS Style Guide was blocked | all | |
| Position relative to punctuation | not specified (same) | all | |
| Order | Appearance order, not alphabetical. Stated on JACS, NANO, CM, LANG | | |
| Initial submission (all seven) | "any style, but ... complete, including titles". Refers to the "ACS Style Quick Guide" for components | all | all seven pages |
| Other in-text systems | not specified. The ACS Style Guide was blocked, so I could not check if it allows others. No journal page I read allows one | | |

### 2.2 Reference-list form

| Item | Rule | Journal | Source |
|---|---|---|---|
| Source of style | "consult The ACS Style Guide, 3rd ed.; American Chemical Society: Washington, DC, 2006" | JACS | JACS |
| Journal abbreviation | CASSI. "should be those used in the Chemical Abstracts Service Source Index (CASSI)" | JACS, NANO, LANG | JACS, NANO, LANG |
| Journal abbreviation | not specified | CM, NL, AMI, AEM | looked: CM, NL, AMI, AEM |
| Article titles | **Required** ("must be included") | JACS | JACS |
| Article titles | Required. NANO: "For journals (include article titles)". CM: "As of spring of 2015, all references should include the title of the paper being cited (in title case format) and the full page range." LANG: article titles listed as a component | NANO, CM, LANG | |
| Article titles | Required at initial submission ("complete, including titles"). Final-version rule not specified | AMI, NL, AEM | |
| Title case | CM: title case. Others: not specified (the CM and NANO examples show title case) | | CM, NANO |
| Author format | Surname, initials with a semicolon between authors: `Williams, G.; Seger, B.; Kamat, P. V.` | NANO, CM | NANO, CM |
| Author count | "more than 20 authors must list the first 20 authors, followed by 'et al.'" | ACS Nano | NANO |
| Author count | not specified | JACS, AMI, NL, CM, AEM, LANG | looked: all six pages |
| Journal entry pattern | Order: `Authors. Title. Journal Year, Volume, Pages.` Text styles (italic, bold) are not readable in my plain-text copy. Style shown by the CSL is in 3.4 | | NANO, CM, LANG |
| Pages | "full page range" (CM, LANG). Article-number rule: not specified | CM, LANG | |
| DOI | Only for papers "in press" or already online: "the DOI should be given if the paper is published online" (NANO). JACS: "References that are only available online should be cited by the Digital Object Identifier (DOI)". Not required for normal published articles on any page | NANO, JACS | |
| Book | `Craighead, H. G. Nanostructures in Electronics. In Nanomaterials: ...; Edelstein, A., Cammatata, R., Eds.; Taylor and Francis: New York, 1998; pp 565-566.` (NANO). `McQuarrie, D. A. *Statistical Mechanics*; University Science Books: Sausalito, CA, 2000.` (CM) | | NANO, CM |
| Thesis | CM example: `Li, D. Title. Ph.D. Thesis, Tsinghua University, Beijing, China, 2012.` | CM | CM |
| Preprint, dataset | not specified on the seven journal pages. JACS and others point to the ACS Research Data Policy for data citation (page not read) | | |
| In press, submitted | Accepted: cite as "in press". Submitted or in preparation: cite in the text, not in the list (NANO). Copies go as "Supporting Information for Review Only" (JACS) | | NANO, JACS |
| Reference caps | See `acs.md`. Not repeated here | | |
| Self-citation | Langmuir: up to 25 %. JACS, NANO: "excessive self-citation" is not permitted | | LANG, JACS, NANO |
| Communications | References are **not** counted in the 2,200-word limit "to allow article titles to be included". No long notes in the References section | JACS | JACS |

### 2.3 achemso documentation (historical, not an ACS web page)

The achemso package says it is "largely of historical interest". It points to the biblatex style `chem-acs` and a short template. What it records:

| Item | Value | Source |
|---|---|---|
| Class base | `\LoadClass[12pt,letter]{article}` | ACHEMSO (class code, line "4") |
| Class margins | `\RequirePackage[margin=2.54cm]{geometry}` | ACHEMSO (class code, line "314") |
| Class option reset | `articletitle = true`, `biblabel = brackets`, `doi = false`, `etalmode = firstonly`, `maxauthors = 15`, `super = true` | ACHEMSO (class code, lines "302-312") |
| Citation engine | `natbib` with `sort&compress,numbers,super` when `super` is true (so ranges collapse) | ACHEMSO (line "1404") |
| ACS Nano config | `abbreviations = true`, `biblabel = fullstop`, `etalmode = truncate`, `maxauthors = 20` | ACHEMSO (`achemso-ancac3.cfg`) |
| JACS Communication layout | `layout = twocolumn`, `letterpaper`, top 12.7 mm, bottom 16.8 mm, left and right 19.3 mm | ACHEMSO (`achemso-jacsat.cfg`) |
| JACS, NL, AMI, AEM, CM, LANG config | No reference option set in their `.cfg` files. Only `keywords`, section and type settings | ACHEMSO |

These are the class author's settings, not ACS rules. Do not cite them as ACS requirements. They agree with the web pages on `super` and the 20-author rule for ACS Nano.

### 2.4 SI references (ACS)

| Journal | Rule | Source |
|---|---|---|
| JACS | "Supplementary references may be placed in Supporting Information." Same wording on the page for Articles and Communications | JACS |
| ACS Nano | "Supplementary references may be placed in Supporting Information." | NANO |
| AMI, NL, CM, AEM, LANG | not specified (looked: all five pages, SI sections) | |
| Same style as main paper | not specified on any page | |
| Separate numbering | not specified on any page | |
| SI description line | Placed before Acknowledgement and References. Already in `acs.md` | JACS |
| Review-only copies | Unpublished or in-press references go as Review-Only SI | JACS |

### 2.5 Page size, margins, font, spacing (ACS)

| Item | Value | Source |
|---|---|---|
| Page size | not specified (looked: seven journal pages, ACS-MPS, ACS-README, ACHEMSO). Only the achemso class uses `letter` (section 2.3). The `.dotx` files were not read | |
| Margins | not specified on ACS pages. achemso class: 2.54 cm (section 2.3) | ACHEMSO |
| Font | JACS Article without template: "only Times and Symbol fonts" | JACS |
| Line spacing | JACS Article without template: "1.5 or double". Langmuir: "single or double spaced". Chem. Mater. reference list: "double-spaced, beginning on a separate page". Others: not specified | JACS, LANG, CM |
| Default body font in the template | not specified (template not read) | |
| ACS-README | Says to use the template paragraph styles. Says to check reference format against the journal. No page size or margin | ACS-README |

---

## Part 3. CSL files (CSL-REPO)

Tree searched for: nature, acs, american-chemical, scientific-reports, chemistry-of-materials, langmuir, nano-letters, applied-materials, electronic, with-titles.

### 3.1 Independent (parent) styles

| File | Title in file | `<citation>` layout | Updated |
|---|---|---|---|
| `american-chemical-society.csl` | "ACS Guide 2026 revision" | `collapse="citation-number"`, `<layout delimiter="," vertical-align="sup">`: **superscript** | 2026-08-25 |
| `nature.csl` | "Nature" | `collapse="citation-number"`, `<layout vertical-align="sup" delimiter=",">`: **superscript** | 2025-09-10 |
| `nature-brackets.csl` | "Nature (brackets, no superscript)" | `<layout prefix="[" suffix="]" delimiter=",">`: **brackets** | 2025-09-10 |
| `nature-no-et-al.csl` | "Nature (no et al.)" | superscript, all authors listed | 2025-09-10 |
| `nature-publishing-group-vancouver.csl` | "Nature Publishing Group - NLM/Vancouver" | superscript, et-al at 7, first 6 | 2014-06-22 |

URL form: `https://raw.githubusercontent.com/citation-style-language/styles/master/<file>`.

### 3.2 Dependent styles (all in `dependent/`)

Each dependent file is only a link to a parent (`rel="independent-parent"`). It has no layout of its own.

| Dependent file | Parent |
|---|---|
| `nature-communications.csl` | `nature` |
| `nature-materials.csl` | `nature` |
| `nature-nanotechnology.csl` | `nature` |
| `scientific-reports.csl` | `nature-brackets` |
| `journal-of-the-american-chemical-society.csl` | `american-chemical-society` |
| `acs-nano.csl` | `american-chemical-society` |
| `acs-applied-materials-and-interfaces.csl` | `american-chemical-society` |
| `nano-letters.csl` | `american-chemical-society` |
| `chemistry-of-materials.csl` | `american-chemical-society` |
| `langmuir.csl` | `american-chemical-society` |

Other family files exist (nature-photonics, nature-physics, nature-chemistry and more). **No file exists** for Nature Electronics or ACS Applied Electronic Materials. Searched: names containing "nature", "acs", "electronic". Nature Electronics and AEM are therefore my inference: use `nature` and `american-chemical-society` (same publisher family, rule pages say the same things).

### 3.3 ACS "with titles" variant

No file named `american-chemical-society-with-titles` or any ACS file with `titles` in its name exists in the tree. The one ACS independent file prints article titles (see `<bibliography>`: article-journal entries call `<text macro="title" suffix="."/>`). So there is **one** ACS style, and it has titles.

### 3.4 What the CSL files print (tested)

| Item | `american-chemical-society.csl` | `nature.csl` | `nature-brackets.csl` |
|---|---|---|---|
| Cite of refs 1 to 5 | `¹⁻⁵` (`<sup>1–5</sup>`, en dash) | same | `[1–5]` |
| Mixed 1,3,4,5,8 | `<sup>1,3–5,8</sup>` | same | `[1,3–5,8]` |
| Separate clusters 1-5 and 6-8 | stay `1–5` and `6–8` (no spaces, no comma added) | same | same |
| List label | `(1) ` | `1. ` | `1. ` |
| Authors | `Smith, J.; Doe, J.; ...` all authors, no et al. (the 2020-03-10 commit says "Remove et-al settings") | `Smith, J. et al.` when 6 or more (`et-al-min="6"`, `et-al-use-first="1"`) | same |
| Article title | printed, then period | printed, hyperlinked to the DOI | same |
| Journal | italic, short form | italic | italic |
| Year and volume | year **bold**, volume *italic*, `(issue)` | volume **bold**, year in parentheses at the end | same |
| DOI | `https://doi.org/...` appended | embedded as a link on the title | same |

Limits to know:
- The CSL cannot make CASSI abbreviations. It prints the short journal name that is in your bibliography data (`container-title-short`).
- ACS CSL lists all authors. ACS Nano's own 20-author rule is not in the CSL.
- The JACS proof you described (superscript with `1-5, 6-8`) is not what CSL gives for separate clusters. For one cluster, CSL joins neighbours (`1–8`). If the proof really shows `1-5, 6-8`, a build cannot match it from CSL alone. Check the proof before you decide.

### 3.5 SI and CSL

Quarto/pandoc builds one bibliography per document. For an SI that restarts numbering at 1 (NC rule) use a separate document with its own reference list. For a bracketed `[1]` SI (your current SI) use `nature-brackets.csl`. No journal page I read asks for brackets in the SI.

---

## Part 4. Summary table

| Journal | In-text form | List form | CSL name |
|---|---|---|---|
| Nature | superscript, appearance order | all authors up to 5, 6+ first author et al.; titles required; italic journal "common usage" abbrev.; bold volume; year at end | `nature` |
| Nature Communications | not stated on page; "standard Nature style" | same as Nature; full page range; 6+ et al. | `dependent/nature-communications` (parent `nature`) |
| Nature Materials | not stated on page; "numerical" | titles required for Articles, Letters, Reviews; author rule not stated | `dependent/nature-materials` (parent `nature`) |
| Nature Nanotechnology | not stated on page; "numerical" | same as Nature Materials | `dependent/nature-nanotechnology` (parent `nature`) |
| Nature Electronics | not stated on page; "numerical" | same as Nature Materials | no file; use `nature` (inference) |
| Scientific Reports | page says refs "sit within square brackets" (unclear) | 6+ et al.; full page range or article number; titles | `dependent/scientific-reports` (parent `nature-brackets`) |
| JACS | superscript, appearance order | titles required; CASSI; ACS Style Guide | `dependent/journal-of-the-american-chemical-society` (parent `american-chemical-society`) |
| ACS Nano | superscript | titles; CASSI; more than 20 authors: first 20 + et al. | `dependent/acs-nano` |
| ACS Applied Materials & Interfaces | not stated on page | any style at submission, complete with titles | `dependent/acs-applied-materials-and-interfaces` |
| Nano Letters | not stated on page | same as AMI | `dependent/nano-letters` |
| Chemistry of Materials | superscript, one consecutive series | titles (title case) and full page range | `dependent/chemistry-of-materials` |
| ACS Applied Electronic Materials | not stated on page | same as AMI | no file; use `american-chemical-society` (inference) |
| Langmuir | appearance order; form not stated | CASSI, titles, full page range, self-cite up to 25 % | `dependent/langmuir` |

---

## Gaps

| # | Gap | Where I looked |
|---|---|---|
| G1 | ACS in-text range and comma format, and position against punctuation | all seven journal pages, ACS-MPS, ACS-README. ACS Style Guide and Quick Guide blocked (403) |
| G2 | In-text form for AMI, NL, AEM, Langmuir (superscript not stated) | their journal pages |
| G3 | Scientific Reports: does "sit within square brackets" mean the text or the list? CSL parent is bracketed | SR page, `scientific-reports.csl` |
| G4 | Nature range/comma format and punctuation position; NC, NM, NN, NE in-text form | N-FMT, N-FIN, NC-SUB, NM/NN/NE-FMT |
| G5 | Author-count rule for NM, NN, NE | the three `aip-and-formatting` pages |
| G6 | CASSI use for CM, NL, AMI, AEM | their pages |
| G7 | ACS and Nature page size and margins (official) | all journal pages. ACS `.dotx` not downloaded. Only the achemso class gives `letter`, 2.54 cm, 12 pt, which is not an ACS rule |
| G8 | Default body font and spacing in the ACS Word template | ACS-README (no value) |
| G9 | SI reference style: ACS (all) and Nature NM, NN, NE, SR | SI sections of each page |
| G10 | No CSL for Nature Electronics and ACS Applied Electronic Materials | CSL-REPO tree search |
| G11 | Nature in-text style on the 3 other Nature-family `aip` pages is only "numerical" | those pages |
| G12 | Resolved by the user's JACS proof (read 2026-11-29): in-text superscript `1–5`, `6–8` as separate clusters, and the list entry `(n) Authors. Title. Journal Year, vol (issue), pages. DOI` match `american-chemical-society.csl` | `PDF-proof_submitted.pdf` pp. 3, 17 |
| G13 | Data and code citation for ACS (ACS Research Data Policy page) | not read |
