# Runtime profile 2026-12-20-ea4efa2.json

wide synthetic orders and staffing (every model named, a Target of each type, additions accepted). Measured 2026-12-20T22:09:56+00:00 with Toolbox EDA Helper 0.4.0 and Python 3.13.16. Reported Git revision ea4efa23c5a14cd21bd845c57ac8361d56971a19. Local changes are unknown.

Raw order counts 2,504, 5,010, 9,941, each 40 columns wide.

## Workflows against each other

Each Workflow's runs, Reports included, one after another at each Raw order count, and how many times their seconds grew between counts.

| Workflow | seconds at 2,504 rows | seconds at 5,010 rows | seconds at 9,941 rows | 2,504 to 5,010 | 5,010 to 9,941 |
|---|---|---|---|---|---|
| prepare | 20 | 28 | 57 | 1.4× | 2.08× |
| explore | 3,616 | 7,159 | 11,122 | 1.98× | 1.55× |
| effects | 7.2 | 15 | 11 | 2.06× | 0.73× |
| periods | 240 | 223 | 171 | 0.93× | 0.77× |
| describe | 58 | 76 | 124 | 1.31× | 1.64× |
| experiment | 5.6 | 12 | 9 | 2.18× | 0.74× |
| forecast | 103 | 109 | 85 | 1.06× | 0.78× |
| serial sweep | 4,049 | 7,621 | 11,580 | 1.88× | 1.52× |

Where each run's seconds went: analysis is its steps' seconds (its Run summary), Report its Reports' graphs, assembly and verification, and other the rest: the Run file, Proposals, Decisions, Checkpoints and the Dashboard. A sitting is one call of `go`.

| rows | run | seconds | analysis | Report | other | each sitting |
|---|---|---|---|---|---|---|
| 2,504 | prepare-orders | 15 | 7.8 | 2.1 | 5.3 | 2.7, 1, 2.2, 2.3, 6.6 |
| 2,504 | prepare-staffing | 4.5 | 1 | 1.1 | 2.4 | 0.6, 0.3, 0.5, 0.6, 2.4 |
| 2,504 | describe | 58 | 49 | 5 | 4.2 | 58 |
| 2,504 | explore | 3,616 | 6,213 | 43 | −2,640 | 1.1, 37, 616, 2,962 |
| 2,504 | periods | 240 | 384 | 6 | −151 | 0.7, 218, 21 |
| 2,504 | effects | 7.2 | 3.5 | 2 | 1.7 | 1, 6.1 |
| 2,504 | experiment | 5.6 | 2.4 | 2.2 | 1 | 5.6 |
| 2,504 | forecast | 103 | 199 | 2 | −97 | 103 |
| 5,010 | prepare-orders | 22 | 14 | 2.3 | 5.8 | 4.8, 1.1, 3.6, 3.4, 8.6 |
| 5,010 | prepare-staffing | 5.5 | 2.1 | 1.2 | 2.2 | 1.1, 0.3, 0.7, 0.7, 2.5 |
| 5,010 | describe | 76 | 65 | 6.1 | 5 | 76 |
| 5,010 | explore | 7,159 | 12,120 | 76 | −5,037 | 1, 55, 1,140, 5,962 |
| 5,010 | periods | 223 | 302 | 11 | −90 | 1.7, 221 |
| 5,010 | effects | 15 | 8 | 3.1 | 3.7 | 2.1, 13 |
| 5,010 | experiment | 12 | 6.2 | 4.1 | 2 | 12 |
| 5,010 | forecast | 109 | 203 | 3.2 | −98 | 109 |
| 9,941 | prepare-orders | 47 | 32 | 3.8 | 11 | 8.8, 2.4, 9.2, 7.2, 18 |
| 9,941 | prepare-staffing | 11 | 4.4 | 1.7 | 4.4 | 2.3, 0.6, 1.3, 1.4, 4.6 |
| 9,941 | describe | 124 | 104 | 11 | 10 | 124 |
| 9,941 | explore | 11,122 | 16,490 | 50 | −5,418 | 4, 79, 3,744, 7,294 |
| 9,941 | periods | 171 | 234 | 7.9 | −71 | 1.2, 169 |
| 9,941 | effects | 11 | 6.2 | 2.2 | 2.5 | 1.6, 9.2 |
| 9,941 | experiment | 9 | 4.3 | 3 | 1.7 | 9 |
| 9,941 | forecast | 85 | 160 | 2.6 | −77 | 85 |

## Steps within each Workflow

Each step's seconds, its pieces and the Workflow's runs added up.

### prepare

| step | seconds at 2,504 rows | seconds at 5,010 rows | seconds at 9,941 rows | 2,504 to 5,010 | 5,010 to 9,941 |
|---|---|---|---|---|---|
| raw_data_profile | 3 | 5.6 | 10 | 1.87× | 1.87× |
| cleaning_scripts | 0 | 0 | 0 |  |  |
| type_proposals | 0 | 0 | 0 | 1.29× | 2.18× |
| column_proposals | 0 | 0 | 0.1 | 1.19× | 2.07× |
| data_quality | 1.5 | 1.4 | 3.2 | 0.91× | 2.38× |
| transform_proposals | 3.6 | 7.7 | 19 | 2.16× | 2.53× |
| split_proposal | 0.3 | 0.5 | 1.1 | 1.54× | 2.11× |
| clean_dataset_export | 0.4 | 0.8 | 1.8 | 1.93× | 2.19× |

### explore

| step | seconds at 2,504 rows | seconds at 5,010 rows | seconds at 9,941 rows | 2,504 to 5,010 | 5,010 to 9,941 |
|---|---|---|---|---|---|
| run_plan_proposal | 0.9 | 0.8 | 3.1 | 0.9× | 4.08× |
| clean_dataset_and_objective | 2.3 | 2.5 | 4.8 | 1.11× | 1.9× |
| distributions | 1.8 | 1.7 | 5.1 | 0.91× | 3.08× |
| unusual_rows_and_drift | 5.6 | 5.9 | 12 | 1.05× | 2.04× |
| predictors_against_targets | 25 | 42 | 52 | 1.67× | 1.24× |
| collinearity_and_pruning | 0.3 | 0.4 | 0.6 | 1.28× | 1.34× |
| models | 1,465 | 3,351 | 9,003 | 2.29× | 2.69× |
| segments_and_leads | 4,417 | 8,040 | 6,738 | 1.82× | 0.84× |
| confirmation | 295 | 676 | 672 | 2.29× | 0.99× |

### effects

| step | seconds at 2,504 rows | seconds at 5,010 rows | seconds at 9,941 rows | 2,504 to 5,010 | 5,010 to 9,941 |
|---|---|---|---|---|---|
| run_plan_proposal | 0.8 | 1.7 | 1.2 | 2.1× | 0.69× |
| graphs_and_units | 0.2 | 0.6 | 0.5 | 2.56× | 0.87× |
| graph_checks | 0.3 | 0.6 | 0.5 | 2.39× | 0.79× |
| graph_search | 0.4 | 1.1 | 0.7 | 2.46× | 0.68× |
| adjustment_sets | 0 | 0 | 0 | 3.17× | 0.74× |
| node_effects | 1.2 | 2.6 | 2.2 | 2.19× | 0.83× |
| robustness | 0 | 0 | 0 | 1.67× | 0.9× |
| confirmation | 0.6 | 1.4 | 1.1 | 2.35× | 0.8× |

### periods

