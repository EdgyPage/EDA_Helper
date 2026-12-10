Beginner-reader report for ticket 38, covering the diff in worktree b438 against 7039790.

Scope: I read every changed docstring, printout, refusal, Report sentence, guide entry, the CHANGES entry and the Copilot text. I printed the new sentences by calling their builder functions with sample inputs (`_why_of`, `_free_text_example_of`, `_interaction_fits_text`) instead of running a whole Workflow. I read no `CONTEXT.md` entry, so none of the stops below are glossary stops.

## Stops

1. **`docs/guide/detectable-difference.md` lines 62-63**: "The Segment table reads each 90th-percentile error's interval the same way, as a 95% one."
   - Line 45 now says the Segment figure is read "at the run's level (5% at 95% confidence)". This line still says it is read as a 95% one. I couldn't tell which is true until I read `segments_detectable.columns_of`. It is stale drift.
   - Cost: stuck.

2. **`docs/guide/detectable-difference.md` lines 46-47 and `segments_detectable.py` `_why_of`**: "more than 1.5, the smallest difference the Objective says matters".
   - The Objective's `smallest_difference` is described in the same entry (lines 17-20, 82) as a difference between group means of the Target.
   - The Segment figure is a shift in the 90th-percentile error. The units match, but the quantities differ, and nothing says why one is compared against the other.
   - A Segment marked by this rule alone still gets the label "few rows: could only detect …". Its rows may not be few, only short of a business bar set for another measure.
   - Cost: stuck.

3. **`suite_models.py` `_unestimated_sentences`**: "...could not estimate separate coefficients for {indicators}, which marks the rows a fill gave a value. Each never varies on {read}, so its coefficient has blank errors."
   - It asserts "never varies" for every aliased indicator. In `streamed_fits._restore_aliased_terms` the rank rule also drops a term that is a combination of others, for example two indicators missing on the same rows.
   - For OLS and logit an unvarying indicator is already left out before the fit, so an indicator that reaches this sentence there is likely collinear, not constant.
   - "Separate coefficients" also doesn't fit a constant column.
   - With two names it reads "for a and b, which marks …", singular after a list.
   - Cost: a reread (also listed under over-claims).

4. **`docs/guide/quantile-regression.md` lines 41-45**: "A coefficient with blank errors and no interval … Its value is as the fit left it, not an estimate: read it as no estimate at all, never as a coefficient of zero."
   - "Blank errors": I had to guess this means standard errors, not prediction errors.
   - "As the fit left it": I don't know what number I will actually see. `_restore_aliased_terms` writes 0.0 into the coefficient, so the table would show 0 while the guide tells me never to read it as 0. Saying "shown as 0, but not an estimate" would remove the guess.
   - Cost: a reread.

5. **`CHANGES.md`, added line 34**: "set by `suite.interaction_models`, which the Run plan's time estimate counts."
   - I took this to mean the minutes include the interaction fits. Per the ticket's Spec answer and `run_plan._estimate_artifact`, they are only named in `projected_work` and are not in the counted shares or minutes.
   - Cost: a reread, after checking the code.

6. **`run_plan.py` `_interaction_fits_text` output**: "Interactions the screen accepts add up to 3 more fits for each Target: suite.interaction_models is 3, so only that many compared models, those scoring best on Validation without them, are fitted again with them."
   - "Add up to" first read as "sum to".
   - "Them" points to interactions three times and to models once.
   - Cost: a reread.

7. **`run_plan.py` module docstring, added lines 261-263**: "An explore plan's estimate names, as the models step's projected work, the interaction fits for the `suite.interaction_models` best compared models, which the plan reads."
   - It doesn't say whether "projected work" is inside or outside the time figure. Same root as stop 5.
   - Cost: a moment.

8. **`interactions.py` `_thin_level_sentence`**: "No slope contrast: on Validation, fewer than 2 Units of south hold more than one value of staff, so its slope's clustered interval can't be read."
   - "Clustered interval" is beyond Green Belt.
   - "Units of south" left me guessing whether south is a level or a column. It would read better quoted, or as "the level south".
   - Cost: a moment.

9. **`CHANGES.md`, added line 32**: "a fill's indicator that never varies on its sample is named as such, with the sample."
   - Whose sample? Only the guide's quantile entry says it is the quantile fit's sample of at most 50,000 rows.
   - Cost: a moment.

10. **`CHANGES.md`, added lines 35-36**: "Segments and Confirmation fit interactions again only for the models kept with them."
    - "Kept with them": I had to infer this means the models whose interaction fit beat their plain fit on Validation.
    - Cost: a moment.

11. **`steps_prepare._free_text_example_of` docstring**: "52 characters, 9 words: \"Arrived late, box was crushed on one\"..."
    - The quoted opening is 36 characters, not the stated 40. I counted, and the real output cuts mid-word ("...on one sid"...).
    - Cost: a moment.

12. **`segments_best_level.columns_of` and `segments_survival.columns_of` docstrings**: "the same at any `smallest_difference`, which every reading is given".
    - It took a moment to see that the keyword is accepted and then ignored.
    - Cost: a moment.

13. **`docs/guide/detectable-difference.md` line 49** is one unwrapped line of about 150 characters. This is cosmetic, not a stop.

## Sentences that claim more than their numbers show

- `suite_models._unestimated_sentences`: "Each never varies on {the Training rows it read | the sample of N Training rows it read, of M}". It asserts a constant column when the rank rule may have dropped the term for repeating another term (see stop 3).
- `CHANGES.md`: "`suite.interaction_models`, which the Run plan's time estimate counts". The minutes don't include those fits; they are only named as projected work.
- The `few_rows` mark when only `smallest_difference` triggered it: "few rows: could only detect 12.5 or more" together with "more than 1.5, the smallest difference the Objective says matters". The label says the rows were too few. The numbers only show that the Segment's p90-error figure is above a bar set for a mean difference.

## The three costliest stops

1. Stop 2: the Segment's p90-error detectable difference is compared against the Objective's `smallest_difference` and labelled "few rows".
2. Stop 1: `docs/guide/detectable-difference.md` lines 62-63 still say "as a 95% one", contradicting line 45.
3. Stop 3, with stop 4: the could-not-estimate sentence says "never varies" for terms the rank rule may have dropped as repeats, and the guide says "never read it as zero" while the table shows 0.0.
