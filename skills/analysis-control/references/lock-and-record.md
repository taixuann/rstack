### Draft, lock, rerun & package (`analysis-control`)

The main folder holds **locked** work. A **draft** is a git branch in its own worktree. Locking merges the draft. Every command is `draft.py`, run from the project folder; `<rstack>` is the plugin folder, the one that holds `skills/`.

```bash
python3 <rstack>/skills/analysis-control/scripts/draft.py --selftest    # proves each refusal
```

```text
draft open -> work, run, commit in the draft -> draft link -> approve checkpoint -> review -> user says "lock" -> draft lock -> deck page on main
                                                                                           \-> user rejects -> draft discard (keeps sha in log.md)
```

**Two analyses side by side.** Open one draft per analysis and work in them at the same time. A draft changes only its own analysis folder (`analysis/<pillar>/<metric>/`), `analysis/lib/` and its result cards (`decision-frames/<frame>/results/<card>/...`). It never edits `analysis.md`, `log.md` of the frame, `docs/rstack/decisions.tsv`, the frame deck or `dashboard/`: `lock` refuses a draft that does, because two drafts would then conflict. Lock them one after the other; each lock merges the main branch in first, so nothing is merged by hand.

## 1. Open a draft (before any change to an analysis)

```bash
python3 <rstack>/skills/analysis-control/scripts/draft.py open <project> analysis/<pillar>/<metric> --frame F<NN>-<slug>
```

It makes branch `draft/<pillar>-<metric>` and the worktree `<project>.drafts/<pillar>-<metric>/`. Every script run, figure, table, card and log line of this attempt is written **there** and committed there. The main folder does not change.

- It refuses until the analysis folder, the frame and `analysis/lib/` are committed on the main branch: the draft would not see them. Committing them is the user's approval to ask for.
- Raw files that git does not track are linked into the draft, not copied. `data/raw/` stays read-only, and raw intake happens on the main branch.
- **Each folder that holds a figure writes `inputs.yaml`**: one per `samples/<id>/` that has a figure, or one in the analysis folder when it has no `samples/` ([layout.md](layout.md)), from `assets/atomic-inputs-template.yaml`. `raw_files:` lists every file under `data/raw/` the run reads (a cross-analysis lists `sources:` instead), each written plainly and relative to the project. The `device-analysis` scripts do not write it. `lock` hashes these files and refuses a path outside `data/raw/` and `analysis/`, a malformed file, and a figure folder with no hashed path, unless the user gives a reason for an analysis that reads no raw file (`--raw-waiver`).
- Commit with `git add analysis decision-frames/<frame>/results`, not `-A`: that would commit the raw links and a review deck. The generated dashboard is ignored by git; run `frames.py build` on the main branch after the lock, not in a draft.
- A draft may change `analysis/lib/`. Every lock hashes all of it: a lib file that another locked analysis hashes, changed or deleted by this draft, is named in the lock's `decisions.tsv` row and on stderr, and `draft.py check` reports that analysis until it is locked again through its own draft. To leave other locks alone, put new code in a new lib file. `analysis/colors.yaml`, `analysis.md`, the frame `log.md` and `frame.md`, `docs/` and the decks change on the main branch, where they are committed before the draft opens or after it locks.
- Nothing under the analysis folder may be ignored by git: the draft is deleted after the lock.
- Commit only `.pdf` figures with their `.yaml` and `_data/`. Other formats exist only when the user asked for them.
- **Enter each figure in `analysis/<...>/figures.yaml`** as you make it. `name` is the file stem (a pattern such as `iv-*` covers many), so one entry also covers that figure in every `samples/<id>/figures/`.

```yaml
- name: iv-overlay          # figures/iv-overlay.pdf
  shows: I-V cycles 1-5, sample S1
- name: vth-cdf
  shows: distribution of V_th
  also: [svg]               # only when the user asked for this format
```

`lock` refuses a figure that is not entered, an entry with no PDF or no `shows`, and any other format not listed in `also`. `figures.yaml` is what you declare; `lock.yaml` is the machine's record and is never edited by hand.

## 2. Link the figures into the result card (in the draft)

```bash
python3 <rstack>/skills/analysis-control/scripts/draft.py link . decision-frames/F<NN>-<slug>/results/<card> analysis/<pillar>/<metric>
```

Run in the draft folder, it makes one relative symlink per figure PDF in `results/<card>/figures/`, never a copy: `<name>.pdf` for a figure of the analysis, `<sample-id>__<name>.pdf` for `samples/<sample-id>/figures/<name>.pdf`. Run it again after a new figure. Commit the links. The same link shows the draft figure in the draft and the locked figure in the main folder, so slides need no later step.

## 2b. Approve figures (per checkpoint, on the user's OK)

```bash
python3 <rstack>/skills/analysis-control/scripts/draft.py approve <project> analysis/<pillar>/<metric> \
    --figure figures/<name>.pdf [--figure samples/<sample-id>/figures/<name>.pdf ...] \
    --approved-by-user [--note "<why>"]
```

