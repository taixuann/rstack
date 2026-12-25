---
type: map
status: hypothesis
created: 2026-12-20
tags:
  - domain-map
  - abstraction-model
  - hypothesis
  - pspp
---
> Copied 2026-12-23 from the user's `models/unified-abstraction-model/`. Links to other files of that folder do not resolve here.

# Unified Abstraction Model *(Working Hypothesis — Test on ≥5 Projects)*

> **Status:** `hypothesis` — locked as a testable draft on `2026-12-20`. **Condition `[user]`:** must be stress-tested against **at least 5 real projects** (across materials, devices, circuits and applications) before treating it as settled.
> **Interactive canvas:** open the **`Abstraction`** tab in the Knowledge Space Dashboard (`dashboard/index.html` → `http://127.0.0.1:8765/`). Data lives in [taxonomy-data.json](taxonomy-data.json). *(Legacy standalone `blueprint.html` removed on 2026-12-21.)*

![[blueprint.png]]

Builds on: [[Research Domain Map]], [[Engineering framework map]], and [[2026-12-20]].

---

## 0. Start: Objective & Literature / Position `[user]`
Two connected anchors set the direction before choosing tools or running experiments:

### 0A · Three Core Objectives
1. **Novelty (*try / discover something new*)** — can target **one or more** parts of PSPP: new *Processing*, new *Structure*, new *Properties / Mechanism*, or (less commonly alone) a new *Performance* function/regime `[agent: distinction]`.
2. **Improve Performance** — beat the baseline/benchmark on specific metrics (via changes in *Processing*, *Structure*, or *Properties*).
3. **Scale-Up** — make what works in a small lab sample survive larger scale (array size, yield, uniformity, cost, throughput, long-term reliability).

*(Where earlier items actually belong `[user]`: **Explore / Screen** is a tiny early baseline step, not an objective. **Reproduce / Benchmark / Method** is a reliability & fair-comparison gate inside Characterization / Performance. **Integrate / Build a system** is **leveling up** the abstraction stack — `Material → Device → Circuit → Application` — rather than a separate objective.)*

### 0A.1 · Idea Filter *(Novelty × Scientific Importance)*
*Distilled from reference matrix (FRED-NEW / PhD Notes; no external image copied).* Use right between `0B · Literature Review` and committing months to `0A`:

| Quadrant | Novelty | Importance | Action |
|---|---|---|---|
| **Worth Investigating** | High | High | Test feasibility with a cheap screen first (37% baseline rule) before committing months. |
| **Unfinished Business** | Low | High | Replication, stronger evidence, **Improve Performance**, or **Scale-Up**. |
| **The Empty Gap** | High | Low | *"Nobody has done it — **why?**"* A missing study is not automatically a scientific problem. |
| **Incremental Work** | Low | Low | Limited payoff — ask what it genuinely adds before spending time. |

*Note:* AI literature searches help assess novelty; they **cannot** prove it conclusively.

### 0B · Literature Review, Strategy & Starting-Position Audit
Literature review is an **action** that pulls baselines, candidate hypotheses, common tools, and known `[?]` — anchored by where *we* stand:
- **Position Audit (4 internal factors `[user]`):**
  - **What we already know** (verified literature + own prior results)
  - **What we're missing** (`[?]` open questions, untested controls, missing numbers)
  - **Our advantages** (tools, materials, speed, prior know-how we have)
  - **Our limitations** (missing instruments, time/cost, variability, constraints)
- **AI-Era Literature Strategy (draft `[agent]`, to refine with user):**
  - **Primary verification & provenance:** AI can map/summarize fast, but never trust a summary without checking primary pages, figures, methods, and exact test conditions (e.g., `[source-checked: p.N]`).
  - **Contradictions & boundary conditions:** explicitly track *where papers disagree* and under what conditions ($T$, RH, substrate, scan rate, stack) each claim holds.
  - **Search stopping rule:** start from anchor reviews + citation trails; stop reading and run your first cheap screening sweep once you have a baseline and clear `[?]`.

*(Repeatable anomalies feed back up to revisit both Objective and Literature / Position.)*

---

## 1. Scope: 4 Abstraction Levels & Categories `[user]`
`Material` ↔ `Device` ↔ `Circuit` ↔ `Application`

- **Bottom-up:** Lower-level *Properties / Performance* feed the next level's *Structure / Properties*.
- **Top-down:** Higher-level *Performance* targets constrain choices below.
- Inside each level, **pick a `Category`** (*which type/family?* — e.g., Organic / Bio-derived / Inorganic; 2T / 3T / Array; Neuromorphic / Biosensor / Energy Harvester). *Categories ≠ PSPP.*
- `Characterization`, `Mechanism`, `Parameters`, and `Performance` appear **inside every level**, not as separate peer levels.

