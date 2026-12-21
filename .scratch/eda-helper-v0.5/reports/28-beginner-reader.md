Beginner reader report for ticket 28 (worktree <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/v05-28, diff against 0665e86)

Scope: the ticket changes no public docstring, Report sentence, Statistics guide entry or Copilot file. The one thing a user sees is new text at the end of two warnings:
- eda_helper/search.py, around line 333 (`_stage_result`)
- eda_helper/halving.py, around line 531 (`_fit_candidate`)

The new docstrings for `score_and_refusal_of`, `trial_fields` and `scoring_note` are internal. `scoring_note` has no leading underscore, but halving.py is not a module a user reads from the cheat sheet. I checked them for wording only.

I ran the ticket's test with warnings shown. It still fails on its last assertion, as the ticket says. This is the exact warning a user would see in the notebook:

"multinomial_logit has no Validation score and interval for off in rote features. The search skips this option. Its scoring said: A Segment's error measures are measured on complete rows, and some actual or predicted values here are missing. Leave out the rows with a missing value, and count them."

STOPS

1. eda_helper/segments.py:404-406 (the refusal text now appended to the search warning): "A Segment's error measures are measured on complete rows"
   - Expected: a reason in terms of the search, along the lines of "the model predicted missing chances".
   - Confused: I never asked for Segments here. I looked up CONTEXT.md:135, which defines a Segment as "A group of rows ... made by a category x time grouping, a supervised split, or grouping rows that are alike". Nothing in a stand-in's Validation scoring is a Segment, so I couldn't tell whether a Segment step had run or failed.
   - Cost: stuck (one CONTEXT.md lookup).

2. Same refusal: "Leave out the rows with a missing value, and count them."
   - Expected: either nothing for me to do, since the search already skipped the option, or something I can actually do.
   - Confused: it reads as an instruction to me. My data has no missing values; the missing values are the model's predicted chances. I can't leave out rows inside the search, and "count them" has no target. I wondered whether I had to clean my data and rerun.
   - Cost: stuck.

3. Same refusal: "some actual or predicted values here are missing"
   - Expected: which side is missing, and how much.
   - Confused: "actual or predicted" doesn't say which; here it is the predictions. "some" doesn't match the test, where every row's chances are missing. "here" has no referent in a search warning.
   - Cost: a reread.

4. eda_helper/search.py:~333, "for off in rote features"
   - Expected: something like "with option off at the rote features stage".
   - Confused: "for off in rote features" parsed as broken English until I matched it to the option and stage columns of the stages table. This wording isn't new, but the new tail makes this warning one a user will now meet and read closely.
   - Cost: a reread.

5. Both warnings, new tail: "Its scoring said:"
   - Expected: who "it" is.
   - Confused: in the search warning, "it" could be multinomial_logit (the stand-in) or the option "off". In the halving warning, it could be the candidate or the round. It is also odd that "scoring" speaks.
   - Cost: a moment.

6. search.py "has no Validation score and interval" vs halving.py "has no usable Validation loss and interval"
   - Expected: one name for one thing.
   - Confused: score vs loss, and "usable" in one but not the other. I stopped to ask whether these are two different failures. With the same "Its scoring said:" tail now on both, the two warnings invite comparison. Not new in this ticket.
   - Cost: a moment.

7. Reading the Report's search path: the stages table now has fewer multinomial_logit rows than options, and neither the table nor the path explains why.
   - The test confirms this. The path text it collects has no "multinomial" or "missing", and the profile shows {'candidates': 1, 'past_budget': None}.
   - Expected: a skipped option named with its reason, as the ticket's "the search's path says why" promises.
   - Confused: a reader of the Report alone would assume the option was never tried. The reason lives only in a Python warning in the notebook output (`steps_explore_models._searched_with_budget` re-emits it).
   - Cost: stuck. The Report gives no clue; only the notebook's warning output does.

