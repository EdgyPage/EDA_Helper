Beginner-reader report, ticket 10 (forecasting methods and the week Split). Worktree: its worktree, diff against 275ca95.

What I read: the public docstrings of `weekly_series`, `forecast_of`, `forecasts_of`, `Forecast` and `split.week_split` (none has a `>>>` example), the six new guide entries, and the refusals. No Workflow notebook writes a forecast Report yet, so I ran `forecast_of` on three synthetic series to see the printed `lines` and `warnings`. All three were 2022-01-03 onward, measure "orders":
- seasonal: 156 weeks, a sine wave plus noise.
- noise: 156 weeks of white noise.
- short: 80 weeks of noise.

I wrote the script only to the scratchpad. The worktree has no `.venv`, so I ran it with the main repo's venv.

## Stops

1. docs/guide/seasonal-naive.md:35-36, "MASE divides a method's MAE by seasonal naive's, so a MASE under 1 beats it", and docs/guide/mase.md:14, "a MASE of 1 or more means it did no better".
   - Expected: seasonal naive's own MASE to be 1.
   - What I saw: on the seasonal series, seasonal naive's own MASE was 1.115 and ETS's was 1.066, yet ETS beat it on Validation. On the noise series ETS had MASE 0.78, "under 1", and was not kept.
   - Why: the scale is in-sample (the weeks before Confirmation), not the Validation weeks. mase.md:41 says so, but the reading rule on lines 14 and 35 contradicts the numbers.
   - Held me: stuck.

2. Report line (noise series): "The weeks show no pattern to carry forward beyond their level (Ljung-Box and known inputs, p = 1.000), so seasonal naive (the same week a year before) is kept".
   - Expected: if there is no pattern beyond the level, a level-only forecast is kept.
   - What I saw: seasonal naive is kept, which carries last year's noise rather than the level. Its Validation MAE was 44.2 against ETS's 24.4, and its forward 80% interval (396 to 552) was about twice what a level forecast would give. I couldn't work out why the Proposal keeps the worse forecast.
   - Held me: stuck.

