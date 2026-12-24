# Understanding

What the user can explain. It goes with the literature review in every frame. Only the user changes a status; a paper never raises it.

## Folder

```
docs/understanding/
  README.md          table of contents, how to answer
  questions/U01-….md one question per file: depth and status in front matter, the answer in the body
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
2. **Sample list**: `Sample | Pre | Main | Post | Differs from | In one thing`. Samples differ by processing, and only what the resources can make.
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

A new frame, argument or method adds questions. Set each one's depth (light, standard, deep) and status (understand, not sure, don't understand, not considered).
