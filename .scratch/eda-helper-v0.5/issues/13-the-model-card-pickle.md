# 13: The Model card pickle that hashes differently each run

Type: task
Status: resolved
Blocked by: 01

## What to build

[D17](../decisions.md#d17---the-05-notes-drain-into-this-map), from the 0.5 notes: a Model
card's pickle (`priority-ordered_logit-full`) hashes differently on each run, because the
pickled model holds scipy's unseeded global random state. Found by the Report consolidation's
byte check, 2026-12-17.

- Find each model whose saved file holds state that differs between identical runs (ordered
  logit first; check every model the byte check runs).
- Make the saved file the same for the same run: drop or seed the state the model doesn't
  need to predict, without changing a prediction.
- Remove it from 01's known differences.

## Files

- `eda_helper/model_cards.py`, `eda_helper/predictions.py`, and the model module whose
  saved state differs (`eda_helper/suite_models.py` or the module of the model found).
- `tools/byte_check.py`: only to remove the Model card from its known differences.
- `tests/toolbox/test_model_cards.py`, `tests/toolbox/test_predictions.py`, and the model's
  test file; `tests/repo/test_byte_check.py` only if the known list changes.
- This ticket.

## Done when

- Two identical small explore runs save byte-identical model files, every model.
- A loaded model predicts as before: a test compares predictions.
- The byte check passes with no known difference left.

## Comments

- Tests phase: `test_suite_models.py::test_each_fittable_row_saves_the_same_bytes_whatever_the_global_random_state` (every fittable row and Target type, fitted and pickled under NumPy's global state seeded 1 then 2, as two processes differ; fails only for `ordered_logit`, whose model pickles `stats.logistic` with the global `RandomState`; the same probe across two processes with different `PYTHONHASHSEED` also differed only there) and `test_the_ordered_logit_loaded_from_its_saved_bytes_predicts_as_statsmodels_does` (a guard, passes now: a loaded fit predicts as the fit and as plain `OrderedModel` at its parameters), at the seam `suite_models.model_row(row).fit` + pickle; `test_predictions.py::test_two_identical_fits_save_the_same_file_and_load_to_the_same_predictions` at the seam `predictions.write_model_file` / `load_model_file` (same bytes and hash from two runs, loaded fits predict as saved; fails on the bytes). `tools/byte_check.py` has no known difference to remove (01 found no pickle in any Report folder or packet), so `tests/repo/test_byte_check.py` is unchanged.
- Implement phase: `suite_models._OrderedLogit` gains `__getstate__`/`__setstate__`: its saved state leaves out `distr` (`stats.logistic`, which carried SciPy's global `RandomState`) and a loaded fit sets it back to `stats.logistic`, so nothing a prediction reads changes. Chose drop-and-restore over seeding a private distribution, so the model stays statsmodels' `distr="logit"` path. No change to `model_cards.py`, `predictions.py` or `tools/byte_check.py` was needed.
- Fix phase: the offline policy refused `import pickle` in `test_suite_models.py`, so its two tests now save and load through the Toolbox's own `predictions.write_model_file` / `load_model_file` in a throwaway Study (helper `saved_and_loaded`), the same bytes a run saves; no assertion changed. Regenerated `eda_helper/guide.html` with `tools/build_guide.py` (it carries `_OrderedLogit`'s new docstring). `test_steps_prepare.py::test_raw_comparison_pass_growth` was a timing flake and passed on rerun.
- Review fixes: `test_suite_models.py`'s imports put back in order, its doubled blank line gone, a long line wrapped, and `saved_and_loaded` returns a named `SavedFit(file, loaded)` in place of an indexed tuple.
- Declined (Standards, `distr` written twice): `stats.logistic` is written once in our code; the other mapping from `distr="logit"` is statsmodels' own `__init__`, which the class doesn't own, and the class is only ever built with `distr="logit"`.
- Declined (Standards, run-folder setup in both test files): it is three lines at two seams in two test files; sharing it would mean a new conftest helper outside this ticket's Files.
- Declined (Standards, `ordinal_rows` beside `shared_rows`): `test_predictions.py` doesn't import from another test file, and `shared_rows` needs `test_suite_models.py`'s `planted_columns` and `SETS`; seeds 3 and 7 are a test's fixed draw, like the file's other planted rows.
- Answered (Spec, time-to-event skipped in the same-bytes test): no `ModelRows` fits a time-to-event row (`fit_cox` refuses, as the existing per-model test skips too); explore saves only cox's `CoxModel`, which holds `CoxTerms` (lists, dicts, a centres array), its coefficients array and a dict of floats, no random state, and the time-to-event baseline saves no model file.
- Answered (Spec, byte check): 01 found no pickle in any Report folder or packet, so `tools/byte_check.py` had no known difference to remove; the ticket isn't a speed-up, so it cites no byte-check run.
- Blocked (fixer, `tests/repo/test_row_loops.py`): the row-loop failure is not this ticket's: commit 31b19a6, already on dev before this ticket's base, added `for column in shown.columns` in `eda_helper/report_explore_cards.py`'s Cox card, a file outside this ticket's Files; it needs a fix there (a vectorised check such as `np.isinf(shown.filter(like="hazard ratio")).any().any()`) on dev.
