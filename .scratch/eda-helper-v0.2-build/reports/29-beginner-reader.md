Beginner-reader report, ticket 29 (two SVM rows). Worktree: <user folder>/Code and Repos/EDA_Helper/.claude/worktrees/b29, diff against b5f13ec.

What I read: the three guide entries (docs/guide/linear-svr.md, docs/guide/approximate-kernel-svm.md, the changed lines of docs/guide/kernel-svm.md), the two new rows in eda_helper/rules.json, the changed docstrings and alternatives in eda_helper/suite_models.py, and the model-library row each row produces (tools/build_guide.py model_row_html). I also rendered the new warning sentences through `_failed_fit_sentence` and `library_warning_sentence`. Read-only throughout; I edited nothing.

I didn't run a whole Workflow with these rows added, so I haven't seen them in a real Report. One quick check: LinearSVR with C 1 and epsilon 0 converged with no warning on a Target with a large mean (20,000 and 200,000 rows), so the default fit looks sound.

## Stops

1. eda_helper/rules.json:4192 (also approximate-kernel-svm.md:26-27 and the guide page's settings cell): `gamma` = "scale" (1 over the number of design columns times their variance, once each is scaled)
   - Expected: a range, since every other setting's parentheses give one ("0.01 to 100").
   - Confused: this is the formula behind the default, not a range, so I can't tell what values gamma may take. Two more snags: "1 over the number … times their variance" reads as either 1/(p·var) or (1/p)·var. And once each column is scaled, isn't its variance 1, so gamma is just 1/p?
   - Cost: stuck.

2. approximate-kernel-svm.md:25-28, with linear-svr.md:20-22 and run_file.py:64-66: "`rows` 50,000 (from 10,000 to 200,000) … `components` 300 (from 100 to 1,000) … Its new columns take the rows times the columns times 8 bytes: 120 MB at the defaults."
   - Expected: settings I can set through `suite.settings` (the Run file docs say settings are held there and rerun explore), with every allowed value inside the 1 GB budget.
   - Confused:
     - The top of both ranges gives 200,000 × 1,000 × 8 = 1.6 GB, past the 1 GB (2 GB at peak) the kernel-svm entry says the Toolbox stays within.
     - The code reads only the defaults (SVR_C, SVR_EPSILON, KERNEL_ROWS, KERNEL_COMPONENTS), so I couldn't tell whether naming a setting changes anything. That last point predates this ticket and holds for every row.
   - Cost: stuck.

3. rules.json:1748 and 1771, shown as the guide page's cost column: "O(svm_iterations·m·q)" and "O(m_s·kernel_components·q + kernel_components³ + 3·K·svm_iterations·m_s·kernel_components)"
   - Expected: the guide entry's letters.
   - Confused:
     - The entry's Going further uses n for rows and m for the sampled comparison rows (the components). The cost column uses m for "rows a sampled model fit reads" and m_s for the kernel SVM's rows. So m means different things on the same page.
     - m_s and q aren't defined where they appear.
     - The 3·K term is the calibration folds, which a number Target doesn't run, so it reads as triple the cost for the SVR case.
   - Cost: a reread, close to stuck.

4. suite_models.py:2556-2558, the approximate kernel SVM's alternative. Rendered for a library warning: "…its library warned (ConvergenceWarning) while fitting it, often that the fit stopped before it settled, so read its coefficients and scores with care. Proposed instead: if a class had no row in the sample, merge it with a class like it; gradient boosting, which always runs, also reads bent shapes."
   - Expected: advice that fits the fit that warned.
   - Confused: for a number Target the class clause doesn't apply, and "read its coefficients" refers to coefficients this model doesn't have (the entry says so at line 42). I had to work out which half of the Proposal was meant for me.
   - Cost: a reread.

5. linear-svr.md:46-48: "so it sits between quantile regression at the median, which has no penalty, and OLS, which squares each miss."
   - Expected: one scale both models sit on.
   - Confused: this sets two different things side by side (the penalty, and absolute versus squared misses), and OLS has no penalty either, so "between" names no single scale. I read it as "median regression plus a coefficient penalty" and wasn't sure that was meant.
   - Cost: a reread.

6. approximate-kernel-svm.md:19-22 against 12-13: "It keeps its own stated, seeded sample of at most 50,000 Training rows" and "it compares each row with a few hundred sampled rows"
   - Confused: two samples (the 50,000 rows, then 300 of those to compare against) are both called "sampled rows". I first took 300 to be the sample size.
   - Cost: a reread.

7. approximate-kernel-svm.md:22-23: "then 300 new columns are made, each scaled in turn, and fed to the linear SVM"
   - Confused: "in turn" could mean one after another or "also". The docstring at suite_models.py:1593-1600 shows it means "also, after the design was scaled".
   - Cost: a moment.

8. rules.json:4165, the purpose column: "Bent boundaries or curves, from a kernel SVM's likeness of rows worked out against a few hundred of them."
   - Confused: hard to parse ("a kernel SVM's likeness of rows"). The page row also nests parentheses: "linear_svr (The linear SVR (support vector regression))".
   - Cost: a reread.

9. suite_models.py:1531-1534, the fit_linear_svr docstring: "then the straight line whose misses beyond SVR_EPSILON, each counted by its size, plus a penalty on its coefficients' size (SVR_C weighing the misses against it) are least."
   - Confused: the subject ("misses … plus a penalty") and the verb ("are least") are a full line apart, with a parenthesis between them.
   - Cost: a reread.

10. Header lines: approximate-kernel-svm.md:3 "Level: Beyond" against kernel-svm.md:3 "Level: Black Belt"; and line 6 of both new entries, "Source checked: no"
    - Confused: the stand-in for an out model is rated a higher level than the model itself. "Source checked: no" left me unsure how far to trust the Sources list.
    - Cost: a moment.

11. approximate-kernel-svm.md:43-45 against linear-svr.md:33-35
    - Confused: the approximate entry lists "the mean absolute error for a number". The linear SVR entry lists the mean absolute error, the root mean squared error and skill, each with an interval. Do number scores differ by model?
    - Cost: a moment.

12. suite_models.py:2575, the kernel_svm refusal's "Run instead: gradient boosting, which always runs …; or the approximate kernel SVM, which runs when named."
    - Confused: the refusal doesn't give the name to type. I had to guess `approximate_kernel_svm`; the guide entry gives it, the refusal doesn't. "Run instead" also points at a model that already runs.
    - Cost: a moment.

13. approximate-kernel-svm.md:36-37 (copied from linear-svm.md): "Every class with rows in the sample, or the fit is refused with a warning proposing to merge the class"
    - Confused: refused (the run stops) or warned (the run goes on)? The rendered sentence ("wasn't fitted … Proposed instead") shows it means a warning.
    - Cost: a moment.

## Sentences claiming more than their numbers show

- linear-svr.md:35-36: "For example, a mean absolute error of $12.40 a day (95% interval $11.90 to $12.90) beside OLS's $12.70 says its line misses a little less on a typical row."
  - OLS's $12.70 sits inside the SVR's own interval, and two models on the same rows need an interval on their difference.
  - "On a typical row" reads a mean as a median.
  - The SVR minimises absolute misses by design, so a lower MAE is expected, not evidence.
- approximate-kernel-svm.md:45-46: "A score above the linear SVM's or the linear SVR's says the bends help."
  - No size and no interval.
  - It fits on at most 50,000 rows against the linear models' 200,000, so a gap can come from the sample, not the bends.
- kernel-svm.md:20-21: "The approximate kernel SVM … runs when named in its place: it bends its boundary or line the same way"
  - "The same way" claims more than an approximation from 300 sampled rows. The approximate entry itself (lines 51-52) says it can't tell you what the exact kernel SVM would give.
- approximate-kernel-svm.md:27-28: "Its new columns take the rows times the columns times 8 bytes: 120 MB at the defaults."
  - The sentence is true for the columns alone. But the same figure is the method's whole stated memory in rules.json (the approximate_kernel_svm "memory": 8·m_s·kernel_components), and the Run plan reads it as a total.
  - The ticket's own note measured 1.25× that (number Target) to about 2.1× (yes/no) at 20,000 rows, with liblinear's copy not traced. So the stated estimate is presented with more certainty than the measurement supports.
- linear-svr.md:12-13: "A row far from the line pulls on it less than it pulls on OLS's line, so the line leans less towards a few rows that miss by a lot."
  - Fine as a property of the absolute loss, but stated without saying when it matters. Minor.

## The three costliest stops

1. Stop 1, gamma's "range" (rules.json:4192, approximate-kernel-svm.md:26-27): a formula where a range belongs, ambiguous to parse, and its variance term is 1 after scaling.
2. Stop 2, settings ranges against the memory budget (approximate-kernel-svm.md:25-28): the top of the ranges is 1.6 GB, past the 1 GB budget, and I couldn't tell whether `suite.settings` changes these models at all.
3. Stop 3, the cost column's letters (rules.json:1748, 1771): m means rows in one place and is swapped with n against the guide entry; m_s and q are undefined, and the ×3 calibration term is counted for number Targets.
