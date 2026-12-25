# 21: Raw data is hashed, and every packet file traced

Type: task
Status: resolved
Blocked by: 20

## What to build

[D05](../decisions.md#d05---the-data-stays-in-the-study-and-is-hashed) and
[13](13-tracing-every-number.md).

- SHA-256 of each Raw data file's bytes, with its name and size, taken when it is read.
- The packet gains the cleaning scripts and, for each row, its number in the source, its Split part and whether the
  models read it. No business data.
- `trace.json`, one a run: for each packet file its hash, the step that made it, and what that step read, back to the
  Raw data. Column hashes stay in the Study.
- **A cleaning script gives the same result whatever memory is free.** `read.rows_per_chunk` sets a chunk by free
  memory, so a script that uses a chunk's mean can change its answer. Fix the size for cleaning, or record it.

## Files

`steps_prepare.py`, `cache.py`, `clean_dataset.py`, `docs/main-readme.md`, `read.py`, `cleaning.py`, `split.py`, `report_publish.py`, `records.py`, tests, `CONTEXT.md` for trace, `CHANGES.md`.

## Done when

- Tests: every packet file is in the trace, and following any one leads to a Raw data file; one changed byte changes
  the hash; the packet holds no cell of the data; cleaning gives the same bytes at two amounts of free memory.
- The hash's cost on the example Study is measured.

## Comments

- **Tests phase.** The seams are `read.raw_file_records(sources)`, one record a file with `source`, `name`, `bytes` and
  `sha256`, a zip being one file (`test_read.py`); `cleaning.cleaned_raw_chunks`, whose chunks may not follow the free
  memory, while `raw_chunks` still may (`test_cleaning.py`); and the Data packet a finished run leaves, read from a small
  prepare run and explore run (`test_trace.py`, new). The packet's shape as the tests fix it:
  - `trace.json` holds `raw_data` (each file's path in the Study, to its `bytes` and `sha256`), `steps` (each step, to
    its `reads`: names of steps, Raw data files or anything else it read) and `files` (every packet file but the trace,
    to its `sha256` and `step`). An explore run's steps lead back through the Clean dataset to prepare's.
  - `rows.csv` holds `source` (its path in the Study), `row` (its number in that source from 0, as `read.py` numbers it,
    before any row is dropped) and `part`, then in explore `models_read:<target>` for each Target, since each Target's
    models read other rows.
  - `cleaning/<script>` holds each script as prepare ran it.
  - The tests edit the Raw data and the script after prepare, so explore must take the hashes, the row numbers and the
    script from what prepare saved, not from the Study's files now.
  - "No cell of the data" is tested on `rows.csv` and `trace.json`: the packet's older Artifacts already show example
    values and category names.
- **For the implement phase.** Prepare's row numbers, hashes and scripts must reach the Clean dataset, so
  `steps_prepare.py`, `clean_dataset.py` or `run.py` probably need an edit outside Files. `test_trace.py`'s time for
  CI's shards isn't measured yet, as its tests fail.
- **Implement phase.** Built in Files: `read.raw_file_records`; one chunk size for a source a Cleaning script reads
  (`raw_chunks(cut_alike=)`, about 4 MiB of text), while other sources still follow the free memory; each script's text in
  its `CleaningScriptRecord`; and the packet's `trace.json`, `rows.csv` and `cleaning/`, all read from the Clean dataset
  (`report_publish.py`). **Blocked:** prepare doesn't save the hashes or the row numbers yet, which needs edits outside
  Files, so 10 of `test_trace.py`'s 14 cases still fail here. With these edits in a scratch copy, all 14 pass, as do
  `test_cache.py`, `test_clean_dataset.py` and `test_steps_prepare.py`:
  - `steps_prepare.py`: `raw_data_profile` puts `raw_file_records` in each source's `files`, and `_cleaned_stream` numbers
    each chunk's index on through every source;
  - `cache.py`: `write_column_cache` saves that index as `read.SOURCE_ROWS_FILE`;
  - `clean_dataset.py`: `write_clean_dataset` copies that file from the column cache.
  - Choices: a step's `reads` are all it was given (the Run file, the run's data, the steps before it), since what it opened
    isn't recorded. `models_read:<target>` is made again from the models step's record. It doesn't tell a Bayesian
    network's rows apart, and a time to event has none. A run on several Clean datasets gets a `clean_dataset` column in
    `rows.csv` and a folder for each under `cleaning/`.
  - Not covered: the hash is taken in prepare's first step, so Raw data edited between that step and a later one of the
    same run isn't noticed.
  - Hash cost on the example Study: 3 files, 2.5 MB, in 0.005 s (0.05 s the first time), against 0.45 s to read them once.
  - Outside Files, as routine edits: `steps_prepare.py` keeps the script's text out of the preparation history a Report
    shows; `test_records.py` lists the new record and field; `test_predictions.py`'s chunk-size test expects chunks a script
    reads to ignore the free memory.
