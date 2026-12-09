# Time to event's methods

Type: task
Status: resolved
Blocked by: 02

## What to build

D39 Q17 to Q19's methods, in `survival.py`:

- the data rules: one row per Unit; delayed entry for a start before the data's first date,
  with the count; zero or negative durations counted and left out; a missing end censored at
  `censor_date`; under a forward Split, Training's follow-up censored at the cut;
- Kaplan-Meier by group (8 levels at most) with log-log 95% bands, the median time with its
  interval, the share without the event at the horizons;
- the log-rank test; a one-term Cox (statsmodels `PHReg`) for a number Predictor;
- the restricted mean time to the event up to the last horizon and its difference; the hazard
  ratio with its interval;
- Harrell's C by ranks, O(n log n), with a Unit-resampled interval, and calibration at each
  horizon; the proportional-hazards check from Schoenfeld residuals, as a warning;
- the censoring sentence and the share-at-horizon sentence.

## Files

- eda_helper/survival.py
- tests/toolbox/test_survival.py (new)
- docs/guide/: kaplan-meier, log-rank, cox, rmst, concordance (new)

## Implements

D39 Q17 to Q19.

## Done when

- On synthetic exponential lifetimes with known hazards and censoring, the curves, median, hazard ratio and C match theory within their intervals.
- Harrell's C is O(n log n): its scaling test doubles rows.
- Scaling along rows (250,000 to 500,000) and along its count, each at most 2.5 times as long; memory flat as the count doubles.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: `tests/toolbox/test_survival.py` pins `survival.py`'s public seam: `durations_of(table, target, *, censor_date, first_date, cut, unit) -> Durations` (`rows`, `time`, `event`, `entry`, `censored`, `delayed`, `left_out`, `warnings`); `kaplan_meier_of(durations, groups=None, *, level) -> list[Curve]` (`group`, `share`, `lower`, `upper`, `median`, `median_interval`, `at_horizons`); `log_rank_of`; `hazard_ratio_of(durations, groups, of, against)`, `cox_of`, `restricted_mean_of(*, horizon)`, `restricted_mean_difference_of`, `concordance_of(*, units, seed)` returning `estimate`/`interval`(/`p_value`); `harrell_c`; `calibration_of(durations, {horizon: predicted}) -> DataFrame` (`horizon`, `predicted`, `observed`, `lower`, `upper`); `proportional_hazards_warning(durations, values) -> str | None`; `censoring_sentence`, `share_at_horizon_sentence`; the five guide entries; slow scaling tests for Harrell's C and the curves along rows and the curves along the group count (4 to 8, flat peak). Bands are held to statsmodels' Greenwood log-log, log-rank to `survdiff`, C to a pair-by-pair count; the null PH test uses seed 2 (its Grambsch-Therneau p is 0.67).
- Implement phase: built `survival.py` to the tests' seam and wrote the five guide entries (all `Source checked: no`, since no source was read first-hand; the export refuses that until someone reads them). Choices the ticket left open: every per-row input (groups, values, risk, Units, predictions) is as long as the table and is read at `Durations.rows`. A Unit's first row is the one kept. With no `first_date`, no row enters late; with no `censor_date`, a missing end is censored at the latest start or end date. A row whose end comes before the first date counts as left out, and `cut` with the duration form is refused. Log-rank uses the same 8 largest levels the curves draw. The PH warning applies Grambsch-Therneau to the rank of the event's day at `1 - level`. The median interval runs from where the lower band falls to a half to where the upper band does. Harrell's C counts by halves in O(n log n) (500k rows: about 1.2 s; the doubling ratio was 2.0 to 2.3 here). Its Unit-resampled interval weights each batch of resamples by Unit counts (`estimates_with_unit_intervals_of`), since one resample at a time took 9 s at 4,000 rows. That is still resamples times n log n, so ticket 26 should hold Validation's size in mind. The `log_rank` test's `abs=1e-300` tolerance became `abs=1e-12` plus a check of `chi2.sf`: survdiff returns `1 - cdf`, which rounds to 0 at p = 2.6e-128.
- Review fixes: fixed the `ShareAt` alias (written out), the hand-written percentages (now `number_text(100 * share, decimals=0)`, whole percentages as the sentence test pins; `percent_text` writes one decimal place), the three Wald intervals (one private `_wald_interval`), the at-risk count (one `_at_risk`, which `log_rank_of` calls), the two `PHReg` fits (one `_cox_fit`), the names (`at_risk_by_group` then `share_of_risk`, `events_each_day`, `lower_later`, `has_residual`, `_kept_values_of`), the `object` hints (per-row inputs `pd.Series | np.ndarray`, dates `str | pd.Timestamp | None`; `of` and `against` stay `object`, a group's label of any type), the `(time, event, entry)` clump and the tuple-of-arrays groups (a private `_FollowUp` record with `at(rows)`, which `_groups_of` and `_pair_of` return), and `_later_and_lower`'s docstring (now three steps).
- Declined: renaming `proportional_hazards_warning` to `..._of`: the tests phase pinned the name, and it already names what it returns, a warning.
- Declined: a one-function table row for the Wald interval: the same `normal_reach_of(level) * error` is written across `effect_sizes`, `effects_models`, `suite_models`, `suite_tests` and `associations`, outside this ticket's Files; one `intervals.wald_interval_of` for all of them is a refactor for the maintainer. Here it stays private to `survival.py`.
- Declined: the new public names were decided by this ticket's tests phase (see the first Comment), as `survival.py`'s seam for tickets 21 and 26.
- Declined: memory of C's resampled interval is bounded already: `estimates_with_unit_intervals_of` draws through `intervals.unit_count_batches`, whose batch is `WEIGHT_CELLS // rows` resamples, so every (resamples x n) array in `_harrell_c` and `_later_and_lower` stays a few times `WEIGHT_CELLS` cells at any size. The flat-peak test the ticket asks for is the curves' along the group count; C's along rows is timed only.
- Declined: making `Estimate.p_value` required: the restricted mean alone and C have no p-value, so a required one would be a made-up number; the seam's readers check for None where a method gives none.
- Spec: the beginner reader's report is still to run and link (Definition of done), for the finish phase; the other Spec notes are recorded choices above.
- Wording: the [beginner reader report](../reports/07-beginner-reader.md) (its worktree path left out, since no tracked file holds a user path). Fixed: the left-out warning and `Durations`/`durations_of` docstrings now name a row that ended by the data's first date; the hazard ratio's direction (`hazard_ratio_of`: of's over against's; cox.md "one group's hazard is another's"); `first_date`'s default (the earliest start, so none enters late) and kaplan-meier.md's "where one is given"; kaplan-meier.md names the Target's `censor_date` in the Run file (ticket 03's key); "its first in the table's order" in the repeats warning, docstring and guide; rmst.md's Greenwood term as d divided by n times (n less d); cox.md's "critical value (1.96 at 95%)" for "reach"; the `Curve` docstring as paired steps and an `at_horizons` docstring; `HORIZON_DAYS`' comment ("share without the event"); the PH warning's "rather than"; `concordance_of`'s docstring (says the resample count, not the batching); concordance.md glosses AUC and finishes "66% were without churn". Left for the user: rmst.md's "unless the Run file gives another" horizon (no key sets one; `HORIZON_DAYS` is fixed); where a `first_date` comes from (no Run file key); why C's interval resamples Units when one row per Unit is kept; which two levels the RMST difference and hazard ratio compare; the pinned share-at-horizon and censoring sentences (interval placement and "95%", "the data's end" under a cut or the duration form); whether a horizon past a group's last day warns; what `Source checked: no` tells a reader; and the claims (cox "at any moment", rmst without "on average", the median as a counted fact, log-rank's size-free p-value, the PH warning's size-free trend).
