# 20: explore reads its Unit key as numbers, not text

Type: task
Status: resolved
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
- 2026-12-20, tests phase: `test_clean_dataset.py`'s three `test_a_unit_key_s_*` pin the one reader as `clean_dataset.read_unit_key(folder, column)`, a result whose `.codes` are the stored codes mapped (-1 missing) and `.text_ranks` each level's rank in sorted text order, keeping under 16 bytes a Unit; `test_suite_models.py::test_explore_s_model_columns_hold_the_unit_key_as_numbers_numbered_by_its_codes` (`_model_columns_of`, then `model_rows_of` and `suite_tests.pair_of` by codes) and `test_interactions.py::test_explore_s_model_columns_number_the_tested_units_by_the_key_s_text` (`test_interactions_of` on the model columns equals it on `open_clean_dataset`'s Categorical, and differs by codes) hold the consumers; `test_run_plan.py::test_the_plan_counts_the_units_the_key_s_codes_hold` holds `_opened_dataset.unit_count` from codes (a level no row uses is no Unit); `test_steps_explore.py`'s `small_chunks()` sets `intervals.WEIGHT_CELLS` to 100,000 and `GROWS_PAST_COLUMN_COPIES` is folded into `HELD_TO_COLUMN_COPIES`. `test_memory_budget.py`'s docstring is left for the implementer, once the scaling numbers are in.
- 2026-12-20, implement phase: `clean_dataset.read_unit_key` gives a `UnitKey` (mapped codes, int64 text ranks, levels' text let go); `unit_key_column_of` makes explore's model-column key a float64 of the codes (NaN missing) carrying the `UnitKey` in `Series.attrs` (its `__deepcopy__` returns itself, so pandas shares it); `unit_numbers_in_code_order_of` (NaN back to -1, so the Units number as `cat.codes` did; replaces `suite_tests._unit_key_numbers_of`, used by `model_rows_of` and `pair_of`) and `unit_numbers_in_text_order_of` (`interactions._units_from_key`) number them. `_model_columns_of` keeps the key in its place among the Clean dataset's columns. `run_plan._opened_dataset` counts used codes through a new `_row_codes_of` (also at its two `_codes_of(...)[0]` sites). Left open: the time-to-event units still open through `_opened_columns` as text (unchanged, not from the model columns); the loss-cache key comment untouched; the explore scaling test wasn't run here (`--full` barred this phase), so its numbers are still to cite. `test_memory_budget.py`'s docstring now says explore's every step is held.
- 2026-12-20, fix phase: regenerated `eda_helper/guide.html` with `tools/build_guide.py` (`suite_models.py` is a guide source; its fingerprint moved).
- 2026-12-20, fix phase: `test_the_shipped_rates_are_what_the_tool_writes_from_the_latest_profile` fails at the base too, not from this ticket: `eda_helper/rates.json` says commit a559956 while the latest profile, `runtime-history/2026-12-20-ea4efa2.json`, came in with 08's merge. Rewriting `rates.json` from that profile (`-m eda_helper.runtime_growth <profile> --rates eda_helper/rates.json`) is outside this ticket's Files; left for the maintainer.
- 2026-12-20, review-fix phase: the time-to-event units now read the key through `unit_key_column_of` (its Training and Validation rows) and number it with `unit_numbers_in_text_order_of`, so that step no longer opens the key's text (Spec (a)); `_replay_model_columns` already reads `_model_columns_of`, so it needed nothing. A missing key's rows there are now one NaN Unit where the text array would have mixed text and NaN.
- review-fix phase, answer to Spec on `_interaction_main_effects`: it passes the key to `grid_of`, whose `pair_of` numbers Units by codes once missing rows are dropped, so it numbers them the same whether or not the slice keeps the attrs (pandas 2.2 keeps them through a boolean slice, `.copy()`, `.iloc` and `reset_index`); no edit needed.
- review-fix phase, answer to Standards 2: `_row_codes_of` is renamed `_codes_without_names_of`, so it reads apart from `_codes_of`. It isn't a Unit-code maker beside `intervals.unit_codes_of`: it reads any grouping column's codes (pandas's own `cat.codes`) for the Run plan's counts, which `unit_numbers_in_code_order_of` doesn't (a non-category column there is factorized, not passed as it is). The Unit count is now `np.bincount`'s nonzero count, O(n), not `np.unique`.
- review-fix phase, answer to Standards 3 (UnitKey in `Series.attrs`, `__deepcopy__` returning itself): the tests pin a non-category key column that still numbers by text in `test_interactions_of`, so the ranks must ride on the Series; pandas deep-copies `attrs` at each operation, which would copy the mapped codes and ranks each time, hence `__deepcopy__`. A key column that has lost its attrs still numbers by codes in every code-order reader; only `_units_from_key` and the time-to-event units would fall back, and both read the column straight from `unit_key_column_of`. An ADR in `docs/adr/` is outside this ticket's Files: left for the maintainer.
- review-fix phase, answer to Standards 4: `_model_columns_of` now places the key with one split (the held columns ahead of it, the key, the rest) instead of a sort by a lambda; the order is kept because the columns were opened in the Clean dataset's order before and the byte check holds outputs to that. Its `read_column_index` is the same read `_opened_columns` makes (Message chains): declined.
- review-fix phase, declined (Standards baseline): one function with an order argument for the two Unit numberings. They differ in more than order (code order gives -1 for a missing key, as `cat.codes` did, which `model_rows_of` ranks first; text order leaves NaN for the caller to drop), so one switch would carry two missing-value rules. The float64 round trip is the price of a column `notna()`, slicing and frames read as a number column.
- review-fix phase, Spec's Done-when items (scaling numbers, the Run plan on the example Study, the byte check) and the 16 loss-cache comment and `models` growth need `--full`, the scaling run and the byte check, which this phase may not run; they stay for the finish phase.

Rows for the one-function table (`run_plan._codes_without_names_of` is private to the Run plan's `_codes_of`, so it has none):

| A Unit key read as numbers, none of its text kept | `clean_dataset.read_unit_key`; as a model column, `clean_dataset.unit_key_column_of` (v0.5 20) |
| Each row's Unit as a number in the key's code order | `clean_dataset.unit_numbers_in_code_order_of` (v0.5 20) |
| Each row's Unit as a number in the key's text order | `clean_dataset.unit_numbers_in_text_order_of` (v0.5 20) |
- 2026-12-20, maintainer, answering the first build:
  - The rates failure was dev's (a profile measured under load in `runtime-history/`), fixed
    on dev; this branch now has dev merged in. Don't rebuild `rates.json`.
  - **Files add** `docs/agents/standards.md`, for the one-function rows the Comments propose
    (`read_unit_key` with `unit_key_column_of`, and the two Unit numberings).
  - **The `UnitKey` in `Series.attrs`**: pandas carries `attrs` through some operations and not
    others, so a key that silently drops is a risk. Pass the `UnitKey` explicitly where a
    caller can; keep `attrs` only where the column must travel through code that can't take
    another argument, and then a test holds that it arrives. No ADR.
  - **The time-to-event units** (`steps_explore_models`, `np.asarray(columns[unit])`) are this
    ticket's, as the Spec review found: they number from the new reader too.
  - Still owed by Done when: the explore scaling numbers (that test only, `--full`), the Run
    plan on the example Study, and the byte check against the base.
- 2026-12-20, implement phase (after the maintainer's answers): the time-to-event units now read the key explicitly through a new `clean_dataset.unit_key_in_text_order_of(folder, column, positions)` (text-rank numbers, NaN missing, from `read_unit_key`; `UnitKey.numbers_in_text_order` is the one ranking both it and `unit_numbers_in_text_order_of` use), so no attrs there; `columns[unit]` holds those numbers, so `durations_of`'s first-row-per-Unit reads them as it read the text. The attrs stay on explore's model column alone, which reaches `model_rows_of` and `test_interactions_of` by name (the tests-phase tests pin that interface); `test_interactions.py::test_the_unit_key_reaches_the_interaction_tests_with_the_numbers_of_its_text` holds it arriving through `_replay_model_columns`, and `test_clean_dataset.py::test_a_unit_key_read_at_some_rows_sorts_as_its_text_there` the new reader. `pair_of` needs no attrs (it drops missing rows before numbering). Standards' one-function table has the three rows. Still owed: the scaling numbers, the Run plan on the example Study, the byte check.
- 2026-12-20, second review-fix phase: fixed Standards 1, the codes-as-float64 round trip is now written once, as `clean_dataset._codes_as_numbers` and `_numbers_as_codes` (code order now gives intp codes, not float, the same Units through `unit_codes_of`). Fixed Standards 3: `unit_key_column_of` is renamed `unit_key_codes_column_of`, `unit_key_in_text_order_of` is renamed `unit_key_text_ranks_of`, and `UNIT_KEY_ATTRIBUTE` is renamed `UNIT_KEY_ATTRS_ENTRY`, in the code, the tests and the standards rows. The docstring typo is fixed. Fixed Standards 4: `_model_columns_of` now builds its result in one expression (the columns ahead of the key, the key, the rest). Fixed Standards 6: the Run plan's comment now says what the count holds (a level no row uses is no Unit, as `test_the_plan_counts_the_units_the_key_s_codes_hold` pins), with no claim about prepare. Fixed Standards 7: `unit is not None` is used at both time-to-event sites.
- second review-fix phase, declined Standards 1's two `CODED_TYPES` branches: each opens a measure key differently (a whole column, or one at positions), and a shared helper would only move the branch.
- second review-fix phase, declined Standards 2: there are four readers because of the maintainer's Comment (pass the key explicitly where a caller can, and keep `attrs` only on explore's model column), and its arrival is held by a test.
- second review-fix phase, declined Standards 4's `read_column_index` reach: it is the same read `_opened_columns` makes.
- second review-fix phase, declined Standards 5: `codes` are read-only already, since `cached_column` maps them with `mmap_mode="r"`. The `UnitKey` docstring now says so.
- second review-fix phase, declined Standards 7's separate time-to-event path: the maintainer asked that step to read the key explicitly, not through `attrs`.
- second review-fix phase, Spec (a): the scaling numbers, the byte check, the Run plan on the example Study, and the loss-cache key against the memory bound all need runs that this phase may not make. They are still owed, by the finish phase. Spec (b) was answered by the earlier phases.
- 2026-12-20, fix phase (scaling test): `models` was still 278-451 bytes a row more after the key's fix. Traced at 20,000 and 40,000 rows (tracemalloc snapshots inside the step): (1) the number Target's peak was the elastic net that lists the search's Predictors, whose stated sample (50,000 Training rows by default) isn't at its cap at either of GROWTH_ROWS; `GROWTH_SUITE` now sets `elastic_net.rows` to 10,000, its least, so the sample is capped at both, as `WEIGHT_CELLS` is (flat at a large run's size); (2) `_interaction_main_effects` sliced each column with a boolean mask through `[]`, which makes pandas cache every row's label (`RangeIndex._data`, 8 bytes a row) on the long-lived column's index for the rest of the run; it now slices with `.iloc`, same values and index; (3) the search's loss-cache keys (16's comment) now hold `checkpoints.rows_fingerprint` of the row positions, not their bytes. Numbers now (20,000 to 40,000 rows): `models` 168-246 bytes a row more, every step under 256 (largest: models 246, run_plan_proposal 163, clean_dataset_and_objective 157, confirmation 157, segments_and_leads 157). What's left of models' growth is the search's gradient boosting fit on every Training row (sklearn's own binned copy and design), the generated features (`model_cards.py:914`, about 32 bytes a row, read by the search) and the earlier steps' Checkpoint arrays (`run.py:313`, about 40 bytes a row).
- fix phase: `test_planning_feature_counts_runtime_tracks_rows_and_predictors` (2.59x against 2.5x on a 0.04 s job) passes on its own; nothing this ticket changed is in `_planned_feature_count`, so it was load noise.
- 2026-12-20, finish phase: the byte check against the base, `.scratch/byte-check/839d2ce-d02a439.md`: 2 of 1964 files differ, both the overview's "HTML pages total" MiB notice (0.4596 against 0.4597, 0.5796 against 0.5794), the size noise dev's 0117ba5 takes out (not yet in this branch); every other file, the explore Run plan's Unit counts on the example Study among them, is the same. With the scaling numbers above (every step under 256 bytes a row more, no exemption list) and the loss-cache key now a fingerprint, Done when is met.
- 2026-12-20, maintainer: byte check of the merge against `374ba00` with dev's tool: 1 of 1,964 files differs, the Run plan estimate's measured time in periods' `library.html` (0.1 against 0.2 seconds), per-run noise the check now strips. Every Unit count is the same. Nearby tests on the merge: 542 passed.
