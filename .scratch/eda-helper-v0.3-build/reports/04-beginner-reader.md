Reader record for linkage (read-only; in-memory sample rendered through estimate and Report table formatters, with no full Workflow run):

## Stops

1. `eda_helper/run_plan.py:724–734`, “Each step's rough count of operations at this run's sizes, and its share of the work” and “Projected work lists extra methods whose calls still depend on the run.” **Stuck.** I expected Operations, share and seconds to refer to all work in the row. `unusual_rows_and_drift` showed 0 operations alongside a 480-million-operations fit. I had to read the calculation to learn that the count, share denominator and seconds exclude the projected work, and that 480 million is a rough formula result for one fit at the plan's Training size. “Remaining costs depend on which methods run and how often” also leaves me guessing whether other optional methods are already in those totals.
2. `eda_helper/run_plan.py:755–769`, “no value of the work” and “The 1 of this run's 9 steps it can count should take about 0 seconds (0 to 0).” **Stuck.** With no prior rate I expected no share when counted operations sum to zero. With an earlier rate I read the sentence as a clock estimate for the entire unusual-rows step. It is zero multiplied by a historical rate, even when the row has additional work whose count is unavailable. “Seconds per operation the step took” at 727–731 also sounds like a measured per-operation time until I work out that it divides measured elapsed seconds by a formula count.
3. `eda_helper/run_summary.py:173–175`, “Learning curves add five extra fits per applicable model. That includes gradient boosting, the explanatory model, and any model named for a curve.” **Reread.** ‘Per applicable model’ gives me five fits for one qualifying model. The second sentence makes me guess whether the same model listed twice is counted twice, and whether five is guaranteed for this run. Its Training sample sentence helps distinguish the fit count from its operation cost.
4. `eda_helper/run_summary.py:128`, “no method calls recorded” beside `0 million` and a nonzero Seconds value. **Reread.** I expect a measured elapsed value for the step. The caption distinguishes measured seconds from the formula count, but the row leaves me guessing whether the step ran no methods or whether a method ran and was not recorded. The zero describes work counted from recorded calls. `run_summary.py:405–406` then says “the Run plan estimated about 0 seconds (0 to 0) for the steps it could count,” which compares partial counted work with the step's whole observed elapsed time.
5. `eda_helper/run_plan.py:720`, “Projected work” in the caption points to a column headed `projected_work` when displayed through the generic table heading renderer (`page.py:301`). **A moment.** I found it at the far right after matching the underscore spelling.

## Claims and wording

The first two strings in stops 1–2 have wider scope than the calculation supports. The Report sentence in stop 4 makes the same scope claim after the run. The elapsed time, optional per-fit formula and approximate five-fit text contain no new clock promise on their own. Dashboard model-card text in `dashboard.py:3584,3595` is unchanged. The evaluator now expands shared terms. I found no changed formula wording visible in the Dashboard or changed claim in the Statistics guide.

## Highest-cost stops

1. 0 operations beside 480 million operations per fit without saying which work the columns total.
2. A 0-second whole-step reading from a zero-only stated count and a historical ratio.
3. Determining which distinct models the five learning-curve fits apply to.