8. halving.py, existing part of the warning shown next to the new tail: "It used {n} stated operations."
   - Expected: a time or a count of fits.
   - Confused: "stated operations" isn't explained in the warning. Not new.
   - Cost: a moment.

SENTENCES THAT CLAIM MORE THAN THEIR NUMBERS SHOW
- None found that overclaim a cause, certainty or significance. One sentence claims less than its data shows: "some actual or predicted values here are missing", when the search's fit predicted missing chances for every row in the test.
- "Leave out the rows with a missing value, and count them." implies the fix is in my data, which the case doesn't support.

THREE COSTLIEST STOPS
1. The refusal from segments.py:404-406, appended as the warning's reason (stops 1 and 2). It talks about "A Segment's error measures" in a search that has no Segment, and tells me to leave out and count rows I can't touch. A reason naming the model and "predicted missing chances" would end the stop.
2. The Report's search path and stages table silently drop the skipped option, with no reason (stop 7). The ticket's own comments mark this as blocked: it needs `_searched_with_budget` and `_search_path_artifacts` in eda_helper/steps_explore_models.py, which is outside the ticket's Files.
3. "for off in rote features" together with the unclear "Its scoring said:" (stops 4 and 5). The warning's first sentence doesn't parse until I map option and stage to the table's columns.

# Beginner reader report for ticket 28

I read the current wording against `91da10e`, using the synthetic explore notebook and Report for context. The example has no missing predictions, so I checked the refusal wording in the Report templates and ticket tests. No public docstring changed.

## Stops

1. **Stuck.** `docs/guide/successive-halving.md:60–61` says “A candidate that misses a score in a later round keeps its earlier result.” `eda_helper/halving.py:540–542` says “The search continues with the scored fits.” I expected the round-one winner to remain eligible. With missing chances in round two, the search discards its earlier score too. I couldn't tell that from the warning or guide.

2. **Stuck.** `eda_helper/search.py:339–341` says “The search skips this option.” `eda_helper/suite_models.py:2461–2462` adds “This model can't be scored because its predicted chances are missing for one or more rows. The comparison leaves it out.” I expected the option to disappear for both stand-ins and the model to disappear from the leaderboard. The other stand-in can still score that option, and the same model’s plain fit can still rank. `eda_helper/search.py:454–456` makes this especially confusing when “The search keeps its current choice” is followed by “The comparison leaves it out.”

3. **A reread.** `eda_helper/report_explore_cards.py:358` says “Permutation importance on Validation.” The refusal immediately follows. I expected an importance result and wondered whether only the shuffle failed. The model had no original Validation score, so importance was never measured. The card also left me expecting I could open this plain fit through `run.model()` under `eda_helper/run.py:392–393`, “Load one of the models this run fitted”. The run saves only scored fits.

4. **A reread.** `eda_helper/report_explore_leaderboards.py:87–88` says “From those options it kept the one with the lowest score for later stages.” For a Target with several classes, I had just read that the highest AUC wins on each class’s leaderboard. I needed the name of the search measure, log loss across all classes, to understand why lower wins here.

5. **A moment.** `eda_helper/halving.py:539` says “It used {number_text(operations)} stated operations.” I had to check the search budget guide to understand that this is an estimate of work. This wording predates the ticket.

## Claims beyond the evidence

- `eda_helper/report_explore_models.py:217` says “Every model is fitted on the Training part and scored on the Validation part”. A refused plain fit was fitted and has no score.
- `docs/guide/permutation-importance.md:18` says “The Model card uses this method for each fitted model.” A refused fit has a card with no importance measurement.
- `docs/guide/guided-search.md:45` says “After successive halving, the search takes one candidate per model.” A model can have no eligible candidate left.
- I found no new claim of causation or statistical significance. The new “can flatter the winner’s Validation score” appropriately describes a risk.

## Three costliest stops

1. Whether a later refusal cancels an earlier winning score.
2. Whether the skip affects one fit, both stand-ins or the entire model.
3. Whether a refused plain fit has measured importance or can be opened for prediction.
