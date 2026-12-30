# 05: Every tested model has a number

Type: task
Status: resolved
Blocked by: 40, 52

Design decisions · [D36](../decisions.md#d36---q1), [D37](../decisions.md#d37---q2)

## What to build

**In the one search:** every fit at every branch of [the one search](../map.md#the-one-search) takes its number from one counter, in the order the fits begin.

**Fit identity, parentage and resume.** Issue Run, Set, Branch and Decision IDs separately from the run-local fit number, action ordinal and legacy Model card identifier. Keep D25 numbering at fit start through halving, sampling, helpers, failed fits and final fits. Cache hits reference the original. A proposal can end without a fit. Reuse a fit in multiple sets. Derive the register from the Run log. Store fitting membership or a deterministic sample recipe, seed, settings, domain and fingerprint. Preserve prior names, scripts and weights.

[D25](../decisions.md#d25---every-tested-model-has-a-number-and-a-register-holds-its-full-name). First of the new behaviour, since every later ticket names models. 40 leaves one place where a fit begins, and the number is given there.

- Every fit the search tries gets a number when it begins: the plain fits, each stage's comparisons, each round of the halving
  and the final fits. A run that stops and goes on gives the numbers one sitting would have.
- **The register** is a table in the packet, made from the Run log: the number, the full name in plain words, the Target, model,
  settings, Predictors, Segment rule (all rows until 13), the rows it was fitted on, its scores, whether it was kept, and a hash
  of what was fitted.
- The Report, the leaderboards, Model cards, scripts and weights' files use the number, with the full name beside it wherever a
  person reads. `Model identifier` in `CONTEXT.md` changes with it.
- A run saved before keeps its names, and its weights and scripts still open.

Today `model_cards.model_id_of` names a fit by its Target and row, such as `order_value-ols-full`, and the Run log's
`model_fitted` rows come from Model cards, so most of the search's fits have no name of their own (read at `6647edf2`).

## Files

`model_cards.py`, `run_log/`, `steps_explore_run_log.py`, `steps_explore_run_log_search.py`, the search's modules, `model_weights.py`,
`replay_recipe.py`, `replay_script.py`, the Report's explore pages, tests, the guide, `CONTEXT.md`, `CHANGES.md`.

## Done when

- Compare interrupted and continuous runs. Match identical fitting contexts across runs while distinguishing changed samples, settings or domains. Test failures, pre-fit refusals, cache hits and two sets sharing a fit. Measure bytes per attempt and register growth.
- Tests: every fit made has one number and one register row; a resumed run numbers alike; the same model in two runs has the same
  hash and a changed setting has another; an older run opens.
- The register's size and the time it adds on the example Study are here.

## Comments

- 2026-12-30, maintainer, before the tests phase, **what 40 and 52 left ready.**
  - Every fit of the models step begins in `suite_models.fit_with_warnings`, the search's by `model_cards.fitted_on_list`: number it there or right above it, and nowhere else. Fits outside the search (time-to-event, quantile ends, learning curves, Confirmation's refits) aren't tried by it. Give each a number or say why it has none.
  - `moves.Record` holds what the search offered, fitted, read back and chose, in order. A "read" entry is a cache hit, and names the first fit's number.
  - A fit is counted when it begins, so one that fails has a number too, with its reason and no score.
  - 40 found that two branches of one Target save a model's fit in the same file, the later replacing the earlier. File names by number mend it.
  - The Set and Branch IDs have a place in the register now, with one Branch and no set. 13 to 15 fill them. The three searches (D52) and the top fives (D59) name their answers by these numbers.
  - Old packets keep their names and open. `follow_model` and the links in a Report find a model by either.
- 2026-12-30, tests phase: `tests/toolbox/test_fit_numbers.py` (18 tests, one of them `scaling`) and three tests in `test_run_scripts.py` test one seam: a run's packet and Run log, read through `run_log.register_of`, with `moves.Entry.number` below it. All but one fail today for want of the number or the register. The interface they set is in the new file's docstring. In short:
  - *The log.* A new action, `model_tried`, has a row for each fit begun, its number in the parameter `fit`. `model_fitted` holds `fit` too. The register is made from the log alone, and `packet/model-register.csv` is it, behind the column `run`, the Run ID.
  - *The older identifier stays* in a card's `model_id`, a card's Artifact id and the log's `model`, as the ticket's "legacy Model card identifier". Beside it, cards and the leaderboard's table hold `number` and `full_name`. Saved files and scripts are named `model-<number>`, and `follow_model` and `build_scripts` take either name.
  - *Every call of `fit_with_warnings` in the models step counts,* the rote features' comparisons and the elastic net's list among them, since the ticket numbers the helpers. A second Target goes on from the first one's last number.
  - *Two sets sharing a fit:* no action of today's makes a set, and one that nothing writes fails `test_run_log.py`. So any row whose parameters name a `set` and its `fits` puts them in it, for 15 to write.
  - *Guards, for what 0.6 saved:* the recipe from an older log passes today. The older log's `follow_model` and `open_saved_model` on files under the older names hold today up to the missing register and number.
  - *Not tested:* two branches of one Target saving the same model, since no run makes two yet. Which fits outside the search have no number, and why, is the implement phase's to write here.
  - *Outside Files:* `tests/file_seconds.json`, for the new test file.
- 2026-12-30, implement phase, **what was built.** `fit_numbers.py` (new) numbers each fit as `suite_models.fit_with_warnings` begins it, and writes it to `checkpoints/models/fits.jsonl` first. `run_log/register.py` (new) makes the register and `packet/model-register.csv`. Choices the ticket left open:
  - *Resume.* A fit is told apart by its purpose, its hash and how many times the sitting has begun it, since one sitting makes some fits twice. A Checkpoint keeps the numbers of the fits begun for it. A search that goes on takes up what it had held (`OfferedMove.recall`, `OwnSteps.recall_runner_up` and `recall_pinned`), so it makes the same fits again under the same numbers. An added test stops one search at four places. A check not kept stopped a number and a yes/no search at every fourth fit, and both ended the same.
  - *A run that goes on after a Decision or a changed Run file* keeps its numbers and takes the next ones, so no number comes to mean another model, and the register keeps the fits made before. Such a run no longer equals a new run in its numbers, so `test_run.py`'s file-for-file test compares models by identifier and leaves out the register, as it did the log.
  - *Helpers and time-to-event models have numbers*, the baseline of a time to event among them. With no number: the two quantile ends of a prediction interval, what a Predictor screen fits on halves and the Target gate on shuffled copies, which are parts of another result, and the later steps' refits, which make a numbered fit again.
  - *A pinned model* now takes the fit it was scored on, with no refit, in place of a plain fit that reads the same: two cards had shared one file.
  - *`decision`.* A kept fit names its `model_fitted` row. A fit of a stage or the halving names that choice's row. (The review fixes below give the search's other fits one too.)
  - *The Report's page of the log* leaves out the `model_tried` rows and points to the register.
  - *Measured.* 880 bytes a fit in the log. On the small walk of `test_predict_script.py`, 57 fits make a register of 70 KB in 1.3 ms. Numbering took 0.09 s of a 2.9 s search of 46 fits. At 1,000,000 rows and 20 columns the first fit's hash takes 0.11 s and each later one 5 ms. The full-size example Study's numbers are CI's to give, and aren't here yet.
  - *Outside Files, needed for it to work:* `run.py`, `report_publish.py`, `predictions.py`, `predict_script.py`, `predict_script_text.py`, `predict_recipe.py` (files by number, the register written), `records.py`, `branch.py`, `bayesian_network.py`, `understanding.py` and `steps_explore_model_*.py` (what a fit is for, and its number), `report_decided.py`, `tools/toolbox_registry.py` (the two new modules).
  - *Outside Files, routine:* `guide.html` and `dashboard.html` built again, `tests/file_seconds.json` measured again, and file names by number in `report_checks.py` and the tests of kept fits, predictions, scripts, the run log and explore.
- 2026-12-30, fix phase, *outside Files, routine:* `model_path_of`'s number given in `test_suite_models.py` and `test_reduction.py`; `UnscoredTrial`, `unscored` and a trial's `number` in `test_records.py`; and the pinned-kernel test of `test_steps_explore_search.py`, which kept its Checkpoints in a folder its fits were not numbered in, now numbers them there, as a run does.
- 2026-12-30, review fixes, **what changed.**
  - *Names:* `count_begun`, `reuse_number`, `record_rows`, `record_failure`, `record_loss` and `latest_number` in `fit_numbers.py`, `ReplayedModel.recipe_head`, `_UnheldFit` and `_refitted_if_unheld`; no local named `held` where the review found one. The `Score` alias is gone.
  - *A full name's settings* are written by `Setting.shown_as`, as every other page writes them.
  - *"How this run decided"* gives the number and full name beside the identifier of each model picked or left out, and each model's life opens on them.
  - *Decisions:* each fit the search tried and passed over names what it lost to. Where its own choice has no row (a runner-up's comparison, an earlier cycle, a halving the plain fit won), that is the row that keeps the fit the search took for its model, whose reason now says so. "" is left for fits nothing chose between (a helper's), for failed ones, whose reason says why, and for those of a model the search took no fit of. Where the plain fit won, the search's record has a "read" entry of it. The rows on tried fits moved to `steps_explore_run_log_search.py`, since `steps_explore_run_log.py` had passed its line limit.
  - *`test_run.py`'s trace* is checked again: each file's hash there must be that file's own, and the files are compared by content.
- 2026-12-30, review fixes, **declined.**
  - *`RowsRead(Protocol)`:* `suite_models` imports `fit_numbers`, so its `ModelRows` can't be named there. `comparing.py`, `streamed_fits.py` and `segments_best_level.py` do the same.
  - *`OfferedMove.recall`'s eight values:* it is given what `fit` is, then the outcome. A record for the one would leave the two unlike.
  - *`set`, `fits` and `sets` in the register:* the ticket asks for two sets sharing a fit, and its test reads them. 15 writes them, and Set IDs are issued there.
  - *`full_name_of` called in four places:* one function makes the name. A fit can't know as it begins that the search will take it, so a kept fit's row takes its card's name, which gives its list.
  - *The log's own reasons and the explore pages' short names,* such as "ols (full)", stay: the leaderboard gives each its number, and a link opens the model's life, which does too.
  - *A pinned model with no refit* stays, as explained above: two cards had shared one file.
  - *The full-size example Study's figures* are still owed. A phase may not run it: CI's nightly gives them.
- 2026-12-30, **wording phase.** The beginner reader's report is [reports/05-beginner-reader.md](../reports/05-beginner-reader.md), its absolute path written as `<user folder>`.
  - *Fixed:* stops 1, 4 to 13. A kept fit's reason names the model the search took, so it reads right on the fits passed over for it too; the baseline's full name ends at "which reads no Predictor", unless it was fitted for another list; a search's list says how many Predictors it holds; the packet's README gives the register's columns by the log's names, with what `kept` and `sets` mean.
  - *Outside Files:* `predictions.py`, a printed Model card shows its number and full name, as `CHANGES.md` says it does; `guide.html` built again.
  - *Left, more than wording:* stop 2 (a fit replaced after a Decision doesn't say so), stop 3 (a feature check's name doesn't name the feature), stop 14 (`copilot/28-the-run-log.md` knows no number or register), and the four sentences that claim more than their numbers show, for the user.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| Numbering a fit of the models step as it begins | `fit_numbers.begin_on_rows`, or `fit_numbers.begin` for one not on `ModelRows` (0.7's 05) |
| Making again, under its number, a fit a stopped run no longer holds | `fit_numbers.reuse_number` (0.7's 05) |
| The fingerprint of what a fit reads | `fit_numbers.DesignFingerprints.of` (0.7's 05, moved from `steps_explore_model_rows`) |
| A fit's full name in plain words | `model_cards.full_name_of`, and `model_cards.full_name_of_fit` for a `FittedModel` (0.7's 05) |
| A fit's number with its full name, as a page names it | `run_log.log.number_and_name_of` (0.7's 05) |
| The name of a numbered fit's files, and the number in it | `run_log.log.numbered_name_of`, `run_log.log.number_in_name` (0.7's 05) |
| The name of each saved fit's files in a run, by its number | `predictions._saved_files_of` (0.7's 05) |
| The register of a run's fits, from its log | `run_log.register_of` (0.7's 05) |

- 2026-12-30, maintainer, **merged beside 42.** Each Target's fits are numbered under the branch that its Causal graph limits. Three sentences of the reader's list were untrue and are mended: the hash is the same within one version, a run that goes on after a Decision takes new numbers, and some fits have none.
- 2026-12-30, maintainer, **checked.** All 625 tables of the seven Workflows' small runs are the same but for times and memory, and so are the ten leaderboards, once the new `number` and `full_name` are left out. The searched run has 170 fits, numbered 1 to 170, 33 kept, in a register of 243 KB. The standard tests pass beside 42.
