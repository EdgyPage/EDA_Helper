# 28: A search candidate whose chances are missing is skipped, not a stop

Type: task
Status: open
Blocked by: -

## What to build

Seen in passing by [16](16-verifying-one-rung-when-the-rungs-coincide.md) (its
[findings](../research/16-one-rung.md)), not yet checked in a whole run: on scikit-learn's
wine data, multinomial logit fits but predicts missing chances for some Validation rows, and
the search's loss raises a refusal instead of returning None, so it may stop the models step
instead of skipping that one candidate. First reproduce it with a failing test (a small
class Target where one candidate predicts a missing chance). If it reproduces, the search
skips that candidate, scored as not fitted, and the search's path says why; any other
candidate and every pick stay as they are. If it does not reproduce through explore, close
this ticket with the test and the reason.

## Files

- `eda_helper/search.py` and `eda_helper/halving.py`, where the loss is asked.
- `tests/toolbox/test_steps_explore_search.py` (or the halving's test file).
- This ticket.

## Done when

- The failing test reproduces it, then passes; or the ticket says why it can't happen.
- The byte check against the base shows every Workflow the same (the example Study has no
  such candidate).

## Comments
