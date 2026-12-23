# 54: kNN refused by the shuffle test, not by the contrast

Type: task
Status: resolved
Blocked by: 30, 50

## What to build

[D25](../decisions.md#d25---a-funnel-that-only-removes-and-a-shuffle-test-for-noise) names
kNN's refusal among the shuffle test's callers; [30](30-knn-reduced-or-refused-by-its-geometry.md)'s
Comment moves its refusal onto it. Within 30's **result change**
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): this ticket introduces
kNN's refusal. List the differences in the byte check and extend 30's `CHANGES.md` line.

After comparing the lists in 30, refuse kNN on a Target where its neighbour table, on the space kNN
would read (as is or reduced), doesn't predict the Validation rows better than 95 of 99
seeded shuffles of the Training Target. One call of 50's module: the table is found once
and re-averaged for each copy, no refit. The relative contrast is still measured and
reported on the Model card, no longer a gate. The refusal's sentence gives p, B and the seed.

What 27 measured, with kNN at 25 neighbours on the full design (the gate's kNN stand-in
alone; 1,820 samples, 20 seeds at 2k, 5k and 20k rows):

- On five pure-noise Targets, kNN alone kept 57/1,100 = 0.052: the test's stated rate.
- It keeps the interaction-only scenario `e_clear` in 60 of 60, where a linear fit keeps 1.
- Cost: one neighbour search, then 99 re-averagings.

Where the gate (51) has refused the Target, kNN is not fitted at all, and this test does
not run.

## Files

