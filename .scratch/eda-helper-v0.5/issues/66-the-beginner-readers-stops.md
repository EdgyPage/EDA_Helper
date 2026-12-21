# 66: The beginner readers' wording stops

Type: task
Status: open
Blocked by: 28

## What to build

[D30](../decisions.md#d30---no-cap-on-run-times-the-version-is-050). Apply the stops the
beginner readers left open, then show the user every changed sentence to review:
[03](../reports/03-beginner-reader.md), [08](../reports/08-beginner-reader.md),
[09](../reports/09-beginner-reader.md), [10](../reports/10-beginner-reader.md),
[11](../reports/11-beginner-reader.md) and 28's (in its ticket). Two are decided:

- A first explore run's estimate says plainly which steps it counts: "this counts 3 of 9
  steps; the model steps aren't estimated yet".
- An Experiment Report's index lists its checks before its effects.

## Files

The writers of the sentences each stop names (`run_summary.py`, `run_plan.py`,
`report_run.py`, the Report index's order, `segments.py`'s refusal), their tests, and this
ticket with a table of each changed sentence, before and after. For 50's remaining stops
include `eda_helper/shuffle_test.py`, `tests/toolbox/test_shuffle_test.py`,
`docs/guide/shuffle-test.md` and the rebuilt guide.

## Done when

- Each stop is applied or answered in this ticket; the beginner reader reads the result and its
  report is linked; the user has reviewed the table.

## Comments
- 2026-12-21, maintainer, first-hand source check for 50. [Phipson and Smyth](https://arxiv.org/pdf/1603.05766),
  sections 5 and 6.2, distinguish sampling without replacement from the valid, potentially
  conservative plus-one calculation with replacement. State the bound under exchangeability,
  count ties and avoid promising an exact percentage. The [permutation test article](https://en.wikipedia.org/wiki/Permutation_test),
  Method and Limitations, explains the exchangeability assumption. [Benjamini and Hochberg](https://www.dcscience.net/Benjamini-Hochberg-1995-FDR.pdf),
  p. 293, procedure (1) and Theorem 1, give the step-up rule and its independence condition.
  The smallest BH threshold must be attainable for a lone discovery, but several discoveries
  can pass together even if none meets that first threshold. Correct the guide's claim about
  this, keep the raw test's rate separate from a screen's adjustment, then mark the source
  check complete and regenerate the guide. Include these changes in the user's wording table.
- 2026-12-20, maintainer: 50's open wording joins this ticket: its beginner reader's stops 10 to 12 and the five sentences it said claim too much ([its report](../reports/50-beginner-reader.md)).