It merges the main branch into the draft, checks the draft scope (`data/raw/`, other analyses, shared files), `figures.yaml`, `inputs.yaml`, committed scripts in `<unit>/scripts/`, and that each `--figure` is a committed PDF declared in `figures.yaml`. It merges the draft into the main branch (`--no-ff`), writes no `lock.yaml`, keeps the draft worktree and branch open, and creates one annotated tag per figure: `frame/F<NN>-analysis/<unit-slug>/<figure-key>/v<N>` (`<figure-key>` matches `link`: `<sample>__<stem>` for a sample figure, else `<stem>`). The tag message holds the figure's SHA-256, the raw input hashes, and the note. Prints each tag, and on stderr the tables and run files that went to the main branch with it: tell the user. It refuses while the draft holds a new or changed figure PDF that no `--figure` names, a changed card that says `locked`, changed tables, scripts, YAML or `analysis/lib/` code when no named figure changed, or an unfinished git operation in the main folder. Approving the same bytes again keeps the version. `lock` stays the last step after every figure is approved, and once any figure was approved it refuses a new or changed one that was not; until then, slides keep `figures: draft`. `discard` does not undo approved figures. A change to an already locked figure opens a new draft, approves it (making `v2`), and locks again.

## 3. Review (in the draft, before lock)

1. Run the analysis's checks.
2. Start a fresh `critic` in analysis-run mode on the draft. It writes `analysis/<...>/review.md` (front matter from `research-mode/templates/analysis/run-review.md`). Commit it. A change to figures, tables or scripts afterwards makes the review stale.
3. Show the user the figures, numbers and findings. A review deck (`figures: draft`) is built in the draft, in the untracked folder `decision-frames/F<NN>-<slug>/review/`. `lock` ignores it and deletes it with the draft. The frame's own deck (`slides/`) is not touched in a draft. `lock` deletes `review/` with the draft: what you want to keep goes into the deck on the main branch.

The user may skip the critic review by saying why. Never write the reason for them.

## 4. Lock (only when the user says "lock")

1. In the draft, pick a `run_id` (`YYYYMMDD-HHMMSS`). In each result card set `- **Provenance:** locked (<run_id>)` and fill the **Verification gate** table: `Measured` (a number), `Accepted range` (`[lo, hi]`, `lo..hi`, `>= x`, `> x`, `<= x`, `< x`, or one value `x` for a count) and `Pass?`. A check that is a word, not a number (`units`, `match`), passes when `Measured` and `Accepted range` are the same word. When a row is outside its range (or a word check does not match), write `fail: <reason>` in `Pass?` only after the user chooses to lock it as failed; never move a range to pass. Append a `lock` row to `analysis/.../log.md`. Leave `Your reading: (yours)`. Commit. The lock hashes each card as it is, so a number cited on the card cannot change afterwards. `Your reading` is the exception: the user writes it after the lock, on the main branch, and that text (from the `**Your reading:**` marker to the next heading or table) is left out of the hash.
2. Run:

```bash
python3 <rstack>/skills/analysis-control/scripts/draft.py lock <project> analysis/<pillar>/<metric> --approved-by-user --run-id <run_id> \
    --review analysis/<pillar>/<metric>/review.md \
    --check "python3 <rstack>/skills/analysis-control/scripts/check_analysis_inputs.py analysis/<pillar>/<metric>/inputs.yaml"
```