| step | seconds at 2,504 rows | seconds at 5,010 rows | seconds at 9,941 rows | 2,504 to 5,010 | 5,010 to 9,941 |
|---|---|---|---|---|---|
| run_plan_proposal | 0.5 | 1.1 | 0.9 | 2.18× | 0.84× |
| dated_clean_dataset | 15 | 23 | 18 | 1.56× | 0.79× |
| weekly_distances | 15 | 26 | 20 | 1.73× | 0.75× |
| found_periods | 14 | 24 | 18 | 1.7× | 0.77× |
| held_out_tests | 317 | 209 | 162 | 0.66× | 0.78× |
| period_column_proposal | 23 | 18 | 14 | 0.81× | 0.76× |

### describe

| step | seconds at 2,504 rows | seconds at 5,010 rows | seconds at 9,941 rows | 2,504 to 5,010 | 5,010 to 9,941 |
|---|---|---|---|---|---|
| distributions | 3.3 | 4.3 | 8.5 | 1.3× | 1.96× |
| missingness | 0.6 | 0.7 | 1.4 | 1.16× | 2.08× |
| associations | 27 | 42 | 68 | 1.56× | 1.63× |
| collinearity | 0.7 | 1 | 2 | 1.39× | 1.99× |
| row_groups | 0.6 | 0.6 | 1.1 | 0.95× | 1.79× |
| unusual_rows_and_drift | 14 | 15 | 19 | 1.05× | 1.31× |
| weekly_charts | 2.5 | 1.3 | 2.9 | 0.53× | 2.2× |

### experiment

| step | seconds at 2,504 rows | seconds at 5,010 rows | seconds at 9,941 rows | 2,504 to 5,010 | 5,010 to 9,941 |
|---|---|---|---|---|---|
| experiment_design | 0.3 | 1 | 0.6 | 2.95× | 0.57× |
| experiment_checks | 0.3 | 0.8 | 0.6 | 2.46× | 0.78× |
| experiment_effects | 0.7 | 2.4 | 1.6 | 3.27× | 0.68× |
| best_levels | 1 | 2.1 | 1.6 | 2.01× | 0.75× |

### forecast

| step | seconds at 2,504 rows | seconds at 5,010 rows | seconds at 9,941 rows | 2,504 to 5,010 | 5,010 to 9,941 |
|---|---|---|---|---|---|
| dated_clean_dataset | 0.3 | 0.8 | 0.7 | 2.24× | 0.92× |
| weekly_series | 0.4 | 1.1 | 0.7 | 2.65× | 0.65× |
| forecasts | 198 | 202 | 158 | 1.02× | 0.79× |

## Models within explore

Timed around each model's fit and predict wherever a step calls them, the search's fits included, and around the time-to-event fits and scores and the search as a whole. The search's total holds the fits it made, so the rows overlap and don't add up to the step.

