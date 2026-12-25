# 17: Explore reads every Node's columns

Type: task
Status: resolved
Blocked by: 16

## What to build

[D16](../decisions.md#d16---models-read-every-nodes-raw-columns). The largest gain 06 measured: 14 points.

- Where no one Clean dataset holds the Target and every Predictor offered, explore no longer refuses
  (`steps_explore_dataset._profile_of_target`). It adds each linked dataset's columns to the Target's own rows, as a
  Derived set: the last value known before the row's cutoff. Rows, their order and their Split parts don't change.
- A column's name and Lineage say its dataset, link and rule. A pair across Nodes is then an ordinary pair.
- A row with no match keeps its place. The Report says how many had no key, no match, or a match only after the cutoff.
- Where many Target rows share one upstream row, the Report gives the number of distinct ones and says that the
  intervals may be too narrow.
- The Report says that columns in the Target's own dataset have no time of their own to check.
- **One dataset stays as it is:** no question, no new file, the same bytes.

## Files

`steps_explore_dataset.py`, 16's module, `lineage.py`, `run_plan.py`, `report_explore_opening.py`, `example.py` if the
example needs a Target that reads two Nodes, tests, a guide entry, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Tests: a pair planted across two datasets is found from the Raw data on; nothing recorded after the outcome is read;
  Confirmation chooses nothing.
- The byte check passes for every Study whose Target has one dataset.
- The step stays within the scaling tests' memory bound, and the Runtime profile is measured again.
- The beginner reader has read the Report's account of the links.

## Comments

- 2026-12-25, maintainer, from 16's close. `eda_helper/links.py` is the reader. This ticket removes the Run file text that
  says no step reads `links` yet, and "(not read yet)" in `copilot/02-writing-a-run-file.md`, and shows the Dashboard's
  hidden "Links between datasets" panel. The Report shows each link's evidence and marks, which 16 makes and nothing
  shows yet. Use the example Study at its tests' small size; the full size is CI's.
- **Tests phase.** `tests/toolbox/test_steps_explore_links.py`, through explore's run (`run.go` on two or three small planted Clean datasets, and once from Raw data), then the Derived set, Data packet, Run file and Report it writes; the Run plan's and the read step's functions; `dashboard.sections_of_workflows`; and one scaling test of `clean_dataset_and_objective` (250,000 to 500,000 orders, two bakes each, at most 2.5 times the time and 512 bytes a Target row, `-m scaling --full -n 0 -rP`). All fail now, on the refusal or on what is missing, but `test_where_one_dataset_holds_every_predictor_nothing_is_linked_or_written`, which guards what works today. With the join made by hand in a throwaway trial, the planted pair was found, and the runs' choices didn't move with the Confirmation values. Choices the tests make:
  - The Objective offers a linked column by its own name (`oven_temp`). The run gives it a name holding the dataset's word (`bakes`), its key columns and, where the dataset has times, "last". Its Lineage names the raw column and the whole dataset name. Only offered columns that the Target's dataset lacks are joined.
  - A changed `links` reruns the read step, and the newest version of the Derived set is the one read.
  - `analysis.explore` "eda" joins too, so its Report carries the links' account. Its words: "no key", "no match" and "only after the cutoff", each soon after its count over all the Target's rows; "6 distinct" (or "different") and "may be too narrow"; "no time of its own" (or "their"); and each link's evidence text.
  - The fixtures name `split.unit_key`, `effects.outcome_time_column` and prepare's Split date alike; the pair from Raw data does too.
- **Open, not tested:** a Predictor that two linked datasets hold; a Target's dataset with no date; which time is the outcome's where `effects.outcome_time_column` and prepare's Split date differ; and whether the Run plan's leakage check (`run_plan._explore_leakage`), which measures only what the Target's own dataset holds, reads the joined columns.
- Outside Files, needed: `workflows.py`, for explore's steps to read `links` and `split.unit_key`; `run_file.py`, `copilot/02-writing-a-run-file.md` and `dashboard.html`, as the maintainer's note above asks.
- **Implement phase, built.** `steps_explore_dataset.py` reads each Predictor that the Target's dataset lacks onto its rows and hands the runner the Derived set `links-<dataset>-<n>`; `record:links-<dataset>` holds each link's counts, evidence and marks, which the EDA Topic's "Columns read from other datasets" shows. The scaling test, at 250,000 to 500,000 orders with `-m scaling --full -n 0 -rP`: 2.07 times the time (bound 2.5) and about 372 bytes a Target row (bound 512). Choices the ticket left open:
  - The outcome time is `effects.outcome_time_column`, else prepare's Split date. With neither, only a dataset with no times that is said to be fixed can be read; one with times is refused. The Report names the column used, and lists a linked dataset's other date columns.
  - A Predictor that two linked datasets hold is refused, as is one in a dataset with no times that isn't said to be fixed.
  - The Unit key is `split.unit_key`, else the one prepare used for the Target's dataset. A hypothesis names a linked Predictor by the name offered; `columns.fills`, `combinations` and the rest use the long name.
  - Prepare's top-levels Decision on a linked category is applied as it is read.
  - The Run plan's leakage check doesn't read the joined columns, and the Report says so. In a full run its count of planned features also leaves out a Target with linked Predictors.
  - The narrow-interval warning shows where, on average, 2 or more Target rows share one row.
- **Left failing, for the maintainer:** `test_the_report_shows_each_link_s_evidence_and_that_a_match_proves_no_key` wants "does not prove" in the Report, and `wording.py` bans "prove" in any form there, which `test_the_report_of_a_linked_run_passes_every_check` holds. Both can't pass. The Report says "Finding a match doesn't show that a key is right". Either that test's last assertion changes, or the user allows "does not prove" in the banned-wording list.
- **Outside Files, needed:** `records.py` and `run.py` (a Derived set may hold columns no Decision made; a run stopped before they are written reads them again), `workflows.py` (the step's reads), `steps_explore.py` and `steps_explore_grid.py` (hypotheses by the name offered), `report_explore.py` (shows the account), `run_file.py`, `dashboard.py` (explore now shows the Split panel, with its Unit key and notes alone) and `copilot/02-writing-a-run-file.md`.
- **Outside Files, routine:** `paths.derived_set_names` moved from `steps_periods.py`, its caller updated; `test_links.py` expects the evidence's new words; `docs/workflows.md`, `dashboard.html` and `guide.html` regenerated; the new test file's time in `tests/file_seconds.json`. Five test cases were added to it, on a hypothesis, column types and refusals.
- **Not done here:** the byte check, the Runtime profile and the beginner reader. `example.py` and `lineage.py` needed no change.
- **Fix phase.** A tests-phase expectation was wrong: `test_the_report_shows_each_link_s_evidence_and_that_a_match_proves_no_key` asked for "does not prove", which `wording.py` bans in every Report. It now asks for the whole clause the Report writes instead, "Finding a match doesn't show that a key is right" (its apostrophe escaped, as in the page). The banned list is unchanged; the user may prefer to allow "doesn't prove" there.
- **Outside Files, routine:** `test_records.py` expects `DerivedSetToWrite`'s new field, `linked_columns`.
- `test_a_link_s_evidence_scales_with_the_rows` failed at 2.68 times beside 4 other pytest workers. Alone (`-m scaling --full -n 0 -rP`), three runs gave 2.24, 2.30 and 2.16 (bound 2.5). Timed in turn with the base, 500,000 rows took 1.46 to 1.64 s there and 1.49 to 1.79 s here, so no code or bound changed; one of the three ratios here was 2.58, so the margin is thin on a busy machine.
- **Review fixes, Standards.** Fixed: the names (`held`, `given`, `taken`); `count_of` in `_sharing_text`; one `report_explore_shared._escaped_with_code` for the names in backticks, with no flag argument; one `_CleanDataset` for each named dataset, its types read once; `_TargetRows` for the rows a link reads onto. A scaling test grows the linked datasets (2 to 4: 1.66 times the time) and the columns read (8 to 16: 1.36 times), and holds the peak flat in both. The columns read are still held until the step ends, since the runner writes them as one Derived set: 8 bytes a row each.
- **Review fixes, Spec.**
  - (a)1, fixed: a saved model that reads a linked column can be fitted again, compared with an earlier run's and used on new rows. `predictions._columns_offered_to` opens the Derived sets beside the Clean dataset. The new data must hold the linked column under the name the Report gives it: `predict` doesn't read the links again. Without the column it is refused by name, saying so.
  - (a)3, fixed in part: the Run plan's model sizes, its Search plan and the Dashboard's Model library count linked Predictors. The count of planned features and the leakage check still leave them out, as noted above.
  - (a)2, declined here: the byte check, the Runtime profile and the beginner reader are the finish's and the maintainer's, not a review fix.
  - (c), fixed in part, and **for the maintainer:** where `effects.outcome_time_column` is null, the Report now warns the reader to check that the Split date is never later than the outcome. The run still goes on without a Decision; whether to stop and ask is the user's to choose.
  - (d), declined: `wording.py` bans "prove" in every Report, so the test can't ask for it; the Fix phase's note above says why.
- **Outside Files, needed:** `predictions.py` and `model_cards.py` (`replay_fits_of` takes what opens the columns), without which a model with a linked column couldn't predict. **Routine:** `report_explore_shared.py` and `report_explore_leaderboards.py`, for the shared function; `guide.html` regenerated. The pair test's setup from Raw data is now a function that the prediction test shares; its assertions are unchanged.
- **Wording phase.** The beginner reader's report is [reports/17-beginner-reader.md](../reports/17-beginner-reader.md)
  (its absolute path written as `<user folder>`, as git holds none). Fixed: stops 2, 4 to 7, 9 and 15 to 20, the missing
  space in 11, and the wording of 8. **For the user**, since each would change what a sentence claims or what the
  Report shows: stops 1, 3, 10, 12, 13 and 14, the rest of 11, a count of the matches with no time in 8, and the
  report's list of sentences that claim more than their numbers show.
- **Outside Files, routine:** the wording phase also edits `links.py`, `run_file.py`, `dashboard.py` and
  `predictions.py`, text only; `dashboard.html` and `guide.html` are remade.
- **Fix phase, the near tests.** `test_a_model_that_reads_a_linked_column_predicts_new_rows` read the predictions with
  `pd.read_csv`, which the offline policy finds; it now reads them with `csv`, and asks for 20 finite numbers.
- **Left failing here, not this ticket's:**
  `test_learning_curves_show_both_defaults_and_the_named_extra_with_their_readings` fails alike at the base,
  `a2a34dab`. Dev's `9d0006d8` (a miss that only rounding makes counts as 0) fixes it, in `segments.py` and
  `suite_models.py`; merging dev brings it. With that commit's `eda_helper` edits on a copy of the base, it passes.
- **Finish phase, not committed; the ticket stays open.** The last run of the two tests left: `test_the_repo_has_no_findings`
  passes, and `test_learning_curves_show_both_defaults_and_the_named_extra_with_their_readings` still fails, as at the
  base. Merge dev's `9d0006d8`, then run it again. Still to do before closing: the byte check (it compares commits, so
  it needs this work committed) and the Runtime profile.

- **2026-12-25, finish phase, the maintainer's answers built.** Dev is merged, and with it `9d0006d8`, so
  `test_learning_curves_show_both_defaults_and_the_named_extra_with_their_readings` passes.
  - `links.py` now works out which dataset gives a Target its rows, where each other Predictor is read from, by which
    column its rows are known and what the cutoff is. The Run plan and the read step both ask it, so they can't differ.
  - The Run plan reads `links`, `split.unit_key` and `effects.outcome_time_column`. It names each linked Predictor's
    dataset, key and cutoff date, adds them to what its Decision answers (`linked_predictors`), and says that the
    leakage check didn't measure them. A link that can't be read is now refused there, before anything runs.
  - The count of planned features includes a Target with linked Predictors. It can't count a linked number's flag for
    missing values before the rows are matched, and says so.
  - D17: a dataset with no times that isn't said to be fixed is left out, with a warning in the Run plan (so its Decision
    needs a reason) and in the Report. A Target left with no Predictor is refused, as is a declared hypothesis on a
    Predictor left out.
  - Known-at default: the end time that a Causal graph in `inputs.causal_graphs` names, else prepare's Split date, else
    the first date column. The Run plan and the Report warn where another date column is later on some rows.
  - With no outcome time named, the Report still warns and the run goes on, as before.
  - The evidence repeats no work that its shuffles could share: they are 0.8 of 1.8 s at 500,000 rows, and putting the
    keys in order first saved nothing, so that code is unchanged. Alone, the test gave 2.17 (bound 2.5), and the read step's 2.34 by rows, 1.51 by datasets and 1.31 by columns.
