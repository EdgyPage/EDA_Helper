# 35: The kernel SVM's columns capped by its fold's rows

Type: task
Status: open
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
- `eda_helper/rules.json` only if the setting's `range_from_data` words change.
- `tests/toolbox/test_suite_models.py` and `tests/toolbox/test_halving.py`.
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

- From 17: the kernel SVM's largest drawn setting, 200,000 rows read at 1,000 columns,
  peaked at 5.4 GB of working set. The cap doesn't reach it. A memory bound on the drawn
  `rows` × `components` is a separate change. It is not this ticket's.
