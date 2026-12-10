Beginner-reader report: ticket 23, the forecast Workflow (worktree b423, diff against 6f2c51f)

**What I read.** The diff to `eda_helper/steps_forecast.py`, `report_forecast.py` and `workflows.py`, the `rules.json` cost meanings, and `docs/workflows.md`. I also read the two Reports that the ticket's own tests write. I wrote them into my scratchpad with `pytest --basetemp`; nothing in the repo was touched.
- Example Study, `order_value` sum and `items` mean: `<scratchpad>/fc/popen-gw0/example0/study/run-forecast-weekly-1/report.html`
- The 9-site noisy Study: `<scratchpad>/fc/popen-gw0/noisy0/study/run-forecast-by-site-1/report.html`

Then I read the guide entries in `docs/guide/` for seasonal-naive, rolling-origin, mase and stl. The Report links none of them.

## Stops

1. **Report Summary, from `report.py:1301`**: "Every interval here is a 95.0% interval. Hypothesis tests are judged at 5.0%." The very next line says "with its 80% interval", and every ahead sentence ends "(80%)".
   - I expected one stated interval level. Instead the Summary contradicts itself in two adjacent lines, and I could not tell whether the 80% ranges were really 95%.
   - Held: stuck.

2. **Methods table in the Example Report (`order_value`)**:
   - The table: "seasonal naive | 8,934 | 1.099 | kept / ETS | 90,739 | 11.17 / ARIMA | 23,977 | 2.95"
   - The sentence above it (`forecasting.py:537`): "No method beat seasonal naive ... so seasonal naive is kept."
   - An ETS error 10 times seasonal naive's on the flagship example looks like a broken fit, and nothing explains it.
   - Seasonal naive's MASE is 1.099, not 1. I expected "MAE over seasonal naive's MAE" to make its own row 1. Only `docs/guide/mase.md` explains why it isn't, and the Report doesn't link that entry.
   - Held: stuck.

3. **Noisy Report, every site but harbour.**
   - The sentence: "The weeks show no sign of a pattern to carry forward beyond their level (Ljung-Box and known inputs, p = 0.181), so seasonal naive (the same week a year before) is kept: a method is kept only where it beats seasonal naive on weeks with a pattern."
   - The table right under it: seasonal naive MAE 4.297, ETS 3.522, ARIMA 3.432.
   - So the method with the worst score is kept. I had to work out that the pattern test overrides the scores.
   - "known inputs" is never defined. The seasonal-naive guide entry says it means an F test of calendar terms plus Bonferroni, but nothing links there.
   - My Green Belt instinct also objects: if the weeks have no pattern, copying last year's noise week by week seems the worst choice, and the Report doesn't say why it is right.
   - Held: stuck.

4. **Example Report**: "STL couldn't be fitted to these weeks, so it was left out."
   - It doesn't say why. The worked example opens on a failure warning, so I wondered whether my data was the problem.
   - The ticket's Comments say this is a bug in `forecasting.py`'s `_stl_ahead`, but the person reading the Report can't know that.
   - Held: reread.

5. **Example Report**: "6 of 13 held-out weeks fell inside the 80% interval." (`forecasting.py:386`)
   - I expected about 10 of 13. The Report gives the count but never says it is far below 80%, and the Summary still offers that 80% interval without a caveat.
   - Held: reread.

6. **Noisy Report, the count measure**: "order_value, north: ... order_value in the week of 2025-12-01 are expected between 14.13 and 25.87 (80%)."
   - The measure is `how: count`, so this is a count of orders. It reads as order value in money, and the word "count" appears only in the read table.
   - "are expected" with a singular subject (`forecasting.py:520`) also tripped me.
   - Held: reread.

7. **"Methods: the Statistics guide's entries"**: "This Report links no Statistics guide entry." (`report.py:1646`)
   - The Report names seasonal naive, ETS, ARIMA, STL, MAE, MASE, Ljung-Box and "empirical intervals", and links none of them. This is blocked on ticket 35.
   - Held: stuck (I had to go to `docs/guide/*.md` by hand).

8. **"This run makes no claim."** (`report.py:652`) and **Test ledger: "The run made no test."** (`report.py:1550`)
   - The noisy Report prints Ljung-Box p-values and decides on them, so a test was made and used. Which part of the Report do I believe?
   - Held: reread.

9. **`report_forecast.py:150`**: "The 95% interval is wider; the model's own intervals, which assume its errors follow a normal distribution, stand beside the empirical ones."
   - "Empirical" isn't defined here; only the forward table's caption explains it. When the two differ, I'm not told which one to use. The rolling-origin entry says so, but nothing links it.
   - Held: reread.

10. **`report_forecast.py:121`**: "the last weeks are held out twice, once to compare the methods on (Validation) and once to score the kept one on (Confirmation)."
    - I first read this as the same weeks being used twice. They are two separate blocks.
    - The same wording is in the `horizon` meaning in `rules.json` ("holds out twice"), which the Run summary prints.
    - Held: reread.

