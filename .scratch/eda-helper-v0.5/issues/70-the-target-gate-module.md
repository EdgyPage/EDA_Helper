# 70: The Target gate's test, one module

Type: task
Status: resolved
Blocked by: 50

## What to build

The part of [51](51-the-target-gate.md) that stands alone, split out by the maintainer on
2026-12-22 so it builds beside the search tickets: `eda_helper/target_gate.py`, which takes a
Target's Training and Validation design and values and returns the decision with D34's evidence:
the measure, the baseline's, the linear fit's and the nearest-neighbour fit's Validation scores,
the copies, how many did at least as well, p, the seed, and whether the check could run and why
not. 51's text and Comments state the statistic, the copies and the cases; the research code is
`gate.py` on `research/27-noise-funnel` (read it with `git show`). The module writes the sentences
D34 asks for, so the Report and the Run summary say them one way.
51 then only calls it before the search, adds the Run file's `rounds` and shows the result.

**No result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): no
Workflow imports the module yet, so every Workflow is byte-equal by construction. The
module is deep: its callers name what they want kept or decided and read a frozen result with
its evidence; the matrices, tables and batches stay inside. Bound its memory by blocks, as
`tests/toolbox/performance.md` asks, and give it a scaling test. Reuse what the Toolbox has
(`shuffle_test`, `intervals.benjamini_hochberg_adjusted`, `collinearity`, `reduction`,
`units`) and no second way to do any of it.

## Files

- A new `eda_helper/target_gate.py`, registered in `tools/toolbox_registry.py`.
- `tests/toolbox/test_target_gate.py`: number, yes/no, many-class, integer, boolean, ordered and
  unordered Targets agree with simple direct calculations; ties count; whole Units move; a noise
  Target is refused and a planted one kept, an interaction-only one by the neighbour fit; the
  check says when it can't run; two fits and no refits; a seeded run repeats; its scaling test.
- The Statistics guide's entry "Target gate" and the rebuilt guide.
- `CONTEXT.md` if a word is new, 51's text (what is left there), and this ticket.

## Done when

- The tests pass and the byte check shows every Workflow byte-equal.
- The beginner reader has read the sentences and the guide entry, and its report is linked here.

## Comments

- 2026-12-22, tests phase: `tests/toolbox/test_target_gate.py` tests one seam, `target_gate.check(target, target_type, *, training_design, training_values, validation_design, validation_values, seed, units=None)` and the frozen `TargetGate` it gives (`target`, `measure`, `baseline`, `linear`, `neighbours`, `copies`, `at_least_as_good`, `p`, `seed`, `why_not`, `ran`, `refused`, `sentences`), plus the guide entry `target-gate`. The expected p comes from `shuffle_test.run` with the Target's name, on scikit-learn models refitted for each copy. The tests also fix two choices the ticket leaves open: `check` scales the design on Training itself, and a check whose Units have fewer than 20 possible orders can't run, since p could then not be expected to reach 0.05.
- 2026-12-22, implement phase: built `eda_helper/target_gate.py`, the guide entry `target-gate`, the glossary word "Target gate" and 51's text. The linear fit is solved through the scaled columns' products (`scipy.linalg.pinvh`), not research 27's pseudo-inverse as long as the Training rows, so its weights stay small. Choices left open: gains that differ by rounding alone (1e-10 of the Target's range, or of 1 for classes) tie; a direction with under 1e-10 of the largest variance is dropped as a repeat; a Target with one Training value can't be checked.
- Scaling evidence (`pytest tests/toolbox/test_target_gate.py --full -m scaling -n 0 -rP`, 3 columns): 50,000 to 100,000 Training rows takes 2.23 times as long (bound 2.5); the traced peak at 250,000 and 500,000 rows is 223 and 241 million bytes, 75 bytes a row more (bound 600); the peak at 24 classes is within 1.5 times that at 12.
- Outside Files: `tests/toolbox/test_public_names.py` imports the new module; `tests/file_seconds.json` holds the new test file's time; `eda_helper/guide.html` is rebuilt.
- 2026-12-22, review fixes. Standards 1: `check` is now `target_gate_of`, in the module, its tests, the guide entry and 51's text; the notes above keep the old name. Standards 2: `_ROUNDING` is `_SCORE_ROUNDING` and used for scores only, the Units' orders are counted in exact whole numbers, and `_in_blocks` is `_scores_in_blocks`. Standards 3: the docstring names each array. Standards 4: scaling tests added for the classes and the design's columns.
- Scaling evidence for the review fixes (the command above, -k "classes or columns or rows", on a machine doing other work): time, 50,000 to 100,000 rows at 3 columns 2.48 times, close to the 2.5 bound; 12 to 24 classes at 30,000 rows 2.33 times; 40 to 80 columns at 30,000 rows 1.35 times.
- Single timings at 20 columns, not a test: 11.7 s at 50,000 rows, 7.6 s at 100,000 and 21.7 s at 200,000, too noisy for a ratio. Past 15 columns the neighbour search compares every pair of rows, so the rows' bound tested at 3 columns doesn't cover a wide design. Noted in 51.
- Standards 6 and 7 hold but are not done: counting the Units' orders beside `_order_drawer`, and `ShuffleTest` carrying its count, both change `eda_helper/shuffle_test.py`, which is outside this ticket's Files. Left for the maintainer.
- Spec (a) 1 and 2, the byte check and the beginner reader, are not done in this phase and are still owed before the ticket closes. Spec (c) 1: the guide entry keeps the wording this ticket asks for, and 51's Comments now say not to export 70 without 51.
- 2026-12-22, wording phase: the beginner reader's report is [reports/70-beginner-reader.md](../reports/70-beginner-reader.md), saved verbatim but for its worktree path, written `<user folder>`. Fixed: the docstring names the `target_type` words (stop 1, in part); the evidence says 0 is perfect and the baseline uses no Predictor (stop 2, in part); it names the gain the shuffles are compared on (stop 4); the Units' reason gives the 20 (stop 5); the guide says what the nearest-neighbour fit predicts for classes and what "similar" means (stop 7); "There is no Predictor to read" (stop 8); the docstrings say copies are shuffles, and "intercept column" (stop 9). Regenerated `eda_helper/guide.html`.
- Not taken from stop 2: "2 is worst" in the printed sentence. The linear fit's chances are clipped class by class and not made to sum to 1, so with three or more classes its score can pass 2. The guide entry's "2 at worst" has the same fault and is left for the user.
- Left for 51, noted there: stops 3 and 6, the Target's unit and the link to the guide entry (stop 2). Left for the user: refusing an unknown `target_type` and a `>>>` example (stop 1), and the two over-claiming sentences.
- 2026-12-22, finish phase: the module is `5507c8e`. The byte check of `8e998b8` against `5507c8e` [passes](../../byte-check/8e998b8-5507c8e.md): 1930 files are the same. That and the beginner reader's report above close Spec (a) 1 and 2. The notes above answer Standards 1 to 4, 6 and 7, and Spec (a) 1 and 2 and (c) 1. They name no Standards 5, and its text isn't in this worktree, so whether it asked for anything is not recorded here.

### Rows for the one-function table

| Whether two simple models show a Target can be predicted, checked before a search | `target_gate.target_gate_of` (0.5's 70) |
| The Target gate's decision and evidence in words | `target_gate.TargetGate.sentences` (0.5's 70) |