- **Checks.** `tools/run_tests.py standard` has no failure. The byte check starts on this commit, and its result is the
  maintainer's to add here. The Runtime profile isn't measured again: it needs an idle machine.
- **Tests changed for the new behaviour.** `test_links.py`: the refusal no longer names effects, and the evidence no
  longer says "as a right key would". `test_steps_explore_links.py`: a dataset with no times is no longer refused, so
  that case left the refusals and has tests of its own.
- **Outside Files, needed:** `report_explore_grid.py`, `report_explore_read.py` and `steps_explore_distributions.py`
  (sentences), `workflows.py` (the Run plan's reads). `units.start_and_end_of` moved from `steps_effects.py`, which calls
  it. **Routine:** `docs/workflows.md`, `dashboard.html` and `guide.html` regenerated.
- **Left as they were in a run that links nothing**, to keep its bytes: "every interval resamples whole Units" and the
  "n = ... rows (every row, no sample drawn)" caption. The reader's point holds there too.

| Where | Before | After |
|---|---|---|
| Run plan | "Every check passed." | "Every check that was made passed.", after "The leakage check, which looks for Predictors that give the Target away, didn't measure oven_temp, so check yourself that nothing recorded after the outcome is in what is read. For value, it also didn't look for Predictors that the Target itself may change." |
| Run plan | (nothing on the links) | "For value, oven_temp is read from clean-bakes-1, linked by order_id: the last value known (by its baked_at, the date that prepare split it on) before the row's outcome time, shipped." |
| Run plan, Report | "crew can't be read. clean-sites-1 has no times, ... and it is left out." (the run stopped) | "The run goes on without crew. clean-sites-1 has no times, ... and it is left out. If its values never change, ... set fixed to true for it ..." |
| Run plan, Report | "clean-bakes-1 also holds `closed`: if its values were known only then, name that column as known_at ..." | "In clean-bakes-1, `closed` is later than its `baked_at` on 40 of 893 rows. The run reads a row as known at `baked_at`, since the Run file names no column, so a value recorded at `closed` could be read before it was known. Name the column that says when the values were known ..." |
| Report | "What shows that the link can be trusted:" | "What was checked about this link:" |
| Report | "51.4% with the keys shuffled, so that rows are paired at random, which is what chance gives." | "51.4% with the keys shuffled, so that rows are paired at random: the mean of 19 shuffles." |
| Report | "That is more than shuffled keys give, as a right key would." | "The share as linked is more than in any of the 19 shuffles." |
| Report | "That is no more than shuffled keys give, so the match could be chance." | "The share as linked is no more than in at least one of the 19 shuffles, so the match could be chance." |
| Report | "That is less than shuffled keys give: ..." | "The share as linked is less than in any of the 19 shuffles: ..." |
| Report | "A row whose match has no time is counted with those after the cutoff." | "60 had only matches with no time", its own count beside the others |
| Report | "the intervals on them may be too narrow" | "The intervals on them may be too narrow, and for the same reason their p-values can be too small.", and a warning that names the columns above the ranking |
| Report | "the row's `shipped` (the date that prepare split the data on, used as the outcome time because ...)" | "the row's outcome time, `shipped` (the date that prepare split the data on, used because ...)" |
| Report | "Selected Derived sets include links-orders-1." | "This run made the Derived set links-orders-1, which holds the columns it read from other datasets." |
| Report | "every interval resamples whole Units." | In a linked run: "an interval made by resampling draws whole Units. Units that read the same row of another dataset are still drawn apart. Any other interval names its method." |
| Report, fits | "n = 500 rows (every row, no sample drawn)" alone | In a linked column's caption, also: "Each fit leaves out the rows that read no value from the linked dataset: its own n counts the rows it used." |
| Refusal, no key | "... this works in explore and effects runs alike." | left out |
| Run file, Dashboard | "the dataset's end time column, or its time column where it has no end time column" | "the dataset's end time where a Causal graph the run reads names one, else the date that prepare split the dataset on, else its first date column" |
| Dashboard | "one with no times is left out" | "The run goes on without the columns of one with no times, and warns you, unless you say here that its values never change." |

### Rows for the one-function table

| Task | The one function |
|---|---|
| The name in a Clean dataset's folder name, without its version | `paths.dataset_name_of` (0.6's 17) |
| The next version's name for the Derived set a run writes for each Clean dataset | `paths.derived_set_names` (0.6's 17) |
| The Unit key prepare used for a Clean dataset | `run_plan.unit_key_of` (0.6's 17) |
| The date a Clean dataset's Split cut on, else its first date column | `links.date_column_of` (0.6's 17) |
| The dataset that gives a Target its rows, and the Predictors it lacks | `links.home_of` (0.6's 17) |
| Where each Predictor a Target's dataset lacks is read from, by which link, known when and before what | `links.linked_reads_of` (0.6's 17) |
| Which of a Node's two date columns is its start and which its end | `units.start_and_end_of` (0.6's 17) |
| Text escaped for a Report, its names in backticks set as code | `report_explore_shared._escaped_with_code` (0.6's 17) |
| The columns a saved model was offered, from its Clean dataset and Derived sets | `predictions._columns_offered_to` (0.6's 17) |

- 2026-12-25, maintainer. The [byte check](../../byte-check/b62cfb07-3e677d8c.md) finds 9 of 3,058 files different, each a
  Dashboard by its text on links: a run on one dataset gives the same Report and packet, byte for byte. Both warnings
  keep asking for a reason, since either can change a result. The Runtime profile waits for 38.
