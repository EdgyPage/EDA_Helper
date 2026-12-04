# Beginner reader: cleanup sweep 2 and the fix wave

The beginner reader (`.claude/agents/beginner-reader.md`, Opus) read the user-facing wording
changed in cleanup sweep 2 (`d922640`..`2536f5a`) and in the fix wave (its working tree before
commit): Report sentences, refusals, guide entries, step titles, the notebook comment. Advisory
only. "Fixed" or "Answered" after each stop is the fix wave's reply.

## Five costliest stops

1. **Stuck: the Confirmation verdict contradicts itself** (`steps_effects.py`, the agreement
   sentence). "The estimate here falls inside the earlier 95% interval, with the opposite sign:
   the two parts don't agree on its direction" contradicts its own first half, and "the two
   parts agree" claims more than an estimate inside an interval shows. **Fixed:** inside the
   interval reads "consistent with it"; the sign is spoken of only outside it.
2. **Stuck: prepare's transform step title** (`workflows.py`): "judged on the column's own
   spread alone" sends a Green Belt looking for a variance rule; the step judges skew.
   **Fixed:** "judged on each column's own shape (its skew), never on a Target".
3. **Stuck: the block-permutation example** (`docs/guide/block-permutation-test.md`, and
   `held-out-year-test.md`): three parentheticals in one quoted sentence, then "cost", a word
   the quote never used. **Not changed in this wave:** the entry is from sweep 2's guide pass
   and its quote is the Report's own sentence; listed for ticket 54's read of the rendered
   Reports.
4. **Reread twice: the Run plan captions** (`run_plan.py`): "a Target alone" and 6 to 7
   clauses in one caption. **Fixed:** "a Target's own section, with no Grouping column".
5. **Reread: a guide entry for a chart never drawn** (`docs/guide/xbar-s-chart.md`): "Drawn,"
   reads as a typo. **Fixed:** "When drawn,".

## Other stops

- `split.py`: "past the rule's most of 0.05"; `steps_prepare.py`: "the draw nearest it was
  kept, where ...". **Fixed:** "above the rule's limit of"; "was kept. It misses the rule
  because ...".
- `steps_effects.py`: "so they neither contradict it nor fail to" (a double negative).
  **Fixed:** "so the data can't say whether the graph fits".
- `workflows.py`: "Test the Periods: the timeline's against shuffled weeks". Left: sweep 1's
  title, read in the notebooks as it is; a moment, not a stop.
- Guide intervals in points ("95% CI 2 to 10.4"): **Fixed** to one decimal in both entries.
- `docs/guide/calibration-curve.md`: weighted or counted once? **Answered** in the entry: the
  scores table's bins are weighted; the Report's chart counts each row once.
- `steps_explore.py`: "{A and B} holds no row of the Confirmation part, such as a month it
  doesn't hold". **Fixed:** "These Segments hold no row of the Confirmation part (such as a
  month it doesn't cover), so they aren't scored there".
- "the real mix" undefined. **Fixed:** "the mix of strata in all the data".
- `docs/guide/e-value.md` "go with ... times as strongly": not changed (sweep 1's entry, its
  source's wording).
- Refusals: a weight "at least 0" in `intervals.py`, then 0 refused in `segments.py`.
  **Answered:** the two check different measures (a zero-weight row can be scored, not be a
  Segment's only weight); left for ticket 54 to see whether a real Split ever gives 0.
- `report_explore.py`: "disagree at the 5% level, so read both". **Fixed:** "so read this
  Predictor's result with care".
- `notebooks.py`: "the notebook's folder doesn't change". **Fixed:** "Python keeps working
  from this notebook's folder" (and the README's two copies).
- "something unmeasured" in a step title against "not measured" in the guide: left, both
  plain.
- "1 time" where "once" is used elsewhere: left (`count_of`'s one form).

## Claims past their numbers

- `steps_effects.py` "the two parts agree": fixed above.
- `segments.py` "so its p-value here is a fair one": **Fixed:** "not shrunk by the search".
- `steps_effects.py` "don't agree on its direction" / "not on its size": fixed above.
