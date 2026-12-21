# 24: Segments and confirmation read the models step's fits back

Type: task
Status: resolved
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
  `eda_helper/steps_explore_confirmation.py`, `eda_helper/steps_explore_interactions.py`
  (the kept interaction fits), and `eda_helper/checkpoints.py` if needed for the
  completed count on the Progress line and safe reads of a fit Checkpoint.
- `eda_helper/suite_models.py` for timing each verified read, and the regenerated
  `eda_helper/guide.html` if its source fingerprint changes.
- `CHANGES.md` for the Progress line recorded in the Run summary.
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

- Maintainer after review. A valid file can belong to a different design. Use the
  existing design fingerprint as well as the hash for saved search, interaction
  and graph Target fits. Keep this metadata private to the run's Checkpoints.
  Rebuild the graph Target's rows without fitting every Node on a hit. Treat an
  unreadable fit Checkpoint as a silent miss in later steps. Keep the models
  step's own warnings. Time each read and count successful reads only. Test
  changed designs, graph reuse and unreadable records. Check how read work grows
  when fit count doubles with the data made before measurement.

- Implementation. The Report and steps share `segments.ranked_rows_of`. The runner
  supplies only its loader to later steps. A miss fits or rebuilds without writing,
  and the Progress line counts successful reads.

- Tests. `test_run.py -k later_steps` resumes each step through `Run.go` on 960 rows, 2 Predictors and 20 resamples, counting plain, interaction and pinned search fits and reads after file or design changes and checking that saved files stay untouched. `test_steps_explore.py -k refused_fit_on_a_short_leaderboard` checks the Report and both steps on 1,440 rows with two ranked fits and one refusal.

- Maintainer. Later steps read only. A miss falls back to the existing fit or
  coefficient rebuild without replacing a models file, record or Checkpoint.
  Use the runner's verified loader for any fit file. A direct call to a step
  without a run folder still works. Keep all Predictor lists, warnings, refusals
  and the order of fits. Count the fits actually read, including the searched and
  interaction ones. Keep the timings and the existing inner lines. The cache must
  stay scoped to the right run and Target. Exercise the fit counters through the
  runner, including missing and changed files and a changed design.

- Maintainer, after 28 and 63. When taking up the later steps, consolidate the two
  filters for ranked Leaderboard rows. `report_explore_leaderboards._ranked_rows_of`
  and `steps_explore_segments._ranked_leaderboard_of` both leave out refused rows
  with no slot. Keep the Artifact lookup in the steps and the filter beside
  `segments.leaderboard_of`, called by the Report and the steps. Check the rules for
  imports in `tools/toolbox_registry.py`. Test a short board with a refusal, and
  commit this refactor separately.

- `steps_explore_models.py` is 20's, then 06's follow-on's ([the map](../map.md), "Who owns
  which file"); this ticket goes after 20 and in a different stage from 06's follow-on.

- Both reviews, changed designs. One Training edit previously left two of four
  stale fits in each later step. Both now make all four again. `TargetFits` passes
  the same Checkpoint reader and writer to `KeptFits` and the other fits for one
  Target, replacing `kept_fits_of` and the implicit context. The models step
  records final fits under their final names using the runner's existing writer.
  Each read checks the design and file hash. A search design includes the chosen
  settings and class balance. No design metadata goes into the Data packet.
- Spec, graph. On a hit, `_network_curve_rows_of` reconstructs the recorded
  graph Target's rows. Its design includes its parents, graph version and the
  regression's own settings. The two later steps together call `fit_network`
  zero times on a hit and twice after a change to a parent only the graph reads.
- Spec, damaged records. The later steps quietly refit on missing fields,
  malformed warnings or truncated Checkpoints. The test checks all four cases
  in one run. A direct call also discards any writer it receives. The models
  step still warns on unreadable JSON. The tests compare bytes and write times.
- Spec, warnings. The kept interaction fit's own warnings accompany its hash.
  The OLS warning about repeated terms appears in the models table and once in
  the recovered `ModelFits`. A saved graph fit retains the network warnings too.
- Spec, timing. Each plain model's line starts before the read and gets its
  label when the work ends. A clock advanced seven seconds during a verified
  read now yields seven seconds on that line. Rebuilt the guide from 231 entries.
- Spec, byte check. Checked every read count and individual read label against
  the integrated base `4b58c40` after 61. The Answer accounts for all four
  differences. The comparison tool and its rules stayed unchanged.
- Standards, scaling. Each fit uses a direct Checkpoint lookup. The models step
  indexes the saved candidates once by name. The later steps scan no Model cards
  for hashes. Run `tests/toolbox/test_run.py::test_later_steps_read_twice_the_fits_in_at_most_two_and_a_half_times_the_time`
  with `--full -m scaling -n 0 -rP`. On 2,000 synthetic rows with the same three
  Predictors, eight to sixteen OLS fits on named lists took 2.20 times as long
  to read (bound 2.5). Rows and fit files were made before timing. Every measured
  call verified exactly eight or sixteen reads.
- Standards, wording and formatting. The Progress line uses `text.number_text`
  and keeps "every model fitted again". The comments describe both reads and
  fallback fits. The changed-design test builds the array filename with an
  f-string. All 14 focused cases and the separate scaling check passed.
