# Interaction features made and tested

Type: task
Status: resolved
Blocked by: 03, 13, G19

## What to build

D26 Q5 and Q6's methods: each candidate pair made into a feature by its columns' types and
tested once on Validation, with one way to make a combination.

- **Which feature each pair becomes** (Q5):
  - number by number: the product, each column first less its Training median; also the ratio,
    only when both are above 0 on every Training row;
  - number by category (or yes/no): the number's slope in each level (the number times each
    level's 0/1 column, the 9 most common levels and one for the rest), and the row's deviation
    from its level's Training mean (09's group aggregate);
  - category by category: the combined category ("north | weekend"), its 15 most common
    combinations and one for the rest, target-encoded past 50 levels (08);
  - a rule: its 0/1 column. Dates enter only through 07's columns.
- **The test** (Q6): each made feature joins the explanatory model beside its two main effects,
  fitted on Training; its gain is the change in the Validation score, with a Unit-resampled
  interval on the same resamples as the plain fit (a paired interval); the candidates are one
  Benjamini-Hochberg family; a feature is kept when its gain's interval leaves out 0 after the
  adjustment; each test is a Test ledger row.
- **One way to make a combination** (Q6, G19): `suite_transforms` makes the operations "slope
  by level", "deviation from group" and "combined" beside v1's, fitted on Training rows after
  the Split, so a rerun makes a kept feature the same way.

## Files

- `eda_helper/interactions.py`, `eda_helper/suite_transforms.py`
- `tests/toolbox/test_interactions.py`, `tests/toolbox/test_suite_transforms.py`
- `docs/guide/interaction-features.md` (new), `docs/guide/combination-predictors.md` (the new
  operations)

## Implements

D26 Q5, Q6; G19.

## Done when

- A planted slope that differs by level is kept; a planted null pair is not, after the
  adjustment.
- The ratio is never made for a column with a Training value at or below 0.
- The paired interval uses the plain fit's resamples (a test counts the resampling calls).
- Scaling along candidates and along rows; memory flat as candidates double.
- The guide entries: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `test_interactions.py` covers typed feature construction, Validation-only
  selection, paired Unit draws, family adjustment and the ledger, stable proposals and
  combination replay, plus row and candidate growth and flat candidate scratch memory.
  `test_suite_transforms.py` covers the Training-fitted named combinations, held-out
  application, the Training cardinality boundary, Unit-excluded encoding, and change
  records. The 16 cases are red at the three missing module interfaces on the base.

- The implementation scores mean absolute miss for a number Target and log loss for
  yes/no. The comparison uses the same complete rows for both fits and scores, and reads
  no Confirmation values. A feature with two or more output columns is one comparison.
  One reduced Training design supplies the plain and augmented least-squares fits.
  Collinear terms are omitted from the fit in design order, while replay keeps every
  named column. This retains the plain main effects and gives an exact zero gain to an
  interaction that adds no term on Training. The paired percentile interval uses the
  observed Validation Units. The exploratory ledger gives the two-sided bootstrap tail
  p-value, with one added to the tail count, and the family-adjusted value. A Proposal
  requires a positive gain, an interval above zero, and an adjusted p-value meeting the
  run's cutoff.
- Handoff for 28: call `test_interactions_of` once per Target and candidate family. Pass
  the eligible Training and Validation masks and the aligned Split Unit codes, including
  kept-duplicate equivalence. Pass the original Predictor columns and the matching
  prepared `model_rows` for the rule indicators. The result carries the Validation table,
  the exploratory ledger and the Proposals. Take original screen ranks from their input
  order and join the test table to the screen before writing the candidates Artifact.
  Keep the tested rows and separately list all screened candidates. The ledger's
  `artifact_id` points to that table. Pass the accepted change to
  `training_combination_of` for a named combination's columns and ChangeRecords, or to
  `replay_interaction_of` when the change holds a rule. In replay, use the same prepared
  category codes used by the fitted rule. Carry the Proposal evidence into Lineage with
  its Decision.
- The existing Run file supports the three named Training operations. Its ordinary
  `"product"` continues to multiply uncentered columns, and its `combinations` chapter
  has no operation or structured conditions field for a rule. Accepted interaction
  changes carry `center_on_training: true` for the product and `positive_training: true`
  for the ratio. Those flags fit again on the specified Training rows when replayed. An
  accepted rule carries `operation: "rule"` and `conditions`, each with `column`, `left`,
  `missing_left`, `threshold`, `left_codes` and `known_codes`. These are the learned branch
  parameters. The `name`, ordered source `columns` and `operation` identify the
  transformation. Ticket 28 needs a Run file contract decision for saving those two
  flags or structured rule conditions as combinations. The Proposal changes themselves
  round-trip as JSON and can be replayed as written.
