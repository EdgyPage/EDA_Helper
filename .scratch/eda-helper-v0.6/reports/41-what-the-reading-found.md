# 41: what the reading of the two Reports found

The explore and describe Reports of the example Study, made at 5544c988 (0.6.0), were checked before they went to the user. `report_checks` finds no
problem in either, none of 5,537 links is broken, and nothing is loaded from outside. The maintainer read both overviews; three readers read the other pages from
their text, all but the Evidence library, most of the log page and the drawn graphs. **None of what follows is mended in 0.6:** the user had said to stop once CI was green.

**Checked by the maintainer against the tables or the code, and true:**

- The weekly charts hold 62 weeks of 103, and 29 of their 61 moving ranges jump a gap, with no word of it. The limits rest on those ranges.
- No moving range is ever flagged: 21 points in describe's 14 charts are over their own limit.
- A model with tied chances gets calibration bands that split the ties by row order: the baseline has ten bands of one chance.
- "improved on the unbinned fit" in the Quantile bins Proposal gives no interval.
- Coefficients that couldn't be estimated are printed as 0.
- `already_combined` is True for late where order_value's combination holds the pair, on the page. The code's cause is a reader's account.

The rest are the readers' accounts, each to be checked first. Most of these parts are as 0.5 had them; which are new in 0.6 wasn't traced.

# The describe Report

Proofread of the describe Report (EDA Helper 0.6.0, `run-describe-orders-1`), worst first. Nothing was edited.

All files are in the packet. "Table" means a CSV in `study/practice/run-describe-orders-1/packet/table`.

**FAULTS**

1. **`describ-process_performance.txt`: 21 moving-range points above their limit are not flagged.**
   - The page says "A diamond marks a point beyond its limits" and "Its points are read against … rule 1, a point beyond its limits". Every moving-range row has an empty "flagged by" cell all the same.
   - Points over the upper limit, by column:
     - items 5 (e.g. 2025-01-13: 0.8993 against 0.7054)
     - order_value 4 (2024-12-30: 174.5 against 112.8)
     - order_value_log 5
     - distance_km, travel_minutes, fuel_cost, their three _log columns and distance_km_was_missing, 1 each
   - Seven of those columns are then told "No week of distance_km's 62 weeks lies outside its limits", and so on. That holds for the means chart only, and the sentence doesn't say so. Six of the seven break the moving-range limit in the same week, 2025-08-25 (distance_km: 3.329 against 2.85).
   - Wrong conclusion: yes. The reader would call these columns fully in control.

2. **`describ-process_performance.txt` and log rows 49-62 of `describ-how_this_run_decided.txt`: the 62 "weeks" are not consecutive, and nothing says so.**
   - Words: "items each week", "week by week", "how far the means move from week to week".
   - The chart spans 103 calendar weeks and shows 62. The missing weeks hold the Validation and Confirmation rows. 29 of the 61 moving ranges jump a gap (e.g. 2024-08-12 to 2024-09-16).
   - This changes the limits. My own calculation, using only ranges between adjacent weeks: items' mean range falls from 0.216 to 0.133, and flagged weeks rise from 27 to 38. order_value goes from 23 to 31, and late from 2 to 5.
   - Wrong conclusion: yes.

3. **`describ-eda.txt` line 574, repeated in `describ-research_opportunities.txt` and `describ-how_this_run_decided.txt`: an untrue reason for leaving out the log columns.**
   - Words: "a column prepare made by transforming another is left out, since it pairs as that column does".
   - That is true of Spearman's rho only. In `explore-eda.txt`, site with distance_km_log is eta 0.5831 (0.5747 to 0.5912); site with distance_km is 0.5085 (0.4989 to 0.5179). late with distance_km_log is 0.1171, against 0.1269 here for distance_km.
   - Wrong conclusion: yes. Describe says the site and distance link "isn't shown to be strong". By its own 0.5 rule, the log column's link is strong.

4. **`describ-process_performance.txt`: the page never answers its capability question.**
   - It asks "Is the process stable and capable of meeting its specifications?" under the heading "Weekly control charts and process capability". The overview marks the Topic "Completed".
   - There is no capability figure, and no sentence saying that none was made or why. There is also no summary answer on stability.
   - Wrong conclusion: possibly. "Completed" suggests capability was checked.

