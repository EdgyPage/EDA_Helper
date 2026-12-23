# 75: A long history scores only the models it needs on Confirmation

Type: task
Status: open
Blocked by: none

## What to build

[D38](../decisions.md#d38---a-long-history-scores-only-the-models-it-needs-on-confirmation). A
**result change** ([D07](../decisions.md#d07---a-speed-up-should-move-no-number)) for a Study with
three or more years of history. `steps_explore_confirmation._confirmation_candidates_of` then scores
every compared model on Confirmation, though the Leads' persistence reads only the models with
Segment tables (at most five a view, 0.5's 63). Score the chosen models, as a shorter history does,
and those with Segment tables, each once.

- The score of each model still scored is unchanged, and so are the Leads, their persistence, the
  Segments and every claim. If a shared resample or a ranking makes a kept model's number depend on
  which others are scored, say so here and keep the number the same.
- The table marks which models were chosen and which are there for the Leads, and its caption says
  that the others were compared on Validation only.
- Anything else that reads the wider set (the search's gain, ranking stability, the coverage and
  cost checks) keeps what it needs or is shown not to read it.

## Files

- `eda_helper/steps_explore_confirmation.py`, and the Confirmation pages' writers if their text
  names the wider set.
- `tests/toolbox/test_steps_explore_confirmation.py` or the file holding its tests, and the
  Report's Confirmation tests.
- The guide and Copilot text that says every model is scored, if any, `CHANGES.md` and this ticket.

## Done when

- On a small three-year Study with more than five models, only the needed models are scored, counted
  at the scoring call, and the kept scores, Leads and claims equal those of the base.
- The byte check is the same: no example run has three years. If one does, its differences are listed.
- The beginner reader has read the caption, and its report is linked here.

## Comments

- 2026-12-23, maintainer. Built beside 54 and 73. Leave `steps_explore_models.py` alone.
