# Understanding

What the user can explain. It goes with the literature review in every frame. Each question keeps two lists, `I can explain` and `Open`, filled only from the user's words; there is no status or depth to rate.

## Folder

```
docs/understanding/
  README.md          table of contents, how to answer
  questions/U01-….md one question per file: the two lists, then notes
  <topic>.md       one note per topic, such as xps.md or eis.md
```

Organize by topic, not by frame: the knowledge carries over.

## Five topics, in order

Every question starts from the research question. Take one topic per round, for each level it uses. Each topic has a **how** question and a **why** question, with mechanism inside them.

| Topic | How | Why |
|---|---|---|
| 1. Basics | what is it, and how does it generally behave? | why is it used for this question? |
| 2. Processing | how is it made or built, and controlled? | why this technique and setup? |
| 3. Structure | how is it arranged, what differs between the comparison groups, and how would you see it? | why does the processing give that difference? |
| 4. Properties | how does it respond, and what differs? | why does the structure give that response? |
| 5. Performance | how is its job measured, and against what? | why do those measures matter, and why should the change affect them? |

General behaviour depends on the level. Material: its electrical, chemical and other properties. Device: how its input becomes its output. Circuit: what function it performs.

**Supporting-layer forms vs main-layer processing (cross-layer Basics check).** For a supporting layer below the main layer (for example `L1 material` under `L2 device`, or any lower layer when `main_layer` is higher), do not stop at a generic name. Identify the relevant **forms, grades, or subtypes**, and compare their **compatibility, advantages, and limitations** under the **main layer's processing** (target quality and failure risks) and use conditions. Keep this comparison at light/decision depth — do not expand unused subtypes into deep PSPP studies. The same check applies upward (compatibility, advantages, and limitations of the main layer with the layer above and against alternatives).

**Internal vs external environment coupling (L2 device check).** When discussing a device (`L2`), ask whether it works mostly self-contained (*internal environment*) or is coupled to an *external environment / target* (for example, human skin/body, gas, or fluid). If coupled, capture the minimal **structure and properties** of *both* the device and the external target so the **interaction mechanism** (plus each side's own mechanism and confounders) is explicit — framed as an interaction, not a fifth box. Keep it at light/decision depth.

**Scope / validation note:** The `A1–A4` / `B1–B4` + 2 topic notes (`environment`, `external-comparison`) format below is the **`main_layer: device` (`L2 device <-> L1 material`) profile**, distilled from one device project. **`L2 device <-> L3 circuit` coupling** and **`main_layer: circuit` (`L3`)** profiles are **not yet drafted or validated** — test and extend this template on a circuit-heavy project rather than assuming `A1–A4`/`B1–B4` covers it as-is.

**Two-section, main-layer-anchored spine (Frame 0 seed layout).** Define the environment upfront in `docs/understanding/README.md` (`Mode`, `Internal environment`, `External environment`) so Processing, Interaction, and Characterization are judged against it. Structure the seed questions in two clean sections (replacing parallel L1/L2 grids):

- **A. Basic / General Knowledge** (pure physical/process reasoning, no characterization mixed in):
  - `A1` (`Processing`): *How it is made* — route (`dry/wet`, `top-down/bottom-up`, `Pre / Main / Post`), substrate/variants x processing compatibility, technique-specific trade-offs/failure traps, internal fabrication interfaces, and open questions routed straight to `decision-frames/slides/outline.md` §5 (no operational material properties or benchmark families mixed in).
  - `A2` (`Structure & Properties`): *What each subject IS and how it behaves on its own* — higher-layer-focused `S + P` of lower-layer materials (plus benchmark families), main-layer device (`S + P` + `L2<->L3` boundary), and external target (if coupled).
  - `A3` (`Mechanism`): *Why they behave that way together* — interaction/interference between `S + P` across layers and subjects (internal x external), signal/transduction path, and back-propagation of lower-layer materials onto interaction/internal/external (link `external-comparison-<topic>.md` so `A3` stays focused on our own device's interaction mechanism).
  - `A4` (`Performance`, concept-level only): what "good" means conceptually for the main-layer device and how `A1-A3` govern each performance dimension (no measurement protocols or pass/fail criteria yet — those stay in `B3`).
- **External category comparison** (`Structure · Properties · Mechanism · Typical Performance · Trade-offs` across competing device categories) works best as a standalone reference topic note `docs/understanding/external-comparison-<topic>.md` alongside any external-environment topic note, linked from `A3` and `A4`.
- **B. Characterization & Hypotheses** (only here discuss measurements, protocols, safety limits, and controls):
  - `B1` Structure characterization (which lab tools verify which structural feature/interface).
  - `B2` Properties characterization (measurement protocol, safety limits, confounders).
  - `B3` Performance characterization (metrics vs benchmark, failure modes, pass/fail).
  - `B4` Gaps -> Hypotheses (controls in `samples.md` + `Question / Hypothesis / Rival / Wrong if` in `frame.md` §C).

Performance only for a level with a job. Basics stays light. Each answer goes: from memory, say why, predict the difference, name a check.

## Mechanism form

Mechanism is not a separate topic. When a question asks how or why:

1. What do I want to explain?
2. What are the parts?
3. What moves or changes (who), where, and what drives it?
4. What else could explain it?
5. What test would break my explanation?

Build the list of possible mechanisms per question from these; never fix one here.

## Where the questions come from

The objective is always both: explain and decide. Questions come from comparisons, not from the list of categories; the categories only check that nothing is missed.

1. **Research question** (section A).
2. **Sample list**, kept as `decision-frames/samples.md`: `Sample | Pre | Main | Post | Differs from | In one thing | Status`. Built from the research question; samples differ by processing, and only what the resources can make. List only samples the user has or says they are considering, or that their records name. Never invent a control or a comparison sample: put a suggestion to the user as a question, and add the row only when they say yes. Questions never assume a sample that is not in the list.
3. **Comparisons**: each pair that differs in one thing.
4. **Questions per comparison**, broad first: what differs in structure, which characterization shows it, which property changes, what that means for performance, and what else could have changed. Make them specific only where the user cannot answer the broad one.

A good question names the user's sample, asks to predict or choose, and its answer changes what they would do. Ask one question at a time; open the next only when this one is answered. The user answers first, then one harder follow-up, without giving the answer. What they cannot answer goes to the literature review.

## A topic note

| Part | What it answers |
|---|---|
| Principle | the concept: how and why it works |
| Method | how to measure or make it |
| Analysis | which model or equation, how to fit and check it |
| Background | general knowledge around it, and what is specific to this project |

Example: knowing that XPS gives composition is not enough; the note also covers what XPS is, how to fit it and which model to aim for.

A new frame, argument or method adds questions. Each starts with both lists empty.
