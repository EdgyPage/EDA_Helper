# Markov blankets and the GGM in explore

Type: task
Status: resolved
Blocked by: 10, 12, 15, G8

## What to build

12's methods in explore's steps and Report.

- **The blanket per Target** (D21 Q5): a table of the Target's Markov blanket found from the
  data, each member's strength and interval measured again on Validation.
- **A found child of the Target** (D21 Q5, G8): a leakage warning and a Proposal to leave it
  out, through `leakage.py` beside 0.2's checks (v02b-25); never a refusal.
- **The Gaussian graphical model** over explore's number columns (D21 Q8), drawn with 10's
  graph; its sentences say "related once every other number column is adjusted for", never a
  direction or a cause.

## Files

- `eda_helper/steps_explore.py`, `eda_helper/report_explore.py`, `eda_helper/leakage.py`
- `tests/toolbox/test_steps_explore.py`, `test_report_explore.py`, `test_leakage.py`

## Implements

D21 Q5, Q8; D29 (the leakage audit it joins).

## Done when

- On the example, each Target's blanket table and the GGM's graph show, and the Report passes
  `report_checks`.
- A planted child of the Target gets the warning and the Proposal.
- `--full` (Report size and the run's time). The new sentences: the beginner reader reads
  them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- The Run plan measures the blanket before its Decisions, using the first named Clean
  dataset that holds the Target and all its offered Predictors. The Report keeps those
  measurements as evidence for the Decision. An accepted Proposal removes the Predictor
  from the later Explore steps, including the shared number graph. Each graph uses the
  union of number Targets and kept number Predictors using its Clean dataset, with the
  saved Split Units where available.
- The Run plan owns the existing leave-out Proposal and its Decision contract.
  `run_plan.py` now places both leakage findings on the same Proposal when they flag the
  same Predictor for the same Target. The shared fit in `graphical_models.py` handles
  NumPy's warning from the unused standard deviation of failed candidate scores. The
  chosen penalty still needs a finite mean across its folds.
- Review repair brings all Target profiles together for the shared graph fit. The blanket
  measures each association on rows present in the columns it tests or adjusts for.
  Both use the Split's row exclusions. The Data packet and Report retain the Clean dataset
  used for the blanket before Decisions and identify any Derived set that supplied a column.
  The shared-fit and source-switch regressions run Explore with accepted and replayed
  Decisions, distinct Clean datasets, and canonical saved Split Units.
- One thread measured the blanket's Training and Validation basis construction and search
  after generating the inputs. With 8,000 rows by 12 Predictors, 16,000 by 12, and 8,000 by 24,
  the median run took 0.076, 0.110, and 0.149 seconds. Peak traced allocations were 9.3,
  17.2, and 18.6 MiB. The probe included one partially missing Predictor and the selected
  blanket stayed the same. Its two common tables have one cross-product matrix each.
- The user chose whole-Unit uncertainty for repeated rows. The association keeps the
  eligible rows and the search floor uses their distinct Unit count. Where a Unit has
  several rows, the interval draws whole Units with replacement. It holds the original
  ranks and bins fixed and refits the adjustment on the weighted cross-products. A
  possible-child warning in repeated data requires matched rows and interval evidence
  that the marginal link stays below its threshold and the adjusted link reaches its
  threshold. Single-row Units retain the existing formula and warning rule.
- Unit resampling prepares grouped sufficient statistics only for selected Validation
  links and potential Training collider comparisons. Packed cross-products have bounded
  buffers. When a whole grouped table would exceed the budget, the code streams terms
  with the same seeded Unit draws. The tests compare the grouped and both streamed paths
  with explicit whole-Unit row draws. Copying rows within the same Units does not tighten
  the interval or supply enough evidence to warn about a weak collider.
- A clustered probe used three rows per Unit, 200 draws per interval and one partly
  missing Predictor. For 6,000 rows by 12 Predictors, 12,000 by 12, and 6,000 by 24,
  median elapsed time was 0.426, 0.512, and 0.483 seconds. Peak traced allocations
  were 7.2, 13.6, and 15.1 MiB. Both the selected blanket and the possible-child
  warning agreed across the three cases.
- The shared GGM's union includes the distance column, its log transform and two related
  measures. A tighter coordinate tolerance let the final fit converge on these
  collinear scores. A fit that exhausts its iteration cap records why it could not
  estimate the relationships.
- The shared graphical model result exposes the positive CV grid entry count, final
  refit iterations and configured iteration cap separately. The estimator reports
  only the final refit's iteration count. A real-estimator regression checks the
  three values for the Describe handoff.
- The focused `--full` run passed 309 graph, interval, Run plan, leakage and repo checks.
  Five Explore runner regressions and three Effects blanket checks passed with `--full`.
  All four frozen example Report checks passed, including honesty, every Target's blanket,
  one undirected number graph, and a Report size of 5,106,280 bytes under the 5 MiB cap.
  The restored frozen assertions stayed as written.
- Follow-up review matched the marginal and adjusted collider tests on the same rows,
  even where the tested child was missing on one row. The GGM records an unavailable
  fit when the Split's Unit groups cannot be recovered. A cited Data packet record
  preserves the blanket's Clean dataset and column sources before Decisions, and the
  Report links selected blanket members and fitted number columns to their Lineage.
- Validation now shares complete rows, grouped products and Unit draws across the
  selected links. With 3,600 rows, 1,200 Units, and 120 draws, resampling six and
  twelve links took 0.330 and 1.968 seconds with sharing, versus 0.536 and 3.914 seconds
  with separate resampling. Shared peak allocations were 21.4 and 79.9 MiB, versus
  16.1 and 66.7 MiB separately. The full shared basis is wider at twelve links and every
  adjusted link still solves a conditioning system for each draw. The dense regression
  checks that the shared path builds only two bounded blocks at twelve links and agrees
  with individually resampled intervals.
- Follow-up verification passed 208 graphical-model, graph-data, Run plan and repo
  checks and seven focused Explore runner regressions. The four frozen Report checks
  passed. Rebuilding from the same Checkpoints ran no step and produced an honest
  5,139,269-byte Report under the 5 MiB cap.
- Independent follow-up review signed off the five findings. The
  [beginner-reader report](../reports/16-beginner-reader.md) led to clearer cutoff
  evidence for one-row Units, the shared graph's scope, the counts of eligible and
  fitted Training rows, and the Guide's explanation of the interval comparisons.
  The final checkpoint-only rebuild again passed all four frozen Report checks at
  5,139,480 bytes, with no step rerun. A planted one-row-per-Unit check confirmed
  the tentative warning gives both threshold comparisons.

### For CHANGES.md

- Explore shows each Target's Markov blanket found on Training and measured again on
  Validation. A possible child prompts a leakage warning and a Decision to keep or drop the
  Predictor. Each Clean dataset gets one undirected graph of adjusted associations among its
  number Targets and kept number Predictors.
