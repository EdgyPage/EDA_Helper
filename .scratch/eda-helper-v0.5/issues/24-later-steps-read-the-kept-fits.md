# 24: Segments and confirmation read the models step's fits back

Type: task
Status: open
Blocked by: 20

## What to build

From [05's findings](../research/05-profiling.md). A pure speed-up: every output stays the
same, held by the byte check ([D08](../decisions.md#d08---the-byte-check-is-the-gate)).

- **Why it refits.** `segments_and_leads` and `confirmation` each fit every model of every
  Target again (`steps_explore_models._rows_and_fits_again_of`, `_fitted_again`: the plain
  fits, the kept interaction fits and the search's candidates, `_searched_again`), so each
  explore run fits its final models three times. Since 04 (D13) the models step keeps each
  plain fit under its design's fingerprint (`steps_explore_model_rows.kept_fits_of`, a Models
  Checkpoint under `("fits", target)` and its file under `models/`), and the runner writes
  every final fit, the search's included, to `models/<target>/<name>.pkl` with its hash in
  `models.json`.
- **What it costs.** The full build of 2026-12-19 (50,183 orders): 333 s of fits in
  `segments_and_leads` and 339 s in `confirmation`, 11 minutes. At 2,504 orders the fits
  again took 52 s of `segments_and_leads`' 830 s (`research/05/probe_segments.py`), and,
  under a profiler, 98 s and 122 s of the two steps.
- **The change.** The fits again read back each fit the models step kept: the plain fits
  through the same `KeptFits` the models step uses (the design fingerprint decides; a fit
  whose design differs is fitted as today), and the search's candidates and kept interaction
  fits from the run's model files by their hash. A fit that can't be read (a missing or
  changed file) is fitted again as today, with nothing printed but its usual line. The step
  keeps its "every model fitted again" inner line, now naming how many were read back.
- **What must not change.** Each fit read back is the fit `_fitted_again` makes today: the
  byte check holds it, as 04's byte check held the models step's own read-backs.

## Files

- `eda_helper/steps_explore_models.py` (`_rows_and_fits_again_of`, `_fitted_again`,
  `_searched_again`), `eda_helper/steps_explore_model_rows.py` (`kept_fits_of`,
  `FitCheckpoints`), `eda_helper/run.py` (handing the later steps the runner's `load`, as the
  models step has it), `eda_helper/steps_explore_segments.py`,
  `eda_helper/steps_explore_confirmation.py`.
- `eda_helper/segments.py`, `report_explore_leaderboards.py` and, if needed for their
  imports, `tools/toolbox_registry.py`, for the shared ranking filter in Comments.
- `tests/toolbox/test_steps_explore.py`, `test_run.py`: a walk's later steps fit nothing the
  models step kept (count the fits at `suite_models.fit_or_rebuild` and `fitted_on_list`),
  and fit again what they can't read.
- This ticket.

## Done when

- The byte check passes against the ticket's base.
- A test counts the fits in `segments_and_leads` and `confirmation`: none for a design the
  models step kept.

## Comments

- Maintainer, after 28 and 63. When taking up the later steps, consolidate the two
  filters for ranked Leaderboard rows. `report_explore_leaderboards._ranked_rows_of`
  and `steps_explore_segments._ranked_leaderboard_of` both leave out refused rows
  with no slot. Keep the Artifact lookup in the steps and the filter beside
  `segments.leaderboard_of`, called by the Report and the steps. Check the rules for
  imports in `tools/toolbox_registry.py`. Test a short board with a refusal, and
  commit this refactor separately.

- `steps_explore_models.py` is 20's, then 06's follow-on's ([the map](../map.md), "Who owns
  which file"); this ticket goes after 20 and in a different stage from 06's follow-on.