| step | what | model | Target | Target type | calls at 9,941 rows | seconds at 2,504 rows | seconds at 5,010 rows | seconds at 9,941 rows | 2,504 to 5,010 | 5,010 to 9,941 |
|---|---|---|---|---|---|---|---|---|---|---|
| models | search |  | channel | categorical | 2 | 63 | 178 | 563 | 2.81× | 3.16× |
| models | fit | approximate_kernel_svm | channel | categorical | 10 | 8.1 | 15 | 528 | 1.82× | 35.72× |
| models | search |  | priority | ordinal | 2 | 73 | 186 | 465 | 2.54× | 2.5× |
| models | fit | approximate_kernel_svm | priority | ordinal | 8 | 12 | 33 | 317 | 2.73× | 9.69× |
| models | fit | gradient_boosting | channel | categorical | 15 | 51 | 148 | 197 | 2.92× | 1.33× |
| models | fit | gradient_boosting | priority | ordinal | 15 | 57 | 147 | 193 | 2.6× | 1.31× |
| models | search |  | items | integer | 2 | 43 | 109 | 193 | 2.56× | 1.77× |
| models | search |  | order_value | numeric | 2 | 52 | 78 | 175 | 1.51× | 2.25× |
| models | search |  | late | boolean | 2 | 41 | 82 | 146 | 1.97× | 1.78× |
| models | fit | gradient_boosting | order_value | numeric | 20 | 40 | 60 | 120 | 1.52× | 1.99× |
| models | predict | gradient_boosting | late | boolean | 691 | 8.1 | 30 | 97 | 3.71× | 3.26× |
| models | fit | gradient_boosting | items | integer | 22 | 29 | 68 | 90 | 2.32× | 1.33× |
| models | fit | gradient_boosting | late | boolean | 16 | 19 | 50 | 78 | 2.64× | 1.55× |
| confirmation | fit | approximate_kernel_svm | channel | categorical | 2 | 3.8 | 15 | 66 | 4.05× | 4.25× |
| models | predict | gradient_boosting | order_value | numeric | 589 | 7.5 | 24 | 65 | 3.16× | 2.77× |
| models | predict | knn | late | boolean | 481 | 4.3 | 12 | 60 | 2.83× | 4.99× |
| models | predict | gradient_boosting | channel | categorical | 217 | 11 | 28 | 59 | 2.66× | 2.09× |
| models | predict | knn | order_value | numeric | 441 | 3.9 | 10 | 50 | 2.66× | 4.81× |
| models | predict | gradient_boosting | priority | ordinal | 172 | 8.4 | 21 | 44 | 2.56× | 2.05× |
| confirmation | fit | approximate_kernel_svm | priority | ordinal | 2 | 8.6 | 33 | 44 | 3.78× | 1.33× |
| segments_and_leads | fit | approximate_kernel_svm | channel | categorical | 2 | 3.5 | 15 | 43 | 4.44× | 2.77× |
| models | fit | approximate_kernel_svm | items | integer | 10 | 1.5 | 5.9 | 40 | 4.04× | 6.77× |
| models | fit | random_forest | priority | ordinal | 10 | 14 | 28 | 37 | 2.06× | 1.31× |
| models | fit | random_forest | channel | categorical | 10 | 13 | 27 | 35 | 2.03× | 1.28× |
| models | predict | random_forest | late | boolean | 483 | 8.5 | 18 | 34 | 2.17× | 1.83× |
| models | fit | random_forest | order_value | numeric | 12 | 12 | 15 | 32 | 1.25× | 2.1× |
| models | fit | approximate_kernel_svm | late | boolean | 7 | 5.7 | 4.5 | 29 | 0.79× | 6.49× |
| models | predict | approximate_kernel_svm | late | boolean | 481 | 3.9 | 9.2 | 29 | 2.38× | 3.14× |
| models | predict | knn | channel | categorical | 211 | 3.1 | 14 | 28 | 4.53× | 2.03× |
| segments_and_leads | fit | approximate_kernel_svm | priority | ordinal | 2 | 9.1 | 17 | 28 | 1.86× | 1.65× |
| models | predict | random_forest | order_value | numeric | 583 | 8.3 | 14 | 28 | 1.72× | 1.95× |
| models | fit | random_forest | items | integer | 11 | 7.4 | 15 | 26 | 2.06× | 1.68× |
| models | fit | random_forest | late | boolean | 9 | 16 | 35 | 23 | 2.24× | 0.64× |
| models | predict | approximate_kernel_svm | order_value | numeric | 374 | 4.5 | 10 | 21 | 2.34× | 2.05× |
| models | predict | knn | priority | ordinal | 166 | 2.3 | 9.4 | 21 | 4.16× | 2.24× |
| models | predict | knn | items | integer | 201 | 1.2 | 8.6 | 20 | 7.17× | 2.33× |
| models | fit | ordered_logit | priority | ordinal | 24 | 2.9 | 9.1 | 19 | 3.13× | 2.06× |
| models | predict | random_forest | channel | categorical | 213 | 4.7 | 14 | 19 | 2.96× | 1.34× |
| models | predict | gradient_boosting | items | integer | 237 | 3.4 | 7.6 | 18 | 2.27× | 2.33× |
| models | predict | approximate_kernel_svm | channel | categorical | 211 | 1.2 | 9.9 | 16 | 7.94× | 1.61× |
| models | predict | random_forest | priority | ordinal | 168 | 4.4 | 10 | 16 | 2.3× | 1.56× |
| segments_and_leads | fit | random_forest | late | boolean | 2 | 9.8 | 13 | 14 | 1.32× | 1.09× |
| models | predict | approximate_kernel_svm | priority | ordinal | 166 | 2.6 | 4.2 | 14 | 1.61× | 3.24× |
| confirmation | fit | gradient_boosting | channel | categorical | 2 | 6.2 | 17 | 13 | 2.81× | 0.73× |
| segments_and_leads | fit | random_forest | order_value | numeric | 3 | 3 | 10 | 13 | 3.32× | 1.26× |
| confirmation | fit | gradient_boosting | priority | ordinal | 2 | 7.9 | 11 | 12 | 1.44× | 1.07× |
| confirmation | fit | random_forest | channel | categorical | 2 | 9.2 | 12 | 12 | 1.29× | 1× |
| models | predict | random_forest | items | integer | 221 | 4.2 | 5.9 | 12 | 1.43× | 2× |
| confirmation | fit | random_forest | late | boolean | 2 | 8.4 | 18 | 11 | 2.19× | 0.59× |
| confirmation | fit | random_forest | priority | ordinal | 2 | 11 | 11 | 11 | 1.03× | 0.99× |
| confirmation | fit | random_forest | order_value | numeric | 3 | 6.3 | 13 | 11 | 2.05× | 0.82× |
| segments_and_leads | fit | random_forest | channel | categorical | 2 | 8.6 | 15 | 10 | 1.71× | 0.71× |
| segments_and_leads | fit | gradient_boosting | channel | categorical | 2 | 6.1 | 15 | 10 | 2.41× | 0.7× |
| segments_and_leads | fit | gradient_boosting | order_value | numeric | 3 | 2.3 | 11 | 10 | 4.8× | 0.94× |
| segments_and_leads | fit | gradient_boosting | priority | ordinal | 2 | 7.6 | 27 | 10 | 3.48× | 0.39× |
| models | predict | approximate_kernel_svm | items | integer | 192 | 1.8 | 4.9 | 10 | 2.8× | 2.06× |
| segments_and_leads | fit | random_forest | priority | ordinal | 2 | 10 | 16 | 9.3 | 1.63× | 0.57× |
| models | score | cox |  | time_to_event | 2 | 0.7 | 3.9 | 9.1 | 5.74× | 2.33× |
| confirmation | fit | gradient_boosting | order_value | numeric | 3 | 4.9 | 13 | 8.1 | 2.65× | 0.63× |
| segments_and_leads | fit | random_forest | items | integer | 2 | 2.1 | 5 | 7.7 | 2.36× | 1.54× |
| models | fit | elastic_net | order_value | numeric | 8 | 3.1 | 4.6 | 7.5 | 1.46× | 1.63× |
| confirmation | fit | random_forest | items | integer | 2 | 2.4 | 5.5 | 6.7 | 2.3× | 1.21× |
| models | predict | linear_svm | late | boolean | 578 | 1.2 | 4.1 | 6.6 | 3.5× | 1.61× |
| segments_and_leads | fit | approximate_kernel_svm | items | integer | 2 | 0.6 | 4.5 | 5.9 | 7.07× | 1.32× |
| segments_and_leads | fit | gradient_boosting | late | boolean | 2 | 3.3 | 5.1 | 5.5 | 1.51× | 1.1× |
| models | fit | quantile_median | items | integer | 6 | 0.5 | 1.3 | 5.4 | 2.43× | 4.05× |
| models | fit | approximate_kernel_svm | order_value | numeric | 6 | 1 | 2.3 | 5.3 | 2.39× | 2.28× |
| unusual_rows_and_drift | fit | gradient_boosting | _source_part | boolean | 2 | 2.3 | 2.4 | 5.3 | 1.04× | 2.16× |
| models | fit | quantile_median | order_value | numeric | 4 | 2.8 | 2.1 | 5.2 | 0.73× | 2.51× |
| segments_and_leads | fit | gradient_boosting | items | integer | 2 | 1.1 | 3.9 | 4.5 | 3.44× | 1.16× |
| confirmation | fit | gradient_boosting | late | boolean | 2 | 2.4 | 5.5 | 4.1 | 2.32× | 0.74× |
| confirmation | fit | approximate_kernel_svm | items | integer | 2 | 0.8 | 5.2 | 4 | 6.58× | 0.77× |
| models | fit | quantile_p90 | order_value | numeric | 4 | 0.9 | 0.8 | 4 | 0.97× | 4.82× |
| segments_and_leads | fit | approximate_kernel_svm | late | boolean | 2 | 2.8 | 4.1 | 3.9 | 1.5× | 0.95× |
| confirmation | fit | gradient_boosting | items | integer | 2 | 1.4 | 5.3 | 3.5 | 3.67× | 0.67× |
| models | fit | ols | order_value | numeric | 56 | 0.8 | 1 | 3 | 1.18× | 3.1× |
| models | fit | logit | late | boolean | 39 | 0.5 | 1.2 | 3 | 2.54× | 2.38× |
| models | predict | linear_svm | channel | categorical | 211 | 0.5 | 3.5 | 2.8 | 7.3× | 0.82× |
| models | fit | cox |  | time_to_event | 2 | 0.5 | 1.8 | 2.8 | 3.49× | 1.58× |
| confirmation | fit | approximate_kernel_svm | late | boolean | 2 | 2.7 | 5.9 | 2.8 | 2.18× | 0.46× |
| models | predict | linear_svm | priority | ordinal | 166 | 0.8 | 1.3 | 2.4 | 1.61× | 1.92× |
| models | fit | negative_binomial_regression | items | integer | 2 | 0.4 | 1 | 2.3 | 2.26× | 2.45× |
| models | predict | linear_svr | order_value | numeric | 573 | 1.1 | 0.9 | 2.1 | 0.82× | 2.25× |
| models | fit | elastic_net | items | integer | 2 | 0.7 | 1.2 | 1.8 | 1.73× | 1.58× |
| models | fit | poisson | items | integer | 31 | 0.4 | 0.7 | 1.8 | 1.76× | 2.49× |
| models | fit | linear_svm | priority | ordinal | 8 | 0.3 | 1 | 1.7 | 2.85× | 1.83× |
| models | fit | linear_svm | channel | categorical | 9 | 0.3 | 0.8 | 1.6 | 2.43× | 2× |
| confirmation | fit | ordered_logit | priority | ordinal | 7 | 0.5 | 1 | 1.6 | 2.17× | 1.59× |
| models | fit | linear_svm | late | boolean | 8 | 0.3 | 0.5 | 1.6 | 1.93× | 3.01× |
| segments_and_leads | fit | ordered_logit | priority | ordinal | 7 | 0.5 | 2 | 1.5 | 4.25× | 0.73× |
| models | fit | multinomial_logit | channel | categorical | 36 | 0.4 | 1 | 1.5 | 2.61× | 1.43× |
| models | predict | naive_bayes | late | boolean | 362 | 0.3 | 0.5 | 1.5 | 1.37× | 3.18× |
| models | fit | linear_svr | items | integer | 10 | 0.3 | 0.9 | 1.4 | 3.57× | 1.56× |
| confirmation | predict | gradient_boosting | channel | categorical | 4 | 0.7 | 0.8 | 1.4 | 1.27× | 1.65× |
| models | predict | shallow_tree | order_value | numeric | 581 | 0.4 | 0.6 | 1.4 | 1.44× | 2.36× |
| confirmation | predict | gradient_boosting | priority | ordinal | 4 | 0.5 | 1.1 | 1.3 | 2.19× | 1.16× |
| models | predict | logit | late | boolean | 655 | 0.1 | 0.2 | 1.3 | 2.23× | 5.35× |
| models | predict | elastic_net | order_value | numeric | 374 | 0.6 | 0.9 | 1.3 | 1.5× | 1.46× |
| segments_and_leads | fit | elastic_net | order_value | numeric | 2 | 0.8 | 2.3 | 1.2 | 2.81× | 0.54× |
| models | predict | shallow_tree | late | boolean | 482 | 0.2 | 0.4 | 1.1 | 2.52× | 2.96× |
| models | fit | bayesian_network | priority |  | 2 | 0.2 | 0.5 | 1.1 | 2.84× | 1.98× |
| models | fit | bayesian_network | order_value | numeric | 4 | 0.2 | 0.4 | 1.1 | 1.65× | 2.89× |
| models | predict | lda | late | boolean | 363 | 0.2 | 0.3 | 1 | 1.41× | 3.34× |
| confirmation | fit | elastic_net | order_value | numeric | 2 | 1.6 | 3 | 1 | 1.87× | 0.32× |
| models | fit | quantile_p90 | items | integer | 2 | 0.4 | 0.5 | 1 | 1.3× | 1.87× |
| models | predict | naive_bayes | channel | categorical | 207 | 0.1 | 0.4 | 1 | 3.62× | 2.29× |
| segments_and_leads | fit | negative_binomial_regression | items | integer | 1 | 0.3 | 0.7 | 0.9 | 2.44× | 1.32× |
| models | fit | gamma_regression | order_value | numeric | 4 | 0.2 | 0.3 | 0.8 | 1.18× | 3.19× |
| segments_and_leads | fit | approximate_kernel_svm | order_value | numeric | 2 | 0.3 | 1.1 | 0.8 | 4.07× | 0.73× |
| models | predict | ols | order_value | numeric | 548 | 0.3 | 0.4 | 0.8 | 1.29× | 1.88× |
| models | fit | bayesian_network | items |  | 2 | 0.2 | 0.4 | 0.7 | 1.87× | 1.81× |
| confirmation | fit | negative_binomial_regression | items | integer | 1 | 0.3 | 1 | 0.7 | 3× | 0.68× |
| models | predict | log_ols | order_value | numeric | 372 | 0.3 | 0.4 | 0.7 | 1.43× | 1.74× |
| models | predict | quantile_p90 | order_value | numeric | 372 | 0.2 | 0.3 | 0.7 | 1.32× | 2.44× |
| models | predict | quantile_median | order_value | numeric | 372 | 0.3 | 0.3 | 0.7 | 1.15× | 2.06× |
| confirmation | fit | approximate_kernel_svm | order_value | numeric | 2 | 0.4 | 1.6 | 0.7 | 4.14× | 0.4× |
| models | fit | bayesian_network | late | boolean | 4 | 0.1 | 0.4 | 0.6 | 3.07× | 1.41× |
| models | predict | robust_regression | order_value | numeric | 372 | 0.2 | 0.3 | 0.6 | 1.43× | 1.83× |
| models | fit | bayesian_network | channel |  | 2 | 0.2 | 0.5 | 0.6 | 2.39× | 1.27× |
| models | predict | lda | channel | categorical | 207 | 0.1 | 0.3 | 0.6 | 2.92× | 2.11× |
| segments_and_leads | predict | gradient_boosting | channel | categorical | 2 | 0.2 | 0.5 | 0.6 | 2.01× | 1.22× |
| models | predict | gamma_regression | order_value | numeric | 372 | 0.3 | 0.3 | 0.6 | 1.36× | 1.68× |
| segments_and_leads | predict | gradient_boosting | priority | ordinal | 2 | 0.2 | 1 | 0.6 | 4.18× | 0.56× |
| models | predict | naive_bayes | priority | ordinal | 162 | 0.1 | 0.3 | 0.6 | 2.48× | 1.94× |
| models | fit | multinomial_logit | site | categorical | 10 | 0.1 | 0.3 | 0.6 | 2.44× | 2.08× |
| models | predict | linear_svr | items | integer | 192 | 0.1 | 0.3 | 0.6 | 2.41× | 1.77× |
| confirmation | predict | knn | priority | ordinal | 4 | 0.1 | 0.3 | 0.5 | 3.48× | 2.15× |
| models | predict | shallow_tree | items | integer | 368 | 0.2 | 0.3 | 0.5 | 1.81× | 1.58× |
| confirmation | predict | knn | channel | categorical | 4 | 0.1 | 0.2 | 0.5 | 3.57× | 2.29× |
| confirmation | predict | random_forest | priority | ordinal | 4 | 0.3 | 0.5 | 0.5 | 1.62× | 0.93× |
| models | fit | shallow_tree | order_value | numeric | 12 | 0.1 | 0.2 | 0.5 | 1.7× | 2.94× |
| models | fit | robust_regression | order_value | numeric | 4 | 0.2 | 0.1 | 0.5 | 0.77× | 3.74× |
| confirmation | predict | gradient_boosting | order_value | numeric | 5 | 0.1 | 0.4 | 0.5 | 4.14× | 1.11× |
| confirmation | predict | random_forest | channel | categorical | 4 | 0.3 | 0.4 | 0.5 | 1.31× | 1.04× |
| segments_and_leads | fit | linear_svm | late | boolean | 2 | 0.1 | 0.3 | 0.4 | 4× | 1.49× |
| segments_and_leads | fit | logit | late | boolean | 7 | 0.1 | 0.3 | 0.4 | 2.11× | 1.36× |
| models | predict | multinomial_logit | channel | categorical | 233 | 0.1 | 0.2 | 0.4 | 3.31× | 1.77× |
| models | predict | lda | priority | ordinal | 162 | 0.1 | 0.2 | 0.4 | 3.07× | 1.95× |
| models | predict | ordered_logit | priority | ordinal | 176 | 0.1 | 0.2 | 0.4 | 3.27× | 1.75× |
| confirmation | fit | linear_svm | late | boolean | 2 | 0.1 | 0.4 | 0.4 | 5.67× | 0.96× |
| models | predict | shallow_tree | channel | categorical | 213 | 0.1 | 0.3 | 0.4 | 3.48× | 1.32× |
| confirmation | fit | linear_svm | channel | categorical | 2 | 0.1 | 0.3 | 0.4 | 3.56× | 1.08× |
| models | fit | shallow_tree | items | integer | 15 | 0.1 | 0.2 | 0.3 | 1.95× | 1.67× |
| confirmation | predict | gradient_boosting | late | boolean | 3 | 0.2 | 0.3 | 0.3 | 2.03× | 0.97× |
| confirmation | fit | linear_svm | priority | ordinal | 2 | 0.1 | 0.2 | 0.3 | 1.78× | 1.41× |
| segments_and_leads | fit | linear_svm | priority | ordinal | 2 | 0.1 | 0.5 | 0.3 | 3.52× | 0.7× |
| confirmation | fit | logit | late | boolean | 7 | 0.1 | 0.4 | 0.3 | 2.88× | 0.84× |
| confirmation | predict | gradient_boosting | items | integer | 3 | 0 | 0.1 | 0.3 | 3.53× | 2.18× |
| segments_and_leads | fit | linear_svm | channel | categorical | 2 | 0.1 | 0.6 | 0.3 | 5.01× | 0.53× |
| confirmation | predict | random_forest | late | boolean | 3 | 0.2 | 0.2 | 0.3 | 1.01× | 1.39× |
| segments_and_leads | fit | bayesian_network | late | boolean | 2 | 0.2 | 0.3 | 0.3 | 1.45× | 0.91× |
| models | fit | shallow_tree | channel | categorical | 13 | 0.1 | 0.2 | 0.3 | 1.9× | 1.57× |
| models | fit | shallow_tree | priority | ordinal | 11 | 0.1 | 0.2 | 0.3 | 2.29× | 1.37× |
| segments_and_leads | predict | gradient_boosting | order_value | numeric | 3 | 0 | 0.2 | 0.3 | 6.82× | 1.14× |
| confirmation | predict | knn | late | boolean | 3 | 0.1 | 0.1 | 0.3 | 2.25× | 2.15× |
| segments_and_leads | fit | bayesian_network | items |  | 1 | 0.1 | 0.3 | 0.3 | 1.84× | 1.05× |
| confirmation | fit | bayesian_network | priority |  | 1 | 0.2 | 0.4 | 0.3 | 1.74× | 0.7× |
| models | fit | shallow_tree | late | boolean | 9 | 0.1 | 0.2 | 0.3 | 1.76× | 1.61× |
| models | fit | linear_svr | order_value | numeric | 6 | 0.1 | 0.2 | 0.3 | 1.54× | 1.45× |
| confirmation | predict | approximate_kernel_svm | channel | categorical | 4 | 0.1 | 0.2 | 0.3 | 3.77× | 1.26× |
| segments_and_leads | predict | gradient_boosting | late | boolean | 2 | 0.1 | 0.2 | 0.3 | 2.43× | 1.41× |
| segments_and_leads | predict | knn | late | boolean | 2 | 0 | 0.1 | 0.2 | 3.69× | 3.51× |
| confirmation | fit | bayesian_network | channel |  | 1 | 0.2 | 0.5 | 0.2 | 3.05× | 0.49× |
| confirmation | predict | knn | items | integer | 3 | 0 | 0.1 | 0.2 | 4.74× | 2.71× |
| models | predict | quantile_p90 | items | integer | 161 | 0.1 | 0.1 | 0.2 | 1.23× | 2.61× |
| segments_and_leads | fit | bayesian_network | priority |  | 1 | 0.2 | 0.7 | 0.2 | 3.38× | 0.35× |
| confirmation | predict | approximate_kernel_svm | priority | ordinal | 4 | 0.1 | 0.2 | 0.2 | 1.86× | 1.54× |
| models | predict | poisson | items | integer | 209 | 0.1 | 0.1 | 0.2 | 2.3× | 1.74× |
| models | predict | shallow_tree | priority | ordinal | 168 | 0.1 | 0.2 | 0.2 | 2.27× | 1.19× |
| segments_and_leads | fit | bayesian_network | order_value | numeric | 2 | 0.1 | 0.3 | 0.2 | 3.11× | 0.7× |
| models | fit | log_ols | order_value | numeric | 4 | 0.1 | 0.1 | 0.2 | 1.08× | 2.2× |
| confirmation | fit | bayesian_network | items |  | 1 | 0.2 | 0.4 | 0.2 | 2.11× | 0.56× |
| segments_and_leads | predict | random_forest | late | boolean | 2 | 0.1 | 0.2 | 0.2 | 2.1× | 1.21× |
| segments_and_leads | predict | knn | priority | ordinal | 2 | 0 | 0.2 | 0.2 | 7.11× | 0.96× |
| segments_and_leads | predict | knn | items | integer | 2 | 0 | 0.1 | 0.2 | 9.81× | 2.6× |
| confirmation | fit | bayesian_network | late | boolean | 2 | 0.2 | 0.4 | 0.2 | 2.69× | 0.51× |
| segments_and_leads | predict | gradient_boosting | items | integer | 2 | 0 | 0.1 | 0.2 | 4.05× | 3.05× |
| confirmation | fit | bayesian_network | order_value | numeric | 2 | 0.2 | 0.4 | 0.2 | 1.58× | 0.55× |
| models | predict | quantile_median | items | integer | 188 | 0.1 | 0.1 | 0.2 | 1.66× | 1.73× |
| segments_and_leads | predict | knn | channel | categorical | 2 | 0 | 0.1 | 0.2 | 2.83× | 2× |
| models | fit | knn | items | integer | 11 | 0 | 0.1 | 0.2 | 1.77× | 3.51× |
| segments_and_leads | fit | gamma_regression | order_value | numeric | 2 | 0.1 | 0.2 | 0.2 | 3.76× | 0.79× |
| segments_and_leads | predict | random_forest | priority | ordinal | 2 | 0.2 | 0.6 | 0.2 | 3.37× | 0.33× |
| segments_and_leads | predict | random_forest | channel | categorical | 2 | 0.1 | 0.2 | 0.2 | 1.87× | 0.85× |
| segments_and_leads | fit | bayesian_network | channel |  | 1 | 0.2 | 0.5 | 0.2 | 3.53× | 0.32× |
| segments_and_leads | predict | knn | order_value | numeric | 2 | 0 | 0.1 | 0.2 | 5.12× | 1.89× |
| segments_and_leads | fit | multinomial_logit | site | categorical | 5 | 0.1 | 0.2 | 0.2 | 2.42× | 0.79× |
| models | fit | ols | distance_km | numeric | 10 | 0 | 0.1 | 0.2 | 2.1× | 1.86× |
| models | fit | knn | priority | ordinal | 8 | 0 | 0.1 | 0.2 | 2.15× | 3.01× |
| unusual_rows_and_drift | predict | gradient_boosting | _source_part | boolean | 2 | 0 | 0.1 | 0.2 | 1.53× | 3.03× |
| confirmation | fit | gamma_regression | order_value | numeric | 2 | 0.1 | 0.3 | 0.2 | 2.5× | 0.47× |
| confirmation | fit | multinomial_logit | channel | categorical | 7 | 0.1 | 0.2 | 0.2 | 2.55× | 0.65× |
| confirmation | fit | multinomial_logit | site | categorical | 5 | 0.1 | 0.2 | 0.2 | 2.06× | 0.61× |
| segments_and_leads | fit | poisson | items | integer | 7 | 0.1 | 0.2 | 0.1 | 2.78× | 0.87× |
| segments_and_leads | fit | linear_svr | items | integer | 2 | 0 | 0.1 | 0.1 | 3.32× | 2.18× |
| models | fit | knn | channel | categorical | 8 | 0 | 0 | 0.1 | 2.1× | 3.05× |
| segments_and_leads | fit | multinomial_logit | channel | categorical | 7 | 0.1 | 0.2 | 0.1 | 2.88× | 0.59× |
| segments_and_leads | fit | ols | order_value | numeric | 7 | 0.1 | 0.2 | 0.1 | 2.37× | 0.76× |
| confirmation | predict | knn | order_value | numeric | 2 | 0 | 0.1 | 0.1 | 2.62× | 1.91× |
| confirmation | fit | ols | order_value | numeric | 7 | 0.1 | 0.2 | 0.1 | 1.85× | 0.65× |
| confirmation | fit | linear_svr | items | integer | 2 | 0 | 0.1 | 0.1 | 3.64× | 1.54× |
| confirmation | predict | approximate_kernel_svm | late | boolean | 3 | 0 | 0.1 | 0.1 | 3.91× | 0.99× |
| models | predict | bayesian_network | order_value | numeric | 134 | 0 | 0.1 | 0.1 | 3.57× | 1.82× |
| confirmation | fit | poisson | items | integer | 7 | 0.1 | 0.1 | 0.1 | 1.82× | 0.8× |
| models | fit | knn | late | boolean | 7 | 0 | 0.1 | 0.1 | 1.15× | 2.15× |
| confirmation | predict | random_forest | items | integer | 3 | 0.1 | 0.1 | 0.1 | 1.68× | 1.13× |
| segments_and_leads | predict | random_forest | order_value | numeric | 3 | 0 | 0.1 | 0.1 | 3.12× | 0.8× |
| segments_and_leads | predict | approximate_kernel_svm | late | boolean | 2 | 0 | 0.1 | 0.1 | 4.17× | 1.31× |
| segments_and_leads | predict | approximate_kernel_svm | channel | categorical | 2 | 0 | 0.1 | 0.1 | 4.23× | 1.25× |
| segments_and_leads | predict | random_forest | items | integer | 2 | 0 | 0.1 | 0.1 | 2.48× | 1.68× |
| confirmation | predict | random_forest | order_value | numeric | 4 | 0.1 | 0.2 | 0.1 | 1.83× | 0.6× |
| models | fit | knn | order_value | numeric | 6 | 0 | 0 | 0.1 | 1.37× | 2.15× |
| segments_and_leads | fit | shallow_tree | order_value | numeric | 3 | 0 | 0.1 | 0.1 | 2.57× | 1.08× |
| segments_and_leads | fit | robust_regression | order_value | numeric | 2 | 0 | 0.1 | 0.1 | 2.85× | 0.9× |
| segments_and_leads | predict | approximate_kernel_svm | priority | ordinal | 2 | 0 | 0.1 | 0.1 | 3.24× | 0.75× |
| confirmation | fit | shallow_tree | order_value | numeric | 3 | 0.1 | 0.1 | 0.1 | 2.29× | 0.71× |
| segments_and_leads | predict | approximate_kernel_svm | order_value | numeric | 2 | 0 | 0.1 | 0.1 | 3.78× | 0.98× |
| models | fit | lda | late | boolean | 4 | 0 | 0 | 0.1 | 1.79× | 3.64× |
| segments_and_leads | predict | approximate_kernel_svm | items | integer | 2 | 0 | 0.1 | 0.1 | 3.47× | 1.4× |
| confirmation | fit | robust_regression | order_value | numeric | 2 | 0.1 | 0.2 | 0.1 | 2.27× | 0.45× |
| models | fit | lda | priority | ordinal | 4 | 0 | 0 | 0.1 | 2.11× | 3.13× |
| segments_and_leads | fit | linear_svr | order_value | numeric | 3 | 0 | 0.1 | 0.1 | 2.28× | 0.96× |
| segments_and_leads | fit | shallow_tree | late | boolean | 2 | 0 | 0.1 | 0.1 | 1.51× | 1.31× |
| models | fit | naive_bayes | late | boolean | 5 | 0 | 0 | 0.1 | 0.89× | 5.32× |
| confirmation | predict | approximate_kernel_svm | order_value | numeric | 2 | 0.1 | 0.1 | 0.1 | 2.55× | 0.44× |
| confirmation | predict | approximate_kernel_svm | items | integer | 2 | 0 | 0.1 | 0.1 | 5.13× | 0.57× |
| segments_and_leads | fit | log_ols | order_value | numeric | 2 | 0 | 0.1 | 0.1 | 2.26× | 0.94× |
| confirmation | fit | linear_svr | order_value | numeric | 3 | 0 | 0.1 | 0.1 | 1.77× | 0.69× |
| confirmation | fit | log_ols | order_value | numeric | 2 | 0 | 0.1 | 0.1 | 2.52× | 0.46× |
| models | predict | bayesian_network | late | boolean | 54 | 0 | 0 | 0.1 | 1.83× | 1.73× |
| confirmation | fit | shallow_tree | late | boolean | 2 | 0 | 0.1 | 0.1 | 2.05× | 0.91× |
| confirmation | predict | linear_svm | channel | categorical | 4 | 0 | 0.1 | 0 | 5.13× | 0.73× |
| models | fit | qda | priority | ordinal | 2 | 0 | 0 | 0 | 2.42× | 2.54× |
| models | fit | lda | channel | categorical | 4 | 0 | 0 | 0 | 2.11× | 1.99× |
| confirmation | fit | ols | distance_km | numeric | 5 | 0 | 0.1 | 0 | 2.18× | 0.5× |
| segments_and_leads | fit | shallow_tree | items | integer | 2 | 0 | 0.1 | 0 | 2.6× | 0.78× |
| segments_and_leads | fit | ols | distance_km | numeric | 5 | 0 | 0.1 | 0 | 1.72× | 0.65× |
| confirmation | fit | shallow_tree | items | integer | 2 | 0 | 0.1 | 0 | 2.35× | 0.56× |
| confirmation | fit | shallow_tree | channel | categorical | 2 | 0 | 0 | 0 | 1.96× | 0.75× |
| segments_and_leads | fit | shallow_tree | channel | categorical | 2 | 0 | 0.1 | 0 | 3.54× | 0.39× |
| confirmation | fit | shallow_tree | priority | ordinal | 2 | 0 | 0.1 | 0 | 1.71× | 0.6× |
| confirmation | predict | linear_svm | priority | ordinal | 3 | 0 | 0 | 0 | 1.38× | 1.4× |
| models | fit | qda | late | boolean | 2 | 0 | 0 | 0 | 1.92× | 1.81× |
| confirmation | fit | knn | priority | ordinal | 2 | 0 | 0 | 0 | 1.7× | 1.13× |
| models | fit | naive_bayes | priority | ordinal | 4 | 0 | 0 | 0 | 1.54× | 2.25× |
| models | fit | naive_bayes | channel | categorical | 4 | 0 | 0 | 0 | 2.29× | 1.64× |
| confirmation | predict | linear_svm | late | boolean | 4 | 0 | 0.1 | 0 | 6.83× | 0.39× |
| segments_and_leads | fit | shallow_tree | priority | ordinal | 2 | 0 | 0.1 | 0 | 2.61× | 0.36× |
| confirmation | fit | knn | channel | categorical | 2 | 0 | 0 | 0 | 1.51× | 1.17× |
| segments_and_leads | fit | knn | priority | ordinal | 2 | 0 | 0.1 | 0 | 3.05× | 0.48× |
| models | fit | qda | channel | categorical | 2 | 0 | 0 | 0 | 1.77× | 1.89× |
| segments_and_leads | fit | knn | late | boolean | 2 | 0 | 0 | 0 | 2.01× | 0.9× |
| segments_and_leads | fit | knn | channel | categorical | 2 | 0 | 0 | 0 | 3.57× | 0.88× |
| confirmation | fit | lda | priority | ordinal | 2 | 0 | 0 | 0 | 2.8× | 1.05× |
| segments_and_leads | fit | knn | items | integer | 2 | 0 | 0 | 0 | 4.47× | 1.11× |
| confirmation | fit | lda | channel | categorical | 2 | 0 | 0 | 0 | 3.42× | 0.98× |
| segments_and_leads | predict | linear_svm | late | boolean | 2 | 0 | 0 | 0 | 6.03× | 0.9× |
| confirmation | fit | knn | items | integer | 2 | 0 | 0 | 0 | 4.67× | 0.76× |
| confirmation | fit | knn | late | boolean | 2 | 0 | 0 | 0 | 3.67× | 0.4× |
| segments_and_leads | fit | knn | order_value | numeric | 2 | 0 | 0 | 0 | 1.99× | 0.86× |
| segments_and_leads | fit | lda | late | boolean | 1 | 0 | 0 | 0 | 2.86× | 1.02× |
| segments_and_leads | predict | linear_svm | channel | categorical | 2 | 0 | 0 | 0 | 2.96× | 0.75× |
| segments_and_leads | predict | linear_svm | priority | ordinal | 2 | 0 | 0 | 0 | 1.66× | 1.6× |
| segments_and_leads | fit | lda | channel | categorical | 2 | 0 | 0 | 0 | 4.26× | 0.54× |
| segments_and_leads | fit | lda | priority | ordinal | 2 | 0 | 0 | 0 | 5.17× | 0.42× |
| confirmation | fit | knn | order_value | numeric | 2 | 0 | 0 | 0 | 2.2× | 0.5× |
| confirmation | fit | naive_bayes | priority | ordinal | 2 | 0 | 0 | 0 | 1.61× | 1.93× |
| confirmation | fit | naive_bayes | channel | categorical | 2 | 0 | 0 | 0 | 1.53× | 1.96× |
| confirmation | predict | naive_bayes | channel | categorical | 4 | 0 | 0 | 0 | 1.33× | 1.7× |
| segments_and_leads | fit | naive_bayes | channel | categorical | 2 | 0 | 0 | 0 | 1.55× | 1.73× |
| segments_and_leads | fit | qda | late | boolean | 1 | 0 | 0 | 0 | 2.59× | 1.01× |
| segments_and_leads | fit | naive_bayes | priority | ordinal | 2 | 0 | 0 | 0 | 1.49× | 1.44× |
| confirmation | predict | naive_bayes | priority | ordinal | 4 | 0 | 0 | 0 | 1.27× | 1.85× |
| confirmation | fit | lda | late | boolean | 1 | 0 | 0 | 0 | 3.98× | 0.41× |
| confirmation | predict | ordered_logit | priority | ordinal | 6 | 0 | 0 | 0 | 1.38× | 2.31× |
| confirmation | fit | qda | priority | ordinal | 1 | 0 | 0 | 0 | 2.48× | 0.79× |
| confirmation | fit | qda | channel | categorical | 1 | 0 | 0 | 0 | 4.37× | 0.39× |
| confirmation | predict | linear_svr | order_value | numeric | 5 | 0 | 0 | 0 | 1× | 0.78× |
| confirmation | fit | qda | late | boolean | 1 | 0 | 0 | 0 | 6.68× | 0.34× |
| segments_and_leads | fit | naive_bayes | late | boolean | 1 | 0 | 0 | 0 | 2.19× | 0.92× |
| segments_and_leads | predict | linear_svr | order_value | numeric | 3 | 0 | 0 | 0 | 2.05× | 0.98× |
| segments_and_leads | fit | qda | priority | ordinal | 1 | 0 | 0 | 0 | 1.33× | 0.93× |
| segments_and_leads | fit | qda | channel | categorical | 1 | 0 | 0 | 0 | 7.64× | 0.18× |
| confirmation | predict | lda | channel | categorical | 4 | 0 | 0 | 0 | 1.4× | 1.63× |
| confirmation | predict | lda | priority | ordinal | 4 | 0 | 0 | 0 | 1.29× | 1.79× |
| confirmation | fit | naive_bayes | late | boolean | 1 | 0 | 0 | 0 | 1.87× | 0.71× |
| confirmation | predict | shallow_tree | channel | categorical | 4 | 0 | 0 | 0 | 1.51× | 0.91× |
| confirmation | predict | logit | late | boolean | 5 | 0 | 0 | 0 | 1.87× | 1.29× |
| confirmation | predict | shallow_tree | order_value | numeric | 4 | 0 | 0 | 0 | 3.96× | 0.36× |
| confirmation | predict | linear_svr | items | integer | 3 | 0 | 0 | 0 | 1.99× | 0.86× |
| confirmation | predict | naive_bayes | late | boolean | 2 | 0 | 0 | 0 | 1.09× | 1.55× |
| models | fit | baseline | order_value | numeric | 4 | 0 | 0 | 0 | 1.09× | 1.67× |
| confirmation | predict | multinomial_logit | channel | categorical | 4 | 0 | 0 | 0 | 1.95× | 0.95× |
| segments_and_leads | predict | shallow_tree | order_value | numeric | 3 | 0 | 0 | 0 | 2.47× | 0.8× |
| segments_and_leads | predict | elastic_net | order_value | numeric | 2 | 0 | 0 | 0 | 2.31× | 0.73× |
| models | predict | bayesian_network | priority | ordinal | 4 | 0 | 0 | 0 | 3.15× | 1.38× |
| segments_and_leads | predict | naive_bayes | channel | categorical | 2 | 0 | 0 | 0 | 1.95× | 1.23× |
| segments_and_leads | predict | naive_bayes | priority | ordinal | 2 | 0 | 0 | 0 | 1.22× | 1.67× |
| confirmation | predict | shallow_tree | priority | ordinal | 3 | 0 | 0 | 0 | 2.07× | 0.77× |
| segments_and_leads | predict | ordered_logit | priority | ordinal | 3 | 0 | 0 | 0 | 2.09× | 1.58× |
| confirmation | predict | shallow_tree | late | boolean | 3 | 0 | 0 | 0 | 2.52× | 0.56× |
| segments_and_leads | predict | logit | late | boolean | 3 | 0 | 0 | 0 | 2.5× | 1.25× |
| confirmation | predict | shallow_tree | items | integer | 4 | 0 | 0 | 0 | 1.65× | 0.62× |
| segments_and_leads | predict | linear_svr | items | integer | 2 | 0 | 0 | 0 | 2.77× | 1.14× |
| confirmation | predict | elastic_net | order_value | numeric | 2 | 0 | 0 | 0 | 3.71× | 0.17× |
| segments_and_leads | predict | shallow_tree | late | boolean | 2 | 0 | 0 | 0 | 1.98× | 1.02× |
| segments_and_leads | predict | naive_bayes | late | boolean | 1 | 0 | 0 | 0 | 3.62× | 0.76× |
| segments_and_leads | predict | lda | channel | categorical | 2 | 0 | 0 | 0 | 2.19× | 1.1× |
| confirmation | predict | ols | order_value | numeric | 4 | 0 | 0 | 0 | 3.97× | 0.28× |
| segments_and_leads | predict | ols | order_value | numeric | 3 | 0 | 0 | 0 | 1.43× | 1.09× |
| confirmation | predict | bayesian_network | priority | ordinal | 2 | 0 | 0 | 0 | 1.5× | 1.58× |
| confirmation | predict | lda | late | boolean | 2 | 0 | 0 | 0 | 3.13× | 0.51× |
| segments_and_leads | predict | multinomial_logit | channel | categorical | 3 | 0 | 0 | 0 | 1.92× | 1.12× |
| segments_and_leads | predict | lda | priority | ordinal | 2 | 0 | 0 | 0 | 1.32× | 1.34× |
| models | predict | bayesian_network | channel | categorical | 4 | 0 | 0 | 0 | 2.45× | 1.25× |
| segments_and_leads | predict | log_ols | order_value | numeric | 2 | 0 | 0 | 0 | 2.9× | 1.06× |
| segments_and_leads | predict | shallow_tree | items | integer | 2 | 0 | 0 | 0 | 2.08× | 0.82× |
| models | fit | baseline | items | integer | 2 | 0 | 0 | 0 | 1.46× | 1.36× |
| segments_and_leads | predict | shallow_tree | channel | categorical | 2 | 0 | 0 | 0 | 1.65× | 0.81× |
| segments_and_leads | predict | quantile_median | order_value | numeric | 2 | 0 | 0 | 0 | 3× | 1.01× |
| segments_and_leads | predict | gamma_regression | order_value | numeric | 2 | 0 | 0 | 0 | 3.01× | 0.96× |
| segments_and_leads | predict | lda | late | boolean | 1 | 0 | 0 | 0 | 3.68× | 0.74× |
| segments_and_leads | predict | poisson | items | integer | 3 | 0 | 0 | 0 | 2.76× | 1.44× |
| confirmation | predict | poisson | items | integer | 5 | 0 | 0 | 0 | 1.24× | 1.14× |
| segments_and_leads | predict | robust_regression | order_value | numeric | 2 | 0 | 0 | 0 | 3.02× | 1.06× |
| confirmation | predict | quantile_median | items | integer | 3 | 0 | 0 | 0 | 1.79× | 0.81× |
| confirmation | predict | log_ols | order_value | numeric | 2 | 0 | 0 | 0 | 1.43× | 0.75× |
| segments_and_leads | predict | shallow_tree | priority | ordinal | 2 | 0 | 0 | 0 | 12.21× | 0.07× |
| confirmation | predict | gamma_regression | order_value | numeric | 2 | 0 | 0 | 0 | 1.24× | 0.77× |
| confirmation | predict | quantile_median | order_value | numeric | 2 | 0 | 0 | 0 | 0.85× | 0.67× |
| confirmation | fit | baseline | order_value | numeric | 2 | 0 | 0 | 0 | 1.21× | 0.7× |
| segments_and_leads | fit | baseline | order_value | numeric | 2 | 0 | 0 | 0 | 1.93× | 0.76× |
| confirmation | predict | robust_regression | order_value | numeric | 2 | 0 | 0 | 0 | 0.81× | 0.69× |
| segments_and_leads | predict | quantile_median | items | integer | 2 | 0 | 0 | 0 | 1.72× | 1.61× |
| confirmation | predict | bayesian_network | order_value | numeric | 2 | 0 | 0 | 0 | 2.88× | 0.65× |
| segments_and_leads | fit | baseline | items | integer | 1 | 0 | 0 | 0 | 1.68× | 0.99× |
| models | predict | baseline | channel | categorical | 4 | 0 | 0 | 0 | 2.97× | 2.03× |
| segments_and_leads | predict | bayesian_network | priority | ordinal | 1 | 0 | 0 | 0 | 1.28× | 1.39× |
| segments_and_leads | predict | bayesian_network | late | boolean | 1 | 0 | 0 | 0 | 1.89× | 1.08× |
| confirmation | fit | baseline | items | integer | 1 | 0 | 0 | 0 | 1.28× | 0.78× |
| models | predict | bayesian_network | items | integer | 4 | 0 | 0 | 0 | 1.72× | 1.37× |
| models | predict | baseline | priority | ordinal | 4 | 0 | 0 | 0 | 2.69× | 1.34× |
| segments_and_leads | predict | bayesian_network | order_value | numeric | 1 | 0 | 0 | 0 | 1.59× | 1.24× |
| confirmation | predict | bayesian_network | late | boolean | 1 | 0 | 0 | 0 | 2.38× | 0.36× |
| models | fit | baseline | priority | ordinal | 2 | 0 | 0 | 0 | 2.4× | 1.55× |
| models | fit | baseline | channel | categorical | 2 | 0 | 0 | 0 | 1.4× | 1.62× |
| models | predict | baseline | order_value | numeric | 8 | 0 | 0 | 0 | 1.1× | 1.7× |
| confirmation | predict | bayesian_network | channel | categorical | 1 | 0 | 0 | 0 | 1.35× | 0.43× |
| models | fit | baseline | late | boolean | 2 | 0 | 0 | 0 | 2.5× | 1.33× |
| segments_and_leads | predict | bayesian_network | channel | categorical | 1 | 0 | 0 | 0 | 1.52× | 0.85× |
| confirmation | predict | baseline | priority | ordinal | 2 | 0 | 0 | 0 | 1.7× | 0.83× |
| confirmation | predict | baseline | channel | categorical | 2 | 0 | 0 | 0 | 1.62× | 0.78× |
| confirmation | predict | bayesian_network | items | integer | 2 | 0 | 0 | 0 | 1.42× | 0.68× |
| models | predict | baseline | items | integer | 4 | 0 | 0 | 0 | 1.12× | 1.52× |
| confirmation | fit | baseline | priority | ordinal | 1 | 0 | 0 | 0 | 1.1× | 1.09× |
| models | predict | baseline | late | boolean | 4 | 0 | 0 | 0 | 1.52× | 1.17× |
| segments_and_leads | predict | baseline | priority | ordinal | 1 | 0 | 0 | 0 | 2.58× | 1.1× |
| models | fit | bayesian_network | channel | categorical | 2 | 0 | 0 | 0 | 1.56× | 1.11× |
| models | fit | bayesian_network | items | integer | 2 | 0 | 0 | 0 | 1.88× | 0.97× |
| confirmation | fit | baseline | channel | categorical | 1 | 0 | 0 | 0 | 4.6× | 0.62× |
| segments_and_leads | fit | baseline | late | boolean | 1 | 0 | 0 | 0 | 1.16× | 1.02× |
| models | fit | bayesian_network | priority | ordinal | 2 | 0 | 0 | 0 | 1.78× | 1.07× |
| segments_and_leads | fit | baseline | priority | ordinal | 1 | 0 | 0 | 0 | 1.53× | 0.89× |
| confirmation | fit | baseline | late | boolean | 1 | 0 | 0 | 0 | 2.01× | 0.88× |
| segments_and_leads | predict | bayesian_network | items | integer | 1 | 0 | 0 | 0 | 2.26× | 0.87× |
| segments_and_leads | predict | baseline | channel | categorical | 1 | 0 | 0 | 0 | 1.78× | 0.93× |
| confirmation | predict | baseline | order_value | numeric | 3 | 0 | 0 | 0 | 1.32× | 0.61× |
| segments_and_leads | predict | baseline | order_value | numeric | 2 | 0 | 0 | 0 | 2.38× | 1.05× |
| confirmation | predict | baseline | late | boolean | 2 | 0 | 0 | 0 | 1.86× | 0.72× |
| segments_and_leads | fit | baseline | channel | categorical | 1 | 0 | 0 | 0 | 1.78× | 0.58× |
| confirmation | predict | baseline | items | integer | 2 | 0 | 0 | 0 | 1.69× | 0.78× |
| segments_and_leads | fit | bayesian_network | items | integer | 1 | 0 | 0 | 0 | 2.96× | 0.86× |
| confirmation | fit | bayesian_network | channel | categorical | 1 | 0 | 0 | 0 | 0.8× | 0.96× |
| confirmation | fit | bayesian_network | priority | ordinal | 1 | 0 | 0 | 0 | 1.78× | 0.63× |
| confirmation | fit | bayesian_network | items | integer | 1 | 0 | 0 | 0 | 2.41× | 0.47× |
| segments_and_leads | fit | bayesian_network | channel | categorical | 1 | 0 | 0 | 0 | 1.58× | 0.47× |
| segments_and_leads | predict | baseline | items | integer | 1 | 0 | 0 | 0 | 3.6× | 0.67× |
| segments_and_leads | predict | baseline | late | boolean | 1 | 0 | 0 | 0 | 4.08× | 0.26× |
| segments_and_leads | fit | bayesian_network | priority | ordinal | 1 | 0 | 0 | 0 | 1.31× | 0.4× |

