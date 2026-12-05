# The confidence level through every interval and test

Type: task
Status: resolved
Blocked by: 05, 06, 10, 11, D49

## What to build

D49's level, read from `objective.confidence` (ticket 11), carried into every interval and
test, so an interval and its test never disagree (D49 Q9 to Q11, round 9's recommendations,
all taken by the user).

- **One place**: `intervals.confidence_of(run_file)`; every interval function takes the level
  as an argument, and the hard-coded `0.025`, `0.975`, `effect_sizes.Z_975`,
  `suite_models.CONFIDENCE`, `effects_models.INTERVAL_LEVEL` and
  `suite_tests.DISAGREEMENT_LEVEL` go (D49 Q9).
- **What follows the level** (D49 Q10): every interval, Unit-resampled and bootstrap ones
  included; the p-value a claim is judged against (1 minus the level); Holm's and
  Benjamini-Hochberg's levels; the Confirmation part's checks. Conformal coverage (0.3), the
  sample sizes, seeds and the Split are left alone.
- **Resamples follow the level** (D49 Q11): enough that each end of an interval rests on at
  least 25 resamples: 2,000 up to 97.5%, 5,000 at 99%, 25,000 at 99.9%; the count is a size the
  stated costs (ticket 12) fill in, so the Run plan's estimate counts it.
- **The steps pass it**: each Workflow's steps read the level once and pass it down.
- The "95%" in these files' docstrings and sentences is written from the level (ticket 20 does
  the Reports, charts, guide and Copilot files).

## Files

- `eda_helper/intervals.py`, `effect_sizes.py`, `effects_models.py`, `suite_models.py`,
  `suite_tests.py`, `streamed_fits.py`, `associations.py`, `graph_data.py`,
  `suite_transforms.py`, `segments.py`, `period_tests.py`, `leads.py`, `graph.py`,
  `run_plan.py`, `records.py` (docstrings)
- `eda_helper/steps_prepare.py`, `steps_explore.py`, `steps_periods.py`, `steps_effects.py`
- each changed file's tests

## Implements

D49 Q9, Q10, Q11 (round 9).

## Done when

- At 0.95 every Report on the example is unchanged.
- At 0.90 and 0.99 every interval is the library's or the worked value's at that level, and
  "its interval leaves out 0" and "p below 1 minus the level" agree on every claim.
- The resample count at 0.99 is 5,000: a scaling test holds a Unit-resampled interval's time
  along the resample count (doubling it at most 2.5 times as long), and its memory peak flat as
  the count grows ("Memory at size": resamples drawn in batches).
- Docstrings and sentences changed: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

**From 09** (2026-12-05): `tests/repo/test_one_way.py` and `test_row_loops.py` count two breaks
in `suite_tests.py` left for this ticket, in their shrink-only `LEFT_FOR_THEIR_TICKETS`: the
`f"test:..."` id at about line 1234 (build it with `artifacts.artifact_id_of`) and the
`.itertuples()` at about line 1429 (make it whole-column). Fix both and remove their entries.

**Built** (2026-12-05). The level is read in one place, `intervals.confidence_of(run_file)`,
and every interval and test function takes it as `level`; `0.025`, `0.975`,
`effect_sizes.Z_975`, `graph_data.Z_95`, `suite_models.CONFIDENCE`,
`effects_models.INTERVAL_LEVEL`, `suite_tests.DISAGREEMENT_LEVEL`,
`period_tests.MOST_P_VALUE_KEPT` and `leads.GAP_FALSE_DISCOVERY_RATE` are gone, and so is
`associations.RESAMPLES` (it was the same 2,000 as `intervals.RESAMPLES`). What follows the
level: every interval (normal, t, Fisher's z, Steiger's noncentral F, Brunner-Munzel, Newcombe,
Fisher's exact, Box-Cox λ's, statsmodels' `conf_int`, the bootstrap, the block bootstrap and
the Unit-resampled ones); the p-value a claim is judged by (`significance_level_of`, 1 minus the
level); Holm's and Benjamini-Hochberg's levels; the rank-test disagreement flag; the Periods'
three permutation tests (`period_tests._is_rare`, one function for the four places that kept
a result); Leads' gap rate; and the Confirmation checks of explore and effects. Conformal
coverage, sample sizes, seeds, the Split and `leads.DATA_CHECK_MARGIN` (a margin, not a level)
are left alone. Resamples: `resamples_of(level)`, 2,000 up to 97.5%, 5,000 up to 99%, 25,000
above. Where a record carries its intervals into later code, it carries the level too
(`ModelRows.level`, `CrossProductTable.level`, `PartialCorrelation.level`, effects' `_Model`);
everywhere else the level is an explicit argument beside `seed`, never bundled. The steps read
it once each: prepare's `transform_proposals`, explore's `predictors_against_targets`, `models`,
`segments_and_leads` and `confirmation`, periods' `dated_clean_dataset`, `found_periods`,
`held_out_tests` and `period_column_proposal`, effects' `graph_checks`, `graph_search`,
`node_effects` and `confirmation`. The "95%" of these files' docstrings, captions and claims is
written from the level (`level_text`, `period_tests.one_in_text`, "1 in 20" at 0.95). 09's two
breaks are fixed: the grid's test id is built by `artifact_id_of("test:grid", ...)` (its prefix
must be a fixed word, as `test_one_way.py` holds, so the ids gain `grid-`) and its rows are read
whole-column; both `LEFT_FOR_THEIR_TICKETS` entries are gone.

