# Forecasting methods and the week Split

Type: task
Status: resolved
Blocked by: 02, G6

## What to build

D38 Q13 to Q16's methods, in `forecasting.py`, and the forecast's own Split:

- the weekly series: `sum`, `mean` or `count` of rows per week, one series per level of an
  optional Grouping column (top 7 plus "Other");
- the week Split in `split.py` (G6): the last h weeks Confirmation, the h before Validation,
  the rest Training, h 13 by default (4 to 52);
- seasonal naive; `ETSModel` (additive error; trend none, additive or damped, by AIC);
  `SARIMAX` (p and q up to 2, d up to 1, by AIC; yearly shape as up to 4 Fourier pairs with 2
  years); `STLForecast` with 2 years; the seasonal ones skipped with a warning under 2 years;
  the holiday table and recurring Periods as known future inputs;
- rolling-origin forecasts over Validation scored by MAE and MASE against seasonal naive; a
  method kept only where it beats seasonal naive; the kept one scored once on Confirmation,
  then refit on every week;
- 80% and 95% empirical intervals per week ahead from the rolling-origin errors, the model's
  own beside them; coverage on Confirmation; the sentence with "expected", never "will".

## Files

- eda_helper/forecasting.py
- eda_helper/split.py
- tests/toolbox/test_forecasting.py (new), tests/toolbox/test_split.py
- docs/guide/: seasonal-naive, ets, arima, stl, mase, rolling-origin (new)

## Implements

D38 Q13 to Q16; G6.

## Done when

- On a synthetic seasonal series, ETS or STL beats seasonal naive and the 80% intervals cover about 80% of held-out weeks; on white noise, seasonal naive is kept and the Report says so.
- Scaling along rows (series building is one pass) and along series.
- The guide entries and any wording a person reads: the beginner reader reads them.
- The Definition of done; nothing that ships names a planning record.

## Comments


