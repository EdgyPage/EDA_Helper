# 69: The four Predictor screens, one module

Type: task
Status: resolved
Blocked by: 50

## What to build

The part of [52](52-screens-as-predictors-stage-options.md) that stands alone, split out by the
maintainer on 2026-12-22 so it builds beside the search tickets: `eda_helper/screens.py`, the four
screens of 52's table (`grid`, `mutual_information`, `relief`, `stability`), each run once on a
Target's Training rows and returning its survivors with its evidence (p-values, scores, selection
shares). 52's text states each test, its copies and its bound; the research code is on
`research/27-noise-funnel` (read it with `git show`; port what holds, don't copy its harness).
Each screen's survivors are VIF-pruned at 10 by `collinearity`'s pruning, and the result keeps the
list before and after. The grid's screen reads the grid's own tests and makes none. A Predictor
is judged whole: a one-hot block counts as one. A Unit key moves whole Units in every shuffle
and every half-sample. Missing values are handled as the search's design handles them.
52 then only offers the lists, removes duplicates and writes the table.

**No result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): no
Workflow imports the module yet, so every Workflow is byte-equal by construction. The
module is deep: its callers name what they want kept or decided and read a frozen result with
its evidence; the matrices, tables and batches stay inside. Bound its memory by blocks, as
`tests/toolbox/performance.md` asks, and give it a scaling test. Reuse what the Toolbox has
(`shuffle_test`, `intervals.benjamini_hochberg_adjusted`, `collinearity`, `reduction`,
`units`) and no second way to do any of it.

## Files

- A new `eda_helper/screens.py`, registered in `tools/toolbox_registry.py`.
- `tests/toolbox/test_screens.py`: 52's tests of the screens (each keeps a planted relation;
  mutual information and ReliefF keep an interaction-only pair alone; each keeps noise at its
  stated rate on seeded noise Targets; a seeded run repeats exactly), and its scaling test.
- The Statistics guide's entries for mutual information, ReliefF and stability selection, and the
  rebuilt guide.
- `CONTEXT.md` if a word is new, 52's text (what is left there), and this ticket.

## Done when

- The tests pass and the byte check shows every Workflow byte-equal.
- The beginner reader has read the guide entries, and its report is linked here.

## Comments

