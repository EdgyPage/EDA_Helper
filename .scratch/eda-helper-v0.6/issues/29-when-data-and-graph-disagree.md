# 29: Where the data and the graph disagree, effects asks

Type: task
Status: open
Blocked by: 28

## What to build

[D03](../decisions.md#d03---the-graph-is-a-guideline-and-timestamps-are-true) and
[D18](../decisions.md#d18---effects-tests-every-pair-the-timing-allows-and-leads-with-the-users-graph).

- Build 04's table "When the data contradicts the graph". The graph's estimate stays first. Beside it, the one that also
  holds the column in question, where the timing allows it, and one plain question.
- A modifier with no path to the Target, a relation with no arrow, and times that run against an arrow are each reported
  this way.
- Don't adjust for a column only because the data relates it: that can create bias. The Report says so.
- "Not contradicted" says what was looked for: straight-line links, and pairs where 28 tested them.
- Nothing edits the graph, or proposes an edit.

## Files

`steps_effects.py`, `graph_data.py`, `report_effects_checks.py`, `report_effects_read.py`, tests, the guide, `CHANGES.md`.

## Done when

- Tests: each row of the table on a planted case; a graph that fits its data asks nothing.
- The beginner reader can say which estimate to use while a question is open.

## Comments

- **Tests phase.** The seam is one new table of `node_effects`, `steps_effects.GRAPH_QUESTIONS_ID` with the Target after it,
  a row for each question: `graph`, `exposure`, `column` (the one in question), `question`, `sentence`, the graph's `estimate`,
  `low` and `high`, the same three ending `_with_column` with `held_fixed_with_column`, `depends_on_answer`, and `note`, why no
  second estimate was made. `tests/toolbox/test_steps_effects_questions.py` plants each row of 04's table under its own graph,
  beside one that fits. The Report's words, in its section on the checks: five tests in `test_report_effects.py`. "Not
  contradicted" in `graph_data.graph_check`: `test_graph_data.py`. The questions file has one test that passes already: it checks the planted Study.
- **Tests phase, choices.** The two estimates disagree where the second is outside the graph's interval. The
  "neither leads" row is read as words, "depends on the answer": the graph's estimate still comes first, as this ticket says.
  28's claim already asks a like question of a modifier with no path, in `effects_models.py`, which is outside Files.
- **Tests phase, routine edit outside Files.** `tests/file_seconds.json` measured for the new test file.
- **Implement phase.** `node_effects` adds the questions' table, and the Report lists each question under its graph's check.
  Choices: the second estimate is the one the graph would give were an arrow drawn from the Node in question to the Target
  (so all of that Node's columns are held), made in memory and never written, over the graph's own contrast, with no p-value
  or Test ledger entry. One question for each Node (or modifier) and exposure, only beside an estimate that was made. Pairs
  that involve neither the exposure nor the Target stay in the check's own list. The step's saved sentence is unchanged
  (`test_steps_effects.py` pins it), so the Report adds what was looked for. `steps_effects.py` imports `_units_by_order`
  from `effects_models.py`, which is outside Files: it could lose its underscore there.
- **Implement phase, routine edit outside Files.** `eda_helper/guide.html` regenerated for the entry on the graph check.
- **Review fixes.** Fixed: times that run against an arrow into the Target are asked about, for the exposure and any other
  column, from the Unit table's own count for each arrow (Spec a1); "Did the exposure change it?" now rests on the timing alone,
  not on the graph's estimate already holding the column (Spec c1); the unclear names; the reason for no second estimate is
  made in one place; inside `steps_effects.py` one function decides whether times run against an arrow. Two tests planted for
  the first two, and two for cost. Cost: `test_time_scales_as_the_questions_double`, 20 to 40 questions on 5,000 Units, 1.98 times
  (bound 2.5); `test_the_memory_peak_stays_flat_as_the_questions_double`, 0.30 to 0.34 MiB. Rerun with
  `pytest tests/toolbox/test_steps_effects_questions.py --full -n 0 -rP -k "double"`.
- **Review finding left for the maintainer: `estimate_text`.** The finding holds: a question says 1.528 where the claim says
  1.53. The tests phase's `test_each_question_is_shown_with_the_graph_s_estimate_first` looks for the estimate as `number_text`
  writes it (1.528), so calling `estimate_text` fails it, and a builder may not change that test.
- **Review findings declined.** The timing test shared with `effects_models.py`, a public `units_by_order`, and names for
  `PAIRS_SHOWN` and `_rest_html` (`report_effects_dependences.py`) that aren't about pairs: each edits a file outside Files.
  `_written_cells`: the effects Report's modules already share it by that name. The arguments that travel together: a class to
  hold them would be one more thing to learn for three short functions. The beginner reader's report (Spec a2) isn't this
  phase's: it is still to be run and linked before the ticket closes.
- **Review fixes, routine edit outside Files.** `tests/file_seconds.json` measured again for the questions' test file.
- **Wording phase.** The beginner reader's report is [reports/29-beginner-reader.md](../reports/29-beginner-reader.md)
  (its absolute path written as `<user folder>`). Fixed: the question names what the first estimate holds, in place of
  "too" (stop 9); "the part of the change that goes through" the column (2); "for none of the Units" in place of "only 0 of"
  (7); "where two other things both changed it" (8); "Questions about" each graph as the heading, title and caption, and "the
  data relates" (12); the guide's list, with the key and the attachment explained there (5, 13). Left for the user, since each
  changes what is claimed or the advice: stops 1, 3, 4, 6 and 11, the rest of 2, an example for 8, and the four sentences that
  claim more than their numbers. Stop 5's question itself is pinned by the tests phase, and stop 10 is already the
  maintainer's.
- **Wording phase, routine edit outside Files.** `eda_helper/guide.html` regenerated for the entry on the graph check.
- **Fix phase.** The two ruff breaks are fixed, with no wording changed. Left:
  `test_report_explore.py::test_learning_curves_show_both_defaults_and_the_named_extra_with_their_readings` fails the same way
  at this ticket's base commit (9787d9c4), so it isn't this ticket's: the best model there is now `quantile_median (full)`,
  where the test expects `ols (full)`. The test is outside Files.
