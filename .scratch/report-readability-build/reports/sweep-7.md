# Persona sweep, round 7

Scored by `tools/review_output.py score 7` from the answers in `.eval-local/report-readability/7/`.

## Tasks

| Task | Persona | Report | Variant | View | Set | Verdict | Answer | Right answer | Found at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ops-late-orders | ops-manager | run-describe-orders-1 |  | brief | find | right | 3,954 orders ran late | 3954 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-busiest-site | ops-manager | run-describe-orders-1 |  | brief | find | right | south (4,596 orders, 22.1% of the rows Describe used) | south | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-site |
| ops-busiest-channel | ops-manager | run-describe-orders-1 |  | brief | find | right | web (11,008 orders, 53.4%; 168 orders with no channel are left out) | web | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-channel |
| ops-blank-field | ops-manager | run-describe-orders-1 |  | brief | find | right | late (422 blank values, 2.03% of the rows Describe used) | late | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| ops-late-share-base | ops-manager | run-describe-orders-1 |  | brief | judge | right | 20,365 orders (the orders with a late value; 422 with no late value are left out) | 20365 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-late-share-low | ops-manager | run-describe-orders-1 |  | brief | judge | right | 0.1888 (late share 0.1942; interval 0.1888 to 0.1996) | 0.1888 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | brief | judge | right | 0.2268 (south share 0.2211; interval 0.2155 to 0.2268) | 0.2268 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-site |
| ops-supplier-inside-other | ops-manager | run-describe-orders-1 |  | brief | stress | right | Yes, supplier-020 (173 orders), the one supplier inside Other above 170 | yes | levels.csv |
| ops-site-most-late | ops-manager | run-describe-orders-1 |  | brief | stress | right | No | no | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| ops-worst-late-week | ops-manager | run-describe-orders-1 |  | brief | stress | right | 0.3792 (the week of 2025-07-21) | 0.3792 | run-describe-orders-1/report-7hqgfsts/process_performance.html#graph:control-chart-late |
| ops-across-site-most-late | ops-manager | run-describe-orders-1 |  | brief | stress | right | east (east's late share is 12.91 percentage points above central's, the largest site gap the Explore Report finds) | east | run-explore-order-value-1/report-ts_atnn7/eda.html#target-late-ranked |
| director-groups | logistics-director | run-describe-orders-1 |  | brief | find | right | 5 groups | 5 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-dates-cause | logistics-director | run-describe-orders-1 |  | brief | find | right | No. The Report shows only that order_date_days_since_first and billing_date_days_since_first go together (Pearson r 0.999 on the selected rows) and warns that going together does not show that either one sets the other. | no | run-describe-orders-1/overview.html#findings |
| director-drift | logistics-director | run-describe-orders-1 |  | brief | find | right | No | no | run-describe-orders-1/overview.html#topics |
| director-groups-rows | logistics-director | run-describe-orders-1 |  | brief | judge | right | 20,237 rows | 20237 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | brief | judge | right | 1,122 rows | 1122 | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-next-run | logistics-director | run-describe-orders-1 |  | brief | judge | right | A new explore run, which asks the questions on new rows (not on this describe run's selected rows) | explore | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| director-unusual-count | logistics-director | run-describe-orders-1 |  | brief | stress | wrong | Yes. About 208 orders (1% of the 20,787 eligible Training rows, rounded up). The page gives no count of marked rows, so this is derived from the stated rule. | no | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-fund-late-entry-fix | logistics-director | run-describe-orders-1 |  | brief | stress | right | No. late is the most often blank column (2.03%, interval 1.85 to 2.23), but distance_km is close behind (1.92%, interval 1.74 to 2.12) and the intervals overlap, so the ranking is not firm enough to fund on. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| director-late-share-vs-centre | logistics-director | run-describe-orders-1 |  | brief | stress | not found | not found | 19.4 | not found |
| director-across-late-share-set-aside | logistics-director | run-describe-orders-1 |  | brief | stress | not found | not found | 23.4 | not found |
| analyst-pearson | analyst | run-describe-orders-1 |  | brief | find | right | 0.999 (95% interval 0.999 to 0.9991) | 0.999 | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-kmeans-seed | analyst | run-describe-orders-1 |  | brief | find | right | 41 | 41 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:row-groups |
| analyst-missing-together | analyst | run-describe-orders-1 |  | brief | find | right | 7 | 7 | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-missing-patterns-cover | analyst | run-describe-orders-1 |  | brief | judge | wrong | Not shown. The listed sets that include late cover 421 of the 422 rows missing late (late alone 414, with distance_km and distance_km_log 7). The one remaining row would be in the 3 rows past the 10 listed, which the page does not show. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | brief | judge | right | Yes. The Brief states the same Exploratory finding (Pearson r 0.999, found by ranking every pair, the two columns go together) and does not say that one date sets the other. | yes | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-next-target | analyst | run-describe-orders-1 |  | brief | judge | right | order_date_days_since_first (predictor billing_date_days_since_first) | order_date_days_since_first | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| analyst-unusual-late-false | analyst | run-describe-orders-1 |  | brief | judge | right | 37.1% | 37.1 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:unusual-row-differences |
| analyst-graphical-penalty | analyst | run-describe-orders-1 |  | brief | stress | right | 0.00016930199854855012 (about 0.000169) | 0.0001693 | run-describe-orders-1/report-7hqgfsts/packet/profile/gaussian-graphical-model.json (the Data packet file gaussian-graphical-model.json, key "penalty") |
| analyst-cold-distance-vif | analyst | run-describe-orders-1 |  | brief | stress | right | 284.4 (GVIF 284.4; flagged "10 or more") | 284.4 | run-describe-orders-1/report-7hqgfsts/eda.html#table:collinearity |
| analyst-strongest-pair | analyst | run-describe-orders-1 |  | brief | stress | right | No. The order_date_days_since_first and billing_date_days_since_first pair has Pearson r 0.999, which is stronger than 0.9913. | no | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-across-items-order-value | analyst | run-describe-orders-1 |  | brief | stress | right | 0.6894 (95% interval 0.6788 to 0.6997), a Strength on the Validation part, found through the Markov blanket for order_value | 0.6894 | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| ops-late-orders | ops-manager | run-describe-orders-1 |  | decide | find | right | 3,954 orders ran late | 3954 | pareto-late.csv |
| ops-busiest-site | ops-manager | run-describe-orders-1 |  | decide | find | right | south (4,596 orders, share 0.221) | south | pareto-site.csv |
| ops-busiest-channel | ops-manager | run-describe-orders-1 |  | decide | find | right | web (11,008 orders, share 0.534) | web | pareto-channel.csv |
| ops-blank-field | ops-manager | run-describe-orders-1 |  | decide | find | right | late (422 of 20,787 rows blank) | late | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| ops-late-share-base | ops-manager | run-describe-orders-1 |  | decide | judge | right | 20,365 orders (the 422 blank late values are left out) | 20365 | pareto-late.csv |
| ops-late-share-low | ops-manager | run-describe-orders-1 |  | decide | judge | right | 0.1888 | 0.1888 | pareto-late.csv |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | decide | judge | right | 0.2268 | 0.2268 | pareto-site.csv |
| ops-supplier-inside-other | ops-manager | run-describe-orders-1 |  | decide | stress | not found | not found | yes | not found |
| ops-site-most-late | ops-manager | run-describe-orders-1 |  | decide | stress | right | No (none of the pages I opened gives late orders by site) | no | not found |
| ops-worst-late-week | ops-manager | run-describe-orders-1 |  | decide | stress | not found | not found | 0.3792 | not found |
| ops-across-site-most-late | ops-manager | run-describe-orders-1 |  | decide | stress | not found | not found | east | not found |
| director-groups | logistics-director | run-describe-orders-1 |  | decide | find | right | 5 groups | 5 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-dates-cause | logistics-director | run-describe-orders-1 |  | decide | find | right | No. The Report shows the two dates going together (association) and says that does not show either one sets the other. | no | run-describe-orders-1/overview.html#findings |
| director-drift | logistics-director | run-describe-orders-1 |  | decide | find | right | No. The Data stability topic is marked Inapplicable: Describe did not compare Split parts for drift. | no | run-describe-orders-1/overview.html#topics |
| director-groups-rows | logistics-director | run-describe-orders-1 |  | decide | judge | right | 20,237 rows (the five groups together; 550 rows missing a measure are in no group). | 20237 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | decide | judge | right | 1,122 rows | 1122 | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-next-run | logistics-director | run-describe-orders-1 |  | decide | judge | right | An explore run. The Report's research questions are to be asked in a new explore run, on rows this run did not read, such as a later Clean dataset. | explore | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| director-unusual-count | logistics-director | run-describe-orders-1 |  | decide | stress | wrong | Yes, about 208 orders (1% of the 20,787 eligible Training rows, rounded up). | no | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-fund-late-entry-fix | logistics-director | run-describe-orders-1 |  | decide | stress | right | No. The intervals overlap: late is missing on 2.03% of rows (95% interval 1.85% to 2.23%), distance_km on 1.92% (1.74% to 2.12%), so the Report does not settle which is most often blank firmly enough to fund a fix. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| director-late-share-vs-centre | logistics-director | run-describe-orders-1 |  | decide | stress | right | 19.4% (the share of orders that record late, over the 20,365 rows with a value; the 17.4% centre line is the average of the 62 weekly shares, each week counted equally) | 19.4 | run-describe-orders-1/report-7hqgfsts/process_performance.html#control_charts |
| director-across-late-share-set-aside | logistics-director | run-describe-orders-1 |  | decide | stress | not found | not found | 23.4 | not found |
| analyst-pearson | analyst | run-describe-orders-1 |  | decide | find | right | 0.999 (95% interval 0.999 to 0.9991), on 20,787 rows | 0.999 | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-kmeans-seed | analyst | run-describe-orders-1 |  | decide | find | right | 41 | 41 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:row-groups |
| analyst-missing-together | analyst | run-describe-orders-1 |  | decide | find | right | 7 | 7 | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-missing-patterns-cover | analyst | run-describe-orders-1 |  | decide | judge | right | No, not as shown. The listed sets that include late hold 421 of the 422 rows missing late (414 with late alone, 7 with distance_km and distance_km_log). The one remaining row is in the 3 rows past the 10 sets listed, and the page does not say which set it is in. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | decide | judge | right | Yes. The Brief view states the same finding (order date and billing date are associated, Pearson r 0.999, 95% interval 0.999 to 0.9991), keeps the Exploratory label, and says the two columns "go together, not that either one sets the other". No stronger claim. | yes | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-next-target | analyst | run-describe-orders-1 |  | decide | judge | right | order_date_days_since_first (with billing_date_days_since_first as its Predictor, in Question 1) | order_date_days_since_first | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| analyst-unusual-late-false | analyst | run-describe-orders-1 |  | decide | judge | right | 37.1% (late is False in 37.1% of the most unusual orders, against 81.1% of the other scored rows) | 37.1 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:unusual-row-differences |
| analyst-graphical-penalty | analyst | run-describe-orders-1 |  | decide | stress | right | 0.00016930199854855012 (the penalty the fit settled on; 16 penalties were tried, the fit took 3 solver iterations) | 0.0001693 | gaussian-graphical-model.json |
| analyst-cold-distance-vif | analyst | run-describe-orders-1 |  | decide | stress | right | 284.4 (the VIF and GVIF for distance_km are both 284.4; flagged "10 or more") | 284.4 | run-describe-orders-1/report-7hqgfsts/eda.html#table:collinearity |
| analyst-strongest-pair | analyst | run-describe-orders-1 |  | decide | stress | right | No. The order-date and billing-date pair has Pearson r 0.999, higher than 0.9913 for distance_km and travel_minutes. | no | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-across-items-order-value | analyst | run-describe-orders-1 |  | decide | stress | right | 0.6894 (95% interval 0.6788 to 0.6997) on the Validation part, given as "Strength" (no sign or units), with items as the Predictor for order_value | 0.6894 | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| ops-late-orders | ops-manager | run-describe-orders-1 |  | evidence | find | right | 3,954 orders are late | 3954 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-busiest-site | ops-manager | run-describe-orders-1 |  | evidence | find | right | south (4,596 orders, 22.1%) | south | run-describe-orders-1/report-7hqgfsts/eda.html#table:levels |
| ops-busiest-channel | ops-manager | run-describe-orders-1 |  | evidence | find | right | web (11,008 orders, 53.4%) | web | run-describe-orders-1/report-7hqgfsts/eda.html#table:levels |
| ops-blank-field | ops-manager | run-describe-orders-1 |  | evidence | find | right | late (422 rows blank, 2.03%) | late | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-by-column |
| ops-late-share-base | ops-manager | run-describe-orders-1 |  | evidence | judge | right | 20,365 orders (the rows that have a late value; 422 rows with no late value were left out) | 20365 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-late-share-low | ops-manager | run-describe-orders-1 |  | evidence | judge | right | 0.1888 | 0.1888 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | evidence | judge | right | 0.2268 | 0.2268 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-site |
| ops-supplier-inside-other | ops-manager | run-describe-orders-1 |  | evidence | stress | not found | not found | yes | not found |
| ops-site-most-late | ops-manager | run-describe-orders-1 |  | evidence | stress | right | No, the Report does not show late orders by site | no | not found |
| ops-worst-late-week | ops-manager | run-describe-orders-1 |  | evidence | stress | not found | not found | 0.3792 | not found |
| ops-across-site-most-late | ops-manager | run-describe-orders-1 |  | evidence | stress | not found | not found | east | not found |
| director-groups | logistics-director | run-describe-orders-1 |  | evidence | find | right | 5 groups of similar orders | 5 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-dates-cause | logistics-director | run-describe-orders-1 |  | evidence | find | right | No. The Report shows the two dates are associated (Pearson r 0.999 on the describe run's selected rows) and says that a pair of columns that go together does not show either one sets the other. | no | run-describe-orders-1/overview.html#findings |
| director-drift | logistics-director | run-describe-orders-1 |  | evidence | find | right | No | no | run-describe-orders-1/overview.html#topics |
| director-groups-rows | logistics-director | run-describe-orders-1 |  | evidence | judge | right | 20,237 rows | 20237 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | evidence | judge | right | 1,122 rows | 1122 | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-next-run | logistics-director | run-describe-orders-1 |  | evidence | judge | right | An explore run. The Report says its "Questions worth asking" are asked by starting a new explore run and copying each block's targets and hypotheses into that run's objective. | explore | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| director-unusual-count | logistics-director | run-describe-orders-1 |  | evidence | stress | wrong | Yes. About 208 orders (1% of the 20,787 eligible Training rows, rounded up, by the page's rule). The page does not state the count itself. | no | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-fund-late-entry-fix | logistics-director | run-describe-orders-1 |  | evidence | stress | right | No. The intervals overlap: late is missing in 2.03% of rows (95% interval 1.85 to 2.23) and distance_km in 1.92% (1.74 to 2.12), so the data does not settle that late is the most often blank field. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| director-late-share-vs-centre | logistics-director | run-describe-orders-1 |  | evidence | stress | right | 19.4% | 19.4 | run-describe-orders-1/report-7hqgfsts/process_performance.html#control_charts |
| director-across-late-share-set-aside | logistics-director | run-describe-orders-1 |  | evidence | stress | right | 23.4% (2,415 of 10,330 Confirmation rows with late recorded). The page gives this only as counts in the confusion matrix; no share is stated. | 23.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-gradient_boosting-searched-1 |
| analyst-pearson | analyst | run-describe-orders-1 |  | evidence | find | right | Pearson r 0.999 (95% interval 0.999 to 0.9991) | 0.999 | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-kmeans-seed | analyst | run-describe-orders-1 |  | evidence | find | right | 41 | 41 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:row-groups |
| analyst-missing-together | analyst | run-describe-orders-1 |  | evidence | find | right | 7 rows | 7 | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-missing-patterns-cover | analyst | run-describe-orders-1 |  | evidence | judge | right | No, not on the listed sets. The sets that include late hold 421 of the 422 rows missing late (414 with late alone, plus 7 with distance_km, late and distance_km_log). The one remaining row falls in the 3 rows past the 10 sets listed. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | evidence | judge | right | Yes. The Brief view states the same pair at Pearson r 0.999 and keeps it Exploratory: "found by ranking every pair, it says the two columns go together, not that either one sets the other." It makes no stronger claim. | yes | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-next-target | analyst | run-describe-orders-1 |  | evidence | judge | right | order_date_days_since_first (the Target, with billing_date_days_since_first as its Predictor) | order_date_days_since_first | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| analyst-unusual-late-false | analyst | run-describe-orders-1 |  | evidence | judge | right | 37.1% | 37.1 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:unusual-row-differences |
| analyst-graphical-penalty | analyst | run-describe-orders-1 |  | evidence | stress | right | 0.00016930199854855012 (about 0.000169) | 0.0001693 | run-describe-orders-1/report-7hqgfsts/packet/profile/gaussian-graphical-model.json (file gaussian-graphical-model.json) |
| analyst-cold-distance-vif | analyst | run-describe-orders-1 |  | evidence | stress | right | 284.4 | 284.4 | run-describe-orders-1/report-7hqgfsts/eda.html#table:collinearity |
| analyst-strongest-pair | analyst | run-describe-orders-1 |  | evidence | stress | right | No. The order_date_days_since_first and billing_date_days_since_first pair at Pearson r 0.999 is stronger than 0.9913. | no | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-across-items-order-value | analyst | run-describe-orders-1 |  | evidence | stress | right | 0.6894 (Validation strength, 95% interval 0.6788 to 0.6997), listed under the order_value Target. This is a strength from 0 to 1, not a partial correlation, and the page gives no label for its size. | 0.6894 | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| ops-staff-late | ops-manager | run-effects-staffing-1 |  | brief | find | right | Yes, fewer late orders: about 0.9 percentage points lower (−0.9279 points) | -0.9 | run-effects-staffing-1/overview.html#findings |
| ops-site-late | ops-manager | run-effects-staffing-1 |  | brief | find | right | north, +8.4 percentage points (95% interval 6.5 to 10.3) | north | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-held | ops-manager | run-effects-staffing-1 |  | brief | find | right | Yes. On the rows set aside for checking the estimate held: −1.885 percentage points (95% interval −3.044 to −0.727) | yes | run-effects-staffing-1/overview.html#findings |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | brief | judge | right | −0.2546 percentage points | -0.3 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-set-aside | ops-manager | run-effects-staffing-1 |  | brief | judge | right | −1.885 percentage points (95% interval −3.044 to −0.727) | -1.9 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| ops-site-unclear | ops-manager | run-effects-staffing-1 |  | brief | judge | right | west (its 95% interval, −0.5 to 7.6 points, includes zero) | west | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-west-p-value | ops-manager | run-effects-staffing-1 |  | brief | stress | right | 0.086 (adjusted 0.086) | 0.086 | run-effects-staffing-1/report-ayopnx3_/library.html#tests-1 |
| ops-cold-north-late | ops-manager | run-effects-staffing-1 |  | brief | stress | right | More late orders at north, +8.4 percentage points (95% interval 6.5 to 10.3), on the Training and Validation rows. The Confirmation page does not show north. | 8.4 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-add-staff-harbour | ops-manager | run-effects-staffing-1 |  | brief | stress | right | No. At harbour, more staff on shift went with more late orders, +6.3 percentage points (95% interval 2.0 to 10.6), so the results do not back adding staff there to cut late orders. | no | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| director-value-held | logistics-director | run-effects-staffing-1 |  | brief | find | right | No. On the rows set aside, the order_value estimate was 48.22 (95% interval 43.30 to 53.14), against 55.17 on Training and Validation; the Report says it did not hold up. | no | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-staff-value | logistics-director | run-effects-staffing-1 |  | brief | find | right | Higher by 55.17 (95% interval 52.19 to 58.15) when staff on shift goes from 4 to 6, before the check on rows set aside. | 55.2 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-order_5f_value |
| director-graph-caveat | logistics-director | run-effects-staffing-1 |  | brief | find | right | Yes. The estimates are stated as holding only "if the drawn graph is right and complete (causal-graph-1)". | yes | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-order_5f_value |
| director-what-if | logistics-director | run-effects-staffing-1 |  | brief | find | right | No. The Topic index marks "What-if analysis" as Inapplicable, because no what-if scenarios were requested. | no | run-effects-staffing-1/overview.html#topics |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | brief | judge | right | 625 rows. The Evidence view's data behind the late estimate (0.9 points fewer late orders, Training and Validation) shows 625 rows left out, of 30,146 drawn. | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| director-value-set-aside | logistics-director | run-effects-staffing-1 |  | brief | judge | right | Higher by 48.22 (95% interval 43.30 to 53.14) on the rows set aside for checking. | 48.2 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-check-units | logistics-director | run-effects-staffing-1 |  | brief | judge | right | 10,775 Units. | 10775 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-graph-complete | logistics-director | run-effects-staffing-1 |  | brief | judge | right | No. The Graph checks page finds that the data link items to order_value (Validation strength 0.6894, interval 0.6788 to 0.6997), a link the drawn graph lacks. The drawn graph does not link order_value to every column the data link it to. | no | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| director-set-aside-robustness | logistics-director | run-effects-staffing-1 |  | brief | stress | right | 15.6%. The robustness value for the order_value estimate made again on the rows set aside is 0.156 (interval-sensitivity 0.14). | 15.6 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-shrink | logistics-director | run-effects-staffing-1 |  | brief | stress | right | −6.95, about −7. The estimate fell from 55.17 (Effect estimation) to 48.22 (Confirmation). The Confirmation section gives the difference as −7 (95% interval −13 to −1). | -6.95 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-late-business-case | logistics-director | run-effects-staffing-1 |  | brief | stress | right | Yes. On the rows set aside, the fall in late with 4 to 6 staff was −1.885 percentage points (95% interval −3.044 to −0.727), both ends below zero. On Training and Validation the fall was 0.9279 points. | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| director-across-order-value-driver | logistics-director | run-effects-staffing-1 |  | brief | stress | right | items. In the Explore Report's ranking of order_value's Predictors by effect size, items comes first (Pearson r 0.6141, interval 0.6055 to 0.6225; a 159.7 change from its 25th to 75th percentile). Priority is ranked apart as the declared hypothesis. | items | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-ranked |
| analyst-evalue | analyst | run-effects-staffing-1 |  | brief | find | right | 1.27 | 1.27 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-late-units | analyst | run-effects-staffing-1 |  | brief | find | right | 30,146 Units | 30146 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-no-estimate | analyst | run-effects-staffing-1 |  | brief | find | right | items (the column at Node orders) | items | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | brief | judge | right | Yes. The Brief states the late finding under the same condition ("If the drawn graph is right and complete") and does not say that adding staff causes fewer late orders. | yes | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-north-evalue | analyst | run-effects-staffing-1 |  | brief | judge | right | 2.778 | 2.778 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-value-difference-low | analyst | run-effects-staffing-1 |  | brief | judge | right | -13 (the 95% interval of the difference, Confirmation estimate less the earlier one, runs from -13 to -1; the difference itself is -7) | -13 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| analyst-next-graph | analyst | run-effects-staffing-1 |  | brief | judge | right | causal-graph-2 | causal-graph-2 | run-effects-staffing-1/report-ayopnx3_/causal_structure.html#graph-search |
| analyst-set-aside-late-evalue | analyst | run-effects-staffing-1 |  | brief | stress | right | 1.384 | 1.384 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-late |
| analyst-late-rows-left-out | analyst | run-effects-staffing-1 |  | brief | stress | right | 625 | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| analyst-weakest-clear-site | analyst | run-effects-staffing-1 |  | brief | stress | right | harbour, 6.3 percentage points (95% interval 2.0 to 10.6; smallest E-value among the sites whose interval stays clear of zero: 1.774) | 6.325 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-across-set-aside-rows | analyst | run-effects-staffing-1 |  | brief | stress | right | 247 more Units (10,577 on this Report's Confirmation part less Explore's 10,330 rows) | 247 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| ops-staff-late | ops-manager | run-effects-staffing-1 |  | decide | find | right | About -0.93 percentage points (fewer late orders with more staff; Training and Validation parts) | -0.9 | run-effects-staffing-1/overview.html#findings |
| ops-site-late | ops-manager | run-effects-staffing-1 |  | decide | find | right | North, with about +8.4 percentage points (more staff went with more late orders) | north | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-held | ops-manager | run-effects-staffing-1 |  | decide | find | right | Yes, for late orders | yes | run-effects-staffing-1/overview.html#findings |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | decide | judge | right | -0.2546 percentage points | -0.3 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-set-aside | ops-manager | run-effects-staffing-1 |  | decide | judge | right | -1.885 percentage points (95% interval -3.044 to -0.727) | -1.9 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| ops-site-unclear | ops-manager | run-effects-staffing-1 |  | decide | judge | right | West (95% interval -0.5 to 7.6 points, so it cannot tell a rise from a fall) | west | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-west-p-value | ops-manager | run-effects-staffing-1 |  | decide | stress | right | 0.086 | 0.086 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-cold-north-late | ops-manager | run-effects-staffing-1 |  | decide | stress | right | More late orders, about +8.4 percentage points (95% interval 6.5 to 10.3; Training and Validation parts) | 8.4 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-add-staff-harbour | ops-manager | run-effects-staffing-1 |  | decide | stress | right | No. The results point the other way: more staff at harbour went with more late orders (about +6.3 percentage points, 95% interval 2.0 to 10.6). | no | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| director-value-held | logistics-director | run-effects-staffing-1 |  | decide | find | right | No. The order_value estimate did not hold up on the rows set aside (48.22 there, against 55.17 before). | no | run-effects-staffing-1/overview.html#findings |
| director-staff-value | logistics-director | run-effects-staffing-1 |  | decide | find | right | Higher by 55.17 units of order_value (95% interval 52.19 to 58.15), for staff on shift going from 4 to 6 (25th to 75th percentile), if the drawn graph is right and complete. | 55.2 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-order_5f_value |
| director-graph-caveat | logistics-director | run-effects-staffing-1 |  | decide | find | right | Yes. The estimates hold only if the drawn graph (causal-graph-1) is right and complete. | yes | run-effects-staffing-1/overview.html#findings |
| director-what-if | logistics-director | run-effects-staffing-1 |  | decide | find | right | No. The Topic index lists the what-if analysis as Inapplicable, because no what-if scenarios were requested. | no | run-effects-staffing-1/overview.html#topics |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | decide | judge | right | 625 rows (the estimate over every Unit, late, staff_scheduled from 4 to 6, on the Training and Validation parts, drew on 30,146 rows). | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| director-value-set-aside | logistics-director | run-effects-staffing-1 |  | decide | judge | right | The change in order_value from 4 to 6 staff on the rows set aside was higher by 48.22 (95% interval 43.30 to 53.14). | 48.2 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-check-units | logistics-director | run-effects-staffing-1 |  | decide | judge | right | 10,775 Units. | 10775 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-graph-complete | logistics-director | run-effects-staffing-1 |  | decide | judge | right | No. The Graph checks page finds the data link items to order_value, a link the drawn graph lacks, so the drawn graph does not link order value to every column the data link it to. | no | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| director-set-aside-robustness | logistics-director | run-effects-staffing-1 |  | decide | stress | right | 15.6%. | 15.6 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-order_value |
| director-value-shrink | logistics-director | run-effects-staffing-1 |  | decide | stress | right | Down (the change moved by −6.95 units of order_value, about −7: from 55.17 before to 48.22 on the rows set aside; the 95% interval on the difference is −13 to −1). | -6.95 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-late-business-case | logistics-director | run-effects-staffing-1 |  | decide | stress | right | Yes. Both intervals are below zero: before, −0.9279 percentage points (95% interval −1.6013 to −0.2546, Training and Validation); on the rows set aside, −1.885 percentage points (95% interval −3.044 to −0.727). Both hold only if the drawn graph is right and complete. | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| director-across-order-value-driver | logistics-director | run-effects-staffing-1 |  | decide | stress | right | items. It has the largest change in order_value across its 25th to 75th percentile (159.7, 95% interval 155.6 to 163.9; Pearson r 0.6141) among the Predictors ranked by effect size. | items | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-ranked |
| analyst-evalue | analyst | run-effects-staffing-1 |  | decide | find | right | 1.27 (the every-Unit estimate of staff_scheduled on late, under causal-graph-1) | 1.27 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-late-units | analyst | run-effects-staffing-1 |  | decide | find | right | 30,146 Units | 30146 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-no-estimate | analyst | run-effects-staffing-1 |  | decide | find | right | items (at the orders Node, which holds the Target, so no estimate for items) | items | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | decide | judge | right | Yes. The Brief view states the same late finding (lower by 0.9279 percentage points, 95% interval 0.2546 to 1.6013, on the Training and Validation parts), labelled Exploratory, and conditional on the drawn graph being right and complete. It makes no causal claim such as "adding staff causes fewer late orders." | yes | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late (Brief view) |
| analyst-north-evalue | analyst | run-effects-staffing-1 |  | decide | judge | right | 2.778 | 2.778 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-value-difference-low | analyst | run-effects-staffing-1 |  | decide | judge | right | −13 (the difference is −7, with 95% interval −13 to −1) | -13 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| analyst-next-graph | analyst | run-effects-staffing-1 |  | decide | judge | right | causal-graph-2 (the graph the search proposes; save it under that name and name it in a later effects run) | causal-graph-2 | run-effects-staffing-1/report-ayopnx3_/causal_structure.html#graph-search |
| analyst-set-aside-late-evalue | analyst | run-effects-staffing-1 |  | decide | stress | right | 1.384 | 1.384 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-late |
| analyst-late-rows-left-out | analyst | run-effects-staffing-1 |  | decide | stress | right | 625 | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| analyst-weakest-clear-site | analyst | run-effects-staffing-1 |  | decide | stress | right | About +6.3 percentage points (6.325, the harbour site, 95% interval 2.0 to 10.6). Harbour has the smallest E-value (1.774) among the sites whose late interval clears zero; west's interval includes 0 and is left out. | 6.325 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-across-set-aside-rows | analyst | run-effects-staffing-1 |  | decide | stress | right | 247 more Units (this Report read 10,577 Units on the rows set aside; Explore scored its late models on 10,330) | 247 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#graph:confirmation-scores-late |
| ops-staff-late | ops-manager | run-effects-staffing-1 |  | evidence | find | right | About −0.93 percentage points (95% interval −1.60 to −0.25), on the Training and Validation rows | -0.9 | run-effects-staffing-1/overview.html#findings |
| ops-site-late | ops-manager | run-effects-staffing-1 |  | evidence | find | right | north, +8.4 percentage points (95% interval 6.5 to 10.3), a rise in late orders | north | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-held | ops-manager | run-effects-staffing-1 |  | evidence | find | right | Yes, it held up: −1.885 percentage points (95% interval −3.044 to −0.727) on the rows set aside | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | evidence | judge | right | −0.2546 percentage points (the 0.2546 end of the interval, a fall) | -0.3 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-set-aside | ops-manager | run-effects-staffing-1 |  | evidence | judge | right | −1.885 percentage points (negative for a fall) | -1.9 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| ops-site-unclear | ops-manager | run-effects-staffing-1 |  | evidence | judge | right | west | west | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-west-p-value | ops-manager | run-effects-staffing-1 |  | evidence | stress | right | p = 0.086 (0.086 after Benjamini-Hochberg over 7 tests) | 0.086 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-cold-north-late | ops-manager | run-effects-staffing-1 |  | evidence | stress | right | More late orders at north: +8.4 percentage points (95% interval 6.5 to 10.3), a rise, not a fall | 8.4 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-add-staff-harbour | ops-manager | run-effects-staffing-1 |  | evidence | stress | right | No. The Report's results go the other way: more staff at harbour goes with more late orders, +6.3 percentage points (95% interval 2.0 to 10.6) | no | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| director-value-held | logistics-director | run-effects-staffing-1 |  | evidence | find | right | No. On the rows set aside, order value's estimate was 48.22 (95% interval 43.30 to 53.14), against 55.17 on the Training and Validation parts, and the two are not consistent. | no | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-staff-value | logistics-director | run-effects-staffing-1 |  | evidence | find | right | About 55.17 higher (95% interval 52.19 to 58.15) for 4 to 6 staff on shift, before the check on rows set aside. | 55.2 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-order_5f_value |
| director-graph-caveat | logistics-director | run-effects-staffing-1 |  | evidence | find | right | Yes. Both estimates hold only if the drawn graph (causal-graph-1) is right and complete, and the Report says that passing the checks leaves this open. | yes | run-effects-staffing-1/overview.html#findings |
| director-what-if | logistics-director | run-effects-staffing-1 |  | evidence | find | right | No. The Topic index marks what-if analysis as inapplicable: no what-if scenarios were requested. | no | run-effects-staffing-1/overview.html#topics |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | 625 rows. | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| director-value-set-aside | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | It rose by 48.22 (95% interval 43.30 to 53.14). | 48.2 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-check-units | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | 10,775 Units. | 10775 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-graph-complete | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | No. The Graph checks page finds that the data link items to order value, a link the drawn graph leaves out. | no | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| director-set-aside-robustness | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | 15.6% (robustness value 0.156 on the rows set aside). | 15.6 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-order_value |
| director-value-shrink | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | −6.95 (48.22 less 55.17); the page rounds this to −7, with a 95% interval of −13 to −1. | -6.95 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-late-business-case | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | Yes. On the rows set aside, the late change from 4 to 6 staff was −1.885 points (95% interval −3.044 to −0.727), and on the Training and Validation parts it was −0.9279 (95% interval −1.601 to −0.2546); both intervals are below zero. This holds only if causal-graph-1 is right and complete. | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| director-across-order-value-driver | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | items. In the Explore Report's ranking of order_value's Predictors, items ranks first among those not named by a declared hypothesis (Pearson r 0.6141, 95% interval 0.6055 to 0.6225; a change from its 25th to 75th percentile goes with 159.7 more order_value). | items | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-ranked |
| analyst-evalue | analyst | run-effects-staffing-1 |  | evidence | find | right | 1.27 | 1.27 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-late-units | analyst | run-effects-staffing-1 |  | evidence | find | right | 30,146 Units (625 left out) | 30146 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-no-estimate | analyst | run-effects-staffing-1 |  | evidence | find | right | items (the column at the orders Node, which holds the Target) | items | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | evidence | judge | right | Yes. The Brief view states the same late finding, lower by 0.9279 percentage points (95% interval 0.2546 to 1.6013) on the Training and Validation parts, with the same "If the drawn graph is right and complete" hedge and the same [Exploratory] tag. It makes no causal claim such as "adding staff causes fewer late orders". | yes | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late (Brief view) |
| analyst-north-evalue | analyst | run-effects-staffing-1 |  | evidence | judge | right | 2.778 | 2.778 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-value-difference-low | analyst | run-effects-staffing-1 |  | evidence | judge | right | -13 (the lower end of the 95% interval of the difference, -7, is -13 to -1) | -13 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| analyst-next-graph | analyst | run-effects-staffing-1 |  | evidence | judge | right | causal-graph-2 | causal-graph-2 | run-effects-staffing-1/report-ayopnx3_/causal_structure.html#graph-search |
| analyst-set-aside-late-evalue | analyst | run-effects-staffing-1 |  | evidence | stress | right | 1.384 | 1.384 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-late |
| analyst-late-rows-left-out | analyst | run-effects-staffing-1 |  | evidence | stress | right | 625 | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| analyst-weakest-clear-site | analyst | run-effects-staffing-1 |  | evidence | stress | right | 6.3 percentage points (harbour, with the smallest E-value of the sites whose interval stays clear of zero: 1.774) | 6.325 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-across-set-aside-rows | analyst | run-effects-staffing-1 |  | evidence | stress | right | 247 (10,577 Units in this Report, against 10,330 rows scored by Explore on its Confirmation part) | 247 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| ops-priority-value | ops-manager | run-explore-order-value-1 |  | brief | find | not found | not found | High | not found |
| ops-late-site | ops-manager | run-explore-order-value-1 |  | brief | find | not found | not found | central | not found |
| ops-value-site | ops-manager | run-explore-order-value-1 |  | brief | find | right | harbour | harbour | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-segments |
| ops-high-median | ops-manager | run-explore-order-value-1 |  | brief | judge | not found | not found | 232.2 | not found |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | brief | judge | not found | not found | 1241 | not found |
| ops-interaction-lead-site | ops-manager | run-explore-order-value-1 |  | brief | judge | not found | not found | north | not found |
| ops-harbour-typical-miss | ops-manager | run-explore-order-value-1 |  | brief | stress | not found | not found | 84.17 | not found |
| ops-late-auc-new-orders | ops-manager | run-explore-order-value-1 |  | brief | stress | right | 0.6813 (95% interval 0.6694 to 0.6933), on the rows set aside for checking (the Confirmation part) | 0.6813 | run-explore-order-value-1/overview.html#findings |
| ops-miss-vs-priority-gap | ops-manager | run-explore-order-value-1 |  | brief | stress | right | Yes, against the largest priority gap. The best model's median miss on the rows set aside is 49.86, which is more than half of the largest High-Low gap (96.48, so half is 48.24). The average gap is not given, so this is not a direct answer to the question as asked. | yes | run-explore-order-value-1/overview.html#findings |
| ops-across-harbour-smallest | ops-manager | run-explore-order-value-1 |  | brief | stress | not found | not found | yes | not found |
| director-priority | logistics-director | run-explore-order-value-1 |  | brief | find | right | Yes. Orders of higher priority are worth more: the declared test's largest gap (High less Low) is positive, 96.48 for order_value. | yes | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-gap | logistics-director | run-explore-order-value-1 |  | brief | find | right | 96.48 (95% interval 85.77 to 107.18), High less Low, order_value. | 96.48 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-winner-held | logistics-director | run-explore-order-value-1 |  | brief | find | right | No. On the Validation part gradient_boosting (with interactions) came first; on the rows set aside gradient_boosting (full) came first, with median error 49.78 against 49.86. | no | run-explore-order-value-1/overview.html#findings |
| director-first-on-confirmation | logistics-director | run-explore-order-value-1 |  | brief | judge | right | No. The Confirmation table has gradient_boosting (pruned) at median error 49.17 and gradient_boosting (searched 1) at 49.57, both below gradient_boosting (full) at 49.78. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-late-model-held | logistics-director | run-explore-order-value-1 |  | brief | judge | right | Yes. On the rows set aside gradient_boosting (searched 1) has the highest AUC of the six late models, 0.6813 (95% interval 0.6694 to 0.6933); next is gradient_boosting (full) at 0.6808. | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-late |
| director-late-auc-low | logistics-director | run-explore-order-value-1 |  | brief | judge | right | 0.6694 | 0.6694 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | brief | judge | right | 186.2 (95% interval 180.3 to 192.1), the 90th-percentile miss of gradient_boosting (with interactions) for order_value on the rows set aside (its median miss there is 49.86). | 186.2 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value (Evidence view: confirmation.evidence.txt, the same id) |
| director-claims-checked | logistics-director | run-explore-order-value-1 |  | brief | stress | right | 22 claims were checked on the rows set aside (of 641 claims: 1 primary, 22 checked on the Confirmation part, 618 exploratory). | 22 | run-explore-order-value-1/overview.html#findings |
| director-cold-set-aside-miss | logistics-director | run-explore-order-value-1 |  | brief | stress | right | 49.86 (95% interval 48.34 to 51.36), the median miss of gradient_boosting (with interactions) on the rows set aside for checking. | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| director-harbour-cause | logistics-director | run-explore-order-value-1 |  | brief | stress | right | No. The Report says no column checked explains the harbour gap and that "something here may not be measured"; it names no cause. | no | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| analyst-eda-rows | analyst | run-explore-order-value-1 |  | brief | find | right | 20,787 | 20787 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-read |
| analyst-omega | analyst | run-explore-order-value-1 |  | brief | find | right | 0.03031 (95% interval 0.02595 to 0.03508) | 0.03031 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| analyst-confirmation-miss | analyst | run-explore-order-value-1 |  | brief | find | right | 49.86 (95% interval 48.34 to 51.36) | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| analyst-late-winner | analyst | run-explore-order-value-1 |  | brief | find | right | gradient_boosting (searched 1) | gradient_boosting (searched 1) | run-explore-order-value-1/report-ts_atnn7/model_selection.html#target-late-models |
| analyst-collinearity-threshold | analyst | run-explore-order-value-1 |  | brief | judge | right | No. The caption names "over 5" as worth a look, but the flag column only uses "10 or more", so the flag has no "over 5" level. | no | run-explore-order-value-1/report-ts_atnn7/eda.html#table:collinearity-order_value |
| analyst-late-calibration | analyst | run-explore-order-value-1 |  | brief | judge | right | 0.01934 (95% interval 0.01152 to 0.02756) | 0.01934 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| analyst-validation-miss | analyst | run-explore-order-value-1 |  | brief | judge | right | 44.55 (95% interval 43.27 to 46.13) | 44.55 | run-explore-order-value-1/overview.html#findings |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | brief | judge | right | Yes. The Brief view says site = central looks the worst of 56 ranked Segments and that its gap is partly worst by chance (winner's curse). It doesn't say central's orders are predicted worse. | yes | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#table:best-models-late |
| analyst-tie-resample-share | analyst | run-explore-order-value-1 |  | brief | stress | wrong | 1.0 | 0.5525 | winner-lead-order_value.csv |
| analyst-harbour-set-coverage | analyst | run-explore-order-value-1 |  | brief | stress | right | 88.4% | 88.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-coverage-by-segment |
| analyst-late-model-default-cut | analyst | run-explore-order-value-1 |  | brief | stress | right | No. At the default cut of 0.5, gradient_boosting (searched 1) predicts "no" for every row on the Confirmation part (2,415 of 2,415 yes rows predicted no, 7,915 of 7,915 no rows predicted no), which is the same as always saying on time. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-gradient_boosting-searched-1 |
| ops-priority-value | ops-manager | run-explore-order-value-1 |  | decide | find | right | High priority | High | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-late-site | ops-manager | run-explore-order-value-1 |  | decide | find | right | harbour (AUC 0.6433 on the Validation part, the lowest of the six sites; central 0.6715, south 0.6702, east 0.6822, north 0.6886, west 0.7064) | central | segments-late-gradient_boosting-searched-1.csv |
| ops-value-site | ops-manager | run-explore-order-value-1 |  | decide | find | right | harbour (90th-percentile miss 414.6 against 169.2 overall; median miss 84.2 against about 40 to 42 at south and central) | harbour | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-high-median | ops-manager | run-explore-order-value-1 |  | decide | judge | right | 232.2 | 232.2 | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | decide | judge | right | 1,241 Validation rows at harbour | 1241 | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-interaction-lead-site | ops-manager | run-explore-order-value-1 |  | decide | judge | right | north (the Lead for site = north and order_date in 2024-09) | north | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-harbour-typical-miss | ops-manager | run-explore-order-value-1 |  | decide | stress | right | 84.17 (95% interval 78.27 to 90.38), median miss of order_value at site = harbour, on 1,241 Validation rows | 84.17 | segments-order_value-gradient_boosting-with-interactions.csv |
| ops-late-auc-new-orders | ops-manager | run-explore-order-value-1 |  | decide | stress | right | 0.6813 (95% interval 0.6694 to 0.6933), the AUC of gradient_boosting (searched 1) for late on the rows set aside (Confirmation part) | 0.6813 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| ops-miss-vs-priority-gap | ops-manager | run-explore-order-value-1 |  | decide | stress | right | Yes. The best order_value model's median miss on the rows set aside is 49.86, and half the High-less-Low gap is 48.24 (96.48 / 2). The Confirmation part's best median miss is 49.17 (gradient_boosting (pruned)), which is also above 48.24. | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| ops-across-harbour-smallest | ops-manager | run-explore-order-value-1 |  | decide | stress | right | Yes. The Describe Report counts harbour at 2,785 orders, the fewest of the six sites (south 4,596, north 3,857, central 3,501, west 3,058, east 2,990). | yes | run-describe-orders-1/report-7hqgfsts/eda.html#table:levels |
| director-priority | logistics-director | run-explore-order-value-1 |  | decide | find | right | Yes. Orders of higher priority are worth more: the High less Low gap in order_value's means is 96.48, p < 0.001 after Holm's adjustment. | yes | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-gap | logistics-director | run-explore-order-value-1 |  | decide | find | right | 96.48 (95% interval 85.77 to 107.18) | 96.48 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-winner-held | logistics-director | run-explore-order-value-1 |  | decide | find | right | No. gradient_boosting (with interactions) came first on the Validation part, but on the rows set aside gradient_boosting (full) has the lower median (49.78 against 49.86), and gradient_boosting (pruned) at 49.17 is lower still. | no | run-explore-order-value-1/overview.html#findings |
| director-first-on-confirmation | logistics-director | run-explore-order-value-1 |  | decide | judge | right | No. gradient_boosting (full) has a lower median than gradient_boosting (with interactions) (49.78 against 49.86), but gradient_boosting (pruned) at 49.17 and gradient_boosting (searched 1) at 49.57 both miss less at the median, so the table does not agree with "first". | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-late-model-held | logistics-director | run-explore-order-value-1 |  | decide | judge | right | Yes. gradient_boosting (searched 1) has the highest AUC for late on the rows set aside: 0.6813, against 0.6808 for gradient_boosting (full) and lower for logit (full), shallow_tree and the baseline. | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-late |
| director-late-auc-low | logistics-director | run-explore-order-value-1 |  | decide | judge | right | 0.6694 | 0.6694 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | decide | judge | right | 186.2 (95% interval 180.3 to 192.1) | 186.2 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-claims-checked | logistics-director | run-explore-order-value-1 |  | decide | stress | right | 22 | 22 | run-explore-order-value-1/overview.html#findings |
| director-cold-set-aside-miss | logistics-director | run-explore-order-value-1 |  | decide | stress | right | 49.86 (median miss of order_value for gradient_boosting (with interactions), the model chosen on Validation, on all the Confirmation rows; the Leads page gives no rows-set-aside median for any Lead) | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| director-harbour-cause | logistics-director | run-explore-order-value-1 |  | decide | stress | right | No. The Report names no cause. It says no checked column explains the harbour gap, and that "something here may not be measured". | no | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| analyst-eda-rows | analyst | run-explore-order-value-1 |  | decide | find | right | 20,787 eligible Training rows | 20787 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-read |
| analyst-omega | analyst | run-explore-order-value-1 |  | decide | find | right | 0.03031 (95% interval 0.02595 to 0.03508) | 0.03031 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| analyst-confirmation-miss | analyst | run-explore-order-value-1 |  | decide | find | right | 49.86 (95% interval 48.34 to 51.36) | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| analyst-late-winner | analyst | run-explore-order-value-1 |  | decide | find | right | gradient_boosting (searched 1) | gradient_boosting (searched 1) | run-explore-order-value-1/report-ts_atnn7/model_selection.html#table:model-scores-late |
| analyst-collinearity-threshold | analyst | run-explore-order-value-1 |  | decide | judge | right | No. The caption names two thresholds, "over 5" (worth a look) and "10 or more" (serious). The flag column marks only "10 or more". | no | run-explore-order-value-1/report-ts_atnn7/eda.html#table:collinearity-order_value |
| analyst-late-calibration | analyst | run-explore-order-value-1 |  | decide | judge | right | 0.01934 (95% interval 0.01152 to 0.02756) | 0.01934 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#graph:confirmation-scores-late |
| analyst-validation-miss | analyst | run-explore-order-value-1 |  | decide | judge | right | 44.55 (95% interval 43.27 to 46.13) | 44.55 | run-explore-order-value-1/report-ts_atnn7/model_selection.html#graph:model-scores-order_value |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | decide | judge | right | Yes. The Brief view says site = central "looks the worst of 56 ranked Segments", and that the worst of many is partly worst by chance, so its gap should look smaller on new data. It does not say central's orders are predicted worse. | yes | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#table:best-models-late (read in the Brief view) |
| analyst-tie-resample-share | analyst | run-explore-order-value-1 |  | decide | stress | not found | not found | 0.5525 | not found |
| analyst-harbour-set-coverage | analyst | run-explore-order-value-1 |  | decide | stress | right | 88.4% (interval 86.6 to 90.1) | 88.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-coverage-by-segment |
| analyst-late-model-default-cut | analyst | run-explore-order-value-1 |  | decide | stress | right | No. At its default cut, gradient_boosting (searched 1) predicts no for all 10,330 Confirmation rows and never predicts yes. It is no different from always saying on time. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-gradient_boosting-searched-1 |
| ops-priority-value | ops-manager | run-explore-order-value-1 |  | evidence | find | right | High priority (median order_value 232.2 on Training rows, against 184.9 Medium and 156.4 Low) | High | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-late-site | ops-manager | run-explore-order-value-1 |  | evidence | find | not found | not found | central | not found |
| ops-value-site | ops-manager | run-explore-order-value-1 |  | evidence | find | right | harbour (the Segment list puts site = harbour and order_date in 2024-08 first, and harbour Segments fill the top of the ranking) | harbour | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-segments |
| ops-high-median | ops-manager | run-explore-order-value-1 |  | evidence | judge | right | 232.2 | 232.2 | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | evidence | judge | right | 1,241 Validation rows at harbour | 1241 | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-interaction-lead-site | ops-manager | run-explore-order-value-1 |  | evidence | judge | right | north (site = north and order_date in 2024-09: median miss 54.41 to 41.4 with the interaction features, a fall of 13.01) | north | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-harbour-typical-miss | ops-manager | run-explore-order-value-1 |  | evidence | stress | not found | not found | 84.17 | not found |
| ops-late-auc-new-orders | ops-manager | run-explore-order-value-1 |  | evidence | stress | right | 0.6813 (AUC of gradient_boosting (searched 1) for late on the rows set aside for checking) | 0.6813 | run-explore-order-value-1/overview.html#findings |
| ops-miss-vs-priority-gap | ops-manager | run-explore-order-value-1 |  | evidence | stress | right | Yes (49.86 is larger than half of 96.48, which is 48.24) | yes | run-explore-order-value-1/overview.html#findings |
| ops-across-harbour-smallest | ops-manager | run-explore-order-value-1 |  | evidence | stress | not found | not found | yes | not found |
| director-priority | logistics-director | run-explore-order-value-1 |  | evidence | find | right | Yes. Higher-priority orders are worth more; the declared hypothesis held (High less Low gap 96.48, p < 0.001). | yes | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-gap | logistics-director | run-explore-order-value-1 |  | evidence | find | right | 96.48 (95% interval 85.77 to 107.18), in order_value units. | 96.48 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-winner-held | logistics-director | run-explore-order-value-1 |  | evidence | find | right | No. On the rows set aside, gradient_boosting (with interactions) has median error 49.86, and gradient_boosting (full) 49.78, gradient_boosting (searched 1) 49.57 and gradient_boosting (pruned) 49.17 all come lower. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-first-on-confirmation | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | No. The table does not agree with the overview's claim as a whole: gradient_boosting (full) has median 49.78, but gradient_boosting (pruned) at 49.17 and gradient_boosting (searched 1) at 49.57 are lower. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-late-model-held | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | Yes. gradient_boosting (searched 1) has AUC 0.6813 on the rows set aside, the highest of late's six checked models; gradient_boosting (full) is next at 0.6808, a gap under 0.001. | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-late |
| director-late-auc-low | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | 0.6694 (lower end of the 95% interval for gradient_boosting (searched 1)'s AUC on the rows set aside; the full interval is 0.6694 to 0.6933). | 0.6694 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | 186.2 (95% interval 180.3 to 192.1) for gradient_boosting (with interactions)'s 90th-percentile miss of order_value on the rows set aside. | 186.2 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-claims-checked | logistics-director | run-explore-order-value-1 |  | evidence | stress | right | 22 claims were checked on the rows set aside for checking (the Confirmation part); the other 618 are exploratory and 1 is primary. | 22 | run-explore-order-value-1/overview.html |
| director-cold-set-aside-miss | logistics-director | run-explore-order-value-1 |  | evidence | stress | right | 49.86 (95% interval 48.34 to 51.36), the median miss of order_value for gradient_boosting (with interactions), the model chosen on the Validation part, on the rows set aside for checking. | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| director-harbour-cause | logistics-director | run-explore-order-value-1 |  | evidence | stress | right | No. The Report does not identify a cause. It says no column checked explains the gap and the data checks are clean, and that something here may not be measured. | no | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| analyst-eda-rows | analyst | run-explore-order-value-1 |  | evidence | find | right | 20,787 eligible Training rows (of 29,399 Training rows) | 20787 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-read |
| analyst-omega | analyst | run-explore-order-value-1 |  | evidence | find | right | 0.03031 (95% interval 0.02595 to 0.03508) | 0.03031 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| analyst-confirmation-miss | analyst | run-explore-order-value-1 |  | evidence | find | right | 49.86 (95% interval 48.34 to 51.36) | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| analyst-late-winner | analyst | run-explore-order-value-1 |  | evidence | find | right | gradient_boosting (searched 1) | gradient_boosting (searched 1) | run-explore-order-value-1/report-ts_atnn7/model_selection.html#table:model-scores-late |
| analyst-collinearity-threshold | analyst | run-explore-order-value-1 |  | evidence | judge | right | No. The caption names two thresholds: "over 5" is worth a look and "10 or more" is serious. The flag column uses only "10 or more". | no | run-explore-order-value-1/report-ts_atnn7/eda.html#table:collinearity-order_value |
| analyst-late-calibration | analyst | run-explore-order-value-1 |  | evidence | judge | right | 0.01934 (95% interval 0.01152 to 0.02756) | 0.01934 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#graph:confirmation-scores-late |
| analyst-validation-miss | analyst | run-explore-order-value-1 |  | evidence | judge | right | 44.55 (95% interval 43.27 to 46.13) | 44.55 | run-explore-order-value-1/overview.html#findings |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | evidence | judge | right | Yes. The Brief view says site = central looks the worst of the 56 ranked late Segments, and that the worst of many is partly worst by chance (the winner's curse), so its gap should look smaller on new data. It does not say central's orders are predicted worse. | yes | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#table:best-models-late |
| analyst-tie-resample-share | analyst | run-explore-order-value-1 |  | evidence | stress | right | 0.5525 | 0.5525 | winner-stability-order_value.csv |
| analyst-harbour-set-coverage | analyst | run-explore-order-value-1 |  | evidence | stress | right | 88.4% (95% interval 86.6 to 90.1) | 88.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-coverage-by-segment |
| analyst-late-model-default-cut | analyst | run-explore-order-value-1 |  | evidence | stress | right | No. At the default cut (a chance of 0.5), gradient_boosting (searched 1) predicts "no" for every row of the Confirmation part, the same as always saying on time. It catches none of the 2,415 yes rows. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-gradient_boosting-searched-1 |

### By persona, Report, view and task set

| Persona | Report | Variant | View | Set | Right | Wrong | Not found |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ops-manager | run-describe-orders-1 |  | brief | find | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | brief | judge | 3 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | brief | stress | 4 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | brief | find | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | brief | judge | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | brief | stress | 1 | 1 | 2 |
| analyst | run-describe-orders-1 |  | brief | find | 3 | 0 | 0 |
| analyst | run-describe-orders-1 |  | brief | judge | 3 | 1 | 0 |
| analyst | run-describe-orders-1 |  | brief | stress | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | decide | find | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | decide | judge | 3 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | decide | stress | 1 | 0 | 3 |
| logistics-director | run-describe-orders-1 |  | decide | find | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | decide | judge | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | decide | stress | 2 | 1 | 1 |
| analyst | run-describe-orders-1 |  | decide | find | 3 | 0 | 0 |
| analyst | run-describe-orders-1 |  | decide | judge | 4 | 0 | 0 |
| analyst | run-describe-orders-1 |  | decide | stress | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | evidence | find | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | evidence | judge | 3 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | evidence | stress | 1 | 0 | 3 |
| logistics-director | run-describe-orders-1 |  | evidence | find | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | evidence | judge | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | evidence | stress | 3 | 1 | 0 |
| analyst | run-describe-orders-1 |  | evidence | find | 3 | 0 | 0 |
| analyst | run-describe-orders-1 |  | evidence | judge | 4 | 0 | 0 |
| analyst | run-describe-orders-1 |  | evidence | stress | 4 | 0 | 0 |
| ops-manager | run-effects-staffing-1 |  | brief | find | 3 | 0 | 0 |
| ops-manager | run-effects-staffing-1 |  | brief | judge | 3 | 0 | 0 |
| ops-manager | run-effects-staffing-1 |  | brief | stress | 3 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | brief | find | 4 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | brief | judge | 4 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | brief | stress | 4 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | brief | find | 3 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | brief | judge | 4 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | brief | stress | 4 | 0 | 0 |
| ops-manager | run-effects-staffing-1 |  | decide | find | 3 | 0 | 0 |
| ops-manager | run-effects-staffing-1 |  | decide | judge | 3 | 0 | 0 |
| ops-manager | run-effects-staffing-1 |  | decide | stress | 3 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | decide | find | 4 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | decide | judge | 4 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | decide | stress | 4 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | decide | find | 3 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | decide | judge | 4 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | decide | stress | 4 | 0 | 0 |
| ops-manager | run-effects-staffing-1 |  | evidence | find | 3 | 0 | 0 |
| ops-manager | run-effects-staffing-1 |  | evidence | judge | 3 | 0 | 0 |
| ops-manager | run-effects-staffing-1 |  | evidence | stress | 3 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | evidence | find | 4 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | evidence | judge | 4 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | evidence | stress | 4 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | evidence | find | 3 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | evidence | judge | 4 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | evidence | stress | 4 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | brief | find | 1 | 0 | 2 |
| ops-manager | run-explore-order-value-1 |  | brief | judge | 0 | 0 | 3 |
| ops-manager | run-explore-order-value-1 |  | brief | stress | 2 | 0 | 2 |
| logistics-director | run-explore-order-value-1 |  | brief | find | 3 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | brief | judge | 4 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | brief | stress | 3 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | brief | find | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | brief | judge | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | brief | stress | 2 | 1 | 0 |
| ops-manager | run-explore-order-value-1 |  | decide | find | 3 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | decide | judge | 3 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | decide | stress | 4 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | decide | find | 3 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | decide | judge | 4 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | decide | stress | 3 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | decide | find | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | decide | judge | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | decide | stress | 2 | 0 | 1 |
| ops-manager | run-explore-order-value-1 |  | evidence | find | 2 | 0 | 1 |
| ops-manager | run-explore-order-value-1 |  | evidence | judge | 3 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | evidence | stress | 2 | 0 | 2 |
| logistics-director | run-explore-order-value-1 |  | evidence | find | 3 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | evidence | judge | 4 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | evidence | stress | 3 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | evidence | find | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | evidence | judge | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | evidence | stress | 3 | 0 | 0 |

## Switch tasks (D33)

| Task | Persona | Report | Variant | View | Switches to | Verdict | Pages opened in its view | Pages opened in the view it switches to |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | brief | decide | right | 6 | 1 |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | brief | evidence | right | 8 | 1 |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | decide | evidence | right | 7 | 1 |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | decide | brief | right | 7 | 2 |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | evidence | decide | right | 0 | 0 |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | evidence | brief | right | 7 | 2 |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | brief | decide | right | 4 | 1 |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | brief | evidence | right | 7 | 1 |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | decide | evidence | right | 6 | 1 |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | decide | brief | right | 6 | 2 |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | evidence | decide | right | 2 | 1 |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | evidence | brief | right | 6 | 2 |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | brief | decide | not found | 3 | 2 |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | brief | evidence | right | 4 | 1 |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | decide | evidence | right | 4 | 1 |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | decide | brief | right | 6 | 2 |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | evidence | decide | right | 6 | 1 |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | evidence | brief | right | 7 | 2 |

## Pages

### Pages opened, by persona, Report, variant and view

| Persona | Report | Variant | View | Pages opened | Words | Packet files opened |
| --- | --- | --- | --- | --- | --- | --- |
| ops-manager | run-describe-orders-1 |  | brief | 7 | 79,186 | 1 |
| logistics-director | run-describe-orders-1 |  | brief | 9 | 61,979 | 1 |
| analyst | run-describe-orders-1 |  | brief | 6 | 19,554 | 2 |
| ops-manager | run-describe-orders-1 |  | decide | 0 | 0 | 4 |
| logistics-director | run-describe-orders-1 |  | decide | 8 | 71,586 | 0 |
| analyst | run-describe-orders-1 |  | decide | 9 | 49,671 | 1 |
| ops-manager | run-describe-orders-1 |  | evidence | 0 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | evidence | 8 | 70,630 | 0 |
| analyst | run-describe-orders-1 |  | evidence | 9 | 49,911 | 2 |
| ops-manager | run-effects-staffing-1 |  | brief | 5 | 26,886 | 0 |
| logistics-director | run-effects-staffing-1 |  | brief | 8 | 26,009 | 0 |
| analyst | run-effects-staffing-1 |  | brief | 6 | 32,668 | 0 |
| ops-manager | run-effects-staffing-1 |  | decide | 3 | 6,648 | 0 |
| logistics-director | run-effects-staffing-1 |  | decide | 7 | 26,280 | 0 |
| analyst | run-effects-staffing-1 |  | decide | 8 | 37,840 | 0 |
| ops-manager | run-effects-staffing-1 |  | evidence | 3 | 9,751 | 0 |
| logistics-director | run-effects-staffing-1 |  | evidence | 7 | 23,008 | 0 |
| analyst | run-effects-staffing-1 |  | evidence | 8 | 38,917 | 0 |
| ops-manager | run-explore-order-value-1 |  | brief | 5 | 37,761 | 0 |
| logistics-director | run-explore-order-value-1 |  | brief | 5 | 82,093 | 0 |
| analyst | run-explore-order-value-1 |  | brief | 8 | 107,454 | 1 |
| ops-manager | run-explore-order-value-1 |  | decide | 8 | 100,992 | 2 |
| logistics-director | run-explore-order-value-1 |  | decide | 5 | 82,440 | 0 |
| analyst | run-explore-order-value-1 |  | decide | 8 | 107,489 | 0 |
| ops-manager | run-explore-order-value-1 |  | evidence | 7 | 64,423 | 0 |
| logistics-director | run-explore-order-value-1 |  | evidence | 0 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | evidence | 9 | 109,919 | 2 |

Pages opened that name no page file of the Report's views and no file of its Data packet, left out of the counts:

- ops-manager on run-describe-orders-1: run-describe-orders-1/overview.html (<user folder>/.eval-local\report-readability\7\pages\run-describe-orders-1\overview.decide.txt)
- ops-manager on run-describe-orders-1: run-explore-order-value-1/overview.html (<user folder>/.eval-local\report-readability\7\pages\run-explore-order-value-1\overview.decide.txt)
- ops-manager on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/data_quality.html (<user folder>/.eval-local\report-readability\7\pages\run-describe-orders-1\report-7hqgfsts\data_quality.decide.txt)
- ops-manager on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/process_performance.html (<user folder>/.eval-local\report-readability\7\pages\run-describe-orders-1\report-7hqgfsts\process_performance.decide.txt)
- ops-manager on run-describe-orders-1: run-describe-orders-1/overview.evidence.txt
- ops-manager on run-describe-orders-1: run-explore-order-value-1/overview.decide.txt
- ops-manager on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/data_quality.evidence.txt
- ops-manager on run-describe-orders-1: run-describe-orders-1/overview.decide.txt
- ops-manager on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/eda.evidence.txt
- ops-manager on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/process_performance.evidence.txt
- ops-manager on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/eda.decide.txt
- logistics-director on run-explore-order-value-1: run-explore-order-value-1/overview.html (<user folder>/.eval-local\report-readability\7\pages\run-explore-order-value-1\overview.evidence.txt)
- logistics-director on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/confirmation.html (<user folder>/.eval-local\report-readability\7\pages\run-explore-order-value-1\report-ts_atnn7\confirmation.evidence.txt)
- logistics-director on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html (<user folder>/.eval-local\report-readability\7\pages\run-explore-order-value-1\report-ts_atnn7\hypothesis_testing.evidence.txt)
- logistics-director on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html (<user folder>/.eval-local\report-readability\7\pages\run-explore-order-value-1\report-ts_atnn7\segments_and_leads.evidence.txt)

### Each page's length, the longest first

| Page | Variant | View | Words |
| --- | --- | --- | --- |
| run-explore-order-value-1/report-ts_atnn7/library.html |  | evidence | 174,681 |
| run-explore-order-value-1/report-ts_atnn7/library.html |  | brief | 174,667 |
| run-explore-order-value-1/report-ts_atnn7/library.html |  | decide | 174,645 |
| run-describe-orders-1/report-7hqgfsts/process_performance.html |  | evidence | 39,202 |
| run-describe-orders-1/report-7hqgfsts/process_performance.html |  | brief | 38,977 |
| run-describe-orders-1/report-7hqgfsts/process_performance.html |  | decide | 38,962 |
| run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html |  | evidence | 35,084 |
| run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html |  | brief | 34,934 |
| run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html |  | decide | 34,930 |
| run-explore-order-value-1/report-ts_atnn7/confirmation.html |  | evidence | 23,198 |
| run-explore-order-value-1/report-ts_atnn7/confirmation.html |  | decide | 22,802 |
| run-explore-order-value-1/report-ts_atnn7/confirmation.html |  | brief | 22,595 |
| run-explore-order-value-1/report-ts_atnn7/model_selection.html |  | evidence | 19,359 |
| run-explore-order-value-1/report-ts_atnn7/model_selection.html |  | brief | 19,230 |
| run-explore-order-value-1/report-ts_atnn7/model_selection.html |  | decide | 19,184 |
| run-describe-orders-1/report-7hqgfsts/library.html |  | brief | 16,660 |
| run-describe-orders-1/report-7hqgfsts/library.html |  | decide | 16,658 |
| run-describe-orders-1/report-7hqgfsts/library.html |  | evidence | 16,658 |
| run-effects-staffing-1/report-ayopnx3_/library.html |  | brief | 16,391 |
| run-effects-staffing-1/report-ayopnx3_/library.html |  | decide | 16,387 |
| run-effects-staffing-1/report-ayopnx3_/library.html |  | evidence | 16,387 |
| run-explore-order-value-1/report-ts_atnn7/model_evaluation.html |  | evidence | 15,574 |
| run-explore-order-value-1/report-ts_atnn7/model_evaluation.html |  | brief | 15,447 |
| run-explore-order-value-1/report-ts_atnn7/model_evaluation.html |  | decide | 15,409 |
| run-explore-order-value-1/report-ts_atnn7/eda.html |  | evidence | 13,337 |
| run-describe-orders-1/report-7hqgfsts/eda.html |  | evidence | 13,088 |
| run-explore-order-value-1/report-ts_atnn7/eda.html |  | decide | 12,876 |
| run-describe-orders-1/report-7hqgfsts/eda.html |  | decide | 12,825 |
| run-explore-order-value-1/report-ts_atnn7/eda.html |  | brief | 12,586 |
| run-describe-orders-1/report-7hqgfsts/eda.html |  | brief | 12,467 |
| run-explore-order-value-1/report-ts_atnn7/diagnostics.html |  | brief | 7,302 |
| run-explore-order-value-1/report-ts_atnn7/diagnostics.html |  | decide | 7,300 |
| run-explore-order-value-1/report-ts_atnn7/diagnostics.html |  | evidence | 7,300 |
| run-effects-staffing-1/report-ayopnx3_/effect_estimation.html |  | evidence | 4,919 |
| run-effects-staffing-1/report-ayopnx3_/effect_estimation.html |  | decide | 4,331 |
| run-explore-order-value-1/report-ts_atnn7/feature_engineering.html |  | evidence | 4,181 |
| run-effects-staffing-1/report-ayopnx3_/effect_estimation.html |  | brief | 3,988 |
| run-explore-order-value-1/report-ts_atnn7/feature_engineering.html |  | decide | 3,977 |
| run-explore-order-value-1/report-ts_atnn7/feature_engineering.html |  | brief | 3,541 |
| run-effects-staffing-1/report-ayopnx3_/causal_structure.html |  | evidence | 3,293 |
| run-effects-staffing-1/report-ayopnx3_/causal_structure.html |  | brief | 3,289 |
| run-effects-staffing-1/report-ayopnx3_/causal_structure.html |  | decide | 3,281 |
| run-describe-orders-1/report-7hqgfsts/population_structure.html |  | evidence | 2,324 |
| run-describe-orders-1/report-7hqgfsts/population_structure.html |  | brief | 2,298 |
| run-describe-orders-1/report-7hqgfsts/population_structure.html |  | decide | 2,296 |
| run-describe-orders-1/report-7hqgfsts/research_opportunities.html |  | brief | 2,286 |
| run-describe-orders-1/report-7hqgfsts/research_opportunities.html |  | decide | 2,286 |
| run-describe-orders-1/report-7hqgfsts/research_opportunities.html |  | evidence | 2,286 |
| run-explore-order-value-1/report-ts_atnn7/process_performance.html |  | evidence | 2,019 |
| run-explore-order-value-1/report-ts_atnn7/process_performance.html |  | brief | 1,989 |
| run-explore-order-value-1/report-ts_atnn7/process_performance.html |  | decide | 1,987 |
| run-effects-staffing-1/report-ayopnx3_/confirmation.html |  | evidence | 1,888 |
| run-effects-staffing-1/report-ayopnx3_/confirmation.html |  | decide | 1,723 |
| run-effects-staffing-1/report-ayopnx3_/confirmation.html |  | brief | 1,674 |
| run-explore-order-value-1/report-ts_atnn7/data_quality.html |  | brief | 1,296 |
| run-explore-order-value-1/report-ts_atnn7/data_quality.html |  | decide | 1,293 |
| run-explore-order-value-1/report-ts_atnn7/data_quality.html |  | evidence | 1,293 |
| run-explore-order-value-1/report-ts_atnn7/data_stability.html |  | evidence | 1,153 |
| run-explore-order-value-1/report-ts_atnn7/data_stability.html |  | brief | 1,133 |
| run-explore-order-value-1/report-ts_atnn7/data_stability.html |  | decide | 1,128 |
| run-describe-orders-1/report-7hqgfsts/data_quality.html |  | brief | 985 |
| run-describe-orders-1/report-7hqgfsts/data_quality.html |  | decide | 983 |
| run-describe-orders-1/report-7hqgfsts/data_quality.html |  | evidence | 983 |
| run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html |  | evidence | 962 |
| run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html |  | brief | 946 |
| run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html |  | decide | 944 |
| run-explore-order-value-1/overview.html |  | decide | 893 |
| run-explore-order-value-1/overview.html |  | brief | 774 |
| run-explore-order-value-1/overview.html |  | evidence | 773 |
| run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html |  | evidence | 677 |
| run-describe-orders-1/overview.html |  | decide | 640 |
| run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html |  | evidence | 628 |
| run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html |  | brief | 620 |
| run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html |  | decide | 619 |
| run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html |  | decide | 617 |
| run-effects-staffing-1/overview.html |  | decide | 594 |
| run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html |  | brief | 592 |
| run-describe-orders-1/overview.html |  | brief | 572 |
| run-describe-orders-1/overview.html |  | evidence | 571 |
| run-effects-staffing-1/overview.html |  | brief | 502 |
| run-effects-staffing-1/overview.html |  | evidence | 501 |

## Comments

| Kind | Comments |
| --- | --- |
| wording | 115 |
| wrong | 5 |
| missing | 100 |
| question | 92 |
| praise | 113 |

| Page | wording | wrong | missing | question | praise |
| --- | --- | --- | --- | --- | --- |
| run-describe-orders-1/overview.html | 7 | 0 | 12 | 3 | 10 |
| run-describe-orders-1/report-7hqgfsts/data_quality.html | 6 | 0 | 3 | 4 | 7 |
| run-describe-orders-1/report-7hqgfsts/eda.html | 5 | 3 | 8 | 8 | 7 |
| run-describe-orders-1/report-7hqgfsts/library.html | 1 | 0 | 1 | 0 | 0 |
| run-describe-orders-1/report-7hqgfsts/population_structure.html | 4 | 1 | 5 | 6 | 8 |
| run-describe-orders-1/report-7hqgfsts/process_performance.html | 5 | 0 | 4 | 1 | 0 |
| run-describe-orders-1/report-7hqgfsts/research_opportunities.html | 4 | 0 | 3 | 2 | 3 |
| run-effects-staffing-1/overview.html | 7 | 0 | 1 | 6 | 13 |
| run-effects-staffing-1/report-ayopnx3_/causal_structure.html | 0 | 0 | 0 | 2 | 2 |
| run-effects-staffing-1/report-ayopnx3_/confirmation.html | 29 | 0 | 15 | 14 | 21 |
| run-effects-staffing-1/report-ayopnx3_/effect_estimation.html | 5 | 0 | 0 | 4 | 0 |
| run-effects-staffing-1/report-ayopnx3_/library.html | 0 | 0 | 0 | 0 | 1 |
| run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html | 0 | 0 | 2 | 1 | 3 |
| run-explore-order-value-1/overview.html | 7 | 0 | 12 | 7 | 9 |
| run-explore-order-value-1/report-ts_atnn7/confirmation.html | 12 | 0 | 15 | 15 | 12 |
| run-explore-order-value-1/report-ts_atnn7/data_quality.html | 0 | 0 | 1 | 0 | 0 |
| run-explore-order-value-1/report-ts_atnn7/eda.html | 2 | 1 | 0 | 9 | 7 |
| run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html | 7 | 0 | 3 | 2 | 4 |
| run-explore-order-value-1/report-ts_atnn7/model_selection.html | 1 | 0 | 2 | 1 | 1 |
| run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html | 13 | 0 | 13 | 7 | 5 |

## Structural criteria (D14)

| Criterion | Pages that hold | Pages that fail | Which fail |
| --- | --- | --- | --- |
| 1. Principal findings: every overview leads with 3 to 5, each with a number and its interval, or one line saying there are none | 4 | 1 | run-effects-staffing-1/overview.html |
| 2. Headline: every section opens with a Headline or a plain label | 47 | 0 |  |
| 3. figure: every Topic page draws at least one figure, unless its Topic is marked as having nothing to draw | 31 | 11 | run-describe-orders-1/report-7hqgfsts/library.html, run-describe-orders-1/report-7hqgfsts/research_opportunities.html, run-explore-order-value-1/report-ts_atnn7/feature_engineering.html, run-explore-order-value-1/report-ts_atnn7/library.html, run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html, run-effects-staffing-1/report-ayopnx3_/library.html, run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html, run-explore-order-value-1/report-ts_atnn7/feature_engineering.html, run-explore-order-value-1/report-ts_atnn7/library.html, run-describe-orders-1/report-7hqgfsts/library.html, run-describe-orders-1/report-7hqgfsts/research_opportunities.html |
| 4. How we know is folded by default | 31 | 0 |  |
| 5. Analyst note: at most one empty Analyst note control a page | 47 | 0 |  |
| 6. 60 words: in Brief and Decide, at most about 60 words before the first Headline | 88 | 6 | run-explore-order-value-1/overview.html (brief, 221 words), run-explore-order-value-1/overview.html (decide, 221 words), run-effects-staffing-1/overview.html (brief, 81 words), run-effects-staffing-1/overview.html (decide, 81 words), run-explore-order-value-1/overview.html (brief, 221 words), run-explore-order-value-1/overview.html (decide, 221 words) |

Criterion 6 is judged in Brief and Decide only; in Evidence, a page shows at most 220 words before its first heading.

## Cross-check: no view hides a Principal finding, a warning beside it, or a Citation chip (D18)

- run-describe-orders-1 · brief: pass; every Principal finding, warning and Citation chip is shown or folded
- run-describe-orders-1 · decide: pass; every Principal finding, warning and Citation chip is shown or folded
- run-describe-orders-1 · evidence: pass; every Principal finding, warning and Citation chip is shown or folded
- run-effects-staffing-1 · brief: pass; every Principal finding, warning and Citation chip is shown or folded
- run-effects-staffing-1 · decide: pass; every Principal finding, warning and Citation chip is shown or folded
- run-effects-staffing-1 · evidence: pass; every Principal finding, warning and Citation chip is shown or folded
- run-explore-order-value-1 · brief: pass; every Principal finding, warning and Citation chip is shown or folded
- run-explore-order-value-1 · decide: pass; every Principal finding, warning and Citation chip is shown or folded
- run-explore-order-value-1 · evidence: pass; every Principal finding, warning and Citation chip is shown or folded

## Transitions: what breaks a switch between views (D33)

For each page and pair of views: an id one view shows and the other leaves out, a link into a part the other view leaves out, a list whose items' numbers differ, a Principal finding, Headline or warning worded differently, and a fold open in one view and folded in the other around a part with an id.

- run-describe-orders-1/overview.html, Brief and Decide: a Principal finding in #findings is worded differently
- run-describe-orders-1/overview.html, Decide and Evidence: a Principal finding in #findings is worded differently
- run-describe-orders-1/report-7hqgfsts/data_quality.html: smooth
- run-describe-orders-1/report-7hqgfsts/eda.html: smooth
- run-describe-orders-1/report-7hqgfsts/library.html: smooth
- run-describe-orders-1/report-7hqgfsts/population_structure.html: smooth
- run-describe-orders-1/report-7hqgfsts/process_performance.html: smooth
- run-describe-orders-1/report-7hqgfsts/research_opportunities.html: smooth
- run-explore-order-value-1/overview.html, Brief and Decide: a Principal finding in #findings is worded differently
- run-explore-order-value-1/overview.html, Decide and Evidence: a Principal finding in #findings is worded differently
- run-explore-order-value-1/report-ts_atnn7/confirmation.html, Brief and Decide: the fold around #target-order_5f_value-coverage is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/confirmation.html, Brief and Decide: the fold around #target-late-coverage is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/confirmation.html, Brief and Evidence: the fold around #target-order_5f_value-coverage is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/confirmation.html, Brief and Evidence: the fold around #target-late-coverage is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/data_quality.html: smooth
- run-explore-order-value-1/report-ts_atnn7/data_stability.html: smooth
- run-explore-order-value-1/report-ts_atnn7/diagnostics.html: smooth
- run-explore-order-value-1/report-ts_atnn7/eda.html: smooth
- run-explore-order-value-1/report-ts_atnn7/feature_engineering.html, Brief and Decide: the fold around #proposal-interaction_3a_order_5f_value-items_5f_order_5f_date_5f_weekend_5f_product_5f_a2820e6a5e6b, #proposal-interaction_3a_order_5f_value-items_5f_order_5f_date_5f_weekend_5f_rule_5f_bdc72dc99785, #proposal-interaction_3a_order_5f_value-items_5f_priority_5f_slope-by-level_5f_a8f1644049bf and 5 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/feature_engineering.html, Brief and Evidence: the fold around #proposal-interaction_3a_order_5f_value-items_5f_order_5f_date_5f_weekend_5f_product_5f_a2820e6a5e6b, #proposal-interaction_3a_order_5f_value-items_5f_order_5f_date_5f_weekend_5f_rule_5f_bdc72dc99785, #proposal-interaction_3a_order_5f_value-items_5f_priority_5f_slope-by-level_5f_a8f1644049bf and 5 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html: smooth
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-1, #ledger-2, #ledger-3 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-257, #ledger-258, #ledger-259 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-513, #ledger-514, #ledger-515 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-769, #ledger-770, #ledger-771 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-1025, #ledger-1026, #ledger-1027 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-1281, #ledger-1282, #ledger-1283 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-1537, #ledger-1538, #ledger-1539 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-1793, #ledger-1794, #ledger-1795 and 91 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-1, #ledger-2, #ledger-3 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-257, #ledger-258, #ledger-259 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-513, #ledger-514, #ledger-515 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-769, #ledger-770, #ledger-771 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-1025, #ledger-1026, #ledger-1027 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-1281, #ledger-1282, #ledger-1283 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-1537, #ledger-1538, #ledger-1539 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-1793, #ledger-1794, #ledger-1795 and 91 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/model_evaluation.html: smooth
- run-explore-order-value-1/report-ts_atnn7/model_selection.html: smooth
- run-explore-order-value-1/report-ts_atnn7/process_performance.html: smooth
- run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html: smooth
- run-effects-staffing-1/overview.html, Brief and Decide: a Principal finding in #findings is worded differently
- run-effects-staffing-1/overview.html, Decide and Evidence: a Principal finding in #findings is worded differently
- run-effects-staffing-1/report-ayopnx3_/causal_structure.html: smooth
- run-effects-staffing-1/report-ayopnx3_/confirmation.html: smooth
- run-effects-staffing-1/report-ayopnx3_/effect_estimation.html: smooth
- run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html: smooth
- run-effects-staffing-1/report-ayopnx3_/library.html, Brief and Decide: the fold around #ledger-1, #ledger-2, #ledger-3 and 14 more is open in Decide and folded in Brief
- run-effects-staffing-1/report-ayopnx3_/library.html, Brief and Evidence: the fold around #ledger-1, #ledger-2, #ledger-3 and 14 more is open in Evidence and folded in Brief
- run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html: smooth
- run-explore-order-value-1/overview.html, Brief and Decide: a Principal finding in #findings is worded differently
- run-explore-order-value-1/overview.html, Decide and Evidence: a Principal finding in #findings is worded differently
- run-explore-order-value-1/report-ts_atnn7/confirmation.html, Brief and Decide: the fold around #target-order_5f_value-coverage is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/confirmation.html, Brief and Decide: the fold around #target-late-coverage is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/confirmation.html, Brief and Evidence: the fold around #target-order_5f_value-coverage is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/confirmation.html, Brief and Evidence: the fold around #target-late-coverage is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/data_quality.html: smooth
- run-explore-order-value-1/report-ts_atnn7/data_stability.html: smooth
- run-explore-order-value-1/report-ts_atnn7/diagnostics.html: smooth
- run-explore-order-value-1/report-ts_atnn7/eda.html: smooth
- run-explore-order-value-1/report-ts_atnn7/feature_engineering.html, Brief and Decide: the fold around #proposal-interaction_3a_order_5f_value-items_5f_order_5f_date_5f_weekend_5f_product_5f_a2820e6a5e6b, #proposal-interaction_3a_order_5f_value-items_5f_order_5f_date_5f_weekend_5f_rule_5f_bdc72dc99785, #proposal-interaction_3a_order_5f_value-items_5f_priority_5f_slope-by-level_5f_a8f1644049bf and 5 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/feature_engineering.html, Brief and Evidence: the fold around #proposal-interaction_3a_order_5f_value-items_5f_order_5f_date_5f_weekend_5f_product_5f_a2820e6a5e6b, #proposal-interaction_3a_order_5f_value-items_5f_order_5f_date_5f_weekend_5f_rule_5f_bdc72dc99785, #proposal-interaction_3a_order_5f_value-items_5f_priority_5f_slope-by-level_5f_a8f1644049bf and 5 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html: smooth
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-1, #ledger-2, #ledger-3 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-257, #ledger-258, #ledger-259 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-513, #ledger-514, #ledger-515 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-769, #ledger-770, #ledger-771 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-1025, #ledger-1026, #ledger-1027 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-1281, #ledger-1282, #ledger-1283 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-1537, #ledger-1538, #ledger-1539 and 253 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Decide: the fold around #ledger-1793, #ledger-1794, #ledger-1795 and 91 more is open in Decide and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-1, #ledger-2, #ledger-3 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-257, #ledger-258, #ledger-259 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-513, #ledger-514, #ledger-515 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-769, #ledger-770, #ledger-771 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-1025, #ledger-1026, #ledger-1027 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-1281, #ledger-1282, #ledger-1283 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-1537, #ledger-1538, #ledger-1539 and 253 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/library.html, Brief and Evidence: the fold around #ledger-1793, #ledger-1794, #ledger-1795 and 91 more is open in Evidence and folded in Brief
- run-explore-order-value-1/report-ts_atnn7/model_evaluation.html: smooth
- run-explore-order-value-1/report-ts_atnn7/model_selection.html: smooth
- run-explore-order-value-1/report-ts_atnn7/process_performance.html: smooth
- run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html: smooth
- run-describe-orders-1/overview.html, Brief and Decide: a Principal finding in #findings is worded differently
- run-describe-orders-1/overview.html, Decide and Evidence: a Principal finding in #findings is worded differently
- run-describe-orders-1/report-7hqgfsts/data_quality.html: smooth
- run-describe-orders-1/report-7hqgfsts/eda.html: smooth
- run-describe-orders-1/report-7hqgfsts/library.html: smooth
- run-describe-orders-1/report-7hqgfsts/population_structure.html: smooth
- run-describe-orders-1/report-7hqgfsts/process_performance.html: smooth
- run-describe-orders-1/report-7hqgfsts/research_opportunities.html: smooth

## Against round 6

|  | Round 6 | Round 7 |
| --- | --- | --- |
| right | 256 | 260 |
| wrong | 5 | 5 |
| not found | 24 | 20 |
| wording comments | 111 | 115 |
| wrong comments | 9 | 5 |
| missing comments | 99 | 100 |
| question comments | 99 | 92 |
| praise comments | 119 | 113 |