3. Same line, "Ljung-Box" and the pattern rule.
   - No guide entry names Ljung-Box. `grep -il ljung docs/guide` finds nothing.
   - The pattern gate (calendar terms' F test plus Ljung-Box at lag 52, Bonferroni, 5%) is described in no user-facing text. Five guide entries only say "the weeks show a pattern to carry forward": seasonal-naive.md:21, ets.md:22, arima.md:22, stl.md:21, rolling-origin (by implication).
   - The only place it is spelled out is the private `_pattern_p` docstring (forecasting.py:332).
   - Held me: stuck.

4. Forward line, "If the weekly pattern of the last 156 weeks continues, orders ... are expected between 396.1 and 552.2 (80%)."
   - Two lines above, the same Report says "The weeks show no pattern".
   - Seasonal naive reads only the last 52 weeks, so "156" didn't match what was used.
   - Held me: a reread.

5. Noise forward frame: the empirical 80% interval (396.1 to 552.2) is wider than the model's own 95% interval (399.1 to 549.1).
   - Nothing tells me which to trust or why they differ this much. ets.md:34-35 and arima.md:35-36 only say "beside the model's own".
   - Held me: a reread.

6. Report line, "with an MAE of 12.65 against 15.59 (MASE 0.9054)".
   - MAE has 4 significant figures and MASE 4 decimals. I wondered whether the extra digits mean something.
   - Held me: a moment.

7. Report line, "13 of 13 held-out weeks fell inside the 80% interval" (noise) and "12 of 13" (seasonal).
   - Nothing says whether that is too wide or fine. rolling-origin.md:43 helps ("uncertain by a few weeks either way"), but the Report doesn't point there.
   - Held me: a moment.

8. forecasting.py, `forecast_of` docstring, "Forecast one weekly series, indexed by each week's Monday, `horizon` weeks forward."
   - It says nothing of what `measure` is (I guessed: the word printed in the sentence) or what `holidays` takes (date strings? the guide calls it "the holiday table").
   - It doesn't mention that it refuses under a year of Training, or what it returns.
   - Held me: a reread.

9. forecasting.py, `weekly_series` docstring, "one per level of the top 7 by rows and one "Other" series for the rest".
   - Expected: a key named "Other".
   - The code names it "Other (n levels)", and makes it only past 8 levels. With 8 levels there is no "Other" at all.
   - "Each series' weekly `how` (sum, mean or count) of `values`, by name" also took a reread to parse.
   - Held me: a reread.

10. split.py, `week_split` docstring, "each week's part code".
    - The docstring doesn't say what the codes are. I guessed the module's TRAINING/VALIDATION/CONFIRMATION ints.
    - Held me: a moment.

11. The two refusals disagree on the minimum length:
    - `week_split`: "needs more than 26 weeks".
    - `forecast_of`: "needs at least 78 weeks, a year to fit on before the two held-out parts of 13 weeks".

    Each is clear alone. Side by side, they made me check which one governs.
    - Held me: a moment.

12. Short-series warning, "so STL and ARIMA's yearly shape were left out".
    - I first read it as "STL's and ARIMA's yearly shape". It means STL is dropped, and ARIMA runs without its Fourier terms.
    - Held me: a reread.

13. docs/guide/arima.md:11, "up to 4 pairs of sine and cosine waves".
    - "Up to" made me expect a choice among 1 to 4. The code always uses 4 (`FOURIER_PAIRS`), and arima.md:48 says "k = 1 to 4".
    - Held me: a moment.

14. "Source checked: no" in all six new entries (line 6 of each).
    - I didn't know whether this means the entry is unverified and not to be trusted.
    - Held me: a moment.

15. docs/guide/rolling-origin.md:29-31, "each miss is divided by the method's own standard error for that forecast, and the size of that ratio that held 80% (and 95%) of the misses sets how many standard errors wide the interval is".
    - I needed two reads to see it is a quantile of |miss/se|, applied as a multiple of each forward week's se.
    - Held me: a reread.

16. docs/guide/arima.md:3, "Level: Beyond", and ETS/STL/MASE/rolling-origin at "Black Belt".
    - MASE and rolling-origin are what every forecast Report line reads. At Black Belt, the entries a Green Belt reader most needs sit above their stated level.
    - Held me: a moment.

## Sentences that claim more than their numbers show

- Report: "The weeks show no pattern to carry forward beyond their level (Ljung-Box and known inputs, p = 1.000)". A non-significant test shows no evidence of a pattern, not "no pattern". "p = 1.000" here is a Bonferroni-capped value that reads as certainty.
- Report: "ARIMA beat seasonal naive ... with an MAE of 12.65 against 15.59". "Beat" from one 13-week Validation window, with no sense of how much of the 2.9 gap is noise. On the seasonal series, ETS (14.89) also "beat" seasonal naive (15.59) by a margin smaller than the run-to-run spread I would expect.
- docs/guide/mase.md:14, "a MASE of 1 or more means it did no better". Contradicted by the numbers (stop 1).
- docs/guide/seasonal-naive.md:35-36, "so a MASE under 1 beats it". Same problem.
- docs/guide/seasonal-naive.md:12-14, "a method that can't forecast better than last year's weeks adds nothing a person couldn't read off last year's chart". This is stated as certain. On white noise the Toolbox keeps seasonal naive even though ETS halved its MAE, so a level method plainly added something.
- docs/guide/arima.md:13-14, "Because the calendar terms are known ahead, the forecast for a coming holiday week rises or falls as past holiday weeks did". Stated as a certainty. It only holds if a holiday fell in Training (arima.md:29-30) and the fitted term is not near zero.
- docs/guide/ets.md:48-49, "AIC charges each for the parameters it adds, so a trend is chosen only where it earns its place". "Earns its place" overstates what a lowest-AIC pick shows.

## Three costliest stops

1. MASE's reading rule versus its numbers (seasonal-naive.md:35-36 and mase.md:14 against seasonal naive's own MASE of 1.12 to 1.42). The rule the guide teaches gives the wrong answer on the Toolbox's own output.
2. Seasonal naive kept on white noise, against a level method with half its MAE: the "no pattern ... beyond their level" line, and the forward line that then says "If the weekly pattern ... continues". I could not reconstruct why the Proposal was made.
3. The pattern gate (Ljung-Box, F test, Bonferroni at 5%) is named in a Report sentence but has no guide entry and appears in no user-facing text. It decides which method is kept.
