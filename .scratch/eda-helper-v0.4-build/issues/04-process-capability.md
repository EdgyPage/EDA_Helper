# Process capability

Type: task
Status: resolved
Blocked by: 02

## What to build

D35 Q2 and Q3's methods, in `capability.py`, for a measure and its stated limits:

- the observed share outside spec in percent and parts per million, with a Unit-resampled
  interval, leading;
- Pp and Ppk from the overall standard deviation; Cp and Cpk from the pooled within-week
  standard deviation over `c4` (the control charts' subgroups), and with no date only Pp and
  Ppk with the line saying why;
- each index's interval from resampling whole weeks using each week's count, sum and sum of
  squares; Z.bench; no 1.5-shift sigma level;
- the percentile method for a measure the normal doesn't fit: data percentiles at 10,000
  values or more, else the best family by AIC among v1's fits; normal-based indices beside
  them only at a Q-Q correlation of 0.99 or more;
- one-sided specs and an optional target value;
- the wording: each index with its interval, 1.33 as "a benchmark many customers ask for",
  never "capable"; the shift warning where the I-MR chart flags weeks.

## Files

- eda_helper/capability.py
- tests/toolbox/test_capability.py (new)
- docs/guide/process-capability.md (new)

## Implements

D35 Q1 to Q3.

## Done when

- On synthetic normal data with known limits, the indices and the share outside spec match their formulas; on skewed data the percentile method is used and the normal indices are left out.
- Week resampling is linear in weeks, not rows.
- Scaling along rows (250,000 to 500,000) and along its count, each at most 2.5 times as long; memory flat as the count doubles.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: `tests/toolbox/test_capability.py` pins the seam `capability.capability_of(values, *, lower=None, upper=None, target=None, dates=None, units=None, seed, level)` returning a record with `n`, `target`, `qq_correlation`, `indices` (name to an `Estimate` with `estimate`, `low`, `high`: Pp, Ppk, Cp, Cpk, or the one-sided Ppk, Cpk), `outside_percent`, `outside_ppm`, `z_bench` (from the overall SD), `percentile` (`source` "data" or the best family, `low_percentile`, `high_percentile`, `indices["Pp"]`) and `lines` (the wording). It checks the formulas (Cp from the pooled within-week SD over c4, held at rel 1e-3 so either c4 convention passes), week-resampled intervals that read only each week's count, sum and sum of squares and are wider than a row-level one, Unit-resampled share outside, no date (Pp and Ppk only), one-sided specs, a target leaving the indices unchanged, missing values, the percentile method under and over 10,000 values, the wording (share first, "a benchmark many customers ask for", never "capable"), the shift warning, refusals for unreadable limits, and slow scaling tests (rows 250,000 to 500,000 over 52 weeks; weeks 52 to 104) with flat memory as weeks double.
- Implement phase: `capability.capability_of` built with `Estimate`, `PercentileMethod` and `Capability` records kept in the module, and `docs/guide/process-capability.md` written (Source checked: no, sources not read first-hand). Choices the ticket left open: an index's interval resamples weeks, else Units with no date, else rows, each resample read from group counts, sums and sums of squares (rows-as-groups costs resamples x rows); the share outside spec resamples Units, else draws the binomial a row resample gives; Z.bench only where the normal fits; percentile indices from fitted shapes (under 10,000 values) have no interval, data-percentile ones resample the same groups; rows with no date are left out when dates are given; the shift warning reads rule 1 of an I-MR chart of the weekly means. For the maintainer: CONTEXT.md lists "benchmark" under _Avoid_, but D35 wants "a benchmark many customers ask for", so the Toolbox's wording keeps it and the guide entry says "a value many customers ask for"; the fit-to-scipy shape mapping (`_shape_of`) could move to `suite_distributions` beside the fits.
- Review fixes: the data-percentile interval now reads each resample by `_few_group_quantiles_of` (halving the ranks, keyed by group: cost per resample grows with the groups, exact to `resampled_quantiles_of`) where groups are few beside the rows, so a skewed measure scales in rows too; a new slow scaling test covers it (lognormal, 250,000 to 500,000 rows over 52 weeks, `scaling.ROWS`, bound 2.5x), which failed at 3.95x before. c4 is worked once per distinct pooled count (`_c4_of`); `_indices_from` takes both half spreads (no flag mode); `_shape_of` became `_percentiles_of` (returns the percentiles, so its hint is true), and a new test holds each continuous family's percentiles to its fit's `qq_fitted`, so a renamed parameter fails; `_interval_text` uses an `if`; `found`/`p`/`low`/`high` renamed; the percentile path adds a line saying why Cp and Cpk don't show, and the guide says so.
- Review answers: moving the family-to-scipy mapping into `suite_distributions` (and an array c4 in `suite_control_charts`, and moving `_few_group_quantiles_of` beside `resampled_quantiles_of` in `intervals`) is outside this ticket's Files: left for the maintainer. `Capability` and `PercentileMethod` are the records `capability_of` returns and its `percentile` field, the seam the tests phase pinned, so the ticket decides them with it. The c4 loop's length is bounded by the resamples (fixed per level), not by rows or weeks, which the existing scaling tests cover. Data clumps (`lower, upper`), `Groups.kind` as a string, `_scaled`/`_interval_text` and `_lines_of` reading `_Groups` are kept: all private to the module, and a limits record or kind enum would add a type for three call sites. The beginner-reader report is the finish phase's; the shift warning reading rule 1 and the fitted-shape indices having no interval are recorded choices above.
- Wording: the [beginner reader report](../reports/04-beginner-reader.md) (its absolute worktree paths written repo-relative, since no tracked file holds a user path). Fixed: Z.bench defined as the fitted normal's share outside spec written as a one-tail standard-normal distance (docstring and printed line); the missing-Cp line says "Cp and Cpk don't show" (true on a one-sided spec) and a new line says why where every week holds one value (in `_normal_lines_of`, split from `_lines_of` for the long-body rule); the shift warning names the flagged weeks by their Mondays' dates (first five, then a count); `shifted_weeks` says days since 1970-01-01; `CAPABILITY_BENCHMARK`'s comment no longer reads as a bar; the `dates` clause untangled; `level` "a share, as 0.95"; c4 no longer read as the subgroups, and the guide gives it at n = pooled degrees of freedom plus 1; the percentile line says Cp and Cpk need the normal shape; the fitted-shape indices have "no interval drawn" since the Toolbox doesn't refit; the guide glosses the Q-Q correlation, works out the 13 values, and its share example matches the printed line. Answered: the guide's `suite.add`/explore/describe wiring is tickets 03, 16 and 19's, and the entry describes the finished release. Left for the user: the share's interval resampling rows or Units, never weeks, with dates; "benchmark" (D35) against CONTEXT.md's _Avoid_; the refusal's Run-file syntax to a Python caller; mixed printed precision (`number_text`); and the claims: "the process shifted" on one rule-1 point, a 0-to-0 interval at zero rows outside, "Cpk well above Ppk", and the Cp/Cpk counterfactual.
