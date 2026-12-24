# 86: No effect is estimated within a Segment the exposure itself changes

Type: task
Status: resolved
Blocked by: -

## What to build

The user, 2026-12-23 ([D39](../decisions.md#d39---five-faults-found-while-planning-06-are-mended-in-05)).
Effects estimates each exposure again within every level of each Grouping or Period column a Node holds
(`steps_effects._segments_of`). The graph is never asked whether that is allowed. If the exposure affects the
column, looking within its levels can make an effect that isn't there.

**Before a Segment's estimate, ask the graph.** Where the Nodes held fixed pass
`graph.is_valid_adjustment` and no longer do with the Segment column's Node added, make no estimate for that
exposure, column and graph. In its place say why, naming the column and the exposure: the exposure comes
before the column in the drawn graph and may change it.

- Decide it for each exposure and graph. The same column can be allowed for one exposure and not another.
- Where the Nodes held fixed don't pass on their own (stand-ins for something not measured), refuse only a
  column whose Node the exposure's Node leads to, or the Target's own Node.
- A column at the exposure's own Node: the graph doesn't say which came first. Keep the estimate and add one
  sentence saying so.
- A refused estimate isn't a test, so it leaves the Benjamini-Hochberg family. The others' adjusted p-values
  can move.
- The confirmation step follows the same rule, and the Run plan says which Segments won't be estimated.
- A **result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)): such estimates go.

## What was measured

At `8b59d26`, 8,000 planted orders. Oven temperature had no effect on scrap. It and humidity, which isn't
measured, both caused rework, and humidity caused scrap:

| Rows | Temperature's estimated effect on scrap | 95% interval |
|---|---|---|
| Every Unit | 0.007 | -0.035 to 0.049 |
| rework = no | -0.41 | -0.47 to -0.36 |
| rework = yes | -0.62 | -0.69 to -0.54 |

Both false effects had p < 0.001 and no warning. `is_valid_adjustment` answers that rework may not be held,
and only tests call it today. It is in `04-effects-that-depend-on-another-node.md` under
`.scratch/eda-helper-v0.6/research/`, on branch `plan/v0.6`.

## Files

- `eda_helper/steps_effects.py`, `effects_models.py`, `graph.py`, `run_plan.py`, `report_effects.py` and
  `report_effects_targets.py`; their tests; `docs/guide/adjustment-sets.md` and `total-effect-model.md`;
  `CHANGES.md`.

## Done when

- Tests: the planted case above gives no Segment estimate and the reason; a column before the exposure is
  estimated as now; one column allowed for one exposure and refused for another; two graphs that disagree;
  a column at the exposure's Node; the Target's Node; the confirmation step.
- The byte check's differences are each a refused Segment, or an adjusted p-value its family moved.
- The beginner reader has read the reason, and its report is linked here.

`CHANGES.md` line:

- **Effects no longer splits an effect by something the cause changes.** Doing so can show an effect that
  isn't there. The Report now says why there is no estimate, such as for temperature within reworked orders
  when temperature can lead to rework.

## Comments

- 2026-12-23, maintainer. The user said to build 82 to 86 in 0.5. Built beside 83: leave `units.py`, the
  Nodes' table and the sentence on Units that hadn't reached the last Node alone.
- A graph the search found gives its effects on Confirmation only: the rule applies there too. Where a
  refused Segment leaves none, the Report says so once and shows no empty table.
- 74's made columns (count, happened, duration) can't be Segments' columns unless a Node names them as
  one: hold that with a test.
- Tests phase. `tests/toolbox/test_steps_effects_segments.py` (new; its seconds measured into
  `tests/file_seconds.json`) pins every "Done when" case through the steps (`run_plan_proposal`, `node_effects`,
  `confirmation`), and `test_report_effects.py`'s two `refused_segment` tests pin the Report. They ask for:
  the reason in the row's `note`, saying "comes before" only where the graph leads from the exposure to the
  column; "came first" in the sentence on the exposure's own Node; the Target's Node refused even where the
  graph draws no path to it (the backdoor check alone allows that one); a reason said once per exposure,
  column and graph, not per level; and 0 `model_fits` for a column every exposure is refused. Five pass
  already, as guards: a column before the exposure, the confirmation step (it estimates no Segment today),
  the made columns (two) and the Report's own checks.