5. **`describ-process_performance.txt`: the two date-count columns are charted as if they were process measures.**
   - Words: "56 of order_date_days_since_first's 62 weeks lie outside their limits" and "55 of billing_date_days_since_first's…". Each week is called "Unusual against this process's own spread".
   - The first column is the chart's own time axis, so it rises by construction. The 111 "unusual" weeks mean nothing, and no note says so.
   - Wrong conclusion: yes.

6. **All pages: 8,612 Training rows went unread, and the Report never says so.**
   - `describ-overview.txt` says "a Describe run reads only the Training part". `describ-how_this_run_decided.txt` row 2 says "describe reads its Training rows".
   - Training has 29,399 rows (`explore-eda.txt`; the packet's `rows.csv` agrees). Describe read 20,787, which is 71%. "Eligible" is the only hint; no count or reason is given. The captions say "every row, no sample drawn" and "No row was left out".
   - Wrong conclusion: yes. The reader would take 20,787 for the whole Training part.

7. **`describ-how_this_run_decided.txt`: "The log holds no row that leaves out a model, a column, a dataset or rows."**
   - The packet's `run-log.csv` contradicts this. Row 38 lists 7 columns left out of the pairs. Row 45 lists 6 left out of the overlap measure, with reasons. Row 48 scored 19,665 of the 20,787 rows.
   - The same page says the log holds "which columns were left out".
   - Wrong conclusion: yes. The reader would think nothing was excluded.

8. **`describ-eda.txt`, "Columns that overlap": supplier is missing and the page doesn't say so.**
   - Words: "How much the number and category columns overlap" and "the other number and category columns".
   - supplier, distance_km_was_missing and late_was_missing are not in the VIF table. The reason for supplier ("more than 50 levels") is only in `run-log.csv`.
   - Wrong conclusion: possibly. The reader could assume supplier was checked and is clear.

9. **`describ-eda.txt` against `explore-eda.txt`, Gaussian graphical model: the same pairs have very different partial correlations.** Both fits use n = 20,237.

   | Pair | describe | explore |
   |---|---|---|
   | distance_km, travel_minutes | 0.6933 | 0.2313 |
   | distance_km, fuel_cost | 0.6525 | 0.2194 |
   | travel_minutes, fuel_cost | 0.06838 | 0.1247 |
   | items, order_value | 0.7049 | 0.6942 |

   - The likely cause is that explore also fits distance_km_log beside distance_km. Neither page warns that the figures depend on which columns are in the fit. Describe names its five columns only in the source line.
   - Wrong conclusion: yes, for anyone comparing the two Reports. The odder choice is explore's.

10. **`describ-population_structure.txt`, "Unusual rows": the list of rows isn't on the page.**
    - It says "The row numbers count from 1 in the Clean dataset" and cites table:unusual-rows, but no row number is shown. The page doesn't say the 197 numbers are in the packet's `unusual-rows.csv`.
    - Wrong conclusion: no. It is a dead end.

11. **`describ-eda.txt`, fit captions for items, distance_km, order_value and the logs of the last two: wrong row count.**
    - Words: "fitted to items by maximum likelihood, on n = 20,787 rows (every row…)".
    - The table's own n is 20,691 for items, 20,388 for distance_km and 20,726 for order_value. The rows with no value were not fitted. `explore-eda.txt` has the same slip.
    - Wrong conclusion: unlikely.

12. **`describ-how_this_run_ran.txt` and `describ-how_this_run_decided.txt`: drift is claimed but wasn't measured.**
    - Words: the step "Find unusual rows and measure drift", and the log "holds … what drift compared".
    - The overview says there was nothing to compare for drift, and the log has no drift row.
    - Wrong conclusion: slight. The reader may think drift was checked and none was found.

13. **`describ-eda.txt` against `explore-eda.txt`: site and late have two intervals for one estimate.**
    - Cramér's V 0.1174 is given as 0.1026 to 0.1314 here and 0.1029 to 0.1315 in explore, on the same 20,365 rows with seed 41 stated in both runs. Explore names a bootstrap; describe's page doesn't name its method for this pair.
    - Wrong conclusion: no.

14. **`describ-process_performance.txt`, every chart caption: the same file name is listed twice.**
    - Words: "control-chart-items.svg · control-chart-items.csv · control-chart-items.csv".
    - They are two different files, one in `packet/graph` and one in `packet/table`. As printed, it reads as a doubled entry.
    - Wrong conclusion: no.

**WHAT AGREED**
- The medians, quantiles, fits, level counts and pair estimates that describe shares with explore all match, apart from faults 9 and 13.
- The 30 listed pairs match `associations.csv` in order and value.
- The missing-value counts add up, and the step times sum to 100%.
- Every control-chart row matches its table. No week is missing against its table or doubled, and every mean outside its limits is listed.
- I found no `nan`, `None` or placeholder. The JSON on the research page is introduced as something to copy.

**WHAT I READ**
- **Whole:** `describ-eda`, `describ-overview`, `describ-how_this_run_decided`, `describ-how_this_run_ran`, `describ-research_opportunities`, `explore-eda`, `explore-data_quality`.
- **Whole but for the standard Notes footer:** `describ-data_quality` and `describ-population_structure`.
- **Only in part by eye:** `describ-process_performance`. I read the items section, the start of distance_km, and nearly all the prose of the other charts. I checked all its data rows and "Unusual against…" sentences by script against the 14 control-chart tables, not line by line.
- **Not checked:** the row-group and unusual-row-difference figures against their CSVs, and the drawn graphs, since I had only the text.

# Explore's model pages

I read all four files whole: explore-model_selection.txt (in four parts), explore-model_evaluation.txt, explore-feature_engineering.txt and explore-diagnostics.txt. I checked selected numbers against the packet's tables, not every table. I also looked at the saved baseline model and some Toolbox source, to confirm causes. I edited nothing.

I found no `nan`, `None`, placeholder or missing table row. "Misleads" says whether the fault could make a person draw a wrong conclusion. Line numbers are those of the text files.

**1. Calibration bands split rows that all have the same prediction.**
- **Where:** model_selection lines 1400-1412 (baseline) and 1439-1451 (shallow_tree (full)); the shallow_tree (with interactions) and (searched 1) tables are affected too. In diagnostics it is the winner-predictions-late data, lines 612-621 and 672-701.
- **Words:** the caption says "Each band of predicted chances against the share of yes in it". The baseline has ten bands, all 0.1939 to 0.1939, with actual shares from 0.09614 to 0.3095. Shallow_tree (full) bands 1 and 2 are both exactly 0.09363, with actual shares 0.09144 and 0.1758.
- **Why:** the rows are cut into ten equal groups by a stable sort (`suite_models.py` lines 3540-3542). Tied rows therefore fall into bands by their order in the data, not by prediction. The baseline has only one real band.
- **Misleads:** yes. It looks as if the models are badly calibrated, or as if the baseline separates rows.

**2. The Quantile bins Proposals say "improved" where the paired interval includes 0.**
- **Where:** feature_engineering lines 29, 44, 131 and 137, repeated at 212, 222, 236 and 240.
- **Words:** "Adding 2 bins beside the original Predictor improved on the unbinned fit".
- **Why:** the feature-check tables give these results:

| Target, Predictor | Unbinned score | Binned score | Improvement interval |
|---|---|---|---|
| order_value, items (2 bins) | 59.574 | 59.474 | −0.239 to 0.548 |
| order_value, fuel_cost (2 bins) | 59.574 | 59.539 | −0.225 to 0.225 |
| late, items (3 bins) | AUC 0.66537 | AUC 0.66545 | −0.00035 to 0.00048 |
| late, distance_km_log (3 bins) | AUC 0.66537 | AUC 0.66597 | −0.00076 to 0.00184 |

  The page gives neither the size nor the interval. The spline Proposal beside them does say its interval is above zero, so the omission is easy to miss.
- **Misleads:** yes. All four read as shown gains.

**3. Two models said to be fitted with interactions never appear, and no reason is given.**
- **Where:** feature_engineering line 52 and model_selection line 1721.
- **Words:** "Gradient boosting, the size-capped random forest and Quantile regression at the median were fitted with the interactions you accepted".
- **Why:** only quantile_median (with interactions) is in the scores, the leaderboard ("24 compared models") and the error table. The code keeps an interaction fit only if it outranks the plain fit (`_kept_interaction_fits`), so the other two were tried and dropped. None of these four pages says so. The only hint is the words "each kept model with interactions".
- **Misleads:** yes. The useful result, that interactions did not help the two best model kinds here, is hidden. A reader may also think rows are missing.

**4. The winner-predictions data shows grid centres as if they were predictions.**
- **Where:** diagnostics lines 50-593 and the note at 595.
- **Words:** "baseline (full) | 80.52 | 214.5 | 3,580", under "Each dot maps predicted against actual".
- **Why:** the saved baseline predicts 174.54, not 214.5. Both columns are centres of cells about 134 wide, and the cells differ by panel (80.52, 69.43, 70.45, 63.77). Neither the caption nor "How we know" mentions rounding or cells.
- **Misleads:** yes. The baseline's prediction reads 40 too high, and the actual values look like only a few distinct numbers.

**5. The smallest-list tables contradict the leaderboard on each model's best fit.**
- **Where:** model_selection line 233 (quantile_median) and line 1269 (logit), with captions at 228 and 1267.
- **Words:** the best list is "the one its fit with the smallest Validation loss reads".
- **Why:** quantile_median's best loss is given as 51.12, but its with-interactions fit scores 50.38 (line 194). Logit's best is given as mutual_information at −0.6663, but its with-interactions fit has AUC 0.6664 and reads the full list (line 1247). Interaction fits seem to be left out, and the caption does not say so.
- **Misleads:** yes for logit, where the best list named is the wrong one, though by a tiny margin. For quantile_median only the loss is wrong.

**6. Coefficients that could not be estimated are printed as 0.**
- **Where:** all the coefficient tables in model_selection, for example lines 280-285, and the elastic net interval tables, lines 966-968.
- **Words:** "site_frequency | 0 | | | |", under "Each term's coefficient with its standard error, p-value and 95% interval".
- **Why:** diagnostics says the fit "could not estimate separate coefficients" for these terms. The coefficient tables give no such note. In the elastic net interval tables, "terms elastic net kept" also show 0.
- **Misleads:** yes. A 0 reads as "no effect".

**7. The record calls reliance "uncertain" for Predictors the model cannot be using.**
- **Where:** model_selection, the order_value Predictor record, many rows from 1627 to 1662.
- **Words:** "Whether ols (pruned) relied on it for the whole Target is uncertain: the fall ... was 0 (95% interval above −0.001 to below 0.001), and the interval holds 0", for site_frequency.
- **Why:** that coefficient is exactly 0. For the same column and the same situation, quantile_median gets "read it but didn't rely on it ... (95% interval 0 to 0)". The difference looks like floating-point noise around 0; I did not trace it in the code.
- **Misleads:** mildly. It suggests doubt where there is none, and the two wordings contradict each other.

**8. "already_combined: True" for late describes an order_value combination.**
- **Where:** model_selection lines 1278 and 1284.
- **Words:** "order_date_week_of_year | order_date_weekend | True".
- **Why:** the only saved combination of that pair has `target: order_value`. Late's with-interactions models read three ratios and not this product (lines 1202-1204). The check compares column pairs and ignores the Target (`_combination_artifacts`).
- **Misleads:** yes. A reader would skip a pair that late's models have not tried.

**9. "No comparison added or removed it" is untrue as worded.**
- **Where:** model_selection, for example lines 1627-1630, 1632, 1634-1652 and 1693-1695.
- **Words:** "Its contribution beyond the other Predictors was unavailable: no comparison added or removed it."
- **Why:** the predictors stage on the same page scores lists that do leave these columns out. The stability list, for example, is only items and order_date_month (line 1092), so it drops site, channel and priority. What is true is that no paired gain was worked out for those lists.
- **Misleads:** mildly. It hides evidence the page already shows.

**10. The elastic net coefficient captions promise columns that are empty.**
- **Where:** model_selection lines 541 and 816.
- **Words:** "Each term's coefficient with its standard error, p-value and 95% interval".
- **Why:** every one of those cells is blank. The reason is given only in diagnostics (line 21).
- **Misleads:** no, but the tables look broken.

**11. Tiny losses are worded so that they read as gains, and the grammar breaks.**
- **Where:** feature_engineering lines 149-187, 190, 193 and 196, and model_selection line 1550.
- **Words:** "The Validation gain in weighted log loss ... was above −0.001"; "95% interval −0.001478 to above −0.001"; "lowered weighted log loss by below 0.001"; "was below 0.001 lower".
- **Why:** "above −0.001" here means a small loss, between −0.001 and 0. In plain English it also covers any gain. The meaning is explained only on other pages, and only for permutation importance.
- **Misleads:** yes for the "above −0.001" rows. A Green Belt could miss that the model got slightly worse.

**12. The count of late's Predictors does not follow its own stated rule.**
- **Where:** model_selection lines 1244-1251, against line 1723.
- **Words:** predictor_count counts "a missing indicator as the Predictor it marks".
- **Why:** the 24 listed Predictors (lines 1152-1175) include distance_km_log_was_missing as its own entry. By the rule the count would be 23, but the leaderboard says 24.
- **Misleads:** no.

**13. The baseline's skill against itself is shown as "above −0.001", with interval 0 to 0.**
- **Where:** model_selection lines 172 and 183.
- **Why:** the stored value is −4.4e-16, which is rounding noise. The cell should read 0. As printed, the estimate seems to lie outside its own interval.
- **Misleads:** no, but it looks like an error.

**14. The pages say missing values were filled in columns where none were.**
- **Where:** model_selection lines 132, 170, 1208 and 1230, and the feature_engineering tables at lines 17, 22, 117-118 and 123-124.
- **Words:** "Where channel and items_quantile_bins were missing, a fill ... gave a value".
- **Why:** the fills tables show 0 rows filled for items_quantile_bins and for distance_km_log_quantile_bins. The "Levels pooled" tables likewise list only "(missing)" levels with 0 Training rows, so they report pooling that touched no Training row.
- **Misleads:** slightly.

**15. Grammar and spacing slips.** None of these misleads.
- model_evaluation lines 41, 148, 255 and 362: "the rows whose gradient_boosting (searched 1)'s errors falls in its bin". It should be "rows whose error from ... falls".
- model_evaluation lines 555, 564, 742 and 751: "20,237 complete rows.Eligible Training sizes were 12,500 rows" (19,879 for late). A space is missing, and the plural is used for one size.
- diagnostics lines 48 and 607: "on the with interactions Predictors". model_selection lines 81 and 1176: "The with interactions models read".
- model_selection line 239: "For order_value, Other models did as well". The capital O is wrong.

# Explore's other pages

Proofread of the 0.6.0 explore Report pages. I edited nothing. I found 14 faults, worst first. "Table" means a CSV in the packet's `table` folder. All page files are in the packet.

**Could lead a reader to a wrong conclusion**

1. **`explore-how_this_run_decided.txt`, "What was left out, by whom and why", Columns.** "distance_km and fuel_cost, Target order_value, Proposal prune:… proposal accepted, by the person".
   - They weren't left out of the run. The same page's life of the winner, order_value-gradient_boosting-searched-1, says "Reads: … distance_km, travel_minutes, fuel_cost …".
   - Accepting the Proposal only made the "pruned" list. Nothing in the entry says so.
   - Wrong conclusion: yes. A reader would think the chosen model doesn't use these two columns.

2. **`explore-process_performance.txt`, order_value.** "23 of order_value's 62 weeks lie outside their limits".
   - That counts only the value panel. `control-chart-order_value.csv` has four moving-range points above their 112.8 limit: 2024-12-30 (174.5), 2025-09-15 (120.0), 2025-11-03 (122.4) and 2025-12-08 (167.2).
   - The first three weeks aren't among the 23, and no sentence mentions any moving-range breach.
   - The page's own table shows 2025-12-08 at 167.2 against 112.8 with "flagged by" empty. Yet the caption says a diamond marks a point beyond its limits, and the rule given is "a point beyond its limits".
   - Wrong conclusion: yes. A Green Belt reads both panels of an I-MR chart.

3. **`explore-segments_and_leads.txt`, best model of late.** "site = south and order_date in 2024-11 looks the worst of 55 ranked Segments … its gap scored there [Confirmation] … is the fairer size".
   - Confirmation never scored that Segment. It re-scored site = **north**, 2024-11, the worst in the winner's own table (`segments-late-gradient_boosting-searched-1.csv`: AUC 0.502, against 0.524 for south).
   - `explore-confirmation.txt` says "the worst-looking Segment" was re-formed there, without naming it or saying it differs. It had 84 rows, so it wasn't ranked.
   - So the two pages use "worst" for different Segments.
   - Wrong conclusion: yes. The reader is sent to a check that doesn't exist.

4. **`explore-eda.txt`, How we know, both Targets.** "20,787 eligible Training rows: the Training rows Prepare's check didn't leave out."
   - Untrue. `explore-data_quality.txt` says Prepare "left out 0 rows". The 8,612 missing Training rows were left out by the **Split**, as the log page and this page's own number-columns graph note say.
   - Wrong conclusion: yes. It reads as 8,612 rows failing a quality check. The sentence comes from `eda_helper/report_explore_read.py`, line 80.

5. **`explore-segments_and_leads.txt`, the 125 "few rows" lines.** "4 ≤ items ≤ 11 (few rows: could only detect 22.04 or more)".
   - This Segment has 2,847 of the 9,726 Validation rows. "site in {west, east, south, north, central} and 3.5 < items ≤ 5.5" has 2,009 and is marked too, while the similar one with 2,091 rows isn't.
   - The mark is really about how wide the error's interval is, not about few rows.
   - Wrong conclusion: yes. A reader may dismiss the best-supported Segments.

6. **`explore-confirmation.txt`, "Calibration of baseline (full)".** Ten "bands of predicted chances", all 0.1939 to 0.1939, with actual shares from 0.1319 to 0.3508.
   - One predicted chance can't make ten bands. The rows are tied, so how they fall into bands is arbitrary, and the spread in actual share isn't calibration.
   - The same happens in shallow_tree (full) bands 4 and 5, and shallow_tree (with interactions) bands 4 and 5.
   - Wrong conclusion: yes, about how calibration varies. The overall calibration figures aren't affected.

7. **`explore-eda.txt`, condition indices of order_value.** The caption says "over 30, one Predictor is nearly a weighted sum of others". The 34.43 row says near-dependency **False**.
   - The code also needs two coefficients with over half their variance on that row (`eda_helper/collinearity.py`, lines 57–60). The caption leaves that out.
   - Wrong conclusion: possibly. The table contradicts its caption.

8. **`explore-eda.txt`, partial correlations by number column.** The fit holds both distance_km and distance_km_log, on a rank scale where they carry the same information.
   - Their arcs come out as identical pairs: 0.2313 and 0.2313 with travel_minutes, 0.2194 and 0.2194 with fuel_cost. Each link is split between the two copies, and nothing says so.
   - Wrong conclusion: possibly. Distance and travel time look weakly tied (0.23), while their Pearson r on the same page is 0.99.

9. **`explore-process_performance.txt`, both headings and the page's question.** "Training control charts and **capability**"; "Is the process stable and **capable of meeting its specifications**?"
   - The page has no capability result, and doesn't say that none was made or why.
   - Wrong conclusion: possibly. The question looks answered, and the overview marks the topic "Completed".

**Unlikely to mislead, but wrong**

10. **`explore-eda.txt`, every "Distributions fitted to…" caption for a column with missing values.** "on n = 20,787 rows (every row…)".
    - The table's own n is 20,726 for order_value, 20,691 for items and 20,388 for distance_km.
    - The order_value effect-size graph's source line likewise says "drawn from 20,726 rows; none left out", while the control chart says 61 were left out for the same column.

11. **`explore-how_this_run_ran.txt`, "Inside the steps".** "Each Target a step ran for, and each part inside it".
    - The model step, 19 of the 22 minutes, has no line for either Target. Its listed parts add up to about 4 minutes of its 1,163 seconds.
    - Nothing says where the other 15 or so minutes went.

12. **`explore-confirmation.txt`, late's chosen models (caption, and again at the foot).** "the models picked on the Validation part, **beside the baseline**. The models picked are … **and baseline (full)**".
    - The baseline is called both a picked model and the thing beside them. It also gets its own "Checked on Confirmation" claim, with skill 0 against itself. order_value's caption doesn't do this.

13. **`explore-data_stability.txt`, PSI by year.** The years are printed as "2024.0" and "2025.0".

14. **`explore-process_performance.txt`, first sentence of both sections.** "on the i_mr chart" is a raw code name. The rest of the page says "Individuals and moving range".

**What agreed**
- The Confirmation scores match across the overview, Confirmation and log pages.
- These also add up: the row counts by site, the Split's rows, the unusual rows (202 + 92 + 113 = 407), the coverage warnings (6 of 54), the 23 listed weeks and the step times.
- The adjusted p-values I spot-checked on Confirmation are right.
- I found no `nan`, `None` or placeholder in the pages' prose.

**What I read**
- **Whole:** confirmation, segments_and_leads, eda, data_quality, data_stability, process_performance, hypothesis_testing and how_this_run_ran. I also read overview, only to check against.
- **In part:** how_this_run_decided. I read the opening, the models picked, what was left out, about the first 95 log rows (long ones cut short), and the lives of order_value-gradient_boosting-searched-1 and late-logit-full (their long score lines cut short). I also read parts of a few withdrawn models' lives.
- **Not read:** diagnostics, feature_engineering, library, model_evaluation and model_selection. I only searched them for a few words.
- I worked from extracted text, so I can't say how the graphs look, including whether the moving-range points in item 2 carry a diamond.
