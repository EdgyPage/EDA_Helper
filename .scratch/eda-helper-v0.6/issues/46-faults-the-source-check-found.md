# 46: Faults that checking the guide's sources found

Type: task
Status: resolved
Blocked by: none

## What to build

Added 2026-12-27 by the maintainer, [D35](../decisions.md#d35---the-faults-the-source-check-found-are-mended-in-06). Reading the sources of 35 guide entries (30) against the
code found published numbers that are wrong. Each is a **result change**, named in `CHANGES.md` with what 0.5 did.

1. **Cox's predicted shares are too high.** `suite_models._cox_fit_of` reads statsmodels' `baseline_cumulative_hazard`, whose sum leaves
   out the current event day. Checked by the maintainer: 200 Units, 80 events on day 30; at day 30 it gives 1.00, where Breslow's
   estimate and Kaplan-Meier give 0.60. Use Breslow's sum with the day's own events. The calibration, the card, the weights, `predict`
   and both scripts follow.
2. **Harrell's C** (`survival._harrell_c`): count a pair with equal times where one had the event and the other was censored, the
   censored one being the longer; and compare an event only with Units being followed on that day, where there is late entry.
3. **Kaplan-Meier's share past the last day followed** (`survival._share_at`) repeats the last value with a band. Give no share for a
   horizon past the last day anyone was followed, say why, and do the same for calibration, as the restricted mean does.
4. **The forecast's test for a pattern** (`forecasting._pattern_p`) finds one in 10% to 16% of pure noise, where 5% is meant. Read at most a
   fifth of the weeks as lags (FPP3 5.4), then find what else adds to it and hold the whole test to its 5%, within what 2,000
   made series of 78, 117, 156 and 260 weeks can show.
5. **ARIMA's d is chosen by AIC across different d** (`forecasting._chosen`), which can't be compared, so the choice changes with the units.
   Choose d first by a test for a unit root or by a rule from the source, then p and q by the criterion. The same series in other
   units gives the same model.
6. **Top terms** (`text_features._term_log_odds_of`): the shown ratio is pulled hard toward none, 1.5 times where the counts say 4.3. Show the
   plain ratio of the shares beside the rank, with a sentence on what each is. The order stays. The size of the prior waits for 0.7.
7. The docstring of `best_level._mcb_intervals` says that the rule is Hsu's exactly only where the levels have equal rows.

## Files

`suite_models.py`, `survival.py`, `forecasting.py`, `text_features.py`, `best_level.py`, `model_weights.py`, the Replay and predicting functions
that copy them, the Reports that show them, tests, the guide's entries, `CHANGES.md`.

## Done when

- Tests: each number against the source's own rule, worked out in the test and by R's or another library's published example where
  one is open; Cox's shares against Kaplan-Meier's where there is no Predictor; the same forecast model in other units.
- How far each number moved, on made Studies, is here: Cox's shares and calibration, C, the share of patterns found in noise, and how
  often ARIMA's choice changes and whether its forecasts do worse on held-out weeks.
- The guide's sentences that describe today's behaviour are replaced: `cox.md`, `arima.md`, `concordance.md`, `kaplan-meier.md`, `seasonal-naive.md`,
  `ljung-box.md`, `top-terms.md`.
- Every script still matches its run.

## Comments

- 2026-12-27, maintainer. 35 and 27 are being built beside this: 35 copies `forecasting.py`'s functions into its scripts by the builder, which
  reads them as they are, so change what they do and not their names or places.
- 2026-12-27, tests phase. Each number is tested at the seam that makes it: `test_suite_models.py` (`time_to_event_fits_of`'s shares against
  Breslow's sum by hand, and against the Kaplan-Meier baseline), `test_survival.py` (`harrell_c`, `concordance_of`, `at_horizons`, `calibration_of`,
  `share_at_horizon_sentence`; the published 6-MP curve), `test_forecasting.py` (`_pattern_p` and `_chosen` called straight, since 2,000 whole
  forecasts would take hours, and `forecast_of` in two units), `test_text_features.py` and `test_steps_describe.py` (`top_terms_of`'s new column
  `share_ratio`), and `test_guide_and_glossary_wording.py` (0.5's sentences are gone).
- For the maintainer: with 80 of 200 Units' events on day 30, Kaplan-Meier gives 0.60 but Breslow's sum gives e^-0.4 = 0.67, not 0.60 as item 1 says. The
  tests hold what item 1 asks for, Breslow's sum; the two agree only where a day's events are few against the Units followed.
- For the build: a cap of a fifth of the weeks alone still finds a pattern in 7% to 13% of noise (1,000 series), and a tenth in 5% to 12%, so the rest is
  the known inputs taken out before the Ljung-Box test or its small-sample reading. In item 6 "the counts say 4.3" is the odds ratio; the
  ratio of the shares, which it asks for, is 4.0. Not tested: item 7's docstring, the caption in `steps_explore_features._add_top_terms`,
  Cox's own share past Training's last day (item 3 names only Kaplan-Meier's), and a curve that ended at 0.
- 2026-12-27, implement phase. All 7 items are built. What the ticket left open: the Ljung-Box statistic is read against 1,999 seeded series of
  normal noise with the same known inputs taken out, not its chi-square curve (at a fifth of the weeks alone the curve still found 7% to 13%);
  ARIMA's d is KPSS's test at 5% on the weeks left after the known inputs, with the lags of R's `forecast::ndiffs` (statsmodels' own choice
  missed a quarter of the wandering series and made their held-out misses 30% larger at 156 weeks), and ARIMA is fitted on standardized
  weeks, so units can't matter; a Kaplan-Meier curve that has fallen to 0 keeps its 0 past the last day; Cox's own share past Training's
  last day still repeats its last value, as the ticket names only Kaplan-Meier's, and `cox.md` says so. `model_weights.py` and the scripts
  needed no edit: they read the saved shares and copy `_harrell_c`.
- How far the numbers moved, old to new (made Studies). Cox's mean predicted share at 30 / 90 / 365 days on 1,500 of 4,000 Units: whole
  days 0.846 to 0.840 / 0.610 to 0.608 / 0.204 to 0.202 (seen 0.843 / 0.622 / 0.211); weeks 0.886 to 0.855 / 0.662 to 0.637 / 0.204 to 0.198
  (seen 0.851 / 0.627 / 0.202); 30-day months 1.000 to 0.855 / 0.730 to 0.630 / 0.246 to 0.211 (seen 0.851 / 0.624 / 0.196). C: 0.6597 to 0.6597,
  0.6648 to 0.6647, 0.6799 to 0.6798. Patterns found in 2,000 series of noise of 78, 117, 156 and 260 weeks: 9.6%, 16.7%, 16.2%, 10.1% to 5.0%,
  4.5%, 4.3%, 4.6% (156 with holidays 4.6%). ARIMA on 20 series of each kind, mean miss over the 13 held-out weeks, and how many changed model:
  91 weeks: noise 37.7 to 37.5 (20), each week keeping half the last miss 56.0 to 49.6 (10), wandering 111.4 to 113.4 (5), yearly 91.2 to 95.8
  (14); 156 weeks: noise 40.5 to 40.5 (16), half kept 53.4 to 52.2 (17), wandering 124.1 to 121.2 (3), yearly, 6 series only, 39.9 to 40.2 (5). In
  units a thousandth the size the old choice changed in 113 of the 146 series, and the new in none.
- Outside Files, implement phase: the captions and sentences in `steps_describe.py`, `steps_explore_features.py`, `steps_explore_grid.py` and
  `steps_explore_model_time_to_event.py` (what each ratio is, why a share is blank), and `guide.html` built again.
- 2026-12-27, fix phase. `test_forecast_run_log.py`'s `forecast_again` refitted ARIMA on the raw weeks; it now standardizes them by Training's
  mean and standard deviation, as the Toolbox does since this ticket, at the same 1e-6 tolerance. For 35: a script that refits ARIMA needs the same.
- 2026-12-27, review fixes. Mended: the `or 1.0` default, `_share_at`'s negated comparison, `_horizons_sentence`'s overwritten values and
  `TOP_TERM_RATIOS`' dense sentence; `_left_after` is now `_residuals_of`, `_standardized` is `_standard_weeks_of` and `_ordered_pairs` is
  `_pair_counts_of` (all three new in this ticket; 35 takes note). New tests: a curve that ended at 0, and
  `test_harrell_s_c_with_late_entries_scales_along_rows` (`scaling.ROWS`, 250,000 to 500,000 rows, half entering late).
- Declined, `centre` and `scale` as one method of `_Fitted`: `_chosen` standardizes the weeks before there is a `_Fitted` to ask.
- Declined, `Curve.last_day` nan by default: a curve read back from its table holds no last day, so a blank share is the honest answer, and
  its docstring and `_share_at` say so; a repeated last value is the fault item 3 mends.
- Answered, Cox's share past Training's last day: left as it is, since item 3 names Kaplan-Meier's share only and `cox.md` says what the number
  is there. `predict` and both scripts read the same shares, so they would change with it. For the maintainer to decide.
- Answered, a curve that fell to 0 keeps its 0: no Unit was left without the event, so later days can't raise the share, and the blank is for
  shares that later days could still lower. Now tested. For the maintainer to confirm, as item 3 states no exception.
- 2026-12-27, wording phase. The beginner reader's report is [reports/46-beginner-reader.md](../reports/46-beginner-reader.md), verbatim but for
  its absolute path, written as `<user folder>`.
  - Fixed, wording only: stops 1 to 5 (the order of the top terms, `log_odds` named and its limit given in odds, the working of 4.3, "endless"), 6 to 10
    (which share is blank and past whose last day; one short clause where neither part was followed that long, now tested), 11 and 12 (Breslow's
    sum in steps, with the working of 67% and 60%), 13 to 15, 17, 19 to 21, 22 and 23 (which series the 5% and the 11% are, from the numbers above).
  - Left for the user, since each changes what a sentence claims: a warning in the Report that Cox's predicted share may be past Training's last
    day (7), which of Breslow's and Kaplan-Meier's shares to trust (11), the 7 to 16 in 100 of `ljung-box.md` (18), what a wrong d costs (20), and the
    four sentences the reader finds claim too much, but for the band's, which now says "where a band is given".
  - No change: 16 is Going further, which a reader may skip; 24, since `comparison-with-the-best.md` already says how uneven rows differ from Hsu's rule.
  - `guide.html` built again.
- 2026-12-27, finish phase, the maintainer's answers built.
  - **Cox with many events on one day.** The day's events now leave one after another (Efron's way), in the shares and in the fit of the
    coefficients, in the models step, the grid's one-term model and the Replay script. With 80 of 200 on day 30: 0.5 gave 1.00, Breslow's sum 0.670,
    now 0.601, Kaplan-Meier 0.600. With one event a day it is Breslow's sum. The two belong together: the fit moved as much as the
    shares. On 5 made Studies of 2,500 Training and 1,500 Validation Units, made with log hazard ratios of 0.6 and 0.8 (Efron's has the
    same standard errors to 0.001):

    | Events on every | Coefficients, Breslow's | Efron's | Share at 30 / 90 / 365, 0.5 | Breslow's | Now | Seen |
    |---|---|---|---|---|---|---|
    | day | 0.604, 0.755 | 0.607, 0.758 | 0.769 / 0.495 / 0.125 | 0.762 / 0.492 / 0.124 | 0.761 / 0.490 / 0.124 | 0.756 / 0.487 / 0.125 |
    | 7th day | 0.584, 0.732 | 0.606, 0.758 | 0.830 / 0.548 / 0.131 | 0.783 / 0.521 / 0.127 | 0.774 / 0.511 / 0.124 | 0.768 / 0.507 / 0.126 |
    | 30th day | 0.516, 0.650 | 0.595, 0.745 | 1.000 / 0.648 / 0.160 | 0.797 / 0.534 / 0.141 | 0.763 / 0.491 / 0.126 | 0.756 / 0.487 / 0.130 |
    | 90th day | 0.378, 0.491 | 0.534, 0.689 | 1.000 / 1.000 / 0.264 | 1.000 / 0.616 / 0.182 | 1.000 / 0.497 / 0.123 | 1.000 / 0.487 / 0.130 |

  - **What the sources could and couldn't check.** There was no WebFetch, so R's manual (`survfit.coxph`, `ctype`) was not read, and that R's
    default matches is the maintainer's word. The coefficient and standard error are tested against R's own for tied events, in the test
    data statsmodels ships (`survival_data_20_1`, -0.9975319 and 0.4792421). That file's cumulative hazard for the same Efron fit is Breslow's sum
    at that coefficient, not Efron's, so it does not back the shares: they rest on Efron's sum by hand and on Kaplan-Meier's. `cox.md` names
    Wikipedia for Efron's way with ties, from memory of the page and not opened again: worth a look when the sources are next read.
  - **The proportional hazards check** reads statsmodels' Schoenfeld residuals, which weigh a tied day Breslow's way. With Efron's fit it still
    warned in 5% or less of made Studies with proportional hazards (300 each with no effect: 4.7%, 4.3%, 2.7%, 0.7% on every 1st, 7th, 30th and
    90th day; 120 each with a log ratio of 0.8: 2.5% and 1.7% on every 7th and 30th), the same as before. Left as it is.
  - **Cox's share past the last day a Training Unit was followed** is blank, with the reason, in the calibration, the card (`null`), `predict`, the
    weights and the predicting script (a step of its own, `note_no_share`, only where a share is missing). The Replay script gives no share.
  - **ARIMA's held-out misses were mixed.** The choice of d is now the source's, and steady in the units. Forecasts did not get better. 60
    made series of each kind, mean miss over the 13 held-out weeks, 95% intervals resampling series; every interval of the change holds 0:

    | Series | Weeks | 0.5 | Now | Change | Right d | Wrong d | A wrong d's cost |
    |---|---|---|---|---|---|---|---|
    | noise | 91 | 40.6 | 40.5 | 0% (-2 to 1) | 40.1 | 40.5 | 1% (-1 to 3) |
    | half of the last miss kept | 91 | 52.9 | 50.1 | -5% (-14 to 1) | 49.0 | 52.9 | 8% (1 to 19) |
    | wandering | 91 | 100.7 | 104.1 | 3% (0 to 8) | 100.0 | 107.2 | 7% (-1 to 16) |
    | yearly | 91 | 88.1 | 90.4 | 3% (-1 to 8) | 88.3 | 88.2 | 0% (-6 to 5) |
    | noise | 156 | 42.2 | 42.2 | 0% (-1 to 1) | 41.8 | 42.4 | 1% (0 to 3) |
    | half of the last miss kept | 156 | 52.5 | 52.3 | 0% (-2 to 1) | 51.2 | 52.4 | 2% (0 to 5) |
    | wandering | 156 | 117.2 | 117.5 | 0% (-2 to 2) | 119.2 | 239.2 | 101% (55 to 156) |
    | yearly | 156 | 42.4 | 42.2 | 0% (-2 to 1) | 41.8 | 42.3 | 1% (0 to 3) |

    In the wandering row at 156 weeks, 1 series is left out of 0.5's comparison and 2 of the wrong d's: undifferenced, their forecasts ran away
    (0.5 chose one such fit). These replace the 20-series figures above.
  - **Growth**, on one machine that was also running tests. Cox's shares: twice the Units (250,000, 500,000, 1,000,000) took 1.8 and 2.2 times as long; twice the
    days (1,000, 2,000, 4,000 at 500,000 Units) 1.2 and 1.1 times. Cox's fit takes 1.6 to 1.9 times what it did with Breslow's ties; twice the Units
    (20,000 to 40,000) took 1.2 times as long, and twice the days 1.7. C with half entering late: 2.2 and 2.3 times for twice the Units (125,000, 250,000,
    500,000). The pattern test: 2.3, 3.4 and 1.8 times for twice the weeks (65, 130, 260, 520), as the lags grow with the weeks up to 52. The scaling
    tests of the C with late entries and of Cox's shares (new) took 2.03 and 1.94 times as long for twice the rows, on their second run.
  - Sentences changed for a reader:

    | Where | Before | After |
    |---|---|---|
    | Calibration's caption | "... and the Kaplan-Meier baseline's predicted share past the last day a Training Unit was. A Cox model's predicted share is still given there." | "... and every model's predicted share past the last day a Training Unit was." |
    | Report, a calibration's last sentence | "Where a band is given, a prediction inside it is as near as these Units can show." | "Where a band is given, these Units don't show a prediction inside it to be wrong." |
    | cox's card | "(Breslow's estimate, in the last table)" | "(in the last table)", and where one is blank, "A share is blank past the last day a Training Unit was followed, as nothing was seen there." |
    | `check_this_row`, `predict` and the script | none | "no share at 365 days, which is past the last day a Training Unit was followed" |
    | `cox.md` | Breslow's sum, 67% beside Kaplan-Meier's 60%; the last share repeated | Efron's way with its working, when the two curves can still differ, and no share past the last day |
    | `ljung-box.md` | "A small p-value says the weeks hold a pattern"; "7 to 16 times in 100, not 5" | "is evidence of a pattern ..., though about 5 in 100 series with none get one under 5% by chance"; the Toolbox's own trials: 7, 16, 13 and 11 in 100 at 78, 117, 156 and 260 weeks |
    | `arima.md` | "A p-value under 5% says that the level wanders"; nothing on a wrong d's cost | "is read as a level that wanders"; what a wrong d cost at 78 and 143 weeks |
    | `CHANGES.md` | "its misses on the next 13 weeks were about the same" | the choice changed, "and not that forecasts got better", with the figures |

    `kaplan-meier.md` already said that a curve that fell to 0 keeps its 0, so it is unchanged.
  - Outside Files: `predict_script.py`'s parts `predict_functions.py`, `predict_notes.py`, `predict_recipe.py` and `predict_script_text.py`, `predictions.py`,
    `model_cards.py` and `replay_functions.py`, for the blank share and the ties; `guide.html` built again.
  - Checks: `near` against f759021d failed 3: a banned word in `ljung-box.md` and a guide not yet built again, both mended and passed since,
    and the time of `mutual_information`'s screen, untouched here (2.51 times for twice the rows, 2.5 allowed, on a busy machine). The scaling
    tests above failed once on that machine (2.9 and 3.0 times) and passed on the next run.
  - **For ticket 30**, what the Copilot files should say. A share without the event is blank, for Cox as for Kaplan-Meier, past the last day the Units were
    followed: say so, and never read a blank as 0. A Kaplan-Meier curve that fell to 0 stays 0. Cox's hazard ratios and shares can differ from
    0.5's where many events share a day, and the new ones are the better read. The `null` in cox's card JSON (`baseline`) means the same blank.

- 2026-12-27, maintainer. The pages it couldn't open were read: Wikipedia gives Efron's way with ties as the build has it, and R's `coxph` and
  `survfit.coxph` make it the default, with a cumulative hazard corrected to agree. `cox.md` lists them.
- 2026-12-27, maintainer. The [byte check](../../byte-check/0c1811ad-c7886271.md) finds 185 of 3,773 files different: the forecast run's methods, scores
  and forecasts, as meant, and the text of functions that the scripts copy. The example has no time to event. No explore or
  effects number moved. **The ticket is done.**
