# 19: Weekly control charts grouped by day number, not text

Type: task
Status: open
Blocked by: -

## What to build

From [07's findings](../research/07-memory-at-size.md) (§"Each step"). A pure fix: every
output stays the same, held by the byte check
([D08](../decisions.md#d08---the-byte-check-is-the-gate)).

- **Why it grows.** `suite_control_charts.weekly_chart_of` turns each row's Monday into a text
  label (`mondays_of(...).astype("datetime64[D]").astype(str)`, a `<U28` string, 112 bytes a
  row) and `i_mr_chart_of_means` groups the rows by it (`_subgroups_of`'s `np.unique` with
  `return_inverse`, which sorts and copies the text). describe's `weekly_charts` grows 470
  bytes a row more (10,000 to 40,000 rows), past the standard's 256; explore's
  `distributions`, which charts its Target the same way on the Training rows, grows 246-257.
- **The change.** Group by each row's Monday as a day number (`int64`) and turn only the
  weeks' labels into text, after grouping. ISO dates sort as their day numbers do, so the
  weeks come in the same order with the same labels. A sketch, as
  `research/07/weekly_chart_probe.py` on `research/07-memory-at-size` tries it:

  ```python
  mondays = mondays_of(days[dated].astype(np.int64))
  if len(np.unique(mondays[~np.isnan(numbers)])) < 2:
      return None
  chart = i_mr_chart_of_means(numbers, mondays, rules)
  return replace(chart, subgroups=chart.subgroups.astype("datetime64[D]").astype(str))
  ```

  The probe's chart tables (`chart_table_of`) are equal to today's, and its peak grows 79
  bytes a row more at 250,000 to 500,000 rows, where today's grows 471. Whether the labels
  turn into text in `weekly_chart_of` or `i_mr_chart_of_means` takes them already as text is
  the builder's call; periods' `i_mr_chart_of_means` call passes its own labels and must not
  change.
- **Not a stream.** The chart reads only each week's rows, sum and mean, which could be summed
  chunk by chunk, but chunked sums add in another order and can move a mean in its last
  bit: a result change. Keep the columns whole, as the step does today.
- **The tests.** describe's scaling test holds `weekly_charts` with the other steps: remove
  `GROWS_PAST_THE_BOUND` from
  `test_each_step_s_memory_grows_only_by_a_few_copies_of_its_columns_as_the_rows_grow`.
  explore's `distributions` leaves its exemption list in 20, which needs 20's other fixes
  too.

## Files

- `eda_helper/suite_control_charts.py` (`weekly_chart_of`, and `i_mr_chart_of_means` or
  `_subgroups_of` only as the change needs).
- `tests/toolbox/test_suite_control_charts.py`: a chart whose weeks cross a year's end gives
  the same table as today's.
- `tests/toolbox/test_steps_describe.py`: `weekly_charts` held to the bound.
- `tests/toolbox/test_memory_budget.py`: its docstring's sentence naming describe's
  `weekly_charts` as a finding for 0.5.

## Done when

- describe's scaling test holds every step, `weekly_charts` among them, under 256 bytes a row
  more, run with `tools/run_tests.py scaling` and its numbers cited here.
- The byte check passes against the base: no output moved.
- explore's `distributions` measures under the bound in explore's scaling test (its number
  cited here; 20 takes it off the exemption list).

## Comments
