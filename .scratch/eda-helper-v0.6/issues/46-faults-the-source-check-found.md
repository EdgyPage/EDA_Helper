# 46: Faults that checking the guide's sources found

Type: task
Status: open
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
