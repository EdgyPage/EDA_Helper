# The interaction screen

Type: task
Status: resolved
Blocked by: 01, 02

## What to build

D26 Q1 to Q4: finding interaction candidates without enumerating every model, in
`interactions.py`. A screen warns and never refuses.

- **FAST** (Q1), on a 200,000-row Training sample:
  - each Predictor in at most 16 bins: number columns at their quantiles, categories as their
    15 most common levels and one for the rest, a missing value as its own bin;
  - what is scored is what the Predictors' main effects leave of the Target (each Predictor's
    bin means, fitted together by a few rounds of backfitting); for a yes/no Target, the 0/1
    Target less its fitted chance;
  - each pair's score is how much the best 2-by-2 split of its grid (one cut on each
    Predictor) reduces what is left, found from one 16-by-16 table of sums per pair.
- **Weak heredity** (Q2): every pair is screened; a pair becomes a candidate only when at least
  one of its two Predictors has a main effect whose interval leaves out 0 in the grid.
- **Tree pairs** (Q3): v1's shallow tree's split pairs, plus gradient boosting's: each pair
  split one below the other in its trees, weighted by the gain of the lower split, read from
  the fit already made.
- **RuleFit rules** (Q3): the paths of at most 2 conditions in the gradient boosting fit
  already made (no new trees), each a 0/1 rule, fitted by an L1 model on the 200,000-row
  sample; its 10 strongest join.
- **One list** (Q3, Q4): a pair found by more than one source is listed once, each source
  named; ranked by FAST score, a tree pair or rule without one last by its own weight; the top
  `suite.interactions` (10; 25 overnight) go on to be made (21); every candidate screened, with
  its score and sources, in one table for the Data packet.

## Files

- `eda_helper/interactions.py`
- `tests/toolbox/test_interactions.py` (new)
- `docs/guide/`: new entries for the FAST screen, heredity and RuleFit

## Implements

D26 Q1, Q2, Q3, Q4; D01 Q32.

## Done when

- A planted interaction ranks first; a planted pair of two noise Predictors is screened but
  never a candidate.
- A pair found by FAST and by a tree is listed once with both sources.
- Scaling along rows and along pairs (doubling the Predictors), each within its bound for
  O(sample × pairs); memory flat as pairs double (one 16-by-16 table at a time).
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- **The user's gap answers** (2026-12-05, the map's "Gaps" section) overrule this ticket's text where they differ: `suite.budget` in minutes only, spent as an allowance of operations by stated cost, with relative costs shown and no clock estimates (G3); no "overnight" word or `suite.search` value for it, so its additions join the search as the allowance covers them (G4); no new glossary word for D34's costs (G6); the default budget keeps explore within 30 minutes (G15).
- Implementation uses the 16-bin ceiling and gives missing values their own bin. A category with
  exactly 15 observed levels and a missing value keeps all 15 named levels. When more than 15
  levels are observed and a missing value also occurs, 14 named levels, Other, and missing fit
  under the ceiling. The two requested reservations and 15 named levels would take 17 bins in
  that case. Numeric quantiles keep ties together and reserve a missing bin only where needed.
- FAST fits the bin means together in four passes. For a binary Target the additive estimate is
  clipped to a chance before taking the 0/1 residual. Each pair reuses temporary cell codes for
  the count and residual-sum reductions, then releases the grids before scoring the next pair.
  A Predictor with only one occupied bin has no two-way cut and gives a score of zero.
- Tree pairs add the gain of each lower split across the fit, using v1's direct parent rule for
  the shallow tree and distinct ancestor Predictors for boosting. Weak heredity gates pair
  eligibility. The table can still show where a screened pair was found in a tree. RuleFit
  ranks rule indicators by absolute coefficient times their standard deviation, keeps the ten
  strongest with nonzero coefficients, and uses a pair's FAST score when both names match it.
  The RuleFit penalty is 1% of the all-zero threshold. The least-squares fit stops at relative
  coefficient update 0.001 or 100 sweeps, with a warning at the limit. It holds indicators at a
  bit per sampled row and unpacks one rule at a time.
- Tickets 21 and 28 can pass the aligned `ModelRows` used by the existing fit as `model_rows=`.
  A kept rule's conditions operate on those prepared columns. The boosting fit's reordering
  and category encoder supply the split codes and its branches supply the missing-value route.
  A category rule without that preparation is skipped with a warning. Pass the prepared
  columns to `rule_indicator_of` to make the same indicator on subsequent parts. The screen
  returns its sample, qualifying candidates in rank order up to the caller's `keep`, warnings,
  and the table of all FAST pairs and the strongest RuleFit rules. A missing table rank marks
  a row that did not qualify, and the Workflow owns the run-time choice of `keep`.
