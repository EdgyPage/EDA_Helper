# Beginner reader: ticket 15, quantile fits made once

Read on the newest Opus (`.claude/agents/beginner-reader.md`) over `git diff 6cbe49e --
eda_helper/` before the commit, the docstrings and comments the ticket changed (no refusal
message, Report sentence, guide entry or public name changed). Advisory only. Line numbers are
the uncommitted tree's. The reader noted the diff also changes code (a `fitted_models_of`
argument, `QUANTILE_ROWS`, `predict_quantile`'s body), which the code review covers.

## Real confusion

1. **`suite_models.py:63-66`, module docstring**: "Explore fits the same models again in its
   later steps ... each quantile regression ... is fitted once" said the models are fitted
   again, then that this one is fitted once; the line above still showed the call as
   `fitted_models_of(rows, added)`, with no third argument. Reread.
2. **`suite_models.py:284-285`**: "`estimator` is ... for a quantile regression, its
   coefficients alone" read as the `coefficients` field, which is a table, until
   `_quantile_model_of` showed an array of its coefficient column. Reread.
3. **`suite_models.py:871-873`, comment**: "(until statsmodels' remove_data drops them)" sent
   the reader looking for where `remove_data` runs; nothing calls it now. It read as history.
4. **`suite_models.py:611-615`**: "from an earlier call on the same rows ... left out with no
   warning" left open what happens when the rows differ or a name is misspelled. A moment.

## Small wording stops

5. **`suite_models.py:165`**: "by explore's models step", where `steps_explore.py` calls it
   "step 6". Two names for one step.
6. **`suite_models.py:880-883`**: "built that way after its fit, and rebuilt from the table,
   with no fit" held too much in one clause.
7. **`suite_models.py:883`**: "The table keeps every digit": does the CSV round? The table
   passes in memory, so the claim holds.
8. **`steps_explore.py:1479-1480`** (and `fitted_models_of`): "which gives the same
   predictions" stated as certain; "exactly, since a prediction reads only the coefficients"
   would back it.

**Most costly:** 3, then 1, then 2.

## What the maintainer changed

All eight were wording, fixed before the commit: the module docstring now says the Segments and
Confirmation steps call `fitted_models_of` again with a third argument, `quantile_coefficients`,
and that each quantile regression is fitted only once (1); `estimator` is "the array of its
coefficients, the `coefficient` column of `coefficients`" (2); the comment says the results,
which hold the sample's rows, are let go, with no "until" (3); the caller's part (the same rows,
names as `model_name_of` writes them) stays the docstring's "from an earlier call on the same
rows, by model name", the one caller building the names with `model_name_of` (4, answered);
`QUANTILE_ROWS`' comment names "explore's models step (step 6)" and "the Segments and
Confirmation steps" (5); `_quantile_model_of`'s docstring is three short sentences, and says the
table keeps every digit in memory and in a Checkpoint (6, 7); both "same predictions" now say
"exactly the same, since a prediction reads only the coefficients" (8).
