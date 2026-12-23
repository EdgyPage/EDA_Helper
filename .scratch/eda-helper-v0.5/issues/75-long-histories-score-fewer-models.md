# 75: A long history scores only the models it needs on Confirmation

Type: task
Status: resolved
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
- 2026-12-23, tests phase. `tests/toolbox/test_steps_explore.py`: four `test_a_long_history_...` tests (the first three on a number and a three-class Target) and `test_a_network_left_out_of_a_long_history_s_scores_still_limits_their_rows`, through `steps_explore_confirmation.confirmation`, counted at its `confirmation_scores_of` call and held to the same step scoring every model. They pin a `why_scored` column (`chosen`, `for the Leads`, `baseline`), only in long histories so the byte check stays the same, and "compared on Validation only" in the caption where a model was left out. Scoring the Bayesian network narrows every model's Confirmation rows, so a long history must keep those shared rows when the network itself isn't scored.
- 2026-12-23, implement phase. `steps_explore_confirmation._Candidates` holds the chosen models, those with Segment tables (`compared_models` in the Segments profile) and the ones to score, kept in fit order since score ties follow it. No kept number depends on which others are scored except through the network's shared rows, which a long history keeps while the network was fitted. The search's gain, the winner checks and the cost check read only models marked for Confirmation, so they lose none; the coverage table lists only the scored models. Choice left open: where the network shares no Confirmation row and is not needed, the caption no longer calls its score unavailable and the winner checks run, as in a shorter history. No guide or Copilot text said every model is scored. Outside Files: `tests/toolbox/test_bayesian_network.py` calls the two changed functions with `_Candidates`. The byte check and the beginner reader are still to run.
- 2026-12-23, review fixes. Standards: all five fixed (`why_scored` maps a dict, `left_out_count_of`, `network_limits_rows`, `tests_persistence`, `verb`).
- 2026-12-23, review fixes. Spec 4, which settles the implement phase's "Choice left open": the base's behaviour is restored. A long history whose fitted network shares no complete Confirmation row says its score is unavailable and skips the winner checks, whether or not the network is needed, since this ticket only scores fewer models. `test_bayesian_network.py` holds it at `_confirmation_scope`.
- 2026-12-23, review fixes. Spec 3: `CHANGES.md` now names the coverage, calibration, confusion and error tables, which also list only the scored models.
- 2026-12-23, review fixes. Spec 1 and 2 not done here: the byte check compares commits and the reader reads the final caption, so both, with the Answer and Status, are left to the finish phase.
- 2026-12-23, wording phase. The beginner reader's report is [reports/75-beginner-reader.md](../reports/75-beginner-reader.md), saved verbatim but for its worktree path, written `<user folder>`. Fixed: what `chosen` was picked for (stop 1); `for the Leads` is a model not picked, and the Leads' check reads models "picked or not" (stop 2, in part); "shows again" for "persisted" (stop 3, in part); `CHANGES.md` says "on its own" and points to the Segment tables change (stop 4); why the others were left out (stop 5, in part); a long history's title names those for the Leads (stop 6); the two columns' explanations sit together in the columns' order (stop 11, in part). For the user: stops 7 and 8, on the Bayesian network, need new statements in the caption. Left as older shared text: stops 9 and 10.

## Answer

With three or more years of history, Confirmation scores the models chosen on Validation and those
with Segment tables, each once, and no other. The scores kept, the Leads, their persistence, the
Segments and the claims equal the base's, which the tests hold on a number and a three-class Target.
The table's `why_scored` column says why each model is there. A result change (D38), in `CHANGES.md`.

The byte check, `30b285a` against `eaa9946` ([result](../../byte-check/30b285a-eaa9946.md)): pass: 3002 files are the same once per-run noise is out.
