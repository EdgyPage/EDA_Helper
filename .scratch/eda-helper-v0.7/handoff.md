# EDA Helper 0.7 handoff · 27 December 2026

**The measuring is done and checked. Nothing of 0.7 is built.** Building starts with [05](issues/05-every-tested-model-has-a-number.md) once 0.6 is
merged into `dev` and CI passes there (D01). 5 of the [map](map.md)'s 29 tickets are resolved: 01, 02, 03, 04 and 28.

Read the [decisions](decisions.md) (D01 to D35) and the [working rules](../../docs/agents/working-rules.md) before any work. What 0.6 left for this version is in
[handoff-notes.md](handoff-notes.md), a different file from this one.

## What 0.7 is for

Explore finds how each Predictor bends the Target, and which rows follow a different rule. New rows go to the model shown to serve them best, and
any tested model can be made again without the Toolbox. The user's own case is a warehouse that runs smoothly until something backs up, and stores
that fail for different reasons.

**The bar (D34, D35):** at least match a naive grid search on fresh rows, preferably exceed it, with less search. Cost is judged by how it grows,
and not by wall time. One limit is absolute: something found in at most 5% of tables where nothing is planted.

## What was found

All on made tables whose true function is known, so 100% caught is the best any model could do. Unless said, 5,000 rows and a signal of 20%.
The maintainer recomputed each headline from the raw results, and ran 03 and 04 again on seeds no one had used.

| | New method | Naive grid | Search |
|---|---|---|---|
| Curves and breaks ([03](issues/03-counting-and-placing-breaks.md)) | right curve 95%, 98.4 caught | 87%, 0.7 less caught (0.2 to 1.5) | 17 to 170 times less CPU |
| Segments ([04](issues/04-finding-segments-that-need-their-own-model.md)) | 98.7 caught | 98.5, the strongest of four grids: a match | about 250 fits, not 70 million |
| Ratios ([28](issues/28-ratios-for-yes-no-targets.md)) | 88.9 caught | 87.9, the strongest of three grids | about 8 fits, not 500 or more |

On most single tables the methods tie. The gain is in the search.

- **Today's Toolbox ([01](issues/01-the-adversarial-set.md)):** a model is picked in 178 of 180 tables with a curve or break, and the right curve drawn in 17. It can't say how many breaks there are or
  where, nor which rows follow another Predictor. With nothing planted it finds something in 22% of yes/no tables and 4% of number ones, and
  proposes bins in 98 of 100. [26](issues/26-alarms-with-nothing-behind-them.md) mends the alarms.
- **Breaks:** test whether a line misses anything, place all breaks together, then try transforms only where something is still missed. One whole
  curve is always the rival. The **takeoff point**, where the relation starts to climb fast, is within 10 percentiles in 91% of tables, and leads in the Report (D30).
- **Segments:** one model caught 55 where rows truly follow different rules. The model's residuals say whether to split, read along every column and never as one average
  (D33), and the breaks and the ordered stores say where. 0.7% of 2,900 tables were split wrongly.
- **Ratios:** offer every form and floor, rank them by likelihood without fitting them, and fit about 10 at most. [02](issues/02-ratios-and-the-order-of-steps.md)'s first list fell short on yes/no Targets, and 28's
  replaces it. Make ratios from raw columns, before any transform.

## What is not known yet

- **The pieces were never run together,** nor inside the Toolbox. That is [19](issues/19-the-adversarial-set-again.md)'s. No whole explore search was run with the new ratios.
- For ratios with a yes in 10% of rows, a match with the strongest grid isn't shown (+0.8, -0.5 to 2.0).
- Not run: missing values, columns that go closely together, over 10,000 rows, several classes, a break whose place differs by store.
- **It can't see past the data.** A break beyond the range seen isn't found, and the takeoff point moves with the range.
- **An average over a varying number of rows fakes a break** (40 of 40) unless that number is offered as a column (1 of 100).
- A Segment needs about 400 rows, or 800 where the split is hidden behind another column. A small store needs about 8 to be placed.
- A bend inside one kind of store got a part too many in 17 of 40 tables.

## What is next, in order

1. **0.6 finishes.** Open on 27 December at 07:13: 27, 30, 35, 37, 38, 41 and 46. 05 changes the names 0.6's scripts use, so it waits for 27.
2. **The user pushes `dev`,** then CI is read. `dev` was 239 commits ahead of GitHub, so CI has seen none of that work.
3. **Merge `plan/v0.7` into `dev`,** on the user's word. It holds this folder, the generator, `tools/side_by_side.py` and its entry in `ALLOWED`, which the user approved.
4. **Build:** 05 first, then 12 and 26, then 06, and on by the map. Set the waves against `dev` as it then stands: two or three explore tickets at once at most, and none that share a file.
   03's two mends and 04's floor for small stores were found after their results, so 10 and 14 measure them on fresh seeds.
5. **After the main build** (D02): 21 to 25, 27 and 29 are research, and the user decides each.

## Where things are

| What | Where |
|---|---|
| This plan | branch `plan/v0.7`, worktree `.claude/worktrees/v07-plan`. Local, never pushed |
| The generator | `tests/toolbox/adversarial_studies.py`: 37 plans, each with its truth |
| Running measurements | `tools/side_by_side.py` (D32). It never ships |
| 03's procedure | `git show research/v07-03-breaks:.scratch/eda-helper-v0.7/research/03-scripts/shapes.py` |
| 04's procedure | `research/v07-04-segments`, `04-scripts/segments.py` in the same folder |
| 28's rule | `research/v07-28-yes-no-ratios`, `28-scripts/rule.py` in the same folder |
| 01's harness, 02's scripts | `research/v07-01-adversarial-set`, `research/v07-02-ratios` |
| Codex's joint search | `research/v07-joint-search`. 04 builds on it |

- **Keep those branches and worktrees.** They are local, never merged, and the only copy of the scripts, which break the repo's style rules and so stay out of `plan/v0.7`.
- **Codex's files were staged and not committed** when this was written. Check that they are before anything touches that worktree.
- Raw results are in the session's `<scratchpad>` and, for 01, untracked in its worktree. They may be cleared. The scripts and seeds make them again.
- Seeds used: 01 2027; 02 202; 03 30 and 303; 04 40 and 404; 28 28 to 30 and 2828; the maintainer's checks 909 and 919. A new test takes others.

## Waiting on the user

- Pushing `dev`, once 0.6 is done.
- The word to merge `plan/v0.7` into `dev`, and to start building.
- About how often the failures they care about happen. The tests used half and 10% of rows. Much rarer needs a test of its own before 19.
- Whether near ties on Validation should go to the simpler model. 28 found that it would help, but it changes every search.

## How the user wants to work

- 0.6's session has priority on this machine: at most 2 processes a ticket, at the lowest priority, until they say otherwise.
- No naive grid searches (D29). Rules are written and committed before a main run, and a missed mark is never reworded into a pass.
- Plain words, short answers, and the figures checked before they are reported.
