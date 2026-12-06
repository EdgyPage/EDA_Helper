Beginner read of build ticket 48 (the leaderboard)

Scope: I read the diff `git -C <worktree b48> diff 842d222`, covering `docs/guide/leaderboard.md` (new), `eda_helper/report_explore.py`, `eda_helper/segments.py` and `eda_helper/steps_explore.py`. I also ran explore on the example data, using the test file's helpers with fewer resamples, and read the Report it wrote: `<scratchpad>\b48run\practice\run-explore-orders-1\report.html`. None of the new functions is in `eda_helper.__all__`, so the cheat sheet and `>>>` examples don't change. No Workflow notebook changed. The lone-winner sentence did not fire on the example; I read it in the code and the guide only. I edited nothing in the repo.

## Stops

1. **Report: "every model is in the Data packet table table:leaderboard-order_value (n = 11,130 Validation rows)"** (`eda_helper/report_explore.py:966-970`, followed by the citation chip)
   - Expected: one "table". The citation chip's id starts with "table:", so "table" appears twice.
   - Held me: a moment.

2. **Report: "the top 10 of 18 compared models"**, then rows 1 to 10 reading gradient_boosting (pruned), gradient_boosting (full), quantile_median (pruned), quantile_median (full), and so on.
   - Expected: 10 different models. I got 5 models, each twice: the full and the pruned fit fill one slot each.
   - It took work to see what follows. The winner's own twin nearly always sits right behind it (slot 2 here), so the winner is almost never "the only one of its family in the top 10". In any run with both lists, the lone-winner sentence (`report_explore.py:1017-1030`) can hardly fire.
   - Held me: stuck.

3. **Report: "The top 4 are within each other's intervals; the Validation part can't rank them."** (`report_explore.py:1009`), against "A model whose interval overlaps the winner's is marked as tied." (`report_explore.py:972`)
   - The mark only checks overlap with the winner. The sentence claims every pair overlaps, and "within" sounds like one interval contains another, which is more than overlapping. I reread the table to check that slots 2 and 4 overlap each other; here they happen to.
   - Held me: a reread.

4. **"Checked on Confirmation"** (`report_explore.py:972-975`, capitalised mid-sentence), plus the Confirmation caption: "The models chosen on the Validation part (gradient_boosting (pruned), quantile_median (pruned), … log_ols (pruned)): each leaderboard's winner and the best of each other family in its top slots, and the best model of each Segment" (`steps_explore.py:1976-1977`)
   - The capital letters sent me to `CONTEXT.md`, which defines the term as "A chosen model's score on the Confirmation part".
   - The leaderboard says "the winner stays the one chosen on the Validation part". The caption then calls all 11 models "chosen", including other families' bests that were explicitly not chosen. So "chosen" means two things.
   - The caption lists 11 names with no role per name. I had to work out that gradient_boosting (full), baseline (full), quantile_median (full), random_forest (full), shallow_tree (full) and log_ols (pruned) are there as Segment bests.
   - Held me: stuck, and it counts as a `CONTEXT.md` lookup.

5. **Data packet caption for `late`: "checked_on_confirmation, the winner and the best of each other family in the top 10"** (`steps_explore.py:1336`)
   - The Report shows "the top 4 of 4 compared models", and only 4 models exist. "top 10" refers to slots that don't exist.
   - Held me: a moment.

6. **Report, `late` leaderboard**
   - The top table and the "Each family's best" table are identical, because every model is its own family.
   - "baseline (full) | baseline | 0.5 | 0.5 | 0.5 | | Checked on Confirmation": I expected the baseline to be a yardstick, not a family whose "best" gets checked.
   - The order_value family-best table also lists "17 | baseline (full) | baseline".
   - Held me: a reread.

7. **Report: "each with its 95% interval and its family"**
   - "family" isn't defined in the Report or in `CONTEXT.md` (that lookup is a stop). Only the guide defines it (`docs/guide/leaderboard.md:12`, "the kind of model it is").
   - "generalized linear" as the family of gamma_regression and logit briefly read to me as the GLM sense of family (gamma, binomial).
   - Held me: a moment.