- 2026-12-25, maintainer. The three blocking edits are allowed and in the tree: prepare saves the hashes and each row's
  number, and the Clean dataset keeps them. `docs/main-readme.md`'s paragraph on the packet names the new files. The
  rows a time-to-event model read are 25's to save, with that model's script.
- **Fix phase.** `report_publish.py` finds the exported Clean dataset by the name the export gives, or, where the
  export is kept from its Checkpoint, by the preparation history the Report links, so it takes no private
  name. It matches each Target's profile to its models' record, which may name no Target.
  - `test_trace.py`'s `rows_of` reads `rows.csv` with `csv`, since the offline policy refuses `read_csv` in tests; every
    assertion stands.
  - Routine edit: `test_run.py`'s `results_by_file` compares `trace.json` without its hashes of the run's
    own records of its time and memory, which differ between any two runs.
- **Review fixes.** Fixed: `read.py` hashes with `run_file.hash_of_file`; `rows.csv` is written one Clean
  dataset at a time, and each Target's replayed rows are let go of before the next's; clearer names
  (`_CleanOrigin`, `made_from`, `_script_without_text`); one loop in `_refresh_packet`; `docs/main-readme.md` now does
  name the new files, which the 2026-12-25 comment said before it was so; `CHANGES.md` says a Bayesian network may read
  other rows.
  - Growth evidence, in `test_trace.py`: `test_writing_the_rows_scales_as_the_rows_and_the_targets_double` (2.03x for
    250,000 to 500,000 rows, 1.49x for 4 to 8 Targets, bound 2.5x) and
    `test_writing_the_rows_keeps_its_peak_flat_as_the_targets_and_datasets_grow` (1 to 8 Targets, 1 to 4 Clean
    datasets). Both stand in for the models step's replay, so they measure the writing, not the replay itself.
  - Declined, for the maintainer: the file names in `paths.py`, and a module of its own for the packet's origins (a row
    in `tools/toolbox_registry.py`), since both files are outside Files.
  - Declined: `_clean_origins_of` still looks for a kept export's Clean dataset by its preparation history, since a
    Checkpoint keeps no name of it (Fix phase, above).
  - Declined: a step's `reads` stay what it was given, as `CONTEXT.md` and `CHANGES.md` say; what a step opened isn't
    recorded anywhere, and too long a list still leads to the right Raw data. `report` made the files no step did.
  - Declined: refusing Raw data edited while a run is under way would be a new stop for the person, the user's to
    decide. Until then the hash is that of the file just after prepare's first read.
  - Declined: a script that isn't UTF-8 stays refused, as `CHANGES.md` says, since the packet keeps a copy of its text.
  - Open: no ticket is named for the rows a Bayesian network read. 25, which replays every model, is the likely one.
  - Routine edit: `tests/file_seconds.json` holds `test_trace.py`'s time.

  **Rows for the one-function table**

  | Task | The one function |
  |---|---|
  | Each Raw data file's size and hash | `read.raw_file_records` |
  | Each row's place in the Raw data, its Split part and whether a Target's models read it, as `rows.csv` | `report_publish._write_rows` |
  | The trace of a Data packet's files, back to the Raw data | `report_publish._write_trace` |
- **Wording phase.** The beginner reader's report is [reports/21-beginner-reader.md](../reports/21-beginner-reader.md)
  (its absolute path written as `<user folder>`, as git holds no local path). Fixed: in `CHANGES.md`, stop 3 (run
  prepare again, then explore on what it exports), stop 6 (the sentence split; a time to event has no column) and stop
  10's "cut the same"; in `docs/main-readme.md`, stop 2 (how a row's number counts), stop 8's "hash", and the names
  `reads` and `report` in `trace.json` (part of stop 4, and stop 5); in `read.py`, stop 11.
- **For the user, as each adds or changes a claim.** What `models_read:` False and True mean (stop 1); that `reads` can
  list more than a step used, with an example of following a file back (stop 4); `models_read:` and several Clean
  datasets in the README (stop 7); what a hash is for (stop 8); that a script using its chunk's mean may answer
  differently than in 0.5 (stop 10); and the four sentences the report says claim more than they show.
- **Left undone.** Stop 9: how to save as UTF-8 in the refusal, and, outside Files, `cleaning_template.py` and
  `copilot/07-fixing-a-refusal.md`, where the refusal matches both P3 and P6.
