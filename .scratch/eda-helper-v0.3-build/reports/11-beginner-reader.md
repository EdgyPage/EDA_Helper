Reviewed the four new guide entries, the calibration-curve edits, and the visible docstrings and warnings in `eda_helper/augmentation.py`. This ticket has no Workflow call site yet, so the review covered the module and guide text.

### Wording stops

1. `docs/guide/calibration-curve.md:35–39` — “The calibration check passes when the intercept's interval holds 0 and the slope's holds 1.” **Stuck.** Explain that 0 and 1 are reference values for offset and spread on the log-odds scale. Distinguish compatibility with the reference values, evidence of a mismatch, and a check that could not be made. The warning at `eda_helper/augmentation.py:617` leaves me guessing whether there were too few Units or the point fit could not be estimated. Both curves are still returned.
2. `docs/guide/platt-sigmoid.md:22–24` — “held-out Training chances” and “when a Training fold lacks a class.” **Reread.** Say that each fold resamples and fits on the other Training Units, scores the excluded Training Units, and skips repair if a class is missing from the fitting rows. Validation is a separate check. The warning at `eda_helper/augmentation.py:500` sounds binary-only and omits the minimum of two folds. The docstring at line 94 could say directly that a skipped sigmoid returns the original chances.
3. `docs/guide/class-weights-and-prior-shift.md:12–13` and `docs/guide/rare-class-sample.md:42–43` — “a prior shift moves its chances back” and “fits a calibration sigmoid.” **Reread.** One cross-reference would connect the two repairs. The class-weight fit computes the shift from class shares. A row-sampled fit learns a curve from real out-of-fold Training scores.
4. `eda_helper/augmentation.py:42,288` — “ratio to the largest class” and “Oversampling needs a ratio above zero and at most one.” **A moment.** Say the ratio is the target size for an enlarged class divided by the largest class's row count.

### Claims to qualify

- `docs/guide/class-weights-and-prior-shift.md:31–33` — “balanced weights give the two classes equal influence.” The method gives the classes equal total fitting weight. The 50%-to-10% example needs a 10% original fitting-weight share or an explicit assumption that no Split stratum weights apply. `eda_helper/augmentation.py:223–229`.
- `docs/guide/platt-sigmoid.md:25` — “The repaired chances pass.” Wide intervals can contain both reference values even when the curves show meaningful gaps. Describe what the intervals support and point back to the curves.
- `docs/guide/rare-class-sample.md:21–22` — “the Toolbox skips the candidate and gives the reason.” An attempted fit returns a reason. The initial choices can screen the candidate out before it reaches that check. `eda_helper/augmentation.py:132,243–245`.

The rare-class example clearly counts 200,000 real rows. The SMOTE entry keeps added rows out of reported sample sizes, tests, and intervals. The guides state that multiclass chances sum to one and that both curves use the same real Validation rows. Neither guide recommends a fold-cap policy.
