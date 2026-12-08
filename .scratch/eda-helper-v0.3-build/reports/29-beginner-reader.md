### Beginner reader report

1. **Stuck** — `docs/guide/filling-missing-values.md:28,51` says a number fill is used “only when the Run file names it in `columns.fills`” and that iterative imputation can run “if the Search allowance covers it.” I had to look up Budget in `CONTEXT.md:365–367` to work out which setting to use. Name `columns.fills` for manual fixed fills and explain that guided Search considers iterative imputation automatically when the `suite.budget` allowance covers it and the Training data supports it.

2. **Reread** — `docs/guide/iterative-imputation.md:35–36` puts “8,210 with a filled value” directly after “paired Validation losses alongside the coverage.” I initially read 8,210 as the number of additional scoreable rows. The planted example at `tests/toolbox/test_missing_data.py:463–485` makes the distinction clear. Mean fill lowers the worst error from 6 to 5 on two shared rows and adds one scoreable row. Median adds two but raises the error to 7. Put that distinction and “lower loss is better” beside the coverage example.

3. **Reread** — `docs/guide/iterative-imputation.md:20–23` says “If all those Predictors are missing on a row.” I had to distinguish an entirely missing replay row, which receives the sampled Training means for fitted Predictors, from a Predictor entirely missing in the Training sample, which stays unfilled. The 200,000-row Training fit cap and preservation of measured values read clearly against the planted examples.

### Overclaims

- `docs/guide/filling-missing-values.md:57–58` says “The same value then fills the Validation and Confirmation rows.” That applies to fixed fills. Iterative estimates can vary by row.
- `docs/guide/filling-missing-values.md:74–77` says each filled Predictor’s Lineage names “which column marks them.” Lines 44–46 explain that a Predictor complete in Training has no indicator, even if later values are filled.

I read the public docstrings, both guides, and the planted examples. The new Workflow Report is pending ticket 38.