`--check` is repeatable (one per `inputs.yaml`, or the analysis's own script); `--waiver "<the user's reason>"` replaces `--review`; `--raw-waiver "<the user's reason>"` is for an analysis with no raw files; `--accept-failed` allows rows acknowledged with `fail: <reason>` and is passed only on the user's word. Always give `--run-id`: the cards must already say it.

It merges the main branch into the draft, then refuses:

- a draft that changes anything outside its own folder, `analysis/lib/` and cards (a file in a card's folder, not any path that only contains `results`), another locked analysis (a rename counts, by its source too), a changed `data/raw/`, a figure not in git, or a broken result link;
- an owning frame whose `tasks.md` has no `## Analysis: <unit without leading analysis/>` section, or has any unticked task line in that section other than `Lock (user)` (a frame without `tasks.md` is unaffected);
- a check that holds an absolute path (use `python3` and paths relative to the project: `lock.yaml` records the command as written);
- no result card that links the analysis, a card whose `Provenance` is not `locked (<run_id>)`, a `Measured` value outside its `Accepted range` without `fail: <reason>` (or a range it cannot read, bare `fail`, or inside-range `fail`) in any Verification table of the card, or an acknowledged `fail: <reason>` without `--accept-failed`;
- a card that shows what this lock does not hold: a link into an analysis that is not locked, or to a file the lock does not hold, a link to a whole folder, a copy of a figure in any letter case, or a card that says locked and links nothing;
- an `inputs.yaml` that is malformed or lists a path outside `data/raw/` and `analysis/`, or a folder with a figure and no raw input (without `--raw-waiver`);
- a run id that is already used (refused before anything is written), a run id that is not a plain name, and a main branch whose `analysis.md` or `decisions.tsv` has uncommitted changes or whose result index cannot take the row (refused before the merge, so a lock is never half recorded);
- a failing check. Python bytecode a check writes is removed, not a reason to refuse.

Then it writes `analysis/.../lock.yaml` (run IDs, review or waiver, the cards and `card_hashes`, checks with paths relative to the project or `<rstack>` (a plugin reached through a link counts), `failed_checks` when `--accept-failed` was used, software, SHA-256 of raw inputs, scripts, `lib/`, tables and figures), copies the figures with that record to `.rstack/provenance/<analysis>/<run_id>/`, merges into the main folder, removes the worktree and branch, and **on the main branch** adds two records, one lock at a time:

- a row in `docs/rstack/decisions.tsv` (`result` is `locked`, or `locked (failed check)` when `failed_checks` is present). The file has one header line and tab-separated rows; `show-me-your-work/scripts/log.py` writes them:

```text
ts	phase	decision	why	evidence	result
```

- the card's row in the result index of the frame's `analysis.md`: `Provenance` becomes `locked (<run_id>)` and `Status` becomes `locked` (or `locked (failed check)` when `failed_checks` is present). A card with no row gets one, its other cells say `see card`.

Any cross-analysis or later use of a number locked with a failed check must say the check failed. `draft.py check` stays clean for such a lock when the records keep `locked (failed check)`.

Nothing is pushed. After the records commit succeeds, `lock` creates an annotated git tag `frame/F<NN>-analysis/<unit-slug>/v<N>` (where `N` is the next unused number) on the commit that holds the lock and its records. An older tag is never moved or deleted. A tag failure does not undo or half-undo the lock: it warns on stderr with the command to tag by hand. `lock` then rebuilds `dashboard/views/decision-frames.html` (`frames.py build`) and `dashboard/rstack.html` (`rstack_dashboard.py`); both are gitignored by init so a rebuilt dashboard never blocks a later lock. If `lock` fails with `locked, but not recorded` (rare: the records are checked before the merge), fix the cause and run `python3 <rstack>/skills/analysis-control/scripts/draft.py record <project> analysis/<pillar>/<metric> --run-id <run_id>` (then tag by hand).

3. On the main branch, one analysis at a time: add its page to the frame deck (`frame-mode/playbooks/slides.md`). (`draft.py lock` already rebuilt both dashboard pages; re-run `python3 <rstack>/skills/research-mode/scripts/frames.py build <project>` after editing the deck.)

On a merge conflict in the draft (another lock changed a file this draft also changed), resolve it in the draft, commit, and run `lock` again.

## 5. Discard (only when the user rejects the draft)

```bash
python3 <rstack>/skills/analysis-control/scripts/draft.py discard <project> analysis/<pillar>/<metric> --rejected-by-user --reason "<why>"
```

Refuses without `--rejected-by-user`, with an empty reason, when no such draft is open, when the draft belongs to another unit or is not on its branch, or when the frame's `log.md` is tracked and has uncommitted edits. Commits the draft's work to the draft branch, appends one dated line with the unit, reason and commit sha (`git branch <name> <sha>` brings it back) to `decision-frames/<frame>/log.md` on the main branch (committing only that file if tracked), moves what no commit keeps (ignored files, the review deck) to `<project>.drafts/discarded/`, then removes the worktree and branch `draft/<slug>`. If that commit fails (a merge in progress, a hook), nothing is removed. Touches no other draft, and leaves the main checkout's `analysis/` and `results/` unchanged. Nothing is pushed. Pass `--frame F<NN>-<slug>` only if the draft has no stored frame, `inputs.yaml` frame, or linked card.

## 6. Rerun (a locked result must change)

Open a new draft, change, compare numbers and figures with the main folder, show the user what moved and why, review, lock again. `lock.yaml` records the run it supersedes. The old figures stay in their snapshot and in git. A redrawn figure is not locked until you lock it again.

## 7. `package` (hand off to slides, paper, or supervisor)

1. `python3 <rstack>/skills/analysis-control/scripts/draft.py check <project>` lists locked analyses whose files, raw inputs or result cards changed or are gone since their lock (the user's `Your reading` is not counted), a figure made after the lock, a card that says `locked (<run_id>)` but cites another run than its lock or is not in its lock's cards, a card with a value outside its range, a card that links an analysis that is not locked (or links nothing, a folder, or holds a copy), a `lock.yaml` check that holds an absolute path, and a lock with no row in `decisions.tsv` or in the result index (`draft.py record` writes them). Fix that through a draft, never in the main folder.
2. Confirm every cited card in `analysis.md` has `Provenance: locked (<run_id>)` (zero `draft` rows cited).
3. Confirm every `log.md` caveat tied to a cited card is noted in its `results/<slug>/README.md`.
4. Slides link figures through `results/<slug>/` (`scientific-slides`); nothing is copied.