- `eda_helper/steps_explore_models.py` (kNN's refusal) and `eda_helper/shuffle_test.py`
  (its caller).
- `tests/toolbox/test_steps_explore_search.py`: kNN is refused on a seeded noise Target and
  kept on a planted relation that only a neighbourhood sees.
- 30's `CHANGES.md` line and Model card wording, and this ticket.

## Done when

- The tests pass; the byte check's differences are in kNN's refusals only, listed here.
- The beginner reader has read the refusal's wording, and its report is linked here.
- Maintainer. Once every caller of `shuffle_test.py` exists, check which thresholds they
  pass. If all use `ALPHA`, drop the wording of `ShuffleTest.sentence` for a threshold that
  is not finite, does not print exactly or is finer than 0.1%, with its test cases. Move the
  explanation of ties and rounding, which every result repeats, to
  `docs/guide/shuffle-test.md`.

- 2026-12-23, maintainer, from 72. A swap of whole Units can't see a relation inside Units, so with
  a Unit key kNN is refused only where both kinds of shuffle fail, as the Target gate does
  (`shuffle_test.run`'s shuffle within Units), on the same bounded sample of rows. Share the
  gate's code for this and don't write it a second time. Its sentence gives the same error rates.

- 2026-12-23, maintainer, from 30's reader ([its report](../reports/30-beginner-reader.md)), since this
  ticket edits the same card: put this model's own result before the rule and the version note
  (stop 4), give the loss's measure and starting value (5), say what one contrast number is and
  that no value is good or bad by itself (9), say when "every Predictor" leaves out the rote
  features the search turned off (3), say class balancing only where it ran (12), and soften the
  card's two over-claims. In `CHANGES.md` say how wide is wide, that the count is an estimate, and
  that kNN's scores can move a little from 0.4's on every column, where rows tie on distance.
- Built beside 73, which owns the Report's search section, the Run plan, the Run file,
  `rules.json` and `docs/guide/guided-search.md`.
- 2026-12-23, tests phase: `tests/toolbox/test_steps_explore_search.py`'s sections "kNN refused
  where its nearest rows predict no better than on shuffled Targets" and "What a kNN card says of
  its list and its distances" test the models step (`steps_explore_models.models`), its leaderboard
  and the Model card's page. They pin: a refused kNN is a plain fit with a `refusal` and no rank,
  as for missing chances, never tried in the halving and left out by Confirmation; its card keeps
  `neighbour_space`; the test also runs with `rounds` "off", where the noise studies need it; the
  refusal gives two p-values, "99", "seed 41", both kinds of shuffle, "1 Target in 10" and, on a
  sample, the gate's "200 of the 500 Training rows"; the card's words "median miss", both losses,
  "rote features", "good or bad by itself", and "class balancing added" only where it ran.
  Three cases pass already, as guards: kNN kept on a product of two columns and on a relation
  inside Units, and no second test for a Target the gate refused. For the builder to settle,
  untested: "kNN is not fitted at all" there is read as the search's fits, since the gate's own
  sentence promises the plain fits; what a pinned kNN and `suite.search` "off" do; the reworded
  `CHANGES.md` line. The reason's measure and starting loss are written in `search.py`, and the
  gate's shared code is in `target_gate.py`, both outside Files. `ShuffleTest.sentence`'s clean-up
  waits until permutation importance calls the module.
- 2026-12-23, implement phase: kNN is checked once, after the halving's draw and before its fits,
  on the list its stage chose (`_neighbour_check_of`), through the gate's own code:
  `target_gate_of` takes a `check`, and `NeighbourCheck` reads the nearest rows alone. Left open
  and settled: a pinned kNN is never refused, as the gate leaves pins alone; `suite.search` "off"
  makes no check; a refusal covers every plain kNN fit of the Target; where no shuffle can run,
  kNN is kept. Every other model's candidates are drawn as before. Edits outside Files, which the
  Comments above ask for: `target_gate.py` (the shared code), `search.py` (a reason names its
  loss and gives both values, for the stand-ins' reasons too) and `report_explore_cards.py` (the
  card's wording). So the byte check also differs in those words. `shuffle_test.py` needed no
  edit. Not done, outside Files: `report_explore_models.py`'s opening says the comparison leaves
  out only "fits with missing predicted chances" where `refusals` holds any, so it is untrue of a
  refused kNN; `docs/guide/k-nearest-neighbours.md` doesn't mention the refusal.
- 2026-12-23, review-fix phase, fixed. The type variable and both class hierarchies are gone:
  `target_gate_of` takes `neighbours_alone` and gives a `TargetGate` either way, whose
  `neighbour_refusal` is kNN's sentence (this replaces the implement phase's `check` and
  `NeighbourCheck`). `_check_on_samples` is `_shuffle_check_of`, the two `kept` names say what they
  hold, the search keeps kNN's reason in `neighbour_refusals` so `refusals` is only ever by fit,
  and the unpicked list and the sum from 0 in `target_gate.py` are written plainly.
- 2026-12-23, kNN's check's cost, traced and timed on number columns with 10,000 Validation rows
  (`test_knn_s_check_scales_with_its_columns_and_stops_growing_past_the_sample`): 40 to 80 columns
  at 20,000 Training rows took 1.35 times as long on every column and 1.37 on the principal
  components (bound 2.5), and the peak stays flat from 30,000 to 60,000 Training rows, both past
  the 25,000 the check reads. Its width is the kNN fit's own. Run it with
  `pytest tests/toolbox/test_steps_explore_search.py --full -m scaling -n 0 -rP -k knn_s_check`.
- 2026-12-23, Rows for the one-function table:
  | Whether a row's nearest rows show a Target can be predicted, in the space kNN reads, checked before kNN's settings are searched | `target_gate.target_gate_of(neighbours_alone=True)` (0.5's 54) |
  | Why kNN is refused for a Target, in words | `target_gate.TargetGate.neighbour_refusal` (0.5's 54) |
- 2026-12-23, review findings declined or left. `report_explore_models.py`'s opening and
  `docs/guide/k-nearest-neighbours.md`: both hold, but both files are outside Files, so they go to
  the maintainer, to fix before the merge. `rounds` "off" still checks kNN: the tests phase pinned
  it, and the Run file's help and `guided-search.md`, which say "off" skips the check, are 73's;
  whether "off" should also skip kNN's is the user's to say. The plain kNN fits of a Target the
  gate refused stay, since the gate's sentence promises them. A pinned kNN and `suite.search`
  "off" stay unchecked, as recorded above. The byte check's list and the reader's report are the
  finish phase's; `ShuffleTest.sentence`'s clean-up waits for permutation importance.
- 2026-12-23, wording phase: the beginner reader's report is
  [reports/54-beginner-reader.md](../reports/54-beginner-reader.md). Fixed: a gain below 0 is said
  to be worse than the baseline (stop 1, in part); the card's distance measures are named where
  neither is a reason to leave the model out (3, in part); "also passes" is "passes this check"
  (4, in part); the pin is given as it is typed (5, in part); the median absolute error is also
  called the median miss (8, in part); a lower loss is said to be a higher AUC (9); the rote
  features have an example and "every Predictor" means every one but those (10); the intrinsic
  dimension is called an estimate (12); the change note's two unclear phrases (13). The gate's own
  sentences share the wording of 1, 4 and 8, in `target_gate.py`, and `search.py` holds 9, both
  outside Files. Left, for the user or the maintainer: 2, 6, 7, 11, 14, the rest of 1, 3, 4, 5 and
  8, and the three sentences the reader says claim too much.
- 2026-12-23, finish phase, the byte check:
  [ecfe20d against 708afa5](../../byte-check/ecfe20d-708afa5.md), 28 of 3,002 files differ, all
  in explore's searched run. The other Workflows and explore's unsearched run are byte-equal.
  The result file shows each file's first difference only, and each one shown is wording: a list's
  reason names its loss and gives both values (Model cards and the models and search profiles of
  `late` and `order_value`), and the gate's sentences explain a gain below 0 and the median miss
  (`library.html`, `model_selection.html`). No table or file of candidates, scores or ranks
  differs, so no kNN was refused in these runs: they show nothing else moved, and only the tests
  show a refusal. "Done when" expected differences in kNN's refusals only; the wording ones come
  from 30's reader's stops, which the Comments above gave this ticket.
- 2026-12-23, finish phase: no test was run here; the workflow's suite passed before this phase.
  Still open for the maintainer: "Done when"'s third point, since permutation importance doesn't
  call `shuffle_test.py` yet, and the two files outside Files named above.

- 2026-12-23, maintainer, at the merge. `rounds: off` now skips kNN's check too, since D25 has `off`
  mean one pass with nothing removed. The guide entry on kNN and the leaderboard's opening say a
  model can be refused. The `ShuffleTest.sentence` clean-up moves to 66.