- An independent least-squares comparison rebuilt the two models and used literal
  Validation Unit draws. Its planted slope gained 7.21348, with interval 7.11608 to
  7.32475, agreeing within 1e-12. The deviation repeated the main terms and gained exactly
  zero. A separate planted yes/no slope gained 0.27803 in log loss, with interval 0.16871
  to 0.36097. A JSON round-trip preserved every tested value in the centered product,
  positive-Training ratio and rule. The test diff is identical to the frozen tests phase.
- A serial replay of the frozen scaling workload used the shared fastest-of-three timing
  and traced-peak helpers. It held the Validation Unit count at 16. Data generation was
  outside the measurement, and the job checked the ledger count each time.

  | Total rows | Two-column rules | Seconds | Traced peak MiB |
  | ---: | ---: | ---: | ---: |
  | 250,000 | 2 | 0.121 | 27.830 |
  | 500,000 | 2 | 0.183 | 55.645 |
  | 250,000 | 10 | 0.591 | 27.844 |
  | 250,000 | 20 | 1.277 | 27.860 |

  At fixed candidate count, doubling rows took 1.52 times as long. At fixed rows,
  doubling candidates took 2.16 times as long and peak grew 1.001 times. Fit and feature
  scratch belongs to the active candidate. Only its small test summary stays for family
  adjustment. Validation resampling reduces each draw to Unit totals, so its work also
  grows with Validation Unit count and the number of draws. The measured workload does
  not estimate time for one Unit per row or for wide category designs.
- The final focused `--full -n 0 -rP -p no:cacheprovider` run passed 881 tests across
  interactions, transforms, the Guide build and repo checks. Frozen Validation scaling
  measured 1.71 times for doubled rows and 2.04 times for doubled candidates. The
  flat-peak check passed. Repo-wide Ruff and `git diff --check` passed.

### Review fixes

- Number, count and yes/no Targets now use the suite's OLS, Poisson and logit explanatory
  rows. The Poisson and logit comparisons reuse the coefficient-only streamed solver.
  The count regression independently scores the established Poisson model's predictions.
  Validation uses the Split's aligned weights in the point score and every paired draw.
  The caller can supply weights explicitly or use the prepared model rows' weights.
  Zero-weight rows and Units stay out of the score and its draws. Invalid score weights
  or fewer than two positively weighted Units leave the comparison unestimated with
  evidence. The weighted regression agrees with direct row-weighted least-squares
  scores and literal Unit draws.
- The replay test exercises a rule with a generated missing indicator that has no raw
  column. It checks a collision with a raw column and another with a reserved persisted
  name. The learned rule fields round-trip as typed JSON. `use_prepared_inputs` records
  whether replay must receive the prepared Predictor values. Invalid condition types and
  mistyped arithmetic flags give actionable refusal messages. Centered products now use
  `cache.exact_quantiles`. The shared quantile path retries a nonfinite interpolation
  between finite bounds without subtracting their potentially overflowing spread.
- One numeric chunk-parity regression fits with the ordinary chunk size and with 13-row
  chunks. Unit totals for an exactly cancelling null had flipped from a gain of
  −4.6e−17 to +4.6e−17 and changed its Proposal decision. Row comparisons now discard
  differences within loss arithmetic roundoff, and Unit totals disregard signs within
  the roundoff of their signed sum. The two chunk sizes agree on all three gains,
  intervals, p-values and decisions within 1e−12. The frozen tests remain byte-identical
  prefixes of both test files.
- Before the model sweep, 28 can call `validation_interaction_draws_of` with the same
  ranked candidates, eligible Training positions, confidence and optional per-comparison
  `draw_allowance`. It counts possible comparisons and omits ratios ruled out on
  Training. This count bounds the number that can be fitted and scored. The smallest
  possible two-sided p-value with B draws is 2/(B + 1). The plan raises the common draw
  count as needed to resolve the smallest Benjamini–Hochberg cutoff, with a ceiling of
  200,000 per comparison and a caller allowance that can lower it. For 51 possible tests
  at 95%, the regression uses 2,040 draws apiece and keeps one isolated interaction.
  With an allowance of 2,000 it retains the nominal interval of 1 to 1 and records
  insufficient family resolution alongside the adjusted result. Keep those two results
  distinct in Reports. If the allowance cannot support the nominal interval, or the
  confidence rounds the cutoff to zero, the candidate table records the reason without
  fitting or drawing.
