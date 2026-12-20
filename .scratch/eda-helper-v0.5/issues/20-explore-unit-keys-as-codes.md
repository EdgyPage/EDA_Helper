# 20: explore reads its Unit key as numbers, not text

Type: task
Status: open
Blocked by: 04, 19

## What to build

From [07's findings](../research/07-memory-at-size.md). Pure fixes: every output stays the
same, held by the byte check ([D08](../decisions.md#d08---the-byte-check-is-the-gate)).

- **Why it grows.** explore's model steps open the Unit key through `open_clean_dataset`
  (`steps_explore_model_rows._model_columns_of`, and the Run plan's `run_plan._opened_dataset`
  through `_columns_and_types`). That reads the key's levels file, one text for each Unit (a
  key such as `order_id` has as many levels as rows), decodes it from JSON and builds a pandas
  Index with a hash table over it; the Categorical keeps them for the whole step. At 40,000
  rows that is about 75 bytes a row of the step's peak (`cache.py:253`'s decode, 47;
  `clean_dataset.py:239`'s Index, 26), the standard's own worst case ("a key of about a
  million distinct strings"). `models` grows 309-346 bytes a row more, past the bound;
  `segments_and_leads` and `confirmation` 204-226 for the number Target; the Run plan 159-163.
- **Two numberings today.** The Units are numbered for resampling in two orders, and each
  must stay as it is or the resamples move:
  - by the key's codes: `suite_models.model_rows_of` (`key.cat.codes`) and
    `suite_tests._unit_key_numbers_of`;
  - by the key's text, sorted: `interactions._units_from_key` (`key[present].to_numpy()`
    holds the text, which `intervals.unit_codes_of` sorts) and the time-to-event scores
    (`steps_explore_models`, `np.asarray(columns[unit])`).
- **The change.** One reader of a Unit key that never keeps its text (in `clean_dataset.py`
  beside `open_clean_dataset`, or `cache.py`): the stored codes as they are
  (`cache.cached_column`, mapped, not counted), -1 for missing; and, for the consumers that
  number by text, each level's rank in sorted text order, read once from the levels file,
  kept as whole numbers, the text let go before the step's work. The model columns hold the
  key as these numbers, not as a Categorical, and each consumer above numbers its Units from
  the one it reads today. `research/07/unit_key_probe.py` numbers explore's model rows from
  the codes alone: the same Unit numbers, 37 bytes a row more where today's path grows 129
  (250,000 to 500,000 rows).
- **The Run plan.** `_opened_dataset` counts Units from `_codes_of(key)`, which builds a list
  of every level's text. Count them from the codes; a Clean dataset's key levels are each
  used (prepare writes them by `pd.factorize`), so the count is the same; check it on the
  example Study. effects' Run plan reads the same function, so 21 needs nothing more there.
- **The test's resample batch.** explore's scaling test runs with `fewer_resamples()` (20
  resamples), where a batch of `intervals.unit_resampled_intervals_of` never reaches its
  `WEIGHT_CELLS` cap and so holds 20 times the rows: the yes/no Target's
  `segments_and_leads` (351) and `confirmation` (367) grow past the bound only for that.
  At the Toolbox's 2,000 resamples the same measures are flat (-12 and 9 bytes a row more,
  `research/07/resample_batch_probe.py`). In `small_chunks()`, shrink `intervals.WEIGHT_CELLS`
  (to about 100,000) so the batch is at its cap at both of `GROWTH_ROWS`, as a large run's
  is. The draws don't change: each resample draws in turn from one generator, whatever the
  batch ([D09](../decisions.md#d09---random-draws-dont-depend-on-chunks)).
- **The tests' bound.** With 19's fix and these, take `distributions`, `models`,
  `segments_and_leads` and `confirmation` off `GROWS_PAST_COLUMN_COPIES` in
  `test_each_step_s_memory_grows_by_a_few_column_copies_as_the_rows_double`, so every step is
  held under 256 bytes a row more. If `models` stays over after the key's fix (the rest of its
  growth is a dozen row-length arrays of the search's generated features and the interaction
  tests' features, 16-32 bytes a row each: `model_cards.py:914`, `suite_transforms.py:520`,
  `steps_explore_interactions.py:428`, `interactions.py:681`), find which of them outlive
  their use and let them go, or bring its number to the maintainer before keeping it on the
  list.

**A result change the user may choose instead (D07), not part of this ticket:** number the
Units by code everywhere, one numbering, so no consumer needs the text ranks. It moves the
interaction tests' and the time-to-event scores' resampled intervals and p-values (different
Units fall in each resample), so it needs its `CHANGES.md` line and makes the version 0.5.0
([D01](../decisions.md#d01---the-version)). The pure change above doesn't need it.

## Files

- `eda_helper/clean_dataset.py` or `eda_helper/cache.py`: the one reader of a Unit key's
  numbers.
- `eda_helper/steps_explore_model_rows.py` (`_model_columns_of`), `eda_helper/suite_models.py`
  (`model_rows_of`'s key), `eda_helper/interactions.py` (`_units_from_key`),
  `eda_helper/suite_tests.py` (`_unit_key_numbers_of`), `eda_helper/steps_explore_models.py`
  (the time-to-event units, `_replay_model_columns`), `eda_helper/steps_explore_interactions.py`
  (`_interaction_main_effects`' key), `eda_helper/run_plan.py` (`_opened_dataset`).
- `tests/toolbox/test_clean_dataset.py` (or `test_cache.py`), `test_suite_models.py`,
  `test_interactions.py`, `test_run_plan.py`: each consumer numbers its Units as before.
- `tests/toolbox/test_steps_explore.py`: `small_chunks()` and the exemption list.
- `tests/toolbox/test_memory_budget.py`: its docstring's sentence naming explore's steps as
  findings for 0.5.

## Done when

- explore's scaling test holds every step under 256 bytes a row more with no exemption list,
  or the maintainer has answered what is left; its numbers cited here.
- The byte check passes against the base: no output moved.
- The Run plan counts the same Units on the example Study.

## Comments
- 2026-12-20, maintainer, from 16: each loss-cache key stores the raw row positions, 2.9 MB at 20k rows and 8.6 MB at 45k. Check it against the memory bound while here; key by a hash of the rows if it matters.