**Seams tested (tdd).** `intervals`: each helper at 0.90, 0.95, 0.99 and 0.999; at least 25
resamples at each end up to 99.8%; the bootstrap is its replicates' percentiles at the level;
the Unit-resampled intervals draw the level's count; the scaling test (slow) holds 5,000 to
10,000 resamples at most 2.5 times as long, and the memory test holds the peak flat across
them. At 0.90 and 0.99 against the library or a worked value: Welch (scipy's
`confidence_interval`), Cohen's d (Borenstein's standard error), Newcombe and Fisher's exact,
eta squared (worked back to Steiger's noncentral F ends), rank-biserial (`rank_compare_2indep`),
the difference in medians (its own seeded resamples), Games-Howell, OLS (statsmodels HC3 with
t), effects' yes/no standardized change (statsmodels' delta method), the difference from an
earlier estimate, graph_data's Fisher z strength, and periods' in-sample effects (5,000
resamples at 0.99, wider). "Its interval leaves out 0" agrees with "p below 1 minus the level"
on a pair built with p near 0.027 (kept at 0.90 and 0.95, not at 0.99), and the rank-test
disagreement flag moves with the level.

**Files outside Files**, each approved by the coordinator: `eda_helper/workflows.py` and the
regenerated `docs/workflows.md` (prepare's `transform_proposals` and periods'
`period_column_proposal` now read `objective.confidence`, so they don't judge at 0.95), and the
regenerated `eda_helper/dashboard.html` (it embeds those reads); `tests/toolbox/test_workflows.py`
(its judging steps); `test_end_to_end.py`, `tests/repo/test_readme.py` and
`test_workflow_notebooks.py` (their `associations` RESAMPLES patch went, as `associations` no
longer holds it); `test_chart_contract.py`, `test_charts_distributions.py`,
`test_charts_findings.py` and `test_report.py` (`level=0.95` only); one Comment each in tickets
23 and 47 on the patch.

**Rows for the one-function table.**

| Task | Function (tickets) |
|---|---|
| The run's confidence level, from its Run file | `intervals.confidence_of` (13) |
| An interval's two end shares at a level | `intervals.interval_ends_of` (13) |
| A normal interval's reach in standard errors at a level | `intervals.normal_reach_of` (13) |
| The p-value a claim is judged by at a level | `intervals.significance_level_of` (13) |
| A level as a sentence writes it ("95%") | `intervals.level_text` (13; ticket 20 may move it to `wording.py`) |
| How many resamples a bootstrap draws at a level | `intervals.resamples_of` (13) |
| A bootstrap's percentile interval from its replicates | `intervals.percentile_interval_of` (13) |
| 1 minus a level as a chance in words ("1 in 20") | `period_tests.one_in_text` (13) |

**The Reports at 0.95.** The five example runs of `test_end_to_end.py` (both prepares, explore,
periods, effects; its 20 resamples), made at a78d5ae and at this change, their Reports compared
as that file's `comparable_text_of` writes them: prepare's two and periods' are byte for byte
the same. explore's differs only in its grid tests' ids and Data packet file names, now
`test:grid-order_value-site-welch_anova` where they were `test:order_value-site-welch_anova`
(09's fix, above); every sentence and number is the same. effects' differs in two numbers, the
upper end of two strengths' intervals in the graph checks, 0.00709 now 0.007091 and 0.09065
now 0.09066: `graph_data` used 1.96 for the normal's 97.5th percentile, and `normal_reach_of`
gives the exact 1.959964, as every other normal interval already did. Both left for the user,
below.

**Run time.** The first `--full` run failed the timed thirty-column graph search (0.565 s
against its 0.5 s): each of a search's 2,629 strengths asked `normal_reach_of` for its reach,
about 34 microseconds of SciPy each, a third of the search. `normal_reach_of` now keeps its
answer per level (`functools.cache`, a pure function of one float), and the search takes 0.185
s against 0.304 s with the uncached reach.

**Suites.** On the rebased tree (dev at 53b9e34), `pytest --full -n 6`: 4338 passed, 1 skipped
(SciPy's own Games-Howell below 1.16), in 6 min 47 s; the memory test's whole-run peaks are
left to CI's Linux runs, as on every Windows run.

**Code review** (fixed point a78d5ae, rebased onto 53b9e34; `review-standards` and
`review-spec` on sonnet).
- Standards, fixed: the rows above added; the stray blank line in `percentile_interval_of` and
  fourteen more like it (inside three f-string sentences and in function bodies, left by the edit
  tool) removed; the four "p at most 1 minus the level" checks in `period_tests` made one
  function, `_is_rare`.
- Standards, answered: `seed` and `level` travel together by choice, as plain explicit
  arguments (the reviewer agrees no standard asks for a bundle). The effects sentences that
  write "(95% CI …)" outside `estimate_text` round with `number_text` where `estimate_text`
  rounds to the estimate's decimals, as before this ticket; making them one is wording, ticket
  20's. The hard-coded 95% in `charts_findings.py` (its Wilson `proportion_ci(confidence_level=
  0.95)` computes a number, not only a caption), `charts_distributions.py`, `report.py`,
  `report_explore.py`, `report_effects.py` and `report_periods.py` is ticket 20's, as this
  ticket's "What to build" says; noted for 20 below.
- Spec, fixed: eta squared, rank-biserial and the difference in medians at 0.90 and 0.99 are now
  checked against Steiger's ends, statsmodels and their worked resamples, not only "wider"; the
  Confirmation's consistency sentence is tested at 0.90.
- Spec, answered: `run_plan.py` needed no change (its 0.95 is `LARGEST_LEVEL_SHARE`, a share of
  rows). Ticket 12, merged while this was built, holds the resample count as the size `B`
  (default 2,000, given by the caller), so ticket 18 fills it with
  `intervals.resamples_of(intervals.confidence_of(run_file))`. The "95% interval" Data packet
  keys stay, as `report_explore` reads them (ticket 20).

**Beginner reader** (docstrings and sentences changed):
[13-beginner-reader.md](../reports/13-beginner-reader.md). Fixed in the wording: stop 1
(`resamples_of` now says 25 at each end only up to 99.8%, and 12 or 13 at 99.9%), stop 2 ("1
minus the level" everywhere), stop 5 (the "say the same" holds for a test and its own
interval, said so), stops 6, 7, 8, 9, 10, 11, 12 and 14. Answered: stop 4 (`level` beside a
category's `levels` is "confidence level", D49's word; the two are different arguments, a float
and a dict of lists, each type-hinted); stop 13 (an `Effect` or `Association` is made and
written within one step, which holds its level; a record that later code reads carries it);
stops 15 and 16 are ticket 20's wording and D49's decision (the false discovery rate follows the
level). Stop 3 is for the user, below.

**For later tickets.**
- 18: fill the stated costs' `B` with `intervals.resamples_of(level)`.
- 20: `charts_findings.py`'s Wilson interval computes at 0.95 whatever the level; the "95%
  interval" Data packet keys (`suite_tests`, `steps_explore`, read by `report_explore`);
  `wording.py`'s 95% sentence; "95% CI" beside "95% interval"; `level_text` may move to
  `wording.py`. At 0.85 `one_in_text` writes "1 in 6.7".

**Left for the user.**
- "At 0.95 every Report on the example is unchanged" holds but for effects' two strength
  interval ends, which move in the fourth figure because `graph_data`'s 1.96 is now the exact
  quantile (one way to make a normal interval; keeping 1.96 at 0.95 would need a second way),
  and explore's grid test ids and their Data packet file names, which gain `grid-` (09's fix,
  as `artifact_id_of`'s prefix is a fixed word; keeping the old ids would need
  `artifact_id_of` changed, outside this ticket's Files).
- Periods' permutation tests draw 199 shuffles whatever the level, so no p-value is below 1 in
  200: above 99.5% no Period, recurring Period or day-of-week group can be kept, whatever the
  data (the docstring now says so). Shuffles following the level as resamples do would cost
  periods' run time about 5 times at 99.9%. Periods are optional; left as it is unless you say.
- At 99.9%, 25,000 resamples give 12 or 13 at each end (D49 chose 25,000).

## Answer

Every interval and test now follows the Run file's `objective.confidence`, read once per step
by `intervals.confidence_of` and passed down as `level`: intervals of every kind, the p-value a
claim is judged by (1 minus the level), Holm's and Benjamini-Hochberg's levels, the Periods'
and Leads' tests and the Confirmation checks, with 2,000, 5,000 or 25,000 resamples as the level
asks. At 0.90 and 0.99 each interval matches its library or worked value, and an interval
leaving out 0 agrees with p below 1 minus the level. At 0.95 the example's Reports are the
same but for two figures in effects' graph checks (the exact normal quantile for 1.96) and
explore's grid test ids (09's fix). Details in Comments.
