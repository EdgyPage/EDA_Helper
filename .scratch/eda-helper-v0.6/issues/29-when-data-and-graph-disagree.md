# 29: Where the data and the graph disagree, effects asks

Type: task
Status: resolved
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
- **2026-12-25, maintainer's hand: which estimate to use (stops 1 and 2).** One rule, in the same words beside the estimate,
  beside the question and in the guide: use the graph's estimate, and give the other beside it, until the question is answered.
  The one exception is where the times leave neither usable: they run against an arrow, or they put a column that the graph's
  estimate holds fixed after the exposure (causal-graph-6 in the tests, whose text had the same fault as stop 2). The question
  then says so, with how many Units, and so does every other question on that estimate. The questions' table gains `node` and
  `beside_estimate`, the words the Effect estimation page and the overview repeat.
- **2026-12-25, the rest.** Stop 4: ticket 28's question is gone from the find's claim (`effects_models.py`); the questions'
  table asks it, with what to draw for each answer. Rounding: `estimate_text` and `difference_text`. Names: `units_by_order` and
  `decimals_for` are public, `ITEMS_SHOWN` and `_rest_of_items_html` replace `PAIRS_SHOWN` and `_rest_html`.
- **2026-12-25, tests corrected.** The question's words for an arrow, key or attachment; the figure's decimals (1.98, not 1.978);
  28's `test_a_question_about_the_graph_says_what_to_do_with_the_answer` moved to the questions' tests, since the question did.
- **2026-12-25, edits outside Files.** `effects_models.py`, `report_effects_dependences.py`, `report_effects_findings.py`,
  `report_effects_targets.py`, `test_effect_dependence.py`, and `guide.html` regenerated.
- **2026-12-25, sentences changed for a reader:**

  | Where | Before | After |
  |---|---|---|
  | Beside each estimate, and the overview | each estimate under it rests on a graph the data disagree with: read it as a check of the graph. | 1 open question about causal-graph-4, given in full under "Questions about causal-graph-4" on the Graph checks page: Is an arrow missing? With moisture held fixed as well as grade and speed, the change is 1.52 (...). ... Until you answer, use causal-graph-4's estimate, the first, and give the second beside it. |
  | The same, with no question open | (as above) | No question is open about it: use it, and say beside it that the data contradict its graph. |
  | Under a contradicted graph's name | (as above) | Where a question about an estimate is open, the Effect estimation page says beside it which one to use until you answer. Where none is, use the estimate, and say beside it that the data contradict its graph. |
  | Question, second estimate outside | Until you answer, give both, causal-graph-4's first, and act on neither alone. | Until you answer, use causal-graph-4's estimate, the first, and give the second beside it. |
  | Question, times against an arrow | Until you answer, use causal-graph-5's estimate, and give this question beside it. | Until you answer the question about wrap, neither causal-graph-5's estimate nor a second one can be relied on: the times run against the arrow for 3,976 of the 3,976 Units with both times. |
  | Question, modifier with no path | was found to differ by grade, but causal-graph-2 draws no path | was found to differ by grade: the change with grade = B minus the change with grade = A is 1.02 (95% interval 0.92 to 1.11). But causal-graph-2 draws no path |
  | The same, what to draw | (in the find's claim only) | If it acts on scrap itself, draw an arrow from "buyer" to "inspection" in the next version of the graph. If it goes with something else that does, add that as a Node, even one that can't be measured. |
  | Question, no arrow | but the two stay related in the data. | but the two stay related in the Validation part: strength 0.3931 on a scale from 0 to 1 (95% interval 0.3388 to 0.4448). |
  | Question, second estimate inside | is inside the first's interval, so the answer changes little here. | is less than 0.01 from the first, inside the first's interval. Each is one figure for every Unit: groups of Units can still differ. |
  | Question, second estimate outside | is outside the first's interval | is 0.46 below the first, outside the first's interval |
  | Question, which Units | the change in scrap with temperature ... is 1.978 | on the Training and Validation parts, the change in scrap with temperature ... is 1.98 |
  | Question, times | wrap came before temperature for none of the 3,976 Units with both times, and may have come after it | wrap came after temperature for 3,976 of the 3,976 Units with both times |
  | Times against an arrow | Is the arrow, the key or the attachment wrong? | Is the arrow drawn the wrong way round, are rows matched to the wrong Unit by their key, or is a dataset attached to the wrong Node? |
  | "Not contradicted" | The number of pairs tried under this graph is 4, and the Effect estimation page gives what they showed. | A separate check asked whether an effect depends on another column, so a graph this one doesn't contradict can still be asked about. The number of pairs tried under this graph is 4, and the number found to depend is 1: the Effect estimation page gives each. |
  | A contradicted pair with no question | (nothing) | The link between "supplier" and "packing" has no question, since neither is the Target's Node, or the Node of an exposure estimated here. The link can still change which columns an estimate should hold fixed, so check that part of the graph too. |
  | Why a relation alone is no reason | where two other things both changed it, holding it fixed can create bias. | The same, then an example: rush orders and poor material that both get more rechecks. |
  | The table's caption | No row means nothing here disagreed. | A graph with no row can still be contradicted: a link between two Nodes that are neither the Target's nor an estimated exposure's gets no row, and the graph checks' own table lists it. |

- **2026-12-25, checks.** `tools/run_tests.py near 9787d9c4`: every test passed but the two style checks of this phase's own
  code (`test_one_way.py`, `test_standard.py`), fixed since, with the tests near that fix passing. The beginner reader wasn't
  run again on the new words.

- 2026-12-25, maintainer. The [byte check](../../byte-check/9787d9c4-c7ca19ed.md) finds 6 of 3,022 files different, all of
  the effects run and each by the new questions table. The example's graph fits its data, so it asks nothing. The wider
  exception, a column held fixed that came after the exposure, stays: it is the same fault.