8. **Report column headers: "median_error | interval low | interval high | against the winner | Confirmation"** (`report_explore.py:994-999`)
   - Mixed styles: snake_case next to plain words.
   - No units for order_value's miss.
   - The winner's row reads "against the winner: winner".
   - Held me: a moment.

9. **Report row "1 | gradient_boosting (pruned) | boosted trees | 57.2 | 55.58 | 58.39"**
   - The score has fewer digits than its own interval ends. "57.2" against "57.3" for slot 2 made me wonder whether rounding was hiding the order.
   - Held me: a moment.

10. **"and may be tuned to these rows"** (`report_explore.py:1030`; guide lines 42-43)
    - The ticket's G13 answer says every 0.2 candidate is a plain fit with no search. Nothing was tuned, so I couldn't tell what "tuned" refers to. Perhaps it means "fit by chance"?
    - Held me: a reread.

11. **"best first by the largest AUC, then the calibration nearest 0"** (`segments.py:977`; guide line 26; Report)
    - For me calibration is a curve or slope with 1 as ideal. I found what 0 means only in `docs/guide/calibration-curve.md` "Going further" ("the overall share of yes less the mean chance"). The leaderboard entry doesn't say it.
    - Held me: a lookup.

12. **Guide lines 20-21: "(5 to 50 reads well)"**
    - Is this the allowed range or advice? `run_file.py:65-66` says "from 5 to 50 with no warning", so values outside warn. The guide doesn't say that.
    - Held me: a moment.

13. **Guide lines 53-56, "Its effect size": "the winner's median miss is 10 minutes (95% interval 9 to 11 …); the boosted trees' best misses by 10.2 minutes (9.4 to 11.0)"**
    - Expected: the gap between the winner and the runner-up, with its interval. The section gives two separate scores and no size of difference.
    - Held me: a reread.

14. **Guide lines 46-49: "the Confirmation part shows how each holds up, never picks again"**
    - If another family's best beats the winner on Confirmation, what do I do? Nothing tells me how to act on it.
    - Held me: a reread.

15. **Report: "The Statistics guide explains: leaderboard."**
    - The link `href="#guide-leaderboard"` leads nowhere: `eda_helper/guide.html` has 0 matches. A reader who clicks finds nothing. The ticket already notes this as open.
    - Held me: stuck, if clicked.

16. **`segments.py:941`: "each at its `slot` from 1. Beside its columns: `tied_with_winner`, …"**
    - "Beside its columns" is ambiguous: it could mean "added to `scores`' columns". It sits in one 90-word sentence. Maintainer-facing only.
    - Held me: a reread.

## Sentences that claim more than their numbers show

- **Report** (`report_explore.py:1009`) and **guide lines 38-39**: "The top 4 are within each other's intervals; the Validation part can't rank them."
  - This is certainty drawn from an overlap rule. All models are scored on the same rows and resamples, so a paired difference can be clear even when the separate 95% intervals overlap.
  - "each other's" is never tested: only overlap with the winner is.
- **Guide lines 55-56**: "two models whose intervals overlap are not shown apart by these rows, whatever their slots say." This is the same overlap-means-no-difference claim, with no size given.
- **Guide lines 43-44**: "One model that beats a whole family by a little is more likely to have fit these rows by chance than the family is." A general certainty with no numbers, in an entry marked "Source checked: no".
- **Report** (`report_explore.py:1030`) and **guide line 42**: "may be tuned to these rows". It suggests a cause (tuning) that 0.2 doesn't do.
- **Guide lines 61-62**: "Read the Confirmation part's scores for a fair one." "Fair" is unqualified. The same caption scores 11 models, and choosing among them there would bias the score again.

## The three costliest stops

1. **"Chosen" and "Checked on Confirmation" mean two things** (stop 4). The leaderboard says only the winner is chosen, while the Confirmation caption calls 11 models "chosen" with no role per name, and `CONTEXT.md` defines the mark as "a chosen model's score".
2. **"top 10 of 18" is 5 models counted twice (full and pruned)** (stop 2). It also means the lone-winner sentence can hardly fire when both lists exist.
3. **"The top N are within each other's intervals; the Validation part can't rank them"** (stop 3). The mark only tests overlap with the winner, the wording claims mutual containment, and the conclusion overstates what overlapping intervals show. The dead `#guide-leaderboard` link (stop 15) comes next.