- 2026-12-25, maintainer's fixes after the review and the reader. These answer the lines above that were declined or
  left for the user.
  - **Raw data changed mid-run.** Prepare hashes each file before its first read, again once the typed columns are
    written, and again after the comparison with the Raw data, where it makes one. Where two differ, the run prints a
    warning at the export, the Report's opening shows it, and the preparation history lists the files in
    `raw_files_changed`. The trace holds the hash of what the Clean dataset's columns were read from. A file changed after
    prepare's last read gives no warning, since nothing was mixed.
  - The warning's advice needed a fix to work: a new prepare run reused the typed columns an earlier run had read from
    the file's old bytes, as their name holds the file's name alone. The runner now reuses them only where their saved
    hashes match. Their names, and so the seed a run picks, are unchanged.
  - A file that grew mid-run would have shifted the row numbers of every source after it. Each row's place now holds its
    source and its number there (`read.source_places`), 8 bytes a row in place of 4. A row past the data quality step's
    marks is kept, where it stopped the step with NumPy's own error.
  - `trace.json`'s key `reads` is now `given`. A script that isn't UTF-8 is refused as such before it is read as Python,
    since one with an accented letter in a string was refused as a fault on "line 2" with no text.
  - Outside Files: `run.py`, `report_prepare.py`, `test_records.py` (the two new fields), `test_report_prepare.py` and
    25's Comments, which now name the rows a time to event and a Bayesian network read.
  - Tests: `test_trace.py`'s three on a file changed mid-run, after the last read and before a new run;
    `test_report_prepare.py`'s on the Report's warning; `test_cleaning.py`'s on the refusal.
    Growth, at their own settings: `test_trace.py`'s two scaling tests, and `test_steps_prepare.py`'s
    `test_memory_stays_flat_as_the_rows_grow` and `test_raw_comparison_export_memory_growth`, pass.

  | Where | Before | After |
  |---|---|---|
  | `CHANGES.md` | Every Data packet file can be traced back to the Raw data. | The Data packet shows which step made each file, and which Raw data that step could have read. |
  | `CHANGES.md` | a fingerprint that changes if one byte does | A hash is a fingerprint that changes if one byte does, so you can check that a file is the one the run read. |
  | `CHANGES.md` | what that step was given to read | what that step was given, which can be more than it used |
  | `CHANGES.md` | a `models_read:` column for each Target says whether its models read the row | True means the Target's models were fitted on the row or scored on it, and False means the Split left the row out, or the row lacks a value the models need. |
  | `CHANGES.md` | A Cleaning script gives the same result whatever memory is free. | How much memory is free no longer changes what a Cleaning script returns. |
  | `CHANGES.md` | (nothing) | Those can differ from the chunks 0.5 cut, so a script that uses its chunk's mean may answer differently than in 0.5. That mean is still of one chunk's rows, not of the whole source. A script that draws random numbers can still differ from run to run, unless it sets its seed. |
  | `CHANGES.md` | (nothing) | The entry "Prepare warns when a Raw data file changes while the run is under way." |
  | README, step 13 | The packet also shows where its files came from. | The packet also shows which step made each of its files, and what that step could have read |
  | README, step 13 | under `reads`, what that step was given to read | Under `steps`, `given` lists what each step was given, which can be more than it used. |
  | README, step 13 | (nothing) | What to compare a hash for; an example that follows `table/types-form.csv` back; what to do when a Raw data file changes mid-run. |
  | README, step 20 | (nothing) | What `models_read:` True and False mean, and what a run on several Clean datasets adds. |
  | `CONTEXT.md`, Trace | what each step was given to read | what each step was given, which can be more than it used |
  | The UTF-8 refusal | Save it as UTF-8 in the Study's cleaning/ folder, then run run.go() again. | Open it in the editor it was written in and save it as UTF-8 in the Study's cleaning/ folder (in Notepad, File, Save As, then UTF-8 under Encoding), then run run.go() again. |
  | The run and the Report | (nothing) | raw/orders.csv changed while this prepare run was under way, so the Clean dataset, or its comparison with the Raw data, may mix two versions of the same file. Nothing was repaired. To read one version throughout, start a new prepare run, leave the Raw data as it is until that run is done, and use the Clean dataset it exports. |

- **For ticket 30.** `copilot/` is unchanged. It should say:
  - `copilot/07-fixing-a-refusal.md`: a Cleaning script that "isn't UTF-8 text" matches both P3 and P6. It is P6's kind:
    save the file as UTF-8. P3's rule R6, to change only the line the message names, doesn't fit, as it names no line.
  - The file on Cleaning scripts: a script must be saved as UTF-8, its chunk's mean isn't its source's, and one that
    draws random numbers sets its seed.
  - What the new warning means: start a new prepare run, and leave `raw/` as it is until that run is done.
  - What `trace.json` (`files`, `steps`, `given`, `raw_data`), `rows.csv` (`models_read:`) and `cleaning/` hold.

- 2026-12-25, maintainer. The [byte check](../../byte-check/5434479a-e1d384e9.md) finds 53 of 3,038 files different: each
  packet's new `trace.json` and `rows.csv`, the publication record that lists them, and prepare's own record of the Raw
  data's hashes. No number or page of a Report moved.