- Supplemental synthetic checks agreed with brute-force quadrant scoring, fitted categorical
  boosting's own branch bitset, and scikit-learn Lasso coefficients within 0.003. The checks
  covered categories with 15, 16, and 21 observed levels, each with and without a missing
  value, and a mixed-category model with Validation rows excluded from the screen.
- Final scoped `--full -n 0 -rP -p no:cacheprovider` passed all 637 screen, guide, standards,
  row-loop, one-way, registry, and planning-reference checks. At 190 pairs, 50,000 to 100,000
  Training rows took 1.70× as long (2.50× bound). At 50,000 rows, 190 to 780 pairs took 1.79×
  as long (4.11× as many pairs, 5.13× time bound). At 1,000 rows, traced peak was 161.1 KiB
  at 190 pairs and 440.4 KiB at 780 pairs. Encoded columns and compact table rows grow with
  Predictor and pair counts. The pair grids do not accumulate. These runs measure FAST
  below the sample cap, with no tree fits supplied. Ruff and the offline scan passed. The
  reverse check of the tests-phase patch confirmed the frozen tests were unchanged.
- Review fixes: `training_eligible` is a boolean mask aligned to `columns`. Ticket 28
  should pass false for each row the Split leaves out of fitting and scoring, including rows
  still labelled Training. This filter comes before the shared FAST and RuleFit sample.
  Predictor missing values still enter the screen. Rule indicators compare numeric values
  as float64, the fit's input precision. The regressions compare a masked screen with the
  same rows physically excluded and check real boosting rules across a split between
  adjacent float32 values.
- Review fixes: the RuleFit indicator cache has a 16 MiB payload budget, which holds up to
  671 packed indicators at 200,000 rows. All nonconstant rules enter the solver. It works
  out each uncached indicator again when that rule comes up in a sweep, keeping the order,
  stopping rule and coefficients. Storage beyond the cache is sampled Predictor vectors,
  one row-length indicator and compact per-rule statistics and coefficients. Work stays
  proportional to rows × rules per sweep, with extra condition evaluations for uncached
  rules. The cache parity regression checks exactly equal coefficients with and without
  cached indicators, on a fixture with more than ten nonzero coefficients.
- Review fixes: the shallow tree takes its pair names from `fit.split_pairs` and sums the
  weighted impurity gain of each matching child split. No changes to the shared fit module
  were needed. Number handling uses `suite_transforms.numbers_of` and `is_number_dtype`.
  The approved amendment to the frozen FAST memory test reuses the shared peak measurement
  helper. Its workload, allowance, and assertion stay the same. All other frozen checks
  remain as written. The two regressions plus above-cap and RuleFit growth checks were
  appended after the frozen tests.
- Review-fix verification: all 11 interaction checks passed with `--full -n 0 -rP` and
  `-p no:cacheprovider`. The 631 scoped guide and repo checks passed in the combined run,
  which exposed a test fixture that removed every lower value from the rule it intended to
  exercise. The final interaction run used the corrected fixture. Ruff, the offline scan,
  and the frozen-prefix verification with the approved substitutions passed. The final
  FAST timing was 2.01× from 50,000 to 100,000 rows and 1.00× from 250,000 to 500,000 rows
  (190 pairs each time, 200,000 sampled rows at each above-cap size). From 190 to 780 pairs
  at 50,000 rows it was 3.05×, with a separate 1,000-row trace of 161.7 to 440.0 KiB. With
  4,000 rows and a deliberately small 4,000-byte indicator cache, the RuleFit preparation and
  solver took 1.96× as long from 80 to 160 rules, and their traced peaks were 72.7 and
  88.3 KiB. The packed payload stayed 4,000 bytes, with new rule statistics making up the
  rest of the growth.

- The [beginner-reader report](../reports/13-beginner-reader.md) covers the public API,
  planted evidence table, and the three guide entries. The wording now explains how to
  read the rank, why a high score can be ineligible, how tree and rule sources overlap,
  and what Validation measures later.
- Finish checks after the wording changes passed 438 focused interaction and Guide checks,
  Ruff, and the staged diff check. The ordinary two-worker suite passed 6,331 tests with three
  environment skips and one failure in the existing graph-search deadline test during
  concurrent runs. That test passed on its own with a single process. The earlier focused
  run passed all 11 interaction checks, including the scaling and allocation checks.

### Rows for the one-function table

| Task | The one function |
|---|---|
| Screen and rank Training interaction candidates | `interactions.screen_of` |
| Which rows match a fitted interaction rule | `interactions.rule_indicator_of` |

### For CHANGES.md

- Explore can rank Predictor pairs on Training, add pairs and short rules from trees already
  fitted, and show which candidates are eligible for Validation testing.
