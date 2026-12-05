# The `.npz` Checkpoint

Type: task
Status: resolved
Blocked by: 14

## What to build

D09 Q6: a Checkpoint keeps its arrays in a NumPy `.npz` file beside its JSON, which keeps only
the small fields (today explore's `distributions` step writes a 91 MB JSON Checkpoint,
research 08). The fingerprint covers both; loading reads the arrays only when asked. A
Checkpoint written before this change still resumes, or is treated as stale and the step runs
again, as the Comments record.

## Files

- `eda_helper/checkpoints.py`
- `tests/toolbox/test_checkpoints.py`

## Implements

D09 Q6.

## Done when

- A run resumes from `.npz` Checkpoints to the same Report on the example.
- A changed array changes the fingerprint.
- Memory: loading a Checkpoint without its arrays keeps the peak flat as the arrays double;
  saving doubles in time at most 2.5 times as the rows double.
- Nothing a user sees changes; the Definition of done.

## Comments

- Tests phase: `tests/toolbox/test_checkpoints.py` pins the seam `write_checkpoint` / `write_piece_checkpoint` / `saved_result` / `piece_results` / `piece_lines` / `steps_to_run` / `progress_text`: `test_saving_leaves_only_the_step_s_checkpoint_files` (now `<step>.json` and `<step>.npz`), `test_a_checkpoint_s_json_keeps_only_the_small_fields`, `test_a_result_and_its_pieces_load_back_exactly_from_their_npz`, `test_a_changed_array_makes_its_step_run_again`, `test_a_changed_array_makes_a_long_step_do_its_pieces_again` (the .npz rewritten with every array changed, read with `allow_pickle=False`), `test_a_checkpoint_from_before_npz_is_stale_and_its_step_runs_again` (the choice taken: an older all-JSON Checkpoint is neither read back nor refused, its step runs again), `test_loading_a_checkpoint_without_its_arrays_keeps_the_peak_flat` (`scaling.check_peak_flat`, 100,000 to 200,000 rows) and the slow `test_saving_a_checkpoint_scales_with_its_rows` (`scaling.check_time_scales`, `scaling.ROWS`). The round-trip and saving-time tests pass today as guards; the other six fail for the missing `.npz`. "Resumes to the same Report on the example" is held by the existing resume tests in `test_run.py` and `test_steps_explore.py`, which run through this module unchanged.
- Implement phase: `checkpoints.py` writes each step's arrays (a table's numpy columns of numbers, dates and time spans, a category's codes, a nullable number or yes/no column as values plus a missing mask, a sample's rows) to `<step>.npz` (uncompressed `np.savez`, read back with `allow_pickle=False`, each array only when named), and the rest to `<step>.json`, which names each array and keeps the SHA-256 of the .npz's bytes under `"arrays"`. Both files are written beside their places, then swapped in npz first. One reader, `_step_file_under`, accepts a step's JSON only when its fingerprint matches and its `"arrays"` hash matches the .npz on disk (hashed a block at a time, so the peak stays flat). Every reader goes through it. Text and object columns stay in the JSON. An older all-JSON Checkpoint, which has no `"arrays"`, is stale (the tests phase's choice). `write_piece_checkpoint` reads the earlier pieces' arrays back and writes them again with the new piece's.
- Fix phase: `test_the_odds_ratio_s_time_scales_with_its_rows` failed on timing noise, not this ticket (no change to `effect_sizes.py` or `scaling.py`; it passed 2 of 3 reruns here). The worktree is based on e877db0; dev's 1da4d4d (a scaling test times a quick job over a batch of runs) fixes it, so it is left to the merge. A second fix phase found it failing 3 of 3 reruns alone: the cause is `effect_sizes.py`'s 64-bit copies of a yes/no group outgrowing the cache at 500,000 rows, which dev's 2a0f4ee fixes. Both files are outside this ticket's Files, so it is still left to the merge.
- Review fixes: `_file_fingerprint` is now `_sha256_of_file` and `_saved_arrays` is now `_open_saved_arrays`. `_write_step_files` writes a new dict with `"arrays"` and leaves the caller's `step_file` as it was. `_step_file_under`'s checks are one `_is_current`, which `_next_step_line` calls on the JSON it has already read, so it reads the JSON once. `write_piece_checkpoint` no longer builds earlier pieces again: `_pieces_kept_besides` copies their arrays across by the names each piece records under `"array_names"`, and `_add_array` picks a name no array has. The new test `test_a_piece_saved_again_replaces_its_arrays_and_keeps_the_others` holds this.
- Declined, the shared file hash with `lineage.script_hash_of`: `lineage.py` is outside this ticket's Files. The two also differ: a Checkpoint's .npz can be tens of MB and is hashed a block at a time to keep the peak flat (the peak test holds this), and a file that is gone gives None. The script hash reads a small script whole. Bringing both under one streaming function in a lower module is left to the maintainer.
- Declined, rows for the one-function table: `_sha256_of_file`, `_add_array` and `_pieces_kept_besides` are private to `checkpoints.py` and have no caller outside it, so none is a recurring task of the Toolbox. If the shared file hash above is made, it gets the row "A file's SHA-256, read a block at a time".
- Declined, the piece-count scaling test: each piece's arrays are now copied across, not built again. The step then holds every earlier piece's arrays at once, which is at most the whole result that `write_checkpoint` holds when the step finishes. A long step has a few Targets or models, so writing the .npz again for each piece costs little beside the work of the piece.
- Declined, the mirrored dtype switch in `_column_json` / `_column_from` and the bare `arrays` dict: the writer and reader are a pair, mirrored by design, and the round-trip tests catch a branch added to only one of them. A record wrapping one dict would add a type and change nothing it does.
