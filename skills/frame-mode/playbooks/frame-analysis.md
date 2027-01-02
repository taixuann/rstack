### Frame analysis (frame-mode, process 2)

Sourcing: rung 1 (bundled). Runs one analysis from an approved setup, one checkpoint (group of figures) at a time. The method lives in the analysis skill (`device-analysis` for the device level today); the branch, approval tags, lock and records live in `analysis-control`.

Specific principles: `principle-raw-data-is-read-only`, `principle-exploratory-vs-confirmatory`, `principle-prove-it-works`.

**Entry:** [frame-setup.md](frame-setup.md) is approved and at least one characterization has data. Leave `waiting` items alone.

Commands run from the project folder; `<rstack>` is the plugin folder holding `skills/`. `draft.py` is `python3 <rstack>/skills/analysis-control/scripts/draft.py`.

## Folders

One folder per measurement: `analysis/<layer>/<method>/` (layer: `processing`, `structure`, `properties`, or `performance`). Create it when it runs. After both source analyses are locked, each `## Relations` entry of `analysis.md` is its own cross-analysis (`analysis/cross-analysis/<slug>/`), built from their locked tables and run IDs, never from `data/raw/`, with its own `## Analysis: cross-analysis/<slug>` task section and the same steps below. If a source number locked with a failed check, say so in the card's Description; `lock` marks the cross-analysis as failed too and needs `--accept-failed`.

## 0. Resume first

Read the frame's `tasks.md` and check for open drafts. If an `## Analysis:` section is partly ticked or a draft is already open, report where it stopped and resume there. An older section lacks the `What you see` and comparison lines: add them and do those steps.

## 1. Observe and plan (main branch, before any draft)

Read `decision-frames/samples.yaml` first, then `analysis.md` (the map and its `Figures` row) and the matching method file in the analysis skill. Each sample's `level` picks the skill; its `configuration` (and `crossbar` size) sets the planned figures (`single`: sweeps only, no map or grid; `crossbar`: map and grid at that size, plus sweeps). Look for these four sections: `## Ask about the recording day`, `## Figures`, `## Check order`, and `## Run from the analysis folder`. If a method file lacks them, ask the general questions below and take the figures from `analysis.md`.

Send **one message** that asks and shows everything:

