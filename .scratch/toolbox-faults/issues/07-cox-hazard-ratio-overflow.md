# 07: A Cox hazard ratio too large to write

Type: task
Status: resolved
Blocked by: -

## What happened

A smoke run of 0.5 ticket 02's every-model profile, at 1,479 Raw orders, stopped while it wrote
explore's Report. A Cox card's coefficient interval reached past about 709, so e to its power,
the hazard ratio, overflowed: numpy's "overflow encountered in exp" warning, an error under
the suite, came from `report_explore_cards._cox_formula_html`. On a small sample a term few
Units have can get a coefficient that large.

## The task

The card shows a hazard ratio too large to write as endless, as the Report's tables show any
infinite number, with a sentence that says why, and writes no warning. A fast test holds it.

## Answer

- `report_explore_cards._cox_formula_html` takes the hazard ratios with numpy's overflow
  ignored, so a ratio past the largest float is infinite and its cell reads "endless", and adds
  a sentence when one does: "A hazard ratio shown as endless is too large to write: its
  coefficient is above about 709, and e to that power is past the largest number the table can
  hold. A coefficient that large means the data hardly pin the term down, often because few
  Units are at that level. Read the term as unmeasured, not as a huge effect, and consider
  leaving it out of the Predictors."
- The Spec review found the same overflow in `survival._one_term_cox`, whose `math.exp` would
  raise. `survival.ratio_of` now gives endless past `LARGEST_LOG_RATIO`, `log` of the largest
  float.
- Tests: `test_a_cox_hazard_ratio_too_large_to_write_reads_as_endless` (every warning an error;
  a finite fit gets no sentence) failed, then passed; `test_a_hazard_ratio_too_large_for_a_float_is_endless`.

## Comments

- Standards review: no hard violation; taken: `hazard_ratios` named for what it holds, a
  finite case in the test. Spec review: taken: the test holds "writes no warning" itself, and
  the one-term Cox's `math.exp` overflow fixed too. A coefficient below about -745 gives 0
  without a warning, which is right.
- Beginner reader ([report](../reports/07-beginner-reader.md)): taken but "pooling the level".