- Spec, second review. With a null hash for the kept OLS interaction,
  Confirmation previously refused to score it. Both later steps now refit
  just that interaction, count three reads and leave the files unchanged.
  A failed plain fit still returns its warning and adds no read to the count.
- Standards, second review, memory. Only a later step replaces a fit's copy
  of its sample with the Target's Training or quantile sample. Its population,
  size, method, seed, row type and ordered positions must all match. Tests
  check shared samples, kNN's own 500 rows and a different seed or order at
  the same size. Search settings and class balance still enter the design.
  The models step keeps the object the runner's weak reference identifies.
- Standards, second review, scaling. Run `tests/toolbox/test_run.py` with
  `-m scaling -k later_steps -n 0 -rP`. With 20,000 synthetic rows and three
  Predictors, eight to sixteen shallow trees raised peak allocations from
  1.0 to 1.8 MiB before sharing. With sharing, the peak passed the 1.5 times
  bound. At eight trees, doubling rows from 10,000 to 20,000 took 0.90 times
  as long. The OLS fit-count check passed again at 1.98 times (both timing
  bounds 2.5). Each check prepares the rows and files before measurement
  and verifies every read. The trees used all Training rows below the sample cap.
- Standards, second review, setup. The missing and changed file cases now
  use `four_fit_run` too. They keep all four file combinations and assertions.

- Scaling. The two sizes read back different numbers of fits, so the first
  comparison could not find a matching Progress line. `explored_peaks` now
  matches "every model fitted again" in Segments and Confirmation without its
  changing read count. It keeps the step, Target, progress fraction, other
  labels and the 256-byte limit. The Explore memory test in
  `test_steps_explore.py` passed with `--full -n 0 -rP` at 20,000 and 40,000
  rows. The largest growth among 44 measurements was 241 bytes per additional
  row in models for `late`. On the matched lines both later steps grew by
  121 bytes for `late` and 115 for `order_value` per additional row.

- [Beginner reader](../reports/24-beginner-reader.md). The Progress line now
  says each fit is made again only if needed, on Training rows. It counts
  reads across all models, including interaction and search fits, and labels
  the fraction as a part of the work. The memory test matches the same line
  at both sizes by replacing just the read count. The docstrings name the
  two checks and explain when the network is fitted again. All 11 focused
  Progress line checks passed. The Explore memory test above passed again
  with all 44 measurements and the same growth on the four revised lines.
- Maintainer. The integrated base for the standard suite, slow walks and byte
  check is `4b58c40`, after 61. The reader's wording is in `CHANGES.md`.
  The Run summary keeps the Progress lines, so the read counts can change
  its saved text. Compare those lines in full if the check finds differences.
  Leave the byte check and its noise list unchanged.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Read only ranked rows from a Leaderboard, superseding 28's filter | `segments.ranked_rows_of` (0.5's 24) |
| Look up a view's Validation Leaderboard Artifact and apply the common filter | `steps_explore_segments._ranked_leaderboard_of` (0.5's 63) |
| Read a plain, interaction, search or graph Target fit by its design and file hash | `steps_explore_model_rows.TargetFits.read` (0.5's 24) |

## Answer

`0896daf` shares the ranked Leaderboard rows so the Report, Segments and
Confirmation all exclude refusals without a rank from comparisons.
`bd542e2` lets both later steps read each saved fit when its design and file
hash match (D13). If recovery fails, the step refits on Training rows or
rebuilds from saved coefficients. Neither step overwrites the saved fit.
Both rounds of review and the [beginner reader's findings](../reports/24-beginner-reader.md)
are answered above.

### Byte check

`.venv/Scripts/python tools/byte_check.py check 4b58c40` compared all seven
Workflows with `bd542e2`. It exited **1**. The [D08 record](../../byte-check/4b58c40-bd542e2.md)
lists four differences among 1,930 files. The required Progress lines changed
the saved Run summary. This output change is in the 0.5.0 section of
`CHANGES.md` (D07 and D30).

All four files are in Explore. The run's `run-record.json`, its
`packet/table/run-summary.csv`, the Report's copy of that CSV and the Report's
`library.html` each carry the same 114 lines. Each file keeps its previous
row order. The page groups the lines differently from the CSV in both builds.
In both Segments and Confirmation, 22 model lines changed from “fit” to
“read back”. Each step's three Target lines now say when a refit is needed
and count 14 reads for `order_value`, four for `late` and four for `priority`.
The fractions still count the same parts of the work.

I compared the complete texts saved from the check after its usual per-run
noise removal. Restoring only those 44 model labels and six Target labels
in order, including the CSV quotes needed for the new commas, reproduced
each previous file exactly. All other fields and the other 64 labels matched.
The remaining 1,926 files matched under D08, including both copies of the
22 Model cards, predictions, intervals, Leaderboards, Segment tables and
Confirmation scores. No rounding tolerance was used.

### Checks

The four-fit run made zero new fits in each later step with intact files.
Each step remade only the two affected fits when one file was missing and
another had changed. Changing the Training data invalidated all four fits.
The focused checks after the two review rounds passed (14 and 13 cases),
as did the 11 wording checks and the scaling checks described above.

The initial nearby run passed 8,037 tests with five skips. After 61, the
standard suite passed 10,193 with seven skips. The nearby slow tests and
Explore end-to-end walks with `--full --slow-only -m 'not scaling'` passed
26 with one skip.