- Implement phase. `graph.why_no_estimate_within` holds the rule and `order_not_drawn_note` the sentence;
  `node_effects_of` (told each Segment's column by `segment_columns`) and the Run plan both ask them. Choices:
  one row per refused column, its `segment` the column's name; a column marked `recorded_before_exposure`
  gets no sentence; a column no Node of a graph holds is estimated as before; the Run plan's lines are
  evidence, not warnings, so its Decision needs no reason. Where the search found every graph, the Report now
  says so instead of that no column was named. The confirmation step still estimates no Segment. Not covered: the
  minimal-set cross-check within an allowed Segment isn't checked against the graph on its own.
- Implement phase, outside Files: `eda_helper/dashboard.html` and `eda_helper/guide.html` regenerated.
- Review fixes phase. Fixed: `run_plan.py`'s names and sentence no longer call this a split (the Split is
  the three parts); `graph.columns_ruled_out` is the one reader of which columns are refused, for the
  estimates and the Run plan; the dict of each Segment's column is `column_of_segment`; the refused rows are
  added in a plain loop; both guide entries say a column at the Target's own Node is refused.
- Review: `CHANGES.md`'s line differs from the one above on purpose, for the same word: "Effects no longer
  estimates an effect within groups the cause can change."
- Review, declined: `segments` and `column_of_segment` stay two arguments. A caller may name a Segment that
  is no column's level (as `node_effects_of`'s own example does), and it then has no column to ask about.
- Review, kept as deliberate departures: a column at the Target's own Node is refused even where the held
  Nodes pass with it, since it may move with the Target; and a column marked `recorded_before_exposure`
  gets no sentence, since that mark already says which came first.
- Review, for the finish phase: the byte check's result and the beginner reader's report are still to be
  linked here. The confirmation step estimates no Segment, so it meets the rule without asking the graph.
- Review fixes phase, outside Files: `eda_helper/dashboard.html` and `eda_helper/guide.html` regenerated.
- Wording phase: the beginner reader's report is [reports/86-beginner-reader.md](../reports/86-beginner-reader.md)
  (its one absolute path written with `<user folder>`). Fixed its small stops: the shared-cause reason starts with
  a capital (part of 2); the Run plan has one sentence per graph (part of 3); the `model_fits` caption no longer
  takes itself back (part of 5); a Segment's missing estimate is labelled "(within reworked)" (6); the guide says
  "leads to the column along the arrows" and "opens a route" (8), and its example says humidity raises scrap (9);
  the total-effect entry's bullet is three, after the model's (10); `effects_models`' docstring sentence is back
  under "The contrast" (12). Left for the user, as they change what a sentence claims or what the Run plan counts:
  1, the rest of 2, 3 and 5, 4, 7, 11 and the over-claiming sentences.
- Wording phase, outside Files: `eda_helper/dashboard.html` and `eda_helper/guide.html` regenerated.
- Test fixes phase: the Run plan's `model_fits` caption again says "estimates within every group", now "of a
  column the graphs allow for any exposure", and its lines fit the standard's length. No test changed. Outside
  Files: `eda_helper/dashboard.html` regenerated.
- Test fixes phase, timing: four scaling tests failed once (Interactions' candidates, the scores at 250,000 rows
  for both Targets, the diagram's layout). No code changed: the ticket's diff touches none of the modules they
  time. Rerun with `--full -n 0`, on a machine still 64% busy with other work, all four passed at their own bounds:
  1.94x and 2.11x (bound 2.5x), and each scores test finished within its limit (94.2 s and 51.4 s), taking 67.4 s
  and 32.9 s with its set-up.
- Test fixes phase, timing again: the diagram's layout failed once under `-n 5` (2.96x, bound 2.5x) and passed 3
  of 3 alone. No code or test changed: `charts_findings.py`, which it times, is not in the ticket's diff. The
  test's job, timed directly at 96 and 192 columns, took 1.99x to 2.30x in six checks, and ran 2.00x the Python
  lines (23,562 to 47,082), so its work grows linearly and the failure was the parallel run's noise.
- Finish phase. The byte check, [d81eb66 against 3db6f7c](../../byte-check/d81eb66-3db6f7c.md): 27 of 2,962 files
  differ. It shows each file's first difference, and every one shown is a result change this ticket asks for or its
  wording. In the effects run, `staff_scheduled`'s six estimates within a Segment are refused (`effects_fits` 7 to 1),
  with their robustness and Test ledger rows; the every-Unit estimates and their p-values stand, and the adjusted
  p-values move as the family goes from 7 tests to 1 (`late`: 0.021 to 0.003). In all seven Workflows the Dashboard
  differs in the Run plan's `model_fits` caption, which is wording and outside the "Done when" line's two kinds.
- For the user: whether this result change moves the Toolbox version, and the beginner reader's stops left above.