- 2026-12-22, tests phase: `tests/toolbox/test_screens.py` tests the seam `screens.grid(rows, ranking)`, `mutual_information(rows)`, `relief(rows)` and `stability(rows)`, `rows` a `suite_models.ModelRows` (its seed, Units, fills) and `ranking` the grid's `table:tests-ranked`, each giving a frozen `Screen` (`name`, `kept`, `pruned`, `evidence`), and the guide entries `mutual-information`, `relieff` and `stability-selection`. Every test fails at import, as the module is missing; a throwaway port in the scratch folder, since deleted, passed all but the guide's three. What it showed: mutual information's null can't be shared by bin shape where Units move whole; summing a pooled null's cells in another order can break ties with the real score by rounding; and ReliefF never sees a category whose nearest neighbours all share its level (few Predictors, many rows), which the guide entry should say. For the maintainer: 52 states stability's fit for a number and a yes/no Target only, so a Target of three or more classes is untested. Scaling check: `.venv/Scripts/python tools/run_tests.py scaling -n 0 -rP`, at 10,000 to 20,000 rows and 8 to 16 Predictors.
- 2026-12-22, implement phase: built `eda_helper/screens.py`, its registry rows, the three guide entries (sources read first-hand), the rebuilt guide, the glossary's **Predictor screen**, and 52's Files. Choices the ticket left open: stability selection reads a Target of three or more classes one class against the rest, a half choosing a Predictor when any class's fit does (its limit on choices applies to that union); it reads at most a stated sample of 50,000 Training rows, as elastic net does, since the L1 logistic holds its design; a number whose 1st and 99th percentiles are equal is scaled by its whole range in ReliefF; each half is centred on its own means for the lasso; a kept Predictor with one value on the Training rows (every level pooled) is left out of VIF pruning, which refuses it. ReliefF keeps 27's neighbours, so rows of the same Unit may be neighbours; the guide says what that misses. Scaling, 10,000 to 20,000 rows then 8 to 16 Predictors (bound 2.5): mutual information 1.36 and 1.01, ReliefF 1.55 and 1.23, stability 1.11 and 1.16; traced peaks at most 239 MB, most of it `shuffle_test`'s stacks of copies. A yes/no Target's stability at 60,000 rows and 22 Predictors took 41 s.
- 2026-12-22, implement phase, outside Files: `tests/file_seconds.json` holds the new test file's measured time, and `tests/toolbox/test_public_names.py` imports the new module, as it does every one.
- 2026-12-22, review fixes, Standards 1 and 2, Spec (a) 3: the scaling tests now double the rows from 250,000 to 500,000 (4 Predictors), with and without Units, and cover stability's number, yes/no and three-class fits from 25,000 to 50,000 rows, where its sample stops their growth, and past it. The rows tests patch down the copies (99) and pairs of halves (3); the Predictor tests keep them. They found a defect, now fixed: ReliefF held every query row's full ordering, 1.03 GB at 250,000 rows and 2.05 GB at 500,000. Time ratios (bound 2.5), rows: mutual information 2.30 (Units 2.14), ReliefF 1.91 (Units 2.17), stability 1.68, 1.95 and 1.88 below its sample and 1.07 past it; 8 to 16 Predictors at 5,000 rows: 0.96 (Units 2.01), 1.45, then 1.12, 1.13 and 1.26. Traced peaks at 500,000 rows: at most 234 MB, up from 219 MB at 250,000, so about 263 MB at 1,000,000 if that growth stays linear; the rows themselves are the caller's and not counted. Rerun: `.venv/Scripts/python -m pytest tests/toolbox/test_screens.py --full -m scaling -n 0 -rP` (about 10 minutes).
- Review fixes, Standards 3 and smells: the table rows are below; the null's key, ReliefF's scores and the penalty loop read plainly, and `_training_rows_of` holds the Training positions. Declined: `adjusted <= ALPHA` stays beside `kept_in_family`, as the evidence shows the adjusted values and the function gives only the verdicts.
- Review fixes, Spec (a) 1 and 2: left to later phases, since the reader runs after this one and the byte check reads commits.
- Review fixes, Spec (b) 1, declined: `STABILITY_ROWS` stays, as it bounds the memory of a design and its half, which liblinear needs whole, and 50,000 is the Toolbox's usual sample (`search.STAGE_TRAINING_ROWS`, `suite_models.QUANTILE_SAMPLE_ROWS`). For the maintainer: no decision states it, so confirm it before 52 offers the list.
- Review fixes, Spec (b) 2: a three-class Target is now tested, for the planted relation on each screen and for stability's noise rate.
- Review fixes, Spec (c): 52's table says a Unit key gives each Predictor its own null; `Screen.unconverged_fits` counts stability's fits that reached their limit (D29), tested, and the guide entry says so. 52 states the count where it isn't 0.
- 2026-12-22, wording phase: the beginner reader's report is [reports/69-beginner-reader.md](../reports/69-beginner-reader.md) (its user folder written as `<user folder>`). Fixed: stops 1, 4 to 8, 10 to 13 and 16 to 19; of 2, that the example's Target is yes/no; of 9, which fits are counted; of 15, where `ModelRows` comes from; of 20, that `kept` is before VIF pruning; and the glossary's "judges each Predictor whole". The guide is rebuilt. Not added: a `>>>` example for the four functions (15), as most Toolbox modules have none and no Workflow calls these yet. Left for the user, as they change what a sentence claims: the rest of 2, 3, 9 and 20, all of 14, and the five over-claiming sentences.
- 2026-12-22, finish phase: the module is `3a3024e`. The byte check of `8e998b8` against `3a3024e` [passes](../../byte-check/8e998b8-3a3024e.md): 1930 files are the same. That and the beginner reader's report above close Spec (a) 1 and 2.

### Rows for the one-function table

| Recurring task | Its function |
| --- | --- |
| The Predictors the test grid's own tests keep for a Target | `screens.grid` (0.5's 69) |
| The Predictors whose mutual information with a Target beats its shuffled copies | `screens.mutual_information` (0.5's 69) |
| The Predictors whose ReliefF score beats its shuffled copies | `screens.relief` (0.5's 69) |
| The Predictors a lasso keeps choosing on halves of the Training rows | `screens.stability` (0.5's 69) |
| The Predictors a screen judges: the full list without missing indicators | `screens._judged_predictors_of` (0.5's 69) |
| The Predictors VIF pruning drops from a screen's list | `screens._dropped_by_vif` (0.5's 69) |