- Tests phase: `tests/toolbox/test_forecasting.py` (new) pins `forecasting.weekly_series(dates, values, how, group=None) -> dict[str, Series]` (Monday-labelled weeks; sum/mean/count; top 7 plus one "Other..." series; unknown `how` refused), `forecast_of(series, *, measure, horizon=HORIZON_WEEKS, holidays=()) -> Forecast` (`kept`, `methods` indexed "seasonal naive"/"ETS"/"ARIMA"/"STL" with `mae`/`mase`, `confirmation_mae`/`_mase`, `held_out_weeks`, `coverage` {80, 95: weeks inside}, `forward` with `forecast, lower_80, upper_80, lower_95, upper_95` then `model_*` columns, `warnings`, `lines`) and `forecasts_of(mapping, ...) -> dict`, with scaling tests (rows for the series, series count 2 to 4 for the forecasts; slow, `scaling`); `tests/toolbox/test_split.py` adds `split.week_split(week_count, horizon)` returning part codes. For the implementer: on white noise a level-only ETS beats seasonal naive by MAE in expectation, so "beats seasonal naive" needs a rule under which white noise keeps it (Done when); recurring Periods as future inputs are left untested (no shape for them yet).
- Implement phase: `split.week_split` (refuses fewer than 2h+1 weeks) and `forecasting.py` (one-pass chunked `weekly_series`, its "Other (n levels)" only past 8 levels, every series over the same weeks, empty weeks 0 or a missing mean, interpolated with a warning in `forecast_of`; methods chosen on Training, rolling-origin with parameters held, STL as STL+damped ETS refitted per origin; kept method refitted on Training+Validation for Confirmation, then on every week). Choices left open: white noise keeps seasonal naive through a pattern rule, Bonferroni of the calendar terms' F test and a Ljung-Box (lag 52) on what is left, at 5%; empirical intervals pool every rolling-origin miss over the method's own standard error (one multiple per level, times each week's se), since a week h ahead has one forecast of its own; MASE scaled on the weeks before Confirmation (Training alone has no seasonal difference at 1.5 years), missing where that scale is 0; a year of Training required (refused below). Recurring Periods as future inputs are not wired: no shape for them yet, left to 23. The six guide entries say `Source checked: no` (not read first-hand offline). A seasonal forecast takes about 11 s, 9 of them the 18-fit ARIMA search the ticket specifies.
- Review fixes (Standards): fixed (a1) Mondays and day numbers through `period_search.days_of`/`mondays_of` in `_chunk_weeks` and `_known_inputs` (the holiday count per week now vectorized); (a2) the model interval's reach through `intervals.normal_reach_of`; (a3) week counts through `wording.count_of` ("1 week had no rows", the refusal); (a4) the `or` defaults in the refits are an `if`; (a5) `said` is `notes`, `_multiples` `_se_multiples`, `held_out` gone, `_same` gone, the methods comment matches the code; (a6) a `Shape` union and the statsmodels result types replace `object`; (a7, smells) the `_CHOSEN`/`_AHEAD`/`_REFIT` dicts and the `_ets_refit`/`_arima_refit` twins are one `_chosen`, one `_model_of`, `_Fitted.ahead` and `.refit` as plain `if`s, `_exog` once, unused `ahead` arguments dropped; `_Ahead` and `_Scored` frozen records replace the tuples; (a8) `CHUNK_ROWS`'s comment now says it bounds the working copies, not the columns given, which are already in memory.
- Declined (Standards a2, `percentile_interval_of`): `_se_multiples` takes one quantile of absolute ratios per level, not a two-ended interval of replicates, so the shared function doesn't fit.
- Declined (Standards a3, `level_text`): it writes "80.0%", and the tests phase pins "the 80% interval." and "(80%)."; levels here are whole percents.
- Declined (Standards a8, loops over a count): the rolling-origin loop and the forward loop run over the horizon, capped at 52 by `HORIZON_RANGE`, not over rows; the holiday loop is now vectorized; the rows and series scaling tests (`--full`) pass.
- Declined (smell, data clump `weeks, inputs, before_confirmation, horizon`): it passes through three private functions of one module; a record used only there would add a name, not clarity.
- Declined (smell, `_Fitted.model` None for seasonal naive and STL): it is what tells `refit` a method holds no parameters; documented on `_Fitted`.
- Spec answers, each an open choice for the reviewer: recurring Periods are not wired (no shape yet, left to 23); holidays enter ARIMA only, as statsmodels' `ETSModel` and `STLForecast` take no known inputs; Fourier pairs are fixed at 4, "up to 4" read as the cap, since choosing 1 to 4 by AIC would make the 18-fit ARIMA search 72 fits (about 36 s a series); empirical intervals pool the standardized rolling-origin errors over weeks ahead (a week h ahead has one forecast of its own) and scale by each week's own se, so they widen per week ahead except seasonal naive's constant se; "Other" only past 8 levels, as an "Other" of one level is that level renamed; the pattern gate is the rule the tests phase asked for so white noise keeps seasonal naive (Done when); the year-of-Training refusal is what seasonal naive's 52-week lag needs; MASE is MAE over one shared scale, so ranking by it equals ranking by MAE; the interpolation note, next-best fallback and STL's damped-ETS remainder are kept as stated in the docstrings.
- Wording: the [beginner reader report](../reports/10-beginner-reader.md) (its absolute worktree path written repo-relative). Fixed: MASE's reading rule in `mase` and `seasonal-naive` (every method shares one scale, so seasonal naive's own MASE need not be 1; compare against it, not 1); the pattern test (F test of the calendar terms, Ljung-Box up to a year, Bonferroni, 5%) described in `seasonal-naive`, with `ets`, `stl`, `arima` pointing there; the Report's "no pattern" now "no sign of a pattern"; `arima`'s "up to 4 pairs" now 4, and its holiday sentence qualified to a holiday in Training; `ets`'s "earns its place" now "lowers the AIC by more than that charge"; `rolling-origin`'s interval sentence reworded, saying what the model's own interval assumes; the docstrings of `weekly_series` (its "Other (n levels)" past 8 levels), `forecast_of` (`measure`, `holidays`, what it returns and refuses) and `week_split` (the part codes); the short-series warning ("STL was left out and ARIMA ran without the year's shape"). Left for the user: keeping seasonal naive on white noise over a level method with half its MAE, and the "If the weekly pattern of the last n weeks continues" line beside "no sign of a pattern" (the tests phase pins its start); a Ljung-Box guide entry; "beat" read from one Validation window; seasonal naive's "adds nothing" claim; the empirical 80% interval wider than the model's 95% on white noise; MAE's and MASE's digits (`number_text`); a pointer from the coverage line to how to read it; the two minimum-length refusals; "Source checked: no"; the entries' levels.
