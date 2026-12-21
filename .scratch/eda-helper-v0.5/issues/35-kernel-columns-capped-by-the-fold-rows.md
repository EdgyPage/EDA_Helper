# 35: The kernel SVM's columns capped by its fold's rows

Type: task
Status: resolved
Blocked by: -

## What to build

S2's kernel SVM rule, verified by [17](17-verifying-models-that-stop-themselves.md) (its
[findings](../research/17-models-stop-themselves.md)). It is a result change
([D07](../decisions.md#d07---a-speed-up-should-move-no-number)). For a Target of classes,
`fit_approximate_kernel_svm` fits liblinear on three calibration folds, each two thirds of the
rows it reads. When a fold's rows are fewer than about 4 to 6 times the kernel columns,
liblinear runs hundreds of iterations, or its 1,000-iteration cap. Below a ratio of 1, every
fit reaches the cap. That is the baseline's 166 s for `channel` and 109 s for `priority`.

- **The cap.** For a Target of classes (yes/no, classes, ordered), the kernel SVM's kernel
  columns are at most `max(100, fold_rows // 4)`. Here `fold_rows` is two thirds of the
  Training rows the fit reads: `min(Training rows, its rows setting)`. A number or count
  Target keeps its columns. Its LinearSVR runs to the cap at every ratio, so the cap changes
  nothing there.
- **Where it acts.** (1) The search's draw: `components`' range for this model tops out at the
  cap, read from the data as the halving's `setting_ranges` already allow. Its candidates then
  stay distinct, so no two fit the same thing. (2) Any fit whose stated `components` is above
  the cap uses the cap: the default 300 on small data, a stage fit, or a value the Run file
  pins. Its Model card states the columns it used and why.
- **Its iterations are recorded.** The fit keeps each fold's `n_iter_`, so the Model card,
  and later the Runtime profile, can show it.
- **What it must not change.** Every number Target's kernel SVM, every other model, and every
  kernel SVM fit already at or under its cap. At 20,000 or more rows the cap is 2,000 or
  more, so nothing in today's range changes.

17's evidence (scenario (a), yes/no and four classes, at 2,000 and 5,000 rows): the capped
search's pick was within one Confirmation SE of the uncapped reference's in 50 of 50 samples
(interval 0.93 to 1.00). It picked the same candidate in 48. It ran 2.1 to 10.5 times faster
and no fit reached the cap (the reference: 588 fits).

## Files

- `eda_helper/suite_models.py` (`fit_approximate_kernel_svm`, the cap and its recorded
  iterations), `eda_helper/halving.py` or explore's caller of `candidates_of` (the draw's
  range from the data), and the Model card's wording for the kernel SVM
  (`eda_helper/model_cards.py`).
- `eda_helper/rules.json` for the shared warning about the requested column
  count or if the setting's `range_from_data` words change.
- `eda_helper/steps_explore_models.py` (the draw's caller), `report_explore_cards.py`
  if needed to show the recorded count and iterations, the guide's kernel SVM
  entry and the rebuilt `eda_helper/guide.html`.
- `tests/toolbox/test_suite_models.py` and `tests/toolbox/test_halving.py`.
- `tests/toolbox/test_model_cards.py` and `test_steps_explore_search.py` as needed.
- The out-of-range warning for this model's column setting in `eda_helper/run_file.py`
  and its Dashboard counterpart, the generated `eda_helper/dashboard.html` and their
  tests. The request is saved as written but the fit may use fewer columns.
- The design of a saved fit in `steps_explore_model_rows.py` and the actual number
  of Training rows after balancing in `augmentation.py`, with focused tests as needed.
- `eda_helper/search.py` and `tests/toolbox/test_search.py` for affected
  model comparisons and pins in a resumed search.
- `CHANGES.md`: one line, below.
- This ticket.

## Done when

- A test fits the kernel SVM on a small Target of classes with `components` above its cap.
  The fit uses the cap, records its iterations, and its Model card says so. A number Target's
  fit is unchanged.
- A test plans the halving's candidates on a small Target of classes. No candidate's
  `components` is above the cap, and no two candidates fit the same thing.
- 17's check reruns against the narrowed draw:
  `research/17/rules.py svm` on `research/17-models-stop-themselves`, with the draw in
  place of the clamp. The pick stays within one Confirmation SE in at least 95% of seeds.
- The byte check against the base shows only the kernel SVM's Model cards and scores moved,
  on Targets of classes under about 6,000 Training rows (the example Study's walks). This
  ticket names each changed output.
- `CHANGES.md` gains, under the next version: "**The approximate kernel SVM.** For a Target
  of classes, its kernel columns are now at most a quarter of the rows each of its
  calibration folds reads (never fewer than 100), so its solver settles in far fewer
  iterations on small data. Its Model card says when the cap applied. On fewer than about
  6,000 Training rows its picks and scores can differ from 0.4's."
- A version item opens for the user (D01): this ticket makes the version 0.5.0.

## Comments

- Review follow-up. On a class Target, a pinned kernel SVM with explicit
  `suite.settings` must use those requests too. Keep other models and number
  Targets unchanged. Cover a saved refusal on the old pin and saved runner-up
  comparisons after a change to the cap. Reuse unaffected stages and models.
  Put the shared Dashboard and Run file warning in the rules' sentences.

- Review. When whole Units do not fill an early sample, use the rows that
  round reads. For oversampling count the additional Training rows too. Keep
  real-row counts in the Report. Reuse the same fit for settings that read
  all available rows on a small class Target, keeping the requested settings
  on its card. A saved fit over the new cap must not be mistaken for a match.
  Older compatible kernels already hold the iterations on their fitted
  estimators. Read those directly. Keep unrelated Checkpoints valid.

- Maintainer. D30 has already set 0.5.0 through ticket 63. The Model library's
  current `rows` draw is 10,000 to 200,000 and `components` is 100 to 1,000.
  The column cap can bind only when all drawn row settings read every Training
  row. In that case do not spend the allowance twice on the same effective
  fit. Include the default in that check. If the cap leaves a single count,
  the default must respect it too. A Run file pin remains recorded as requested.
  Its Model card must distinguish that request from the columns actually made
  (a tiny sample can have fewer than 100 rows). Keep every other model's rules
  and the numeric and integer draw unchanged. One cap function serves both
  planning and fitting. Keep the memory limit separate for 36.
- Keep the rendered card check with the card evidence tests in
  `test_model_cards.py`. Ticket 12 owns `test_report_explore.py` and
  `tools/toolbox_registry.py`. It keeps the Report links the cards use in
  `report.py`. Check with the maintainer if another file is needed.
- Repeat 17's yes/no scenarios for the same 20 seeds each at 2,000 and 5,000
  rows and four classes for 10 seeds at 2,000 rows. Use 17's reference and
  original budget to isolate the draw change. Retain the same Confirmation
  standard error comparison. The rule's candidate count can differ from
  the reference's. Match picks by actual settings, never by position.

- From 17: the kernel SVM's largest drawn setting, 200,000 rows read at 1,000 columns,
  peaked at 5.4 GB of working set. The cap doesn't reach it. A memory bound on the drawn
  `rows` × `components` is a separate change. It is not this ticket's.

- Tests phase on `59a903d`. The new regular cases gave 10 expected failures and one
  passing control. In `test_suite_models.py`,
  `test_the_approximate_kernel_svm_matches_scikit_learn_on_its_own_sample` checks the
  default against a direct fit on 2,000 planted rows. The new ordered case used 300
  instead of 194. The new integer control passed.
  `test_the_kernel_svm_caps_only_requests_above_a_quarter_of_the_sampled_fold` sampled
  803 rows, kept 112 and 133 but used 165 instead of 133.
- In `test_halving.py`, `test_the_kernel_draw_charges_the_capped_default_and_each_distinct_fit_once`
  gives `candidates_of` a `setting_ranges` entry of
  `{"approximate_kernel_svm": {"components": (100, cap)}}`. The default stayed at 300
  for caps 100 and 103. A cap of 301 still repeated fits. At one operation per column,
  406 buys all four counts from 100 through 103. In `test_steps_explore_search.py`,
  `test_the_kernel_search_draw_uses_only_the_class_target_s_training_rows` runs the
  models step with 642 rows per part and a two-minute budget. Both number types kept
  300, but the yes/no draw gave 300 and 117 instead of topping out at 107.
- In `test_model_cards.py`,
  `test_the_kernel_card_saves_and_shows_the_columns_used_and_each_fold_s_iterations`
  writes and renders the JSON from `model_card_of` with `card_html` for samples of
  803 and 75 rows. All three lacked `kernel_columns`. Keep the requested setting,
  save the actual count and `fold_iterations` in calibration order, and show the
  saved `kernel_column_note` explaining any reduction.
- Rerun the scaling check with `.venv/Scripts/python tools/run_tests.py scaling -n 0
  -rP tests/toolbox/test_suite_models.py::test_the_capped_kernel_svm_scales_with_rows_at_the_column_floor`.
  At 400 and 800 planted rows with four Predictors and 150 requested columns, both
  fits should make 100. The first still made 150, before timing the growth.
- Implementation. The draw and fit share `kernel_column_cap`. When it narrows the draw,
  keep `rows` at its default and count costs in fits at the capped default. Cards keep
  the request beside the actual columns and each fold's iterations. Rebuilt the guide.
  All 14 regular cases above passed. The scaling check above used 100 columns at each
  size and took 1.82 times as long at 800 rows as at 400 (bound 2.5).
- Suite fix. In a mixed search, narrowing the kernel draw changed the shared random
  sequence and how much the other models could spend. The first round now reserves
  turns at the original settings and prices, then draws affordable, distinct kernel
  settings for those turns within the allowance the other models left. Only the
  resulting plan runs. The kernel default stays first among its model's turns.
  Any turns it cannot fill go unused, so the search can leave allowance unspent.
  A kernel-only search still counts fits at the capped default.
- The new `test_a_capped_kernel_draw_preserves_the_other_models_settings_and_order`
  failed before the fix and passed after it. At 1,204 Training rows, two classes,
  no stages, seed 41 and 60 default fits, the original and capped plans both give
  the forest, kernel SVM and kNN 11, 8 and 8 turns. The second kNN setting again
  uses 18 neighbours. A non-binding limit leaves the whole plan unchanged.
  At a limit of 100 on the same prices, a separate check got 11, 1 and 8 turns.
- Restored the guide's literal defaults and ranges, rebuilt the page and clarified
  in `CHANGES.md` that samples under 100 rows can yield fewer than 100 columns.
  All three failed nodes passed in isolation. The unchanged importance timing
  check measured 2.33 times as long at width 8 as at 4 (bound 2.5). The 14
  affected planning and models step cases, Ruff and the diff check passed.

### Review fixes

- Spec 1. The loss key and the check for a duplicate of a plain fit now compare
  effective settings on both sides. At 600 Training rows the 10,000-row request and
  the 50,000-row candidate both use all 600 rows and 100 columns. The new check
  found two extra fits before the fix and none after. The plain card keeps the
  request for 10,000 rows and 300 columns.
- Spec 2. Planning reads the first round with both Training and Validation rows.
  Halving uses the same iterator, including the empty rounds. Later samples are
  drawn on demand. With a 700-row limit, a large Unit left 600 Training rows
  (100 columns). When it left none, round two used 1,500 rows (250 columns).
  At 1,080 against 120, random oversampling gave 2,160 fitting rows, so the
  column limit rose from 200 to 360 and the draw kept the default 300.
  The loss key includes the balance method and the sampled rows. Distinct
  fits above 200 columns now get their own scores. The Report counts only real
  rows. Count additions once per nested sample, using the same rule as fitting.
  The stated cost reads the existing Confirmation count instead of scanning the
  Split for each price.
- Spec 3. A fit Checkpoint's design uses effective settings when the requested
  kernel columns were reduced. An older 120-column fit on 600 rows now misses.
  Its replacement reads back at 100. A compatible 100-column fit and the number
  Target's fit still read back. A read-only property takes iterations directly
  from the calibrated classifiers, so an older fit needs no new saved field.
  A whole step Checkpoint is separate. An unchanged, completed models step at
  the same Toolbox version can still return its earlier results without reading
  individual fits. The runner and version are unchanged.
- Spec 4 and Standards. The Run file and Dashboard warn that a class fit can
  make fewer columns than requested. Verified the rebuilt Dashboard's warning
  in Node for 1,200 columns and checked the other settings keep their wording.
- Standards 1. Only the replacement draws in a mixed plan now use the stream
  seeded by `[seed, 1]`. The original turns and the kernel-only draw still use
  `seed`. At one Operation per fit the 12-turn mixed plan gave six turns to
  each model, keeping the other model's settings. The earlier mixed case at
  60 default fits still passes.
- Standards 2. Ran `.venv/Scripts/python tools/run_tests.py scaling -n 0 -rP
  tests/toolbox/test_halving.py::test_mixed_kernel_planning_scales_with_the_number_of_candidates`.
  With seed 41, equal prices and a limit of 750 columns, doubling the plan
  from 64 to 128 candidates took 2.11 times as long (bound 2.5). Traced peak
  rose from 43,284 to 73,643 bytes, about 474 bytes per extra candidate (bound
  2,048). The returned list and the draw's records grow with candidate count.
  This measures planning alone, with half the turns for each model.
- Standards 3 to 6. Vetted settings have `int | float | str` values. The card
  uses `count_of` for kernel columns and sampled rows, including a request for
  one column. The shared tasks are below. The separable refactor gives default
  settings and overrides one home in `settings_of` and extracts the existing
  round samples. Effective settings remain separate from the request.
- Rebuilt the guide after the model edits. All 126 focused cases passed,
  including the previous 14, the new regressions, warning parity, tree rules
  and Toolbox registry. Ruff and `git diff --check` passed.

### Second review fixes

- Spec 1. A pinned class kernel SVM now reads its Run file settings. With
  1,200 Training rows, the pin used to request the defaults, 50,000 rows
  and 300 columns. Its card now gives the requested 803 rows and 165 columns
  and the 133 columns used. Pins for number Targets and other models still
  take their defaults.
- Spec 2 and Standards. A saved refusal previously left the pin off the
  Leaderboard. Its Checkpoint now includes the effective settings when the
  column limit or a Run file request changes what the pin fits. Replaying
  the old refusal scored the pin once and reused that score on the next
  pass. Verified the default (200 columns used), the request above and
  803 rows with 120 columns (all 120 used). For a narrowed draw the two
  runner-up checks include the class kernel limit at the chosen balance.
  The search test held the baseline fixed and changed the limit to 200,
  then 133. Each change reran just the two kernel comparisons once, keeping
  the stage trials and the other two models' comparisons. Completed whole
  steps and the Toolbox version remain unchanged.
- Standards 3. The warning now lives among the Run file sentences in
  `rules.json`. The rebuilt Dashboard and the Python check agree on the
  warning at 1,200 columns. In Node the Dashboard also kept the original
  warning for 803 rows and gave none at 300 columns.
- Standards 4. The mixed plan tracks just the kernel allowance. The same
  small scaling command and workload as in Standards 2 above gave 1.82
  times the runtime for 128 candidates as for 64. Peak rose from 43,100
  to 73,510 bytes, about 475 bytes per additional candidate. The mixed
  and standalone draw tests passed. Rebuilt the guide. All 70 focused
  cases passed, along with Ruff and `git diff --check`.

### Beginner reader

- [Reader report](../reports/35-beginner-reader.md), stop 1. The class kernel
  Model card now saves `kernel_rows` from the fitted scaler. It shows the real
  Training population separately from the sample that set the limit, without
  claiming every real row entered that sample. No Checkpoint field changed.
  In `test_the_kernel_card_distinguishes_real_training_rows_from_the_sample_after_balancing`,
  both cases first failed for the missing count. At 1,080 no and 120 yes with
  random oversampling and 450 requested columns, the saved and rendered cards
  now show 1,200 real Training rows, 2,160 fitting rows and 360 columns. Setting
  `rows` to 803 gives 803 fitting rows and 133 columns.
- Stop 2. A fold's iteration count alone cannot tell the reader whether it
  settled. [65](65-convergence-is-the-stop.md) owns the solver's stop reason.
- Stop 3. The shared Run file and Dashboard warning now points to the Model
  card. Checked the rebuilt Dashboard in Node at 1,200 requested columns,
  at 803 rows with its unchanged warning and at 300 columns with none.
- Stop 4. The guide and change notes explain that class balancing can add
  rows before the model applies its `rows` setting. The guide works through
  both samples above. Rebuilt the guide.
- The existing claim about bends needs a separate correction for the direction
  and uncertainty of a score difference. Left it for the user's wording review
  in [66](66-the-beginner-readers-stops.md).
- All 48 focused cases passed, including the saved and rendered cards,
  Checkpoint reuse, warning parity and the generated pages. Ruff and
  `git diff --check` passed.

### Suite fix after the reader

- The only failure in `standard` was the glossary check on “library” in
  the kernel SVM entry. Reworded the sentence introducing the defaults and
  ranges and rebuilt the guide. The values and tests are unchanged.
  The entry's glossary and banned wording checks and the shipped guide's
  source and anchor check all passed by node ID with `--full -n 0 -p no:cacheprovider`.

### The narrowed draw against 17

Replayed 17's planted scenarios on the separate `research/35-draw`
branch at `2f620fc` (`research/35/README.md` and `trials.csv`).
The original planner at `59a903d` reproduced all 25 settings in each
trial. All 50 original winners, Confirmation scores, standard errors,
iteration totals and limit counts matched 17. The new draw came from
the planner in this ticket, before halving. Both searches fitted every
candidate on each of the same samples and chose by Validation loss.
The kernel SVM was the sole model in the draw. The budget stayed at 60.

| Target | Rows | Trials | Lower Confirmation loss | Equal | Higher | Within one SE |
|---|---:|---:|---:|---:|---:|---:|
| Four classes | 2,000 | 10 | 7 | 1 | 2 | 10 |
| Yes/no | 2,000 | 20 | 17 | 0 | 3 | 20 |
| Yes/no | 5,000 | 20 | 12 | 0 | 8 | 20 |

The loss was log loss for four classes and negative AUC for yes/no.
All 50 choices met D23's Confirmation bound (100%, Wilson 95% interval
92.9% to 100%). The largest increase was 0.328 of the reference standard error.
The observed proportion clears 95%. Its lower confidence limit does not.
Unlike 17's clamp, narrowing the draw changes the choices offered. No
winning request was identical. One produced the same fit after accounting
for row limits above the sample size.

The budget bought 2,373 candidates against 1,250. Total solver iterations
fell from 1,689,983 to 942,230. No calibration fold reached its limit,
against 588 before. This check measures the choices and solver work.
The timings for 17's clamp do not measure this draw.

The final planner reproduced the full draw byte for byte. The research
branch's standard run had 10,011 passes, seven skips and one lint failure
on seven long lines inherited from 17. Wrapping them in `b8b0c9b` left
both syntax trees identical. The failing check passed on rerun.

### Rows for the one-function table

Update the existing `settings_of` row and add the others.

| Task | The one function |
|---|---|
| A model's Run file or candidate settings with omitted defaults filled in | `suite_models.settings_of` (32, 0.5's 35) |
| The kernel column limit for a sample of a Target of classes | `suite_models.kernel_column_cap` (0.5's 35) |
| The kernel settings a capped class fit uses | `suite_models.kernel_settings_for_classes` (0.5's 35) |
| The Training and Validation samples offered at each halving round | `halving.round_samples` (0.5's 35) |
| Additional Training rows per class for an oversampling ratio | `augmentation._extra_by_class` (0.5's 35) |
| The search's Training size after oversampling | `augmentation.oversampled_rows_of` (0.5's 35) |
| The allowance left and the amount reserved for kernel turns | `halving._allowances_after_turn` (0.5's 35) |
| A model's additional inputs in a pin or runner-up Checkpoint | `search._model_fingerprint` (0.5's 35) |

### Scope

- Rebuilt `eda_helper/guide.html` and `eda_helper/dashboard.html` from the
  Statistics guide entry and the shared Dashboard warning.
- Outside the listed files, saved [the beginner reader's report](../reports/35-beginner-reader.md)
  and the two comparison records linked below. The research scripts and
  trials remain on their separate branch.
- [36](36-the-kernel-svm-within-the-memory-bound.md) owns the memory bound
  for large settings. [65](65-convergence-is-the-stop.md) owns the solver's
  stop reason. The guide's existing claim about bends awaits the user's
  review with [66](66-the-beginner-readers-stops.md).

## Answer

`c0d81c8` gives the Run file and the search one way to fill in model
defaults. It also shares the halving rounds' Training and Validation samples
so planning and fitting agree on which whole Units fit.

`013425a` limits a class kernel SVM to one column per four rows in the
smallest calibration fit. The limit is at least 100. Each column also needs
its own sampled row. The search narrows its draw and counts each distinct
fit once. It preserves the turns and settings of other models. Number and
count Targets keep the previous draw and fit. The two reviews and the
[reader's stops](../reports/35-beginner-reader.md) are answered above.

The class Model card keeps the request and gives `kernel_rows`,
`kernel_columns`, `fold_iterations` and, for a reduction, `kernel_column_note`.
The Report explains how balancing and sampling affect the limit. A class
pin now honors explicit Run file settings even when the requested columns
fit below the limit. The guide and the 0.5.0 change notes describe the new
limit and when picks and scores can change. [D30](../decisions.md#d30---no-cap-on-run-times-the-version-is-050)
already set 0.5.0 through 63.

Individual fit, pin and runner-up Checkpoints account for the settings
that change what the model fits. A completed models step saved by an
earlier development build of 0.5.0 can still return its old results if
the runner reuses that whole step. It then skips the individual checks.
Use a fresh run to measure the change against such a build.

### Byte check

`.venv/Scripts/python tools/byte_check.py check 59a903d` compared all
seven Workflows at the base and `013425a`. It exited **1**. The
[D08 record](../../byte-check/59a903d-013425a.md) lists the eight changed
files and the first difference in each, on line 174. The other 1,922
files matched after the usual per-run noise removal. No rounding
tolerance was used.

| Workflow | Changed file in the run folder |
|---|---|
| Describe | `dashboard-run-describe-orders-1.html` |
| Effects | `dashboard-run-effects-staffing-1.html` |
| Experiment | `dashboard-run-experiment-channel-and-priority-1.html` |
| Explore | `dashboard-run-explore-first-look-explore-1.html` |
| Forecast | `dashboard-run-forecast-site-values-1.html` |
| Periods | `dashboard-run-periods-busy-weeks-1.html` |
| Prepare | `dashboard-run-prepare-first-look-1.html` |
| Prepare | `dashboard-run-prepare-staffing-1.html` |

`run.write_take_away` embeds each run's inputs in the same Dashboard,
including the Run file checks for every Workflow. The shared template
has five edits. The rules gained `kernel_column_warning`. Removing that
179-character insertion reproduces the entire earlier rules line. Two
comments dropped the blanket promise to use every setting as written.
A conditional selects the new warning for out-of-range
`suite.settings.approximate_kernel_svm.components`, and the return line
uses that choice. The warning says the Run file keeps the request, a
class fit may use fewer columns and the Model card gives the count.
Other settings keep their previous warning. The complete Dashboard in
[the extra small Explore walk](../../byte-check/59a903d-013425a-kernel.md)
showed exactly these five edits.

The usual Explore walk fits only baseline, OLS, logit, ordered logit
and the shallow tree. Its matching Model cards and scores check those
models. It does not exercise the kernel SVM.

The [extra walk's full inventory](../../byte-check/59a903d-013425a-kernel.md#changed-files)
accounts for 145 differences among 1,019 outputs. On 1,988 synthetic
orders with the kernel SVM added and no settings search, the default
300 columns became 124 for `late` and 130 for `priority`. The changed
chances affected scores, calibration, intervals, importance, stability
and the winners in four `priority` Segment rows. For `late`, the kernel
SVM supplied a cost threshold where naive Bayes had none. The decision
field alone changed on the naive Bayes card. The new cost results
added one claim on Confirmation. Every other model's Validation and
Confirmation scores matched exactly. All five Validation Leaderboards
kept their order. No `order_value` table or card changed.

### Checks

- In the [repeat of 17](#the-narrowed-draw-against-17), all 50 selections
  cleared the one-standard-error test against a 95% target. At the same
  budget the draw made **more** candidate fits (2,373 against 1,250).
  This ticket allows the candidate count to differ. D23's broader goal
  of fewer fits was not met. Total solver iterations fell from 1,689,983
  to 942,230. No elapsed-time speedup was measured for this draw.
- The nearby run passed 7,792 tests and skipped three. Both guide failures
  passed after the corrections above. The unchanged importance timing
  check passed on its own at 2.33 times against the initial 2.58
  (bound 2.5).
- The standard suite passed 10,221 tests and skipped seven. Its one
  wording failure and the two related guide checks passed after the
  correction. Nearby slow tests with `--full --slow-only -m 'not scaling'`
  passed 37 with one skip.
- The two focused scaling checks above each measured 1.82 times the
  runtime, one from 400 to 800 planted rows at 100 columns and one from
  64 to 128 planned candidates. The latter added about 475 bytes per
  extra candidate.