- Price the plan's draws before allocating work in 28. At 100 possible tests, 95% needs
  4,000 draws per test, up to 400,000 instead of 200,000 draws. At 99.9% it can need
  200,000 per test, up to 20 million instead of 2.5 million. Each draw selects as many Units
  as its comparison scored, and uses the existing Unit totals without refitting.
  The table's `fitted_models` counts fits that reached Validation prediction, and
  `resamples` counts completed draws. Allow up to two fit attempts per possible test.
  A feature that adds no separate Training term has zero fitted models and a zero gain.
  Its nominal interval still uses the family draws. If the budget will not cover the
  plan, pass the permitted draw allowance or price a smaller candidate set before fitting.
- The review replay used the same unweighted numeric-rule fixture and fastest-of-three
  and traced-peak helpers, with data generation outside the measurement. The category
  runs used a synthetic number by category pair with a planted slope, and also checked
  the zero-gain deviation. In the category-width comparison with 16 Validation Units,
  8 to 16 Training levels increased the main-effect width independently of Unit count.
  The Unit-count comparison holds the pair at eight levels.

  | Total rows | Workload | Validation Units | Fitted models | Unit resamples | Seconds | Traced peak MiB |
  | ---: | --- | ---: | ---: | ---: | ---: | ---: |
  | 250,000 | 2 rules | 16 | 4 | 4,000 | 0.081 | 27.831 |
  | 500,000 | 2 rules | 16 | 4 | 4,000 | 0.152 | 55.646 |
  | 250,000 | 10 rules | 16 | 20 | 20,000 | 0.383 | 27.843 |
  | 250,000 | 20 rules | 16 | 40 | 40,000 | 0.779 | 27.858 |
  | 100,000 | 8 category levels | 16 | 2 | 4,000 | 0.064 | 32.613 |
  | 100,000 | 16 category levels | 16 | 2 | 4,000 | 0.091 | 46.357 |
  | 100,000 | 8 category levels | 512 | 2 | 4,000 | 0.107 | 32.688 |
  | 100,000 | 8 category levels | 1,024 | 2 | 4,000 | 0.139 | 33.007 |

  Holding candidate shape fixed, time grew 1.86 times for the doubled rows and 2.03
  times with doubled candidates. Candidate-count peak stayed within 0.02 MiB. Doubling
  category levels grew time 1.42 times and peak 1.42 times. The category peak includes
  storage for the active fit's design and QR work. Doubling Units from 512 grew time
  1.31 times and peak 1.01 times. The number of scored Units and draws drive resampling work.
  These measured workloads do not project to one million unique Units or 200,000 draws.
- The first serial review gate measured 2.74 times growth in the unchanged RuleFit
  fixture against its 2.5 bound. The other 996 checks passed. The final scoped serial
  gate passed all 997 checks, including cache and interval tests, the Guide and repository
  guards. It measured 1.90 times on RuleFit, 1.80 times on interaction Validation row
  growth, and 1.88 times on candidate growth with the flat-peak check passing.
  `ruff check --no-cache` and `git diff --check` passed.
- The [beginner-reader report](../reports/21-beginner-reader.md) led to wording on
  per-comparison complete rows and weights, the count score, centered products and ratio
  boundaries, and how a tree rule treats missing values. The Guide distinguishes the
  paired interval from the adjusted cutoff and describes the callable and saved Proposal
  replay ahead of Workflow integration. Proposal evidence names the operation and its
  Predictors as well as the screen rank.
- After the wording changes, the focused serial full run passed 631 checks. The
  candidate-count timing measured 2.57 times against the 2.5 bound. The unchanged isolated
  check passed at 1.93 times and kept scratch memory within its bound. The interaction
  row check passed at 1.68 times on the focused run.
- The ordinary suite passed 6,440 tests with three environment skips. Ruff, the staged
  diff check and both frozen test prefixes passed.

### Rows for the one-function table

| Task | The one function |
| --- | --- |
| A fitted combination's values in input row order | `suite_transforms.training_combination_values_of` |
| Category level order from Training row counts | `suite_transforms.ranked_training_levels_of` |
| A Validation gain and paired interval over whole Units | `interactions._paired_gain_of` |
| The draw count and cutoff resolution before testing interaction candidates | `interactions.validation_interaction_draws_of` |

### For CHANGES.md

- Explore can test proposed interactions on Validation and replay accepted combinations
  using their Training rows and the Split's Units.
