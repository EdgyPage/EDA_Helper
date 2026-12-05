# Each 0.3 method's stated cost

Type: task
Status: open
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
