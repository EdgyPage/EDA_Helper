# Round 6: the 0.4 tickets: capability and Pareto, power, designed experiments, forecasting, time-to-event, text and location columns

Questions for tickets 35 to 41. Each has a recommendation. Answer "all else as you said" to
take every recommendation you don't name.

Holding for every answer below: only numpy, pandas, scipy, statsmodels and scikit-learn
(floors 0.14.6 and 1.5.2 for the last two); fully offline; 1,000,000 rows by 40 columns in
about 1 GB; intervals, never "significant"; screens warn, never refuse, though a Run file entry
that can't run at all still stops the check.

## 35 - Capability and Pareto

Facts: control charts take limits from the data only, "and there are no spec limits"
(`suite_control_charts.py:8`); explore charts each week's mean on an I-MR chart, and `d2`, `d3`,
`c4` are computed there. Standard values already enter by `suite.add` names, such as
`one_proportion:<Target>:<share>` (`steps_explore.py:55`). Distributions (normal, lognormal,
gamma, Weibull and others) are fitted on a 200,000-row sample with Q-Q and AIC
(`suite_distributions.py:374`). No Pareto chart exists.

❓ **Q1 - Where spec limits are stated, and where capability shows:**
- (a) a `suite.add` name, as the standard tests do: `capability:<column>:<LSL>:<USL>`;
- (b) a new `columns.specs` section.

➡️ (a), one way for every value the person states against a column. Either limit may be
empty for a one-sided spec (`capability:delivery_days::5`); an optional target value as a 4th
part. Capability shows in explore (a Target or any measure) and in describe, as a section
beside that column's control chart, with a guide entry `process-capability`.

❓ **Q2 - Which indices, from which spread, and how they're worded:**

➡️ In this order:
1. **The observed share outside spec**, in percent and parts per million, with a
   Unit-resampled interval. It needs no shape assumption, so it leads.
2. **Pp and Ppk** from the overall standard deviation: what the customer got.
3. **Cp and Cpk** from the spread within weeks (pooled within-week SD over `c4`), the
   control charts' subgroups. With no date, only Pp and Ppk, with one line saying why.

Each index gets an interval from resampling whole weeks, using each week's count, sum and
sum of squares (cheap at size; a row-level formula would be falsely narrow, since rows in a
week move together). Z.bench is shown; no "sigma level" with the 1.5 shift. Where the I-MR
chart flags weeks, the section warns: "the process shifted during these weeks, so these indices
describe the past mix, not a stable process." The wording gives each index with its interval
and names 1.33 as "a benchmark many customers ask for", never "capable" or "not capable".

