# Beginner reader, ticket 73: the Predictor lists where a user meets them

**What I read**
- The diff's user-facing text: `CHANGES.md`, Copilot file 20, "Guided search", "Principal component analysis (PCA)", the Dashboard's pin help, the Run file's docstring and refusal, the Run plan's caption, and the Report's captions and notes.
- The guide entries the new Report text links to, in part. The ticket adds no public function, so I did not walk the cheat sheet or a notebook.
- The Report of the example Study's searched explore run on this worktree's uncommitted code (the byte check's setup, small data). It finished and wrote its Report.
- The same Report section for two small test studies.

I did not see these in a Report: the note on a pinned list that can't be made, the Run plan's text when every model is pinned, and stability selection's sample note. I read them only in the code.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-73/`. The Report is `<scratchpad>/v05/t73/reader-73/study/run-explore-searched-1/report-997jrn05/`.

## What now works
Ticket 52's worst stops are mostly gone. The table says what each name is, gives a count, names lists that came out the same and says why a list is missing. "`elastic_net didn't run: an elastic net fits only a number Target here.`" and "`relief kept no Predictors.`" answered my questions at once. The refusal for `reduced` on `ols` is clear.

## Stops

**1. `model_selection.html`, order_value, predictors stage table. Stuck.**
> `ols | full (frozen) | 60.29 | ... | 8 | mutual_information`
> `gradient_boosting | full | 47.7 | ... | 35 |`
> `gradient_boosting | mutual_information (frozen) | 43.54 | ... | 9 |`

- The caption says "full is every Predictor", yet full is 8 for one model and 35 for the other. I had to go back to the rote features table: ols chose `off`, gradient_boosting `on`. The caption's "after its choices at the stages before" is the only hint.
- For ols, `mutual_information` is the same as every Predictor. For gradient_boosting it is 9 of 35. I read that as "mutual information kept everything" in one row and "kept 9" in another.
- The reason is only in the code (`eda_helper/steps_explore_models.py:1697-1700`): with rote features off, a list that held only rote features becomes every Predictor offered but them. Nothing in the Report or guide says so. The kNN table repeats it.

**2. `model_selection.html`, the reason under kNN's own table. Stuck.**
> "For knn, the relief list was shown better than the full list (every Predictor), so the search took it. ... The Report's stage tables leave this comparison out."

- The table showing this comparison is directly above. I looked for a second, missing comparison.
- The sentence is false now. It comes from `eda_helper/search.py:243` and also shows on kNN's Model card in `library.html`. The ticket already lists it as waiting on the maintainer.

**3. Same predictors table: identical scores, no "same list as". A reread, then a guess.**
> `gradient_boosting | relief | 53.18 | 48.75 | 58.98 | 2 |`
> `gradient_boosting | stability | 53.18 | 48.75 | 58.98 | 1 |`

- The CSV scores agree to every digit, though one list has 2 Predictors and the other 1. After the caption's promise about same lists, this looked like the bug it says it fixed.
- My guess is that the second Predictor is a binned copy of the first, which a tree model can't use further. The Report doesn't show which Predictors a list holds, so I couldn't check.

**4. Run plan (`data_quality.html`, and `packet/table/run-plan-search.csv`): kNN is missing. A lookup.**
> `models,"baseline, ols, logit, ordered_logit, gradient_boosting, shallow_tree, ..."`

- This run named kNN in `suite.only`, and the search fitted it and compared its lists for order_value and late. The plan has no `knn_predictors` row, and its `models` row leaves kNN out while listing models I hadn't asked for.
- The cause is a comment in `eda_helper/run_plan.py`, in `_plan_with_estimates`: the runner never hands the plan `suite.only`. So the new row appears only when kNN is in `suite.add`. The gap is older than this ticket, but it hides the ticket's new row, and nothing in the plan says so.

**5. Same Run plan, the predictors row. A reread.**
> `predictors,"full, pruned, elastic_net, grid, mutual_information, relief, stability",38,0.231...`

- Seven lists, two stand-ins and three Targets make 42, not 38. The missing 4 are `elastic_net`, which only a number Target has. The caption doesn't say an option may apply to some Targets only.
- "Each Predictor list counts as a different one" took two readings. I think it means "the plan assumes no two lists come out the same".

**6. Small test study, notes under the predictors table. A reread.**
> "stability kept no Predictors."
> "Stability selection's fits that reached their limit of 1,000 iterations before they converged: 31. Their choices of Predictors count as they stood, so read its list with more care."

- There is no list to read. The useful message would be that "kept no Predictors" is itself less certain. (`steps_explore_models.py:2191-2194`)
- In the example Report the same note says 115, with no total. I can't tell whether that is most of the fits or a few.

**7. `model_selection.html`, late, the reason under the predictors table. A reread.**
> "with a paired Validation interval from below 0.001 to 0.08341, wholly above 0"

- "Below 0.001" could be negative. I had to trust "wholly above 0". This is the number format, not new here, but the whole decision rests on that end of the interval.

**8. "Each choice was made from 3 different lists, and the best of several looks better than it is..." A reread.**
- It also appears where the choice was `full`. For late, kNN kept `full`, no reason is printed, and the sentence follows alone. I wondered why `full` was kept: it had the smallest score, but nothing says so.
- "The score on Confirmation is the check" gives no link or place to find it.

**9. The caption of the predictors table. A reread.**
- It is about nine sentences in one block above the table, with list names in plain text: "full is every Predictor. pruned holds those..." The names run into the prose. The guide's bullets, with the names in code style, were much easier.
- "Predictors is how many the list has the model read" needed two readings. So did "is named under same list as".

**10. kNN's own table, the `reduced` row. A moment.**
> `knn | reduced | 106.7 | ... | 8 |`

- The caption says "a few principal components", but the count is 8, the same as `full`. The number of components isn't shown.
- The only link is to PCA. The guide sends me to "kNN: k nearest neighbours" too, and the rule for the count is in "Intrinsic dimension (TwoNN)".

**11. `blanket` in the pin values. A lookup, unresolved.**
> `"stability"`, `"blanket"`, and for `knn` alone `"reduced"` (`copilot/20-the-guided-search.md:41-43`; also the Dashboard's help and the refusal)

- "Guided search" and the Report's caption explain every other name but not this one.
- The code comments say no stage makes this list yet. The Run file accepts it, then the search warns it "can't fit" it, with no reason (`_missing_reason_of` returns "" for it). Every other missing list now gets a reason.

**12. `docs/guide/guided-search.md:36`. A moment.**
> "For most models, the stand-in is the explanatory model for the Target type"

- "Two stand-ins" comes first, and which models use which is split over three sentences. That kNN is an exception comes 45 lines later.

**13. `docs/guide/guided-search.md:59-62`. A reread.**
> "`relief`: those that differ more between similar rows where the Target differs"

- I needed the ReliefF entry to parse it. `mutual_information`'s "tell something about the Target when read alone" sounds the same as `grid`'s one-Predictor test. "It also sees curves" would separate them.

**14. `docs/guide/principal-component-analysis.md:37`. A moment.**
> "Elsewhere than in that `reduced` list, the Toolbox keeps the fewest components..."

- An awkward opening. "Outside the `reduced` list" would do.

**15. `docs/guide/guided-search.md:66-68`. A moment.**
> "Two lists that hold the same Predictors are fitted once, and the Report names both."

- The Report decides this per stand-in, after rote features. The sentence reads as one answer for the whole Target, which is why stop 1 surprised me.

## Sentences that claim more than their numbers show

- Report, under kNN's table: "The Report's stage tables leave this comparison out." It is untrue.
- Report: "For gradient_boosting, the grid list was shown better than the full list ... lowers the Validation loss by 0.04189, with a paired Validation interval from below 0.001 to 0.08341, wholly above 0."
  - "Shown better" is strong for an interval that starts almost at 0, for the best of three lists. The new sentence on the best of several helps, but it is a separate paragraph and doesn't say the interval ignores how many lists were tried.
- Report: "full is every Predictor", beside a count of 8 where the same Target offers 35.
- `eda_helper/run_plan.py`, caption: "The run makes fewer fits where a list turns out empty or the same as another." The ticket's Comments say `search.py` still asks for a list left out as another's and counts it in the fits spent. A reader comparing the plan with the Report's "Fits spent" won't see the saving.

`CHANGES.md`'s softened lines read fairly to me.

## The three costliest stops

1. **Stop 1:** `full` is 8 or 35 Predictors, and `mutual_information` equals `full` for one model and not the other, with the reason only in the code.
2. **Stop 2:** the sentence under kNN's table says the table isn't there.
3. **Stop 4:** the Run plan leaves out kNN and its list comparison when kNN is named in `suite.only`.
