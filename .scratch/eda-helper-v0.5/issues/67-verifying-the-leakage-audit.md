# 67: How well the Run plan finds leakage

Type: research
Status: resolved
Blocked by: -
Findings: `research/67-leakage`, `research/67-leakage.md` beside this map.

## The question

D32, from [29](29-predictor-relevance-design.md), tract 7. When does a very good prediction
give us reason to ask when the Predictor became available? What does the Run plan already
catch, what slips past it, and which useful Predictors would we risk losing by removing
every flagged column?

## Method

- Trace the Run plan's existing leakage audit and Decisions. Distinguish its evidence about
  timing and graph direction from a score that only raises suspicion. State which Target
  types reach each check. Exercise the Toolbox's own checks on a throwaway research branch.
- Plant numeric and yes/no Targets. Include a copy, a recoding, a noisy late measurement,
  a useful pre-outcome measurement, pure noise and a leak visible only jointly. Include a
  pair of scenarios with identical values and different times of availability. Check a
  class Target too. Keep outcomes and the times they become available explicit.
- Fit on Training, score on Validation, and leave Confirmation untouched. Use seeds 0 to 19
  at 2,000, 5,000 and 20,000 rows as in D21. Give counts and Wilson intervals for flags and
  misses by scenario, distinguishing an unsupported check from a negative result.
- Compare keeping the flagged column with leaving it out, scoring on fresh rows where
  information only available after the outcome is unavailable at prediction time. Say when
  the two cases cannot be distinguished from values alone. State the extra work per column.

## Done when

The findings give reproducible commands and seeds, denominators, uncertainty, a recommendation
and the open decision. Keep scripts and generated data on the research branch. Bring only the
findings and ticket record to dev. No change to the Toolbox or its policy on leaving columns out.

## Answer

The [findings](../research/67-leakage.md) cover 1,800 synthetic runs plus date, graph
and identifier controls. The score check flagged a useful early reading and its identical
delayed twin equally often. Timing determined whether the value could be used. Both the
weaker late readings and the jointly revealing pair escaped detection. The one-column check
does not score three-class Targets. The possible-child rule also flagged early combinations.

Keep the Decision. A later design can ask when a value first became available and show
which checks actually ran. D32 leaves implementation for a later user decision. The
comparison used a diagnostic fit with a Training-mean fallback for unavailable terms.
Its error rates apply to these synthetic scenarios only.

## Comments

- `research/67/audit.py` on `research/67-leakage` exercised the Run plan's own checks,
  both Decision answers and subsequent Predictor selection. All 20 seeds at each size
  completed. See the findings for the script command, Wilson intervals and scope limits.
- The research branch's commit is `8792635`. Nearby checks and Ruff passed. The standard
  suite's one failure was Git's shell failing to start in the Windows sandbox. The same
  test passed outside the sandbox against its disposable local remote.
