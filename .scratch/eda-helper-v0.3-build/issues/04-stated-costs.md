# Each 0.3 method's stated cost

Type: task
Status: resolved
Blocked by: 01, 03

## What to build

The stated cost of every method 0.3 adds, in the form 0.2's ticket 12 built (`rules.json`'s
`costs` section, filled by `costs.py`), so the Run plan, the Search plan and the Model library
panel can read it before the methods exist.

- **The methods**, each with its big O in the sizes' own names, its time and memory as terms,
  and its source (the Answer that states it, in words):
  - the interaction screen, O(sample × pairs) (D26 Q1); reading tree pairs; RuleFit's L1 fit
    on the sample (D26 Q3); each interaction's test on Validation (D26 Q6);
  - IAMB on the cross-product table; `GraphicalLassoCV` with 5 folds on the sample (D21 Q5,
    Q8); the Bayesian network as the sum of its Nodes' stated costs (D21 Q6); the "what if"
    pass (D21 Q7);
  - the isolation forest, O(n × 100 × log 256); `MinCovDet`, O(m·p²) per step (D31 Q9); PSI,
    one pass per column (D31 Q11); adversarial validation's gradient boosting on 200,000 rows
    (D31 Q12);
  - permutation importance, Predictors × 5 × one prediction of 20,000 rows (D32 Q13); model
    curves (D32 Q14); learning curves, 5 more fits per model (D32 Q15);
  - conformal quantiles and sets (D33 Q17); the cost threshold's search and resamples (D34
    Q20);
  - each rote feature, encoding and group aggregate (D27); class weights, the rare-class
    sample, SMOTE, Platt's sigmoid (D22, D23 Q22); cluster means, PCA or FAMD, PLS and LDA's
    projection (D24); iterative imputation (D28 Q17);
  - a guided-search stage on its 50,000-row sample with each stand-in, and each halving rung
    (D25 Q3, Q4).
- **The steps**: each step 03 adds, and explore's models step and Confirmation with their new
  calls.
- **Sizes the code fixes** default to the stubs' constants (01), held by 0.2's test.
- `costs.py` changes only if a term needs a form its evaluator lacks.

## Files

- `eda_helper/rules.json` (its `costs` section), `eda_helper/costs.py` (only if needed),
  `eda_helper/dashboard.html` (regenerated)
- `tests/toolbox/test_costs.py`

## Implements

D06 and D07 Q5 (a stated cost beside each method), for D21 Q5 to Q8, D22, D23 Q22, D24, D25 Q3,
Q4, D26 Q1, Q3, Q6, D27, D28 Q17, D31 Q9, Q11, Q12, D32 Q13 to Q15, D33 Q17 and D34 Q20.

## Done when

- Each cost, filled in at 1,000,000 rows by 40 columns, gives the count its formula gives.
- Every 0.3 method and every step 03 names has a cost; the test fails on one without.
- Each size the code fixes defaults to its stub's constant.
- Nothing a user sees changes yet; the Definition of done.

## Comments

- Tests phase: `test_costs.py` exercises the method and step cost readers at 1,000,000 rows
  by 40 columns, compares the sample and work limits with their stub constants, and checks
  that the completed unusual-rows stubs still record zero work alongside measured seconds.
  The focused run passed 549 existing cases and failed 105 cases on the missing method and
  size entries, step calls and projected work.
- Implementation: added 62 method costs. The existing term format covers the new formulas,
  including the summed Node fits and the five learning-curve fits. The new optional calls
  default to zero until the step supplies a count. A counted call still needs its workload
  inputs. The caller change in `run_summary.py` preserves unknown fit counts for existing
  models and leaves inactive optional calls out of the printed formula. `costs.py` now
  evaluates a logarithm at an empty size as the documented floor of 1.
- Worked evidence: the synthetic baseline has 1,000,000 rows, 40 columns, 39 Predictors,
  40 design terms, and 600,000/200,000/200,000 rows in the three Split parts. FAST states
  148,200,000 operations for 741 pairs at its 200,000-row cap and 741,000 on 1,000 Training
  rows at the same width. The isolation forest states 480,000,000 operations and 36,489,472
  bytes at the baseline. The empty unusual-rows steps still record zero operations alongside
  their measured elapsed seconds. The OLS and boosting stand-ins are checked between
  25,000 and 50,000 Training rows and above their 50,000-row cap. These are formula checks
  from `tests/toolbox/test_costs.py`.
- Focused verification passed 1,344 cost, Run summary, Dashboard, standards and
  planning-reference cases. The generated Dashboard matches the generator byte for byte.
- Review fixes:
  - **Shared work terms.** Capped stand-ins and adversarial boosting borrow their base fit
    terms with the sampled sizes filled in. Stand-ins, learning curves and halving borrow
    the common Validation cost. The two end-quantile fits borrow the existing quantile fit
    formula. The Dashboard evaluator in `dashboard.py` reads the same term references as
    Python. Both still read the original canonical rule data.
  - **Worked estimates.** The million-row tests give each workload explicit representative
    counts. The interaction, Node, learning-curve, halving and bin-validation fit work
    comes from stated fit costs at the example widths and sample sizes. For example, the
    five learning-curve samples read 387,500 Training rows combined and pay for five full
    Validation scores. Permutation importance, model curves, learning curves and halving
    now require prediction work for the actual model when they consume a per-row cost.
    The example uses 40 for its linear model.
  - **Plan and observed work.** `run_plan.py` shows projected per-fit isolation forest work
    and five additional fits per applicable learning-curve model. Its projected-work column
    identifies estimates still dependent on choices made during the run. The existing time
    estimate uses counted work. Empty steps retain their measured seconds and zero work.
    Their Run summary says that no method calls were recorded.
  - **Conditional work.** Drift prices importance above the adversarial AUC threshold with
    the declared permutation cap and repeat count. Skewed Targets price the two end-quantile
    regressions on the capped sample. Quantile bin selection prices active candidate
    feasibility checks, actual fit and prediction work for viable candidates and the
    unbinned fit, and each Validation score. The later Workflow tickets own the call counts
    and supply their actual budgets. The weight and sigmoid sources name prior-shift and
    out-of-fold work, with the latter charged to its own refits and resampling.
  - **Unit-excluded target encoding.** The user's later decision, recorded in the map
    at `edbe10e`, uses eligible Training rows and summaries for observed levels, Units and
    Unit–level pairs. The feature's cost covers grouped accumulation and application.
    The model fit is charged separately.
- Review-fix verification passed the focused cost, Run plan, Run summary, rule data,
  Dashboard, standards and planning-reference tests. A Node check matched Python's
  operations and bytes for six formulas, including a sampled halving rung and the two
  conformal fits. The new Run plan column and empty-step wording need the beginner reader.
- [Beginner reader report](../reports/04-beginner-reader.md). The Run plan now labels its
  counts, shares and seconds as counted work only when it lists additional work. Zero-only
  counted totals give no shares or time estimate. The Report labels partial estimates
  without comparing them to whole-step times. The table explains the historical rate and
  counts each learning-curve model once per Target.
- Suite fixes kept the Run summary wording while splitting out the historical comparison
  for the lint limit. The resumed-Report comparison now normalizes the current historical
  estimate wording, with the projected-work note and surrounding evidence still compared.
- Final verification: 6,181 tests passed in the ordinary suite, with one SciPy version skip.
  The resumed-Report equality case passed with slow tests enabled. The generated Dashboard
  matches the checked-in page byte for byte.