❓ **Q3 - A measure the normal shape doesn't fit:**
- (a) Box-Cox both the values and the limits (v1's transform);
- (b) the percentile method: (USL - LSL) / (P99.865 - P0.135), from the data or a fitted family;
- (c) normal indices only, with a warning.

➡️ (b). With at least 10,000 values, the 0.135th and 99.865th percentiles come from the data
(over 13 values beyond each). Below that, they come from the best-fitting family by AIC among
v1's fits. The normal-based indices are shown beside them only when the normal's Q-Q
correlation is at least 0.99, never decided by a normality p-value. The observed share outside
spec (Q2) needs neither.

❓ **Q4 - The Pareto chart:**

➡️ A Graph menu kind, `pareto`: a category column's levels by row count, or by the sum of a
measure named as `weight` (cost, minutes lost), sorted largest first, with a cumulative-share
line. Up to 20 bars, with the rest as one "Other" bar always last. Each bar's share has its
interval in the table, not on the chart. describe's level counts for each category column are
drawn as a Pareto, so there aren't two bar charts of one thing. For a yes/no Target, explore
offers one Pareto per category Predictor of the rows where the Target is yes. The guide entry
is `pareto-chart`, and the wording is "these 3 of 14 causes make up 81% of the late orders".

## 36 - Power and detectable effect

Facts: "no difference" and "no effect" are banned; `not_detected_sentence` (`wording.py:116`)
writes "Not detected" with the estimate, its 95% CI and n. No power code exists anywhere.
Segments are ranked only at 100 Validation rows and 5 Units (`FLOOR_ROWS`, defined twice:
`segments.py:55` and `run_plan.py:71`), and Cochran's rule warns below 30 rows a group
(`effect_sizes.py:35`). `statsmodels.stats.power` is at the floor.

❓ **Q5 - How the smallest detectable difference is worked out:**
- (a) per test, from `statsmodels.stats.power` (t, proportions, ANOVA, chi-square);
- (b) from each claim's own interval: half-width x 2.80 / 1.96, about 1.43 times, which is
  the difference found 80% of the time at the 5% level;
- (c) report "observed power".

➡️ (b). It works for every interval the grid already makes, including the Unit-resampled and
bootstrap ones, so clustered rows can't overstate it, and it costs nothing more. It is written
in the Target's units. It's figured at the level the claim is judged at: 5% for exploratory
claims, and Holm's level for declared hypotheses. (c) is out: observed power only restates
the p-value (Hoenig and Heisey 2001). One guide entry, `detectable-difference`.

❓ **Q6 - A stated smallest difference that matters, and the "not detected" wording:**

➡️ An optional `smallest_difference` per Target in the Objective, in its units, written
before the run like a declared hypothesis.
- **Without it:** every not-detected claim adds "With these rows, a difference of 0.6 days or
  more would have been found 80% of the time; a smaller one could be missed."
- **With it:** each test also gives its power to find that difference. Where the whole 90%
  interval lies inside plus or minus that difference (TOST, statsmodels' `ttost_ind` for two
  means), the claim reads "any difference is smaller than 0.5 days, the smallest you said
  matters." That is the only way a Report says the groups are alike.

`not_detected_sentence` gains both clauses, so the wording lives in one place.

❓ **Q7 - Flagging a Segment's small n:**

➡️ Every Segment row in a table carries its detectable difference beside its estimate. A
Segment whose detectable difference is more than twice the every-row one, or larger than the
stated `smallest_difference`, is marked "few rows: could only detect 2.1 days or more". It is
never hidden, and its not-detected claims say so. The Run plan, before anything runs, shows the
detectable difference for each Target over every row and for its smallest Segment, from
Training's spread. Fold the two `FLOOR_ROWS` into one constant while there.

## 37 - Designed experiments

Facts: `two_way_anova` (Type II sums of squares, two category Predictors, optional
interaction, partial eta squared with no interval; `suite_tests.py:917`) runs when `suite.add`
names it. The Split computes standardized mean differences to rebalance its draws
(`split.py:1025`). Causal words are allowed only inside "If the drawn graph is right and
complete" (`wording.py`), and effects reads a Causal graph. Nothing knows a column was assigned
at random, and nothing checks the planned group sizes.

❓ **Q8 - Where it lives:**
- (a) a fifth Workflow, `experiment`, built from explore's and effects' functions;
- (b) an option in explore;
- (c) a Causal graph with the randomized factor as a root Node, in effects.

➡️ (a), as `describe` was made: no public name added, and nothing written twice. Its Objective
names the randomized factor columns, the response Targets, and needs at least one declared
hypothesis. The glossary gains "experiment" (Workflow) and "Factor" (a column the person
assigned at random).

❓ **Q9 - The Split in an experiment run:**
- (a) no Split: every row answers the declared hypotheses, once;
- (b) the usual three parts, with the declared hypotheses scored on the Confirmation part only.

➡️ (a). The randomization and the hypotheses written beforehand do the Split's job, and (b)
throws away 80% of the rows. Everything not declared (other interactions, Segments, covariates)
is marked exploratory. The glossary's Split entry gains "except in an experiment run".

❓ **Q10 - The designs it reads, and the models:**

➡️ **Read:**
- A/B and A/B/n;
- full factorials, 2-level and general;
- 2-level fractional factorials, with the aliased terms found from the model matrix's rank and
  named ("A x B is aliased with C x D: read as one");
- randomized blocks, the block as a fixed term.

**Out**, with reasons: split-plot and repeated measures (mixed models past a Green Belt's
reading), response surfaces, mixtures, Taguchi designs, sequential or peeking tests, and
making a design (the person designs in their usual tool; the Toolbox analyses).

**Models:**
- a number response gets OLS on the factors coded -1/+1, a Type II ANOVA table
  (`two_way_anova` generalized through `statsmodels.stats.anova_lm`), and two-way interactions
  by default, with three-way only when named;
- a yes/no response gets a Logit, with differences in percentage points.

**Graphs** (new Graph menu kinds): the main effects plot, the interaction plot, a Pareto of
standardized effects, and, for an unreplicated design, a half-normal plot with Lenth's PSE.
Each effect is shown in the response's units with its 95% interval.

❓ **Q11 - The checks:**

➡️ Each one warns, never stops the run:
- **Sample ratio mismatch:** the planned shares are stated in the Objective (default equal).
  A chi-square goodness-of-fit test warns at p under 0.001, the usual SRM convention, and the
  section reads "the groups' sizes differ from the plan more than chance allows: check how rows
  were assigned before reading any effect".
- **Balance:** the standardized mean difference of each pre-assignment column the person
  names, reusing the Split's function, with a warning past 0.1.
- **Cell counts:** for each factor combination, with empty cells named.
- **Unit of randomization:** where it differs from the row (stores assigned, orders measured),
  standard errors are clustered by it.
- **Residuals:** a Q-Q plot and residuals against fitted values.

❓ **Q12 - How its claims differ from effects':**

➡️ A claim about a Factor opens with a second permitted clause: "Since <factor> was assigned at
random, setting it to high rather than low changed late_rate by -2.1 points (-3.0 to -1.2)."
`wording.py` allows causal words inside that clause only, and only for a Factor; anything about
a column that wasn't randomized stays an association. Where a compliance column shows rows
didn't get their assignment, the claim is the effect of being assigned (intent to treat), and
it says so. Holm's adjustment runs across the declared hypotheses, as in explore.

## 38 - Forecasting

Facts: periods reads Predictors only, never a Target (`steps_periods.py:8`), and charts weeks
for finding Periods, not for projecting them. The Split's `forward_cycles` holds out whole years
(`run_file.py`), and `intervals.block_bootstrap_interval` exists (`intervals.py:62`). statsmodels
at the floor has `ETSModel`, `SARIMAX` and `STLForecast`. The Graph menu has a weekly line. A
weekly series of ten years is 520 points, so fitting costs seconds; the work is the
million-row weekly sum, one pass.

❓ **Q13 - Where it lives:**
- (a) its own Workflow, `forecast`;
- (b) a step in periods;
- (c) a section of describe.

➡️ (a). It reads a Clean dataset, a date column, one or more measures, and how each week is
made (`sum`, `mean` or `count` of rows). An optional Grouping column makes one series per
level, top 7 plus "Other", as the Graph menu does. periods stays Target-blind and unchanged.

❓ **Q14 - The methods:**

➡️ Four, each fitted to every series:
- **seasonal naive:** the same week last year, or the last week with under 2 years;
- **ETS:** `ETSModel`, with additive error, trend none, additive or damped, chosen by AIC;
- **ARIMA:** `SARIMAX` with no seasonal part, p and q up to 2 and d up to 1 chosen by AIC,
  with yearly shape as Fourier terms (up to 4 pairs) once there are 2 years;
- **STL then ETS:** `STLForecast`, with 2 years or more.

A season of 52 inside SARIMA or ETS is out: slow and unstable on weekly data. Known future
inputs are the person's holiday table (27) and recurring Periods only, since a one-off Period's
future isn't known. With under 2 years, the seasonal methods are skipped, with a warning.

❓ **Q15 - How a forecast is judged:**

➡️ The Workflow's own Split, forward in time: the last h weeks are the Confirmation part, the
h before them the Validation part, and the rest the Training part (h, the horizon, defaults to
13 weeks, 4 to 52). Methods are compared on Validation by rolling-origin forecasts, scored by
MAE in the measure's units and MASE against seasonal naive. A method is kept only where it
beats seasonal naive on Validation, else seasonal naive is the forecast and the Report says so.
The kept one is scored once on Confirmation, then refit on every week to forecast forward.

❓ **Q16 - Intervals and wording:**

➡️ 80% and 95% intervals per week ahead, from the rolling-origin errors at each horizon (an
empirical interval that needs no model's assumptions), with the model's own interval beside it.
Coverage is checked on Confirmation: "11 of 13 held-out weeks fell inside the 80% interval." The
wording is "If the weekly pattern of the last 3 years continues, orders in the week of 3 March
are expected between 4,100 and 5,300 (80%)." Never "will". Guide entries for seasonal naive,
ETS, ARIMA, STL, MASE and rolling-origin evaluation.

## 39 - Time-to-event

Facts: effects leaves out the Units that never reached the end, stating their share
(`effects_models.py:909`). That is the bias censoring fixes. `units.py:508` already makes
"duration in hours" between Nodes. statsmodels' `duration` module at the floor has
`SurvfuncRight` (Kaplan-Meier with intervals, entry times), `survdiff` (log-rank) and `PHReg`
(Cox, with strata and entry times). None of the five libraries has a concordance index.

❓ **Q17 - The data it needs:**

➡️ A Target of kind `time_to_event` in the Objective, written one of two ways:
- `{"start": "signup_date", "end": "churn_date"}`, where a missing end is censored at a
  `censor_date` (default: the data's latest date);
- `{"duration": "days_open", "event": "churned"}`.

The rules:
- **One row per Unit**; repeated events are out.
- **A start before the data's first date** uses delayed entry, with a warning naming the count.
- **A negative or zero duration** is counted and left out, with a warning.
- **Under a forward Split**, a Training Unit's follow-up is censored at the cut, so Training
  never sees past it.

❓ **Q18 - Where it lives:**
- (a) a Target kind in explore;
- (b) its own Workflow;
- (c) in effects.

➡️ (a). The grid, models, Segments and Confirmation already fit it:
- the grid's row for a category Predictor is Kaplan-Meier by level with the log-rank test, and
  for a number Predictor a one-term Cox;
- the Model library gains `cox` (PHReg), with Kaplan-Meier overall as its baseline;
- models are scored on Validation by Harrell's C (written here, O(n log n) by ranks) with a
  Unit-resampled interval, and calibration at each horizon.

Cox in effects, with the drawn graph's adjustment set, goes to the fog.

❓ **Q19 - The views, effect sizes and wording:**

➡️ **Views:**
- Kaplan-Meier curves by group, up to 8 levels, with log-log 95% bands;
- the median time with its interval;
- the share still without the event at horizons the person names (default 30, 90 and 365
  days).

**Effect sizes:**
- in units: the difference in restricted mean time to the event up to the last horizon, which
  holds even when hazards aren't proportional;
- standardized: the hazard ratio with its interval.

**Checks:** proportional hazards from Schoenfeld residuals against time, with a warning, not a
p-value verdict.

**Wording:**
- "At 90 days, 72% of north's customers (70 to 74) hadn't churned, against 65% (63 to 67) at
  south."
- Censoring is always stated: "1,240 of 9,800 customers hadn't churned by the data's end and
  are counted until then."

Guide entries for Kaplan-Meier, log-rank, Cox, RMST and concordance.

## 40 - Text columns

Facts: "free text" is already one of the nine types, proposed at over 50 levels, a mean of 25
characters or more, and half the values holding a space (`column_types.py:646`). It is stored
as codes into a levels file, not counted per level (`cache.py:13`, `:37`). explore refuses a
free-text Predictor (`steps_explore.py:386`), and 27 gave text-like columns only length and
prefix, by proposal. scikit-learn ships `CountVectorizer` and an English stop-word list inside
the library, so nothing is downloaded.

❓ **Q20 - The type and its role:**

➡️ Keep "free text" as the Types form's type. It is never a Target. As a Predictor it is read
only through its rote features (Q21), so explore stops refusing it and the "will get" column
lists them. Text written after the outcome ("refund issued") is caught by 29's leakage audit,
like any too-good Predictor, and the audit names the terms.

❓ **Q21 - The features, and what stays out:**

➡️ **On by default** (cheap and safe): characters, words, and empty-or-missing.

**Proposed** (leak-prone, costly): a bag of words.
- `CountVectorizer` fitted on a 200,000-row Training sample: lower-cased, Unicode words,
  scikit-learn's English stop words plus an optional `stop-words.txt` in the Study, and single
  words (pairs when named).
- Kept: terms in at least 50 rows and 20 Units; the top 50 by Training row count.
- Each term is a 0/1 column. The setting `terms` defaults to 50 (10 to 200), with 11's memory
  warning.

**Only when named:** TF-IDF reduced to 20 components (TruncatedSVD), joining 24's reductions.

**Out:**
- language models, embeddings and sentiment word lists (none in the five, and nothing comes
  from a network);
- stemming and spelling (no library for them);
- the hashing vectorizer (its columns can't be read back as words).

❓ **Q22 - Top terms by group, and keeping text private:**

➡️ **The ranking:** for each level of a Grouping column, or a yes/no Target, the terms that set
it apart, ranked by the log-odds ratio with an informative Dirichlet prior (Monroe, Colaresi and
Quinn 2008), each with its interval, 15 per level. They are found on Training and checked once
on Confirmation, like describe's pairs.

**Privacy:** before counting, digits, emails and web addresses become placeholder tokens. A
term in fewer than 20 rows or 5 Units is never shown, nor carried in the Data packet or the
Dashboard. No raw text value appears anywhere in a Report.

## 41 - Location columns

Facts: there is no location type: latitude and longitude read as numeric today, so they're
tested and modelled as plain numbers. scikit-learn at the floor has `BallTree` with the
haversine metric and `KMeans`. The Graph menu has a hexbin (13). 27's holiday table set the
pattern for a table the person supplies in the Study.

❓ **Q23 - The type:**
- (a) a tenth column type, location, holding a pair;
- (b) two types, latitude and longitude, paired in the Run file;
- (c) the Run file pairing only.

➡️ (b). The Types form proposes latitude or longitude by name (`lat`, `latitude`, `lon`, `lng`,
`long`) and range, stored as float64. Values outside plus or minus 90 or 180 count as failed,
and (0, 0) is proposed as a missing marker. The person pairs them in
`columns.locations: [{"name": "store", "lat": "store_lat", "lon": "store_lon"}]`. A paired
coordinate is never a plain number Predictor; it is read only through Q24's features.

❓ **Q24 - The features:**

➡️ **On:** the haversine distance in km between each two named locations (one numpy pass).

**Proposed when a `sites.csv` (name, lat, lon) is in the Study:**
- the distance to the nearest site and which site it is, via `BallTree`, O(n log m);
- with a named radius, the count of sites within it.

**Proposed:** a grid cell of about 50 km as a category, target-encoded past 50 levels (27).

**Only when named:** location clusters, `KMeans` on the 3-D unit-sphere points, k up to 20,
fitted on Training.

**Out:**
- counting the dataset's own rows within a radius (rows x rows at a million, and it leaks
  later rows);
- geocoding, addresses, travel times, and anything else needing a network or a downloaded map.

❓ **Q25 - The views, and staying honest about place:**

➡️ **Views:**
- a hexbin of longitude by latitude, longitude scaled by the cosine of the mean latitude so
  distances look right, coloured by row count or the Target's mean, with no basemap;
- a binned line of the Target against distance to the nearest site.

**Privacy:** hexagons under 10 rows are left blank, so no home or single site shows, and no raw
coordinate goes in the Data packet or the Dashboard.

**Honesty:** where Validation rows sit within 1 km of Training rows for over half of them, the
Report warns that scores may flatter the models on new places. It suggests the Split's
`column` method with the grid cell (Q24) so whole cells are held out.

## Graduating from the fog

- **A claim's test and p-value (Q29):** Q5's detectable difference reads each claim's interval
  and judging level, so recording the test on `Claim` is ticketable with 36's build.
- **A category exposure's effect per level (Q13):** Q10's per-level factor effects need the
  same per-level estimate, so it can be ticketed beside 37 and shared with effects.
- **The 0.4 build map's slicing:** once these seven resolve, 0.4's tickets are all decided and
  its build map can be cut.
- **Joins the fog:** Cox in effects with the drawn graph's adjustment set (Q18), and making a
  design rather than analysing one (Q10), each for after 0.4.

<!-- Checked 2026-12-05 against statsmodels 0.14.6 (the floor): ttost_ind, ETSModel, STLForecast, SurvfuncRight(entry=), PHReg(entry=) and PHReg.fit(groups=) for clustered errors all exist. -->