---

## 2. The Real System (`PSPP`) `[user]`
`Processing` → `Structure` → `Properties` → `Performance`
- **Processing** (make / set up — knobs changed *before* testing)
- **Structure** (physical / logical arrangement formed)
- **Properties** (intrinsic behavior)
- **Performance** (how well it works — **only one `Performance` node per level**; includes reliability & benchmark comparison against others)

---

## 3. The Lab Loop `[user]` + `[agent: explicit analysis bridge]`
1. **Characterization** *(start cheap/broad screening sweep → go deep under controlled $T, P, \text{RH}$, bias; includes reproduce/benchmark reliability check)* → raw data from `Structure`, `Properties`, and `Performance`.
2. **Quantitative Analysis** → extracts **Parameters & Equations** (numbers, fits, units, error bars).
3. **Qualitative Judgment** → identifies **Mechanism** and assesses **Performance** (checks whether rival explanations are ruled out).
4. **Decision / Hypothesis** → compares vs. baseline, updates `[?]`, and adjusts **Processing** (or switches **Category**) for the next iteration.

### Qualitative vs. Quantitative Flow
`Rough qualitative observation (optional)` → `Quantitative analysis` → `Rigorous qualitative assessment` *(trustworthy only once backed by numbers, error bars, and rival elimination).*

---

## 4. Cross-Cutting Rules

- **37% Rule Intuition (Baseline First)** `[user]` + `[agent: scope limit]` — *Game Theory dropped `[user]`.* Use **Literature + cheap screening sweeps** to establish a standard/baseline before optimizing or committing. *(Principle, not a literal lab formula.)*
- **Two Clocks of Time** `[user]`:
  - **Research / knowledge time:** `don't know [?]` → `observe` → `quantify` → `verify`.
  - **Physical time ($t_\text{phys}$):** `synthesis / processing` → `transient (AC/pulse)` → `long-term drift / aging`.
- **Unexpected Events (Anywhere Interrupt)** `[user]` + `[agent: 2-step triage]`:
  - *Not repeatable / artifact* (bad contact, drift, contamination, glitch) → **fix & re-run** (do not change hypothesis).
  - *Repeatable, artifact-free anomaly* → **log `[?]`** and **revisit Start** (`Objective / Literature / Mechanism`).
- **Comparison — Internal vs. External (the cross-cutting engine)** `[user]`:
  A single number means little alone; comparison powers every arrow (`3A → 3B → 3C → 3D`) across Processing, Structure, Properties, and Performance:
  - **Internal comparison** *(within your own system/study)*: Processing A vs. B (ablation), sample vs. control/blank (artifact check), cross-tool triangulation (e.g., FTIR vs. Raman, EIS vs. pulse), competing hypotheses A vs. B, and time $t_1$ vs. $t_2$ (drift/aging).
  - **External comparison** *(outside your own lab/system)*: your result vs. literature benchmarks (under **matched conditions** + error bars), your Category vs. rival Categories (e.g., PDA vs. PEDOT:PSS; 2T vs. 3T), and your level's Performance vs. the next level's target specs.
- **Unknowns & Mysteries (`[?]`)** `[user]` — explicit room for known unknowns and surprises.

---

## 5. AI Delegation Policy *(Scientific Judgment × Ease of Verification)*
*Distilled from reference matrix (FRED-NEW / PhD Notes; no external image copied).* Aligns with `CLAUDE.md` (*the user's thinking stays the user's*).

| Quadrant | Rule | Where it maps in this model |
|---|---|---|
| **Human Must Lead** *(high judgment, hard to verify)* | Do **not** outsource scientific decisions | **`0A`** define RQ · **`3D`** form hypotheses & final exp. design · **`3B`** validate data/analyses/figures · **`3C`** interpret & claim · write core argument |
| **AI as Research Partner** *(high judgment, easier to check)* | Use AI to **challenge**, not decide | **`3C/3D`** explore rival hypotheses & critique assumptions · **`3A`** suggest controls/failure cases · **`3B`** draft analysis/stats/simulation code |
| **Verify Before Trusting** *(lower judgment, hard to check)* | AI can miss context or invent details | **`0B`** search candidate papers, summarize *after* you read, extract methods/data, trace claims to original pages |
| **Delegate with Review** *(lower judgment, easy to check)* | Save time on routine, checkable work | Format slides/posters/refs, polish grammar/wording, standardize terms, plotting code (run & check) |

