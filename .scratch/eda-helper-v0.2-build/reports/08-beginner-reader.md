# Beginner reader: build ticket 08

This ran on the uncommitted change against `8c3b198`, on the newest Opus. Its sample was fifteen
pairs of Report sentences, before and after, taken from the end-to-end run's five Reports, with
the base and the change diffed by their shown text. Only number formatting changed in those
Reports. The reader read `number_text` in `eda_helper/text.py` and ran no Workflow. Its report
follows, then what changed in answer.

## Verdict

Most of the changed sentences read as well as before, or better: "1,000 or more" and "396.8 …
206.6". It stopped in four places:

- the same quantity shown twice in one sentence at two precisions (pairs 1 and 2);
- two numbers side by side at different precisions (pairs 10 and 14);
- four significant figures giving false precision (pairs 6 and 8);
- a value that is really zero written in scientific notation (pair 9).

## Stops

1. **Prepare, a number's card.** It read "Its skew is 0.8712 … Its skew, 0.87, is within ±1",
   and "correlation … is 0.8797 … goes from 0.880 to 0.872". **Stuck briefly:** it reread to
   check whether the second skew, or the base correlation, was a different statistic. This
   was the costliest stop. Before the change, the two numbers matched.
2. **An interval's ends.** "95% interval 0.608 to 0.6308". **A moment:** `.4g` drops trailing
   zeros, so one end of the interval shows three decimals and the other four.
3. **Effects, an edge.** "strength 0.7288, 95% CI 0.7222 to 0.7353 … the strength 0.741 (95%
   interval 0.732 to 0.749)". **A moment:** the Validation figure looks less precise.
4. **Explore, years of history.** "over 2.001 years of history". **A reread:** the .001 adds
   nothing.
5. **A fitted distribution's parameter.** "size 12,520,006" where it was "1.252e+07".
   **A reread:** the exact digits stand in for "effectively endless".
6. **A skill score that is really zero.** "1.11e−15". **A reread:** it expected "0".
7. **Shares.** "1.935%" beside "1% or more", and "29.24%". Noise rather than a stop.
8. **Copying a number out.** The true minus won't paste into `float()` or a spreadsheet. The
   reader noted that the Data packet keeps the raw values, so this is only a note.
9. **Pair 15.** It asked whether "4.97%" of 6,000 Units against "4.9%" before was
   miswritten. The before sentence in the sample was my error: the old `.1%` wrote "5.0%".
   That 4.97% isn't a whole number of Units comes from the share the step records, which the
   Report only writes out. This ticket didn't change it.

## What changed in answer

Nothing in this ticket's files. The answers:

- **Stops 1 and 3.** The second number in each sentence is written by a module this ticket
  doesn't own:
  - the skew and correlation by `suite_transforms.py`, which is ticket 05's;
  - the Validation strength by `graph_data.py`, which is ticket 06's.

  Those tickets move those numbers onto `number_text` in the same stage. Once the stage is
  merged, each sentence writes both numbers alike. The stage's merged Reports should be read
  for this.
- **Stops 2, 4, 5, 6 and 7.** These are `number_text`'s own rule: four significant figures,
  no trailing zeros, numbers of 1,000 or more written whole, and `.4g` for a tiny value. The
  rule is ticket 02's decision, and `text.py` isn't this ticket's file. They are left for the
  user.
- **Stop 8.** The true minus is the standard's choice. The Data packet keeps the raw values.