11. **Noisy harbour**: "ETS beat seasonal naive ... with an MAE of 3.518 against 4.549 (MASE 1.001), so it is kept."
    - A MASE of about 1 reads to me as "no better than naive". The table also shows ARIMA at 3.52, a tie with ETS that the Report doesn't mention.
    - Held: reread.

12. **Forward table caption**: "n = 105" (Example) and "n = 100" (noisy), on a table of 13 rows.
    - n is the series' weeks, not the table's rows (`steps_forecast.py`, `n=weeks`).
    - Held: a moment.

13. **Table titles**: "The forecast of order_value, all rows" and "...-all-rows" in the ids.
    - It took me a moment to see that "all rows" means "no Grouping column". The h3 heading is the bare "order_value", directly under "The forecast of order_value".
    - Held: a moment.

14. **"order_value, Other (2 levels)"**: which two sites? They aren't named anywhere in the Report.
    - Held: a moment.

15. **Summary opening**: "If the weekly pattern of the last 100 weeks continues ..." This follows sections that say the weeks show "no sign of a pattern".
    - The kept method, seasonal naive, also uses only the last 52 weeks, not 100.
    - Held: reread.

16. **Rows dropped table**: "weekly_series | 50,183 | 50,183 | 0".
    - The step is named by its Python function name, while the Run summary uses its title.
    - Held: a moment.

17. **Run summary**: Step 1 shows "1.305 million" operations and took 0.8 s. Step 3 shows "0.2209 million" and took 18 s.
    - The stated costs look out of proportion to the seconds. I don't know whether to trust the formulas for a larger run.
    - Held: a moment.

18. **`steps_forecast.py:97`**: "Refused where a series has no more than twice `horizon` weeks."
    - `seasonal-naive.md` says the Toolbox refuses a series without "a year to fit on before its two held-out parts". These are two different thresholds, and I couldn't tell which one holds.
    - Held: reread.

19. **`steps_forecast.py:13`**: "(past 8 levels, the top 7 and one "Other")". I had to parse it to get "more than 8 levels → top 7 + Other".
    - Held: a moment.

20. **`steps_forecast.py:227`**: "MASE (its MAE over seasonal naive's on the weeks before Confirmation)".
    - "Weeks before Confirmation" means Training plus Validation, not the Validation weeks the MAE is scored on. Only `mase.md` makes this clear.
    - Held: reread.

21. **`steps_forecast.py:65`**: "has no column named {a and b}". The grammar reads wrong with more than one name ("no columns named a and b").
    - Held: a moment.

22. **`report_forecast.py:102`**: "forecast made 2 weekly forecasts." A sentence that opens on the lowercase Workflow name reads as a typo.
    - Held: a moment.

## Sentences that claim more than their numbers show

- "Every interval here is a 95.0% interval." (Summary, `report.py:1301`): false on this page, since its intervals are 80% and 95%.
- "This run makes no claim." / "The run made no test." (`report.py:652`, `:1550`): these claim less than the page does. The forecasts are claims, and Ljung-Box p-values decide which method is kept.
- "The weeks show no sign of a pattern to carry forward beyond their level (Ljung-Box and known inputs, p = 0.062)" (`forecasting.py:533`):
  - "no sign" at p = 0.062 is stronger than the guide's own wording: "no evidence ... found, not that there is none".
  - It also gives no size.
- "ETS beat seasonal naive (the same week a year before) over the 13 Validation weeks, with an MAE of 3.518 against 4.549 (MASE 1.001), so it is kept." (`forecasting.py:528`):
  - "beat" rests on 13 weeks with no uncertainty given.
  - ARIMA's 3.52 is effectively tied and isn't mentioned.
- "If the weekly pattern of the last 105 weeks continues, order_value in the week of 2026-01-05 are expected between 21,927 and 40,609 (80%)." (Summary and section):
  - It is offered as an 80% interval, yet that interval covered only 6 of 13 Confirmation weeks, and the sentence doesn't say so.
  - In the noisy Report, the same "weekly pattern" wording follows a finding of no pattern.
- "No method beat seasonal naive ... so seasonal naive is kept." This holds on the numbers. But with ETS at 10 times the MAE, the honest reading is "ETS's fit failed", not "seasonal naive won".
- Guide, `seasonal-naive.md`: "a method that can't forecast better than last year's weeks adds nothing a person couldn't read off last year's chart". This is categorical, not shown. That file isn't in this diff.

## The three costliest stops

1. **The interval levels contradict each other.** The Summary says "Every interval here is a 95.0% interval", then presents 80% intervals, and the 80% interval covered 6 of 13 weeks without a word. I couldn't tell what any range on the page means. (Stops 1 and 5.)
2. **The method choice.** The Report keeps seasonal naive when ETS and ARIMA scored lower (noisy), or when ETS scored absurdly high (Example). The deciding test ("Ljung-Box and known inputs") isn't defined, and there is no guide link to explain it. (Stops 2, 3 and 7.)
3. **The count measure.** A count measure is printed as "order_value ... are expected between 14.13 and 25.87", so I read order counts as money. (Stop 6.)

The STL failure on the Example (stop 4) and the missing guide links (stop 7) are already recorded as blocked in the ticket's Comments, on `forecasting.py` and ticket 35. Once the Report goes out, the reader pays for both all the same.
