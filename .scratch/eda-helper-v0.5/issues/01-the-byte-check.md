# 01: The byte check, and random draws that don't depend on chunks

Type: task
Status: resolved
Blocked by: -

## What to build

The gate every later ticket passes ([D08](../decisions.md#d08---the-byte-check-is-the-gate),
[D09](../decisions.md#d09---random-draws-dont-depend-on-chunks)).

- **A dev tool**, beside `tools/review_output.py`: given two commits, build the same set of
  small runs at each, in worktrees of their own, and compare their Report folders and Data
  packets file by file. The set covers the seven Workflows on the example Study's small walks
  (`tests/toolbox/explore_walks.py`), as the Report consolidation's check did by hand
  (`.scratch/report-consolidation/issues/03-one-place.md`, its Comments of 2026-12-17: 902
  files, 867 byte-identical, 35 once per-run noise was normalized).
- **Per-run noise** is named once in the tool, each with its reason: the Report folder's
  random name, start and end times, seconds, memory, and the hashes and fingerprints that hold
  them. Nothing else is normalized.
- **Its result** says pass, or lists each file that differs with its first differing line,
  sorted by Workflow, and is written where a ticket can cite it.
- **The seed rule** in `docs/agents/standards.md`: chunked work draws random numbers by row
  or Unit, never by chunk, so a different chunk size gives the same draws. Find the places
  that draw by chunk today (the readers through `read.raw_chunks` and any `CHUNK_ROWS` loop
  that draws) and list them in the Answer; changing them is a result change and goes to the
  ticket that owns the step.
- The Model card pickle that hashes differently each run is 13's; until then the tool may
  name it as a known difference.

## Files

- `tools/byte_check.py` (new): the tool.
- `tests/repo/test_byte_check.py` (new): its tests, on small fixtures.
- `docs/agents/standards.md`: the seed rule, and the tool's row in the table of where each
  thing is done.
- `AGENTS.md`'s Checks section: one line naming the byte check as the gate for speed-ups.
- This ticket.

## Done when

- The tool run on `HEAD` against itself passes, and against a commit with a deliberate change
  to one number reports that file.
- Its tests (`tests/repo/`) cover the noise list and the report of a difference, on small
  fixtures.
- The seed rule is in the standards, with the list of chunk-drawing places.

## Comments
- Tests phase: `tests/repo/test_byte_check.py` (11 tests) pins `tools/byte_check.py`'s compare seam on small fixtures laid out one folder per Workflow: `NOISE` (entries with `name` and `reason`, covering the Report folder's name, times, seconds, memory, hashes and fingerprints), `compare(before, after) -> Comparison` (`passed`, `differences` of `workflow`, `path`, 1-based `line`, `before`, `after`, sorted by Workflow), and `result_text(comparison)` (starts "pass", or lists each file with its first differing line). Rounding, a number beside noise, a one-sided file and a binary file all count as differences. Building the runs at two commits is not tested here (too slow); the Done-when's HEAD-against-itself run checks it.
- Implement phase: built `tools/byte_check.py` (run as `tools/byte_check.py`, since it imports `export_main` from `tools/` as `review_output` does). `check BEFORE [AFTER]` builds both commits at once, each in a detached worktree with this file copied in and run through `export_main.run_in_fresh_python` (an `ALLOWED` process site, so no new one), and writes `.scratch/byte-check/<before>-<after>.md`; `build` and `compare` do each half. The runs: the small example prepared, explore fitting SMALL_SUITE (both Reports rebuilt real from their stub), then describe, periods, experiment, forecast and effects from ORDERS_RUNS, each Report folder and Data packet copied under its Workflow. Choices: NOISE also names the time the steps took in all, the Report's byte sizes and the Report generation paragraph's padding (both follow the seconds' length), all found by building HEAD twice: 1,870 files, 6 differed before those three, then `pass`; the same builds with one number planted in an explore packet CSV report that file and line (exit 1). No Model card pickle is in any Report folder or packet, so the tool names no known difference. A Decision's or confirmation opening's date is not noise: the two builds run together. Seed rule: no place draws by chunk today (the chunked readers draw nothing; samples come from `cache.stated_sample` over all rows; the `*_CHUNK_ROWS` loops only score, transform or sum), written as a Reviewer row beside "A random generator". Not run here: `check` itself on HEAD against HEAD and against a commit with a changed number (two parallel builds take about 10 minutes, past this phase's command limit, and this phase can't commit).
- Implement phase, outside Files: measured `tests/repo/test_byte_check.py` into `tests/file_seconds.json` for CI's shards.
- Fix phase: `tools/byte_check.py`'s two `next` with a default became one `_first_difference` helper, and its lambda a `partial`; `tests/repo/test_byte_check.py` got ruff's style fixes only (docstring line wrapped, `dict.fromkeys`), no assertion changed.
- Review-fix phase, Answer (the chunk-drawing places): none draws by chunk. Read: `read.raw_chunks`'s callers `read.rows_per_source`, `features.read_holidays`, `steps_prepare.raw_data_profile`, `steps_prepare._raw_training_pass` and `cleaning._chunks_with_cleaned`; `cleaning.cleaned_raw_chunks`'s callers `steps_prepare._cleaned_stream` and `predictions._replay_chunks`; the chunk loops `split._mean_distance` (ENERGY_CHUNK_ROWS, sums distances), `suite_models._kernel_columns_fitted_on` and `predict_approximate_kernel_svm` (KERNEL_CHUNK_ROWS, transform with a kernel fitted once from `seed`), `outliers.unusual_rows_of` (SCORE_CHUNK_ROWS, scores) and `streamed_fits.ols_fit`, `glm_fit` and `design_chunks` (`_chunk_rows_of`, sum designs). Samples are drawn once over all rows by `cache.stated_sample`.
- Review-fix phase, Rows for the one-function table (moved here from `docs/agents/standards.md`, per its rule for a running build):
  | Comparing two commits' Report folders and Data packets, per-run noise out: the byte check, the gate for a speed-up | `tools/byte_check.py`'s `write_byte_check` (0.5's 01) |
- Review-fix phase, Done when run: `tools/byte_check.py check HEAD HEAD` at 6a645bc, end to end (worktrees, fresh Pythons, both builds at once, 9.5 minutes): `pass: 1870 files are the same once per-run noise is out.`, written to `.scratch/byte-check/6a645bc-6a645bc.md` (committed with the ticket). The planted-number half ran through `compare` in the Implement phase; `check` against a commit with a changed number needs a commit, which this phase can't make.
- Review-fix phase, fixed: `check` renamed `write_byte_check` (the CLI word stays `check`); `_files`, `_shown`, `_listed` renamed `_files_by_path`, `_line_shown`, `_result_lines`; `WINDOW` renamed `EXCERPT_CHARACTERS` and `_excerpts`' closure made the function `_excerpt`; the walk's path now reads the commit's own `pyproject.toml` pythonpath plus `tests/toolbox`, no copy of it; the padding noise takes spaces only, so a changed line break after the paragraph is a difference; the docstring says times and hashes are out wherever they stand, and that the example's raw data holds days, never times to the second, and no 64-hex string.
- Review-fix phase, declined: the Workflow read by position in `walk` (from a run folder's name) and in `compare` (a build's first folder) are the two sides of the build's layout, which `walk` writes and `compare` reads, not one fact parsed twice; the repeated `"(no file)"`/`"(the file)"` strings are two lines in one function, a helper would be longer; `build` and `compare` stay, as halves a person reruns alone (a failed build, or two kept builds) and as the planted-number check used them; `build`'s `ValueError` stays, the reviewer accepted it for a tool; the hash pattern stays whole, since the 64-hex strings stand under many keys and in page text (lineage, run file, Run summary, Report build hashes) and a narrowed list would need a build per key to prove.
- Review-fix phase, for the user: NOISE holds three kinds beyond the ticket's list (the time the steps took in all, the Report's byte sizes, the Report generation paragraph's padding), each following the seconds' length; without them HEAD against itself differs in 6 files. Accept them, or the ticket's "nothing else" needs a different check.
