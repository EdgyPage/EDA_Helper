# One-sided tests for declared hypotheses

Type: task
Status: resolved
Blocked by: 15, 16, 20, 52, D49

## What to build

D49 Q13 and Q14 (round 9's recommendations, taken by the user), on the `direction` ticket 11
added to a declared hypothesis.

- **Which tests** (D49 Q13): declared hypotheses only; every exploratory test stays two-sided.
  `direction` "greater" or "less" runs on every test with a one-sided form: t-tests and
  Welch's, proportions, Mann-Whitney, the correlation tests and a single coefficient. A test
  with no one-sided form (ANOVA, chi-square, Kruskal-Wallis, a Predictor of many levels) warns
  that the hypothesis is tested two-sided and says why.
- **How it is shown** (D49 Q14): a one-sided interval at the run's level ("order_value is at
  least $9.50 higher at the south site (95% lower bound, one-sided as declared; n = 1,200)");
  its one-sided p-value judged at 1 minus the level, inside Holm's adjustment with the other
  declared hypotheses; an estimate going the other way said plainly ("the difference went the
  other way from the one declared: $4 lower"), never "not detected" alone; the Test ledger's row
  names the direction.
- **Guide**: one entry for one- and two-sided tests; `copilot/02-writing-a-run-file.md` shows
  `objective.confidence` and `direction` (still under 9,000 characters).

## Files

- `eda_helper/suite_tests.py`, `effect_sizes.py`, `streamed_fits.py` (a single coefficient),
  `steps_explore.py`, `report_explore.py`, `report.py` (the Test ledger's direction)
- `docs/guide/one-and-two-sided-tests.md` (new)
- `copilot/02-writing-a-run-file.md`
- each changed file's tests

## Implements

D49 Q13, Q14 (round 9).

## Done when

- Each one-sided form matches SciPy's or statsmodels' `alternative=` result on a worked case.
- On the example with a declared hypothesis per direction, the claims, the warning and the
  "other way" sentence show, and the Report passes `report_checks`.
- The claims, warnings, ledger, guide entry and Copilot lines: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments

- Tests phase: `test_suite_tests.py` (one-sided section: `outcomes_of(..., direction=)` against SciPy/statsmodels `alternative=`, a one-sided bound as the 2L-1 two-sided end, `grid_of(..., directions_of={target: {predictor: direction}})` claims "at least ... (95% lower bound, one-sided as declared; n = ...)", "went the other way from the one declared: ...", "tested two-sided", ledger note naming the direction, the guide entry), `test_streamed_fits.py` (`one_sided_coefficient(fit, term, direction=, level=) -> (p_value, bound)` against `linregress`/the normal), `test_report.py` (`claim_html` and the Test ledger write a bound and the direction from an interval with an endless end, never "inf"), `test_steps_explore.py`/`test_report_explore.py` (the example run now declares `HYPOTHESES`, one per direction plus a warned one; the declared-family, summary-count and ranking tests were updated to it), `tests/repo/test_copilot_files.py` (02 shows `objective.confidence` and `"direction"`).
- Implement phase: `effect_sizes` gains the direction names (`TWO_SIDED`, `GREATER`, `LESS`), `two_sided_level_of` (2L-1) and `one_sided_of` (opens the end not declared); `suite_tests` rows with a one-sided form (`TestRow.one_sided`: Welch's and the paired t, two proportions, Mann-Whitney, Wilcoxon, Pearson, Spearman) take `direction`, pass it to the library's `alternative=`, and `Outcome.direction` records it; `grid_of(directions_of=)` writes the one-sided claim ("at least ... higher (95% lower bound, one-sided as declared; n = ...)", "the estimate went the other way from the one declared: ...", or, with the bound past 0, the estimate and its bound), the "tested two-sided" sentence with why, and a ledger note naming the direction (on the claimed tests only, not the spread checks); `streamed_fits.one_sided_coefficient`; `steps_explore` passes each declared Predictor's direction and refuses one Predictor declared in two directions; `report.one_sided_text` writes a bound and the direction from the open end (claims, ledger, explore's ranked lines), and explore's ranking tables show an open end blank. Choices left open: Fisher's exact test stays two-sided with the warning (its 2 by 2 table's orientation isn't the comparison's); no step calls `one_sided_coefficient` yet, since explore's grid tests no model coefficient; no claim links the new guide entry, as `guide.html` (ticket 47's to rebuild) doesn't hold it yet. For CHANGES.md: a declared hypothesis's `direction` now runs its tests one-sided; Copilot file 02 shows `direction` and `objective.confidence`.
- Routine edit outside Files: `tests/toolbox/test_steps_explore.py`'s named-units test now also accepts a one-sided claim's " dollars higher (95% lower bound" form, which the example's new "greater" hypothesis gives.
- Review fixes: the three `value or default` interval fallbacks (`report._claim_numbers`, `report._ledger_row`, `report_explore._ranked_line`) are now `if`s on `effect_sizes.direction_of`; the bound text is one function, `effect_sizes.bound_text` (on `bound_of`), which `report.one_sided_text` and `suite_tests._interval_text` both use, and the direction word comes from `direction_of`, not hardcoded "greater"/"less"; `TestRow.function` is hinted as the union of its two call shapes; `streamed_fits._distribution_of` returns a `_Distribution` Protocol (`sf`, `cdf`, `ppf`), since SciPy's normal and frozen t share no public type; `_open_ends_blank` is `_ranking_as_shown`; the `headline` flag is gone (`not parts` marks the first effect); `one_sided_of` sets its interval with a plain if/else; `_one_sided_text` names its rows `rows`, and `DIRECTION_WORDS`' tuple index is two maps, `GOES` and `GOES_STANDARDIZED`.
- Rows for the one-function table:
  | The confidence level a one-sided bound's interval is made at (2L-1) | `effect_sizes.two_sided_level_of` (24) |
  | An effect's interval as a one-sided bound in a declared direction | `effect_sizes.one_sided_of` (24) |
  | The direction a one-sided interval looks, read from its open end | `effect_sizes.direction_of` (24) |
  | A one-sided interval's bound, its end and value, and as text ("95% lower bound 4") | `effect_sizes.bound_of`, `effect_sizes.bound_text` (24) |
  | A one-sided interval as a Report writes it, with its direction | `report.one_sided_text` (24) |
  | A single coefficient's one-sided p-value and bound | `streamed_fits.one_sided_coefficient` (24) |
- Declined (standards smells): `direction` stays the plain string the Run file holds and SciPy's `alternative=` reads, named once as `effect_sizes.TWO_SIDED`/`GREATER`/`LESS`; a record would need translating back at every library call. `(level, direction)` stays two arguments: every row function already takes `level` alone, and a one-sided row needs both apart (its p-value's direction, its effects' 2L-1 level). `outcomes_of`'s two call shapes stay: giving every row a `direction` it ignores would widen eight functions for nothing.
- Declined (spec): `one_sided_coefficient` has no caller, as the implement phase noted: the spec names a single coefficient and the tests phase tests it, but no Workflow yet tests a declared hypothesis on a model coefficient; the maintainer decides whether it stays until one does. Fisher's exact test stays two-sided with the warning, as noted above. The refusal of one Predictor declared in two directions stays: without it one pair would have two directions and no one-sided test could run. Holm: the declared family's ranking holds each pair's one-sided p-value, which `_as_declared` adjusts by Holm with the others, judged at 1 minus the level as before.
- **Beginner reader:** [report](../reports/24-beginner-reader.md) (saved as given, its worktree path written as `<user folder>`). Fixed: the guide entry now says which way "greater" points for two groups (the second group's value higher, in the grouping column's category order; "yes" against "no"), that a one-sided p-value near 1 for an estimate the other way is not an error, "reads no other" is "takes it from there alone", and its examples are in the Report's own form ("at least 9.5 dollars higher (95% lower bound, ...), estimated at 12 dollars higher", no "goes"); `effect_sizes.two_sided_level_of`'s and `one_sided_of`'s first lines now say what the caller does (make the interval at the 2L-1 level first). Left for the user: stop 1 (the chart's "no interval: rows of one Unit" on every one-sided effect, `charts_findings.py`, outside Files, and a fault, not wording), stops 3 and 5 (flag an estimate the other way in the ranked line and ledger; the Hedges' g comparison's direction words), 6 and 7 (the ordered Predictor's and Fisher's reasons for two-sided), 8 and 9 (the ledger's "Estimate (95% CI)" heading and the Summary's "Every interval here is a 95% interval" beside one-sided bounds), 10 (a percentile change said "higher"), 14 (the guide's `Runs as: streamed_fits.one_sided_coefficient`, no caller), 15 and 16 (Copilot 02's `objective.confidence` form and its two cut sentences, at 8,999 of 9,000 characters), 17 (the ledger note's "late lower" for a yes/no Target), and stop 2's matching line in `run_file.py` (outside Files) and Copilot 02 (no room). Not changed: stop 11's `>>>` examples (the Toolbox's docstrings rarely carry them), stop 13's "Source checked: no" (the guide template's field).