- **What was observed:** first read what the frame already holds (`frame.md`, `analysis.md`, `log.md`), show it, and ask only what is missing. For any property, ask for each recording date: did anything change or go wrong in the setup or instrument; was any sample damaged or unusual before measuring; was any run odd, interrupted or repeated; did the conditions (temperature, humidity, light, time since processing) matter. Then add the method file's `## Ask about the recording day` questions.
- **Folder and how:** the analysis folder, raw folders and samples (intake status, `.intake.log`, `data-control` profile check via `validate_profile.py summarize`; ask to run raw intake if missing, list unmatched files), and how it runs (the skill's scripts copied into `<unit>/scripts/`; use the `device-analysis` CLI only if the user asks).
- **Checkpoints and figures:** the planned figures grouped into checkpoints (from `analysis.md` and `## Figures`, matching the configuration in `samples.yaml`), and ask if they want others. The last checkpoint of every analysis is `comparisons` (internal and external; any comparison figure is approved like other figures).
- **Checks and choices:** each `Verify` check, accepted range and checkpoint from `analysis.md`, the method's `## Check order`, and every choice the method leaves open. Unknown stays unknown, never guessed.

Add an `Analysis plan` page to the frame deck ([slides.md](slides.md)).

Append the user's observations to the frame's `log.md` marked `[user]` (never state a cause) and commit only that file (`git add <log.md> && git commit -m "log: observations" -- <log.md>`). If the project ignores `log.md`, leave it uncommitted and say so.

Build the task section in the frame's `tasks.md` from the analysis map (under each checkpoint, put its `Verify:` lines, one `<figure-key>` line per figure, `<sample>__<stem>` for a sample figure else `<stem>`, and one `What you see` line; end with the `comparisons` checkpoint), then commit `tasks.md`:

```markdown
## Analysis: <layer>/<method>

- [ ] Observations saved for each recording date | Evidence:
- [ ] Plan shown and approved (user) | Evidence:

### Checkpoint 1: <name>

- [ ] Verify: <check and range> | Evidence:
- [ ] `<figure-key>` approved (user) | Evidence:
- [ ] What you see at checkpoint 1, saved (user) | Evidence:

### Checkpoint 2: <name>

- [ ] Verify: <check and range> | Evidence:
- [ ] `<figure-key>` approved (user) | Evidence:
- [ ] What you see at checkpoint 2, saved (user) | Evidence:

### Checkpoint 3: comparisons

- [ ] Verify: <check and range> | Evidence:
- [ ] `<figure-key>` approved (user) | Evidence:
- [ ] What you see at checkpoint 3, saved (user) | Evidence:
- [ ] Internal comparison (user) | Evidence:
- [ ] External comparison (user) | Evidence:

- [ ] Checks run | Evidence:
- [ ] Independent review, or why it was skipped | Evidence:
- [ ] You have read the results (user) | Evidence:
- [ ] Lock (user)
```

A figure known only after a run, such as the sweep of a doubtful junction, gets its line as soon as it is known. For each figure line: tick only when the user says it is good; if not good, leave it unticked with their words; if a figure is dropped, tick it with their words as the reason. If there is nothing to compare, tick `Internal comparison` or `External comparison` with the reason as evidence. `draft.py lock` refuses while any task line in this section other than `Lock (user)` is unticked, or when the section is missing.

**Hard stop:** run nothing and write nothing in `analysis/` or `results/` until the user approves the plan.

## 2. Open the draft and run one checkpoint at a time

1. Commit the frame first, then open the draft:
   `draft.py open <project> analysis/<layer>/<method> --frame F<NN>-<slug>`
2. Copy the method's scripts into `analysis/<layer>/<method>/scripts/` and commit them (per `## Run from the analysis folder`; `approve` refuses without a committed script there). Keep run configs beside the run. `inputs.yaml` must list every raw file read under `data/raw/`. Log each run (`draft`, `rerun`, or `failed`) in `analysis/<layer>/<method>/log.md`.
3. Create the result card `decision-frames/F<NN>-<slug>/results/<card>/README.md` from the [result card template](../../analysis-control/assets/result-card-template.md) (one card per analysis folder). Its Provenance stays `draft` until lock.
4. **For each checkpoint, in the planned order.** Make the next checkpoint's figures only after this checkpoint is approved: `approve` refuses while the draft holds a new or changed figure it was not given.
   - Run the copied script to make all PDF figures of this checkpoint (with their recipe files and CSV tables; follow the `figures` skill preset). Enter each in `figures.yaml` and commit.
   - Link them in the draft: `draft.py link . decision-frames/F<NN>-<slug>/results/<card> analysis/<layer>/<method>`. Commit.
   - **Run this checkpoint's `Verify:` checks BEFORE showing it.** Write each measured value, accepted range, and pass or fail (`fail: <reason>` only if the user chooses to lock a failed check) in the result card's Verification gate. Never move a range to pass; a change follows the "changed after seeing results" rule. Tick each `Verify:` line under this checkpoint with its measured value.
   - Show all figures and verification rows of the checkpoint together (and their numbers, if any) to the user. Wait for their OK (where the method's `## Check order` puts a decision, get it before making later checkpoints). If any check failed, ask the user: fix and rerun, or lock as failed with their reason.
   - **Ask: "What do you see in these?"** Save the answer verbatim, marked `[user]`, with the figure keys, as a new entry at the END of `decision-frames/log.md` with heading `## YYYY-MM-DD HH:MM:SS · F<NN> · analysis` (passes `frames.py check`). `nothing noted` in their words is a valid answer. Never add a cause the user did not say. Commit only `decision-frames/log.md` on the main branch (if ignored, leave it uncommitted and say so). Tick `What you see at checkpoint <N>, saved (user)` with the log timestamp as evidence.
   - On the user's OK, run one `approve` with a repeated `--figure` for every PDF in the checkpoint:
     `draft.py approve <project> analysis/<layer>/<method> --figure <pdf-1> --figure <pdf-2> --approved-by-user [--note TEXT]`
     (each path is relative to the analysis folder; it merges the draft `--no-ff` into main, keeps the draft open, writes no `lock.yaml`, and tags `frame/F<NN>-analysis/<unit-slug>/<figure-key>/v<N>` per figure). Tell the user any other file it says also went to main.
   - Then tick each `<figure-key>` line of the checkpoint in `tasks.md` on the main branch, with its tag and the user's words as evidence, and commit `tasks.md`. If a figure is not good, leave it unticked with their words; if dropped, tick it with their words as the reason.
   - Add the checkpoint's figure pages to the frame deck ([slides.md](slides.md)). Keep `figures: draft` in the deck YAML until the analysis is locked.
5. **Last checkpoint: `comparisons`.** Run internal comparison (from the map's `Compare` row: which samples, n, spread) and external comparison (literature at matched conditions, searched with `qmd` and the `literature-review` skill; never invent a citation; if nothing matches, say what was searched and write `none found`). External values can be searched again later when a new rival appears. Fill `## 4. Comparisons` in the result card (no `TODO` left). Approve any comparison figure and ask "What do you see in these?" as in step 4. Tick `Internal comparison (user)` and `External comparison (user)` (if nothing to compare, tick with the reason as evidence).

**Changes:** stay in the same draft for edits. A change after a figure was approved (or locked) is done in a draft and approved again, making `v2` (a locked figure must also be locked again). Before the new `approve`, set the card's Provenance back to `draft`. Untick that figure's task and the ones after it (checks, review, reading, lock), with the reason.

## 3. Check, review, and lock

After every checkpoint is approved:

- **Checks** (then tick `Checks run`): confirm every `Verify:` row from every checkpoint is already in the result card's Verification gate, with measured value, accepted range, and pass or fail. Never move a range to pass; a change follows the "changed after seeing results" rule. If any check failed, show it and ask the user: fix and rerun, or lock as failed with their reason (`fail: <reason>` in `Pass?`). Every number carries value, unit, spread and `n`; recompute the main one from the saved tables. **Excluding data is the user's call:** propose it with evidence, and record what was excluded and why in the card and config. Offer a rival explanation marked `(proposed)`.
- **Independent review:** run `critic` (analysis-run mode) on the draft to write `analysis/<layer>/<method>/review.md` (`blocking: 0` once fixed), or record the user's reason for skipping it; then tick `Independent review`. Set outliers against the frame's `log.md`.
- **Question rounds** on the results, as in setup: one numbered list, with the **brainstorming** skill's moves (a rival, a missing control, what would prove it wrong), until nothing open would change the result or the user says it is enough. Save each round verbatim in `docs/inputs/<date>_interview_f<nn>-<slug>-r<round>.md` with the same front matter as setup (`created`, `kind: interview`, `voice: user`, `source: interview`, `topic`, `report: none`, `confirmed: user`) and re-index (`qmd update && qmd embed`).
- **User reads results:** show the deck and a short table of numbers and checks. Ask whether they have read the results and tick that task with their words.
- **Lock (only on the user's word):** set `Provenance: locked (<run_id>)` in each card, verify each `inputs.yaml` (`check_analysis_inputs.py`), commit, then run:
  `draft.py lock <project> analysis/<layer>/<method> --approved-by-user --run-id <run_id> --check "<command>" (--review analysis/<layer>/<method>/review.md | --waiver "<reason>") [--accept-failed]`
  ([lock-and-record.md](../../analysis-control/references/lock-and-record.md)). Pass `--accept-failed` only on the user's word when a check is acknowledged as `fail: <reason>`. If the owning frame has a `tasks.md`, `lock` refuses unless `## Analysis: <layer>/<method>` exists, every task line in it except `Lock (user)` is ticked (including `What you see`, `Internal comparison`, `External comparison`), and no `## 4. Comparisons` bullet still says `TODO`. It writes `lock.yaml` (with `failed_checks` if any), the result-index and `decisions.tsv` rows (marked `locked (failed check)` when failed), tags `frame/F<NN>-analysis/<unit-slug>/v<N>`, removes the draft, and rebuilds the dashboard. Then tick `Lock (user)` with the run id. Any cross-analysis or later use of a number locked with a failed check says the check failed.
- **After lock:** once every figure on the frame deck is locked, remove `figures: draft` and rebuild ([slides.md](slides.md)). The user writes the reading in `frame.md`.

**A quantity the map does not have:** add it to `analysis.md` with its check on the main branch and ask, before running it. Keep one result card per analysis folder.

**Reject / discard:** `draft.py discard <project> analysis/<layer>/<method> --rejected-by-user --reason "<their reason>"`. Observations stay on main; the draft stays recoverable. Figures already approved stay on main with their tags, tables and judgements: say so. If the analysis was locked before, `draft.py check` reports it until it is locked again.

## 4. Keep the method

After the lock, ask once: "should this go into the skill?" If yes, run [keep-method.md](keep-method.md).

## Done when

- Every checkpoint ran its `Verify:` checks before being shown, its rows are in the card's Verification gate, its figures are approved (or dropped with the user's reason), and the user's "What do you see in these?" answer is saved verbatim in `decision-frames/log.md`.
- The last checkpoint (`comparisons`) is done: internal and external comparisons are ticked (or ticked with a reason), and `## 4. Comparisons` in the result card has no `TODO`.
- `Checks run` confirmed every check row; any failed check was fixed or locked with `fail: <reason>` and `--accept-failed` on the user's word.
- Review (or recorded reason) is stored, result question rounds are saved in `docs/inputs/`, the user read the results, and the analysis is locked (or the card says why not).
- `draft.py check <project>` is clean and no draft is left open without the user knowing.
- The user was asked once about [keep-method.md](keep-method.md).