*Rule:* Never fabricate data, references, or findings. Verify code, figures, and claims against original evidence. *(The 3rd reference image — AI safety × capability — was omitted here because it addresses AI-safety R&D priorities, not materials/device research delegation.)*

---

## 6. The Human Layer *(What Actually Runs `0A`, `3B → 3C` & `3C → 3D`)* `[user]` + `[agent]`
The boxes in this model aren't automated math — **human judgment** runs the hardest arrows:
- **Accumulated Knowledge & Intuition** — prior cases, physics sense, pattern library. *Critical thinking grows only after accumulating enough real cases (testing ≥5 projects loops back to fuel sharper `0A` questions).*
- **Judgment & Trade-offs** — choosing between rival models, balancing risk vs. gain, deciding when evidence is "enough."
- **Cognitive Biases (watch out)** — confirmation bias, sunk-cost attachment to a favorite hypothesis, cherry-picking favorable runs, premature stopping.
- **Constraints & Context** — time, budget, equipment queue, advisor/group goals, collaboration, safety & ethics.
- **Ownership & Clarity** — explaining claims honestly, keeping raw separate from derived, staying open to being proved wrong.

---

## 7. Open Hard Questions `[user]`
- `[?]` **Cold start:** Best cheap screening sweep per Objective when starting from zero knowledge.
- `[?]` **Stopping criterion:** How much quantitative analysis is enough to trust a qualitative claim?
- `[?]` **Multi-role tools:** How to categorize tools that probe multiple aspects (e.g., Raman → chemical *and* structural; EIS → electrochemical *and* electrical).
- `[?]` **Cross-level translation:** How a quantitative parameter at one level maps cleanly to performance at the next.

---

## 8. Next Step: Categorizing Characterization `[user]`
Candidate split (to discuss and test):
- **Chemical** (Raman, FTIR, XPS, UPS)
- **Structural / Morphological** (SEM, TEM, AFM, OM, XRD)
- **Electrical** (DC sweeps, AC/EIS, pulsed/transient, 4-probe)
- **Electrochemical** (CV, EIS, chronoamperometry, OCP)
- **Environmental / Thermal** ($T$, $P$, RH, pH, controlled atmosphere)
- **Dynamic / Reliability** (retention, endurance, drift, aging, cyclic bending)

---

## 9. Validation

The model is a hypothesis until tested on at least five projects. The test log, with project results, stays in the user's own notes, not in this plugin.

---

## Open in the model

- **Hypothesis = Frame-Transition Engine (`[user]` `2026-12-22`, queued for `v4`):** Only create a new Frame at a real **Hypothesis + Decision** turning point (dates group inside frames). Nodes show *what* you ran/found; **Hypotheses & real forks (`chosen / rejected / testing / parked`) stay on the *frame*** — keeping the main canvas clean.
- **2-Lane Characterization → Hypothesis Pipeline (`[user]` `2026-12-22`, queued for `v4`):** From raw data: **(1) Raw Overlay** (internal A-vs-B / cycle / device check + external *trend* shape) AND **(2) Quant. Analysis** (`3B` gate: model/equation, fit verification, extracted numbers ± error → internal Δ + external quantitative benchmark). Both lanes + comparison combine into a **Qualitative Decision → Next Hypothesis**.
- **Cross-Cutting Statistics (`[user]` `2026-12-22`, queued for `v4`):** Statistics is NOT one isolated box — it sits inside **Experimental Design** (sample count `n`, batch/device spread before deciding/pivoting) AND inside **`Performance ★`** (yield, `D2D / S2S / B2B` CDFs, ratio histograms, `SE / SD / 95% CI`).
- **Universal Project-Opening Sequence (`[user]` `2026-12-21`, queued for `v4`):** Trace down supporting layers → **`Q1`** base fab control & verify + **`Q2`** added-factor control → **`★`** basic `Structure` (Dimensions/Surface via `AFM+OM`; Composition/Identity via `Raman` cheap → `XPS` direct) + **`○`** Future Levers → **`≥1`** Property domain matching physical principle.
- `[?]` Map **`Device` (`L2`)** solid-state characterization tools & headline `Performance` metrics in a matching companion section.
- `[?]` Decide where **coupled/environmental** tests (`T`-dep, `RH`, `D₂O` isotope, gas) sit cleanly (`Controlled Environment` axis vs. `Properties` branch).
- `[?]` Add **Statistical / Reproducibility** parameters (`n`, `SD/CI`, `c2c / d2d / s2s / b2b`) explicitly as a cross-cutting reliability gate.
