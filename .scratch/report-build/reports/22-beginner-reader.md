### 22 Forecast

Stops, most costly first

1. `eda_helper/forecasting.py:398` — “held-out weeks fell inside the 80% interval.” **Stuck.** Forecast results show empirical and model intervals. I couldn’t tell from Confirmation alone which one the count checks.
2. `eda_helper/forecasting.py:396–397` — “had an MAE of … (MASE …)”. **A reread.** I expected both scores to use the same units. The guide explained that MASE compares the misses with seasonal naive’s earlier misses.
3. `eda_helper/report_forecast.py:38–40` — “including any held out in the Clean dataset.” **A moment.** I wondered how weeks could still be held out. “What Forecast read” explained that Forecast makes its own split by week.

**Overclaims** — None found in the wording reviewed.

These reports cover renderer text and guide context. I read the generated Forecast notebook but did not inspect a completed synthetic Report.
