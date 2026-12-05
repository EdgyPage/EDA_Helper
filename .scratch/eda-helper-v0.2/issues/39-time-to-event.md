# Time-to-event

Type: grilling
Status: resolved
Release: 0.4
Blocked by: -

## Question

How does the Toolbox analyse time until an event, such as churn or failure? Settle the data it needs (a start, an end or censoring), the views (Kaplan-Meier curves by group, with intervals) and models (Cox regression through statsmodels), where it lives, and its Report wording.

## Answer

Resolved 2026-12-05 by grilling (round 6, `.scratch/eda-helper-v0.2/round-6.md`, Q17 to Q19): the user answered "all as you said", so every recommendation is the decision.

### Q17 - The data it needs

A Target of kind `time_to_event` in the Objective, written one of two ways:
- `{"start": "signup_date", "end": "churn_date"}`, where a missing end is censored at a
  `censor_date` (default: the data's latest date);
- `{"duration": "days_open", "event": "churned"}`.

The rules:
- **One row per Unit**; repeated events are out.
- **A start before the data's first date** uses delayed entry, with a warning naming the count.
- **A negative or zero duration** is counted and left out, with a warning.
- **Under a forward Split**, a Training Unit's follow-up is censored at the cut, so Training never
  sees past it.

### Q18 - Where it lives

A Target kind in explore (not its own Workflow, and not effects). The grid, models, Segments and
Confirmation already fit it:
- the grid's row for a category Predictor is Kaplan-Meier by level with the log-rank test, and
  for a number Predictor a one-term Cox;
- the Model library gains `cox` (PHReg), with Kaplan-Meier overall as its baseline;
- models are scored on Validation by Harrell's C (written here, O(n log n) by ranks) with a
  Unit-resampled interval, and calibration at each horizon.

Cox in effects, with the drawn graph's adjustment set, goes to the fog (the map's Not yet
specified, after 0.4).

### Q19 - The views, effect sizes and wording

**Views:**
- Kaplan-Meier curves by group, up to 8 levels, with log-log 95% bands;
- the median time with its interval;
- the share still without the event at horizons the person names (default 30, 90 and 365 days).

**Effect sizes:**
- in units: the difference in restricted mean time to the event up to the last horizon, which
  holds even when hazards aren't proportional;
- standardized: the hazard ratio with its interval.

**Checks:** proportional hazards from Schoenfeld residuals against time, with a warning, not a
p-value verdict.

**Wording:**
- "At 90 days, 72% of north's customers (70 to 74) hadn't churned, against 65% (63 to 67) at
  south."
- Censoring is always stated: "1,240 of 9,800 customers hadn't churned by the data's end and are
  counted until then."

Guide entries for Kaplan-Meier, log-rank, Cox, RMST and concordance.
