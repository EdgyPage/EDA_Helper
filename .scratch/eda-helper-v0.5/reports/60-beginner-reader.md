# Beginner reader: ticket 60

**What I read:** the diff's changed docstrings, printouts, Report, Model card and Run summary text, the guide entry and `CHANGES.md`. I did not do the full first-time reading (cheat sheet, every docstring, a whole notebook).

**What I rendered:** the Report's search section on the tests' two synthetic studies, `clear_list_study` and `tied_lists_study`, and one searched model's card (from the clear study). I read the no-interval messages from the code and by calling `_comparison_reason`. The Run summary caption I read in source only. No Copilot file is in the diff.

Paths are under `<user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-60/`.

## Stops

1. **Stuck. The search keeps "full", then the leaderboard ranks "pruned" first.** `eda_helper/search.py:228`, as the tied study's Report shows it:
   > "For ols, the pruned list has the smallest loss but was not shown better, so the predictors stage kept every Predictor (full)."
   - The same run's leaderboard has slot 1 `ols (pruned)` at 0.7291 and slot 2 `ols (full)` at 0.7357. The path graph also gives the best score as 0.7291.
   - I expected the kept list to be the one ranked first. Nothing here says the pruned plain fit still competes on its own score, or that the leaderboard ranks by the smallest score without this test.
   - A sentence below the reason would settle it.

2. **Stuck. The rule is stated without its exception.** `eda_helper/search.py:60`:
   > "the search keeps every Predictor unless another list is shown better"

   `eda_helper/search.py:221`:
   > "The predictors stage took the {alternative} list on its loss alone."
   - Where no paired interval can be made, a Report prints both, and they contradict each other. The guide states the fallback (`docs/guide/guided-search.md:53`). The Report's rule, the card, the Run summary and `CHANGES.md` do not.

3. **Reread, twice. The rule's second half.** `eda_helper/search.py:62`:
   > "the whole paired Validation interval for how much that list lowers the loss must be above 0."
   - "Paired" is not explained here or in the guide's new paragraph, beyond "on the same Validation rows". I had to work out that it is an interval for a difference between two lists.
   - No confidence level is given (95%?).
   - The tables beside it show a different interval, one for each score, and those overlap. I first tried to check the rule against those.

4. **Reread. "It" points at the wrong list.** `eda_helper/search.py:223`, following the sentence in stop 1:
   > "It lowers the Validation loss by 0.06759, with a paired Validation interval from −0.5997 to 0.1872, not wholly above 0."
   - The last thing named is "every Predictor (full)", so I read "it" as full. It means the other list. Naming the list would fix it.

5. **Reread. "Loss" and "score" for one thing.** `eda_helper/report_explore_leaderboards.py:139`:
   > "That is the one with the smallest score, even where the intervals overlap."
   - The table column says "Validation score", while the rule and reasons say "loss". I had to guess they are the same number. They are (1.671 less 0.9801 is the 0.6911 given).

6. **Reread. The rule, then its exception, then the rule again.** `eda_helper/report_explore_leaderboards.py:114`:
   > "The predictors stage is the exception. At the predictors stage, the search keeps every Predictor unless..."
   - "That is the one with the smallest score" reads as true of every stage until the next sentence takes it back. "Predictors stage" also comes twice running.

7. **Reread. The card doesn't say what happened to this model.** `eda_helper/steps_explore_models.py:1740`:
   > "This model follows the choice made with the stand-in model ols, though a later check of runner-up choices can change its list."
   - On one model's card I expected to learn whether its list was changed. "Can change" leaves me to compare the Predictors listed above it.
   - For OLS itself, "follows the stand-in model ols" sounds circular.

8. **Reread. The guide's garden path.** `docs/guide/guided-search.md:48`:
   > "then compares the one with the smallest loss with every Predictor on the same Validation rows."
   - I first read it as comparing a list with each Predictor in turn. "With the full list, which holds every Predictor" would be clear.
   - `search.py:226`, "was shown better than every Predictor (full)", has the same trap.
   - The guide never uses "full", the name the Report's table shows.

9. **A moment. A version note on a result.** `eda_helper/search.py:65`:
   > "Version 0.4 took the list with the smallest loss, even when the difference was within the noise."
   - I never used 0.4, so on a Model card I wondered whether this model came from 0.4. "The noise" is not defined. "Before version 0.5, the search took..." would read as history.

10. **A moment. The rule is hard to find in the Run summary.** `eda_helper/run_summary.py:572`:
    > "{_measured_sentence(rows, estimate)}{read_note}{list_note}"
    - The rule comes last in a very long caption about times, memory and operations. I would not look for it there, and it doesn't say which Target or which list.

11. **A moment. The same fact three times.** `eda_helper/search.py:466`:
    > "So {stand_in} has no paired Validation interval between this list and another."
    - The next message says there is no paired interval, then "The full list has no Validation score."
    - "Between this list and another" is vague, since "this list" is only named as "option full".

12. **A moment. Docstring.** `eda_helper/search.py:264`:
    > "`compare_lists` is asked once for each stand-in whose smallest loss isn't "full"'s, with the choices of "full" and then of that list."
    - The `"full"'s` and "that list" took a second look.

**What worked:** the guide's two worked examples (-0.01 to 0.07 keeps every Predictor, 0.01 to 0.05 takes the pruned list) made the rule clear at once. The reasons sit directly under the table they explain, with numbers.

## Sentences that claim more than their numbers show

- `search.py:223`: "It lowers the Validation loss by 0.06759, with a paired Validation interval from −0.5997 to 0.1872". The interval allows a rise much larger than the fall. "Its Validation loss was 0.06759 lower" states only what was measured.
- `search.py:226`: "the elastic_net list was shown better than every Predictor (full)". The list was picked for having the smallest loss on the same Validation rows that then test it. The interval doesn't allow for that pick, and the sentence doesn't say so. "Better on these Validation rows" is safer.
- `CHANGES.md:73`: "The search changes its Predictor list only on evidence." This is untrue in the fallback, where it changes on the loss alone.
- `CHANGES.md:76`: "So the lists it chooses change less from one run to the next." No number is given. The ticket's measurement is about two seeds picking the same list, not about a user's repeated runs.
- `CHANGES.md:75`: "clearly better on Validation". This is milder, but "clearly" stands in for the interval test.

I found no causal claim and no "significant" in the new text.

## The three costliest stops

1. Stop 1: the stage keeps "full" while the leaderboard puts `ols (pruned)` first, with no explanation.
2. Stop 2: the rule is stated as absolute, but the fallback breaks it in the same Report.
3. Stop 3: "the whole paired Validation interval for how much that list lowers the loss", with "paired" unexplained, no level, and different intervals in the table above.
