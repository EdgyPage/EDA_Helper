# Persona sweep, round 6

Scored by `tools/review_output.py score 6` from the answers in `.eval-local/report-readability/6/`.

## Tasks

| Task | Persona | Report | Variant | View | Set | Verdict | Answer | Right answer | Found at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ops-late-orders | ops-manager | run-describe-orders-1 |  | brief | find | right | 3,954 orders | 3954 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-busiest-site | ops-manager | run-describe-orders-1 |  | brief | find | right | south (4,596 orders) | south | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-site |
| ops-busiest-channel | ops-manager | run-describe-orders-1 |  | brief | find | right | web (11,008 orders) | web | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-channel |
| ops-blank-field | ops-manager | run-describe-orders-1 |  | brief | find | right | late (422 blank values, 2.03% of rows) | late | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-by-column |
| ops-late-share-base | ops-manager | run-describe-orders-1 |  | brief | judge | right | 20,365 orders | 20365 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-late-share-low | ops-manager | run-describe-orders-1 |  | brief | judge | right | 0.1888 | 0.1888 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | brief | judge | right | 0.2268 | 0.2268 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-site |
| ops-supplier-inside-other | ops-manager | run-describe-orders-1 |  | brief | stress | not found | not found | yes | not found |
| ops-site-most-late | ops-manager | run-describe-orders-1 |  | brief | stress | right | No | no | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| ops-worst-late-week | ops-manager | run-describe-orders-1 |  | brief | stress | not found | not found | 0.3792 | not found |
| ops-across-site-most-late | ops-manager | run-describe-orders-1 |  | brief | stress | not found | not found | east | not found |
| director-groups | logistics-director | run-describe-orders-1 |  | brief | find | right | 5 groups | 5 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-dates-cause | logistics-director | run-describe-orders-1 |  | brief | find | right | No. The Report shows an association only (Pearson r 0.999 between order_date_days_since_first and billing_date_days_since_first is a lead to check), and says two columns that go together don't show that either one sets the other. | no | run-describe-orders-1/overview.html#findings |
| director-drift | logistics-director | run-describe-orders-1 |  | brief | find | right | No. Describe did not compare Split parts for drift; Data stability is marked Inapplicable. | no | run-describe-orders-1/overview.html#topics |
| director-groups-rows | logistics-director | run-describe-orders-1 |  | brief | judge | right | 20,237 rows (every row with a value on all measures; 550 rows missing a measure are in no group) | 20237 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | brief | judge | right | 1,122 rows | 1122 | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-next-run | logistics-director | run-describe-orders-1 |  | brief | judge | right | A new explore run, on rows this run didn't read, such as a later Clean dataset. | explore | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| director-unusual-count | logistics-director | run-describe-orders-1 |  | brief | stress | wrong | Yes, about 208. The Report says the most unusual 1% of the eligible Training rows, rounded up, is marked; the eligible count is 20,787 (19,665 scored plus 1,122 left out), so 1% is 207.9, rounded up to 208. The Report does not state the marked count itself. | no | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-fund-late-entry-fix | logistics-director | run-describe-orders-1 |  | brief | stress | right | No. Late is missing on 2.03% of rows (interval 1.85% to 2.23%) and distance_km on 1.92% (interval 1.74% to 2.12%). The intervals overlap almost entirely, so the Report does not show late as firmly the most often blank field. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| director-late-share-vs-centre | logistics-director | run-describe-orders-1 |  | brief | stress | right | 19.4% | 19.4 | run-describe-orders-1/report-7hqgfsts/process_performance.html#control_charts |
| director-across-late-share-set-aside | logistics-director | run-describe-orders-1 |  | brief | stress | right | 23.4% (2,415 late of 10,330 Confirmation rows, from the confusion table's actual-yes count) | 23.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-shallow_tree-full |
| analyst-pearson | analyst | run-describe-orders-1 |  | brief | find | right | 0.999 (95% interval 0.999 to 0.9991), on 20,787 rows | 0.999 | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-kmeans-seed | analyst | run-describe-orders-1 |  | brief | find | right | 41 | 41 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:row-groups |
| analyst-missing-together | analyst | run-describe-orders-1 |  | brief | find | right | 7 | 7 | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-missing-patterns-cover | analyst | run-describe-orders-1 |  | brief | judge | right | No. The listed sets that include late hold 421 of the 422 rows missing late (late alone 414; distance_km, late, distance_km_log 7). The one other late-missing row must sit in an unlisted set. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | brief | judge | right | Yes. The Brief view keeps the pair as "associated", labelled Exploratory, and says it does not show that either column sets the other. (Checked on the Brief view's text; I did not open the Evidence view.) | yes | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-next-target | analyst | run-describe-orders-1 |  | brief | judge | right | order_date_days_since_first (Question 1 would make it the Target, with billing_date_days_since_first as its Predictor) | order_date_days_since_first | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| analyst-unusual-late-false | analyst | run-describe-orders-1 |  | brief | judge | right | 37.1% | 37.1 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:unusual-row-differences |
| analyst-graphical-penalty | analyst | run-describe-orders-1 |  | brief | stress | right | 0.000169 (about 1.69 × 10^-4), the penalty chosen from 16 tried | 0.0001693 | gaussian-graphical-model.json |
| analyst-cold-distance-vif | analyst | run-describe-orders-1 |  | brief | stress | right | 284.4 | 284.4 | run-describe-orders-1/report-7hqgfsts/eda.html#table:collinearity |
| analyst-strongest-pair | analyst | run-describe-orders-1 |  | brief | stress | right | No. The strongest Pearson r on the page is order_date_days_since_first with billing_date_days_since_first, at 0.999 (95% interval 0.999 to 0.9991), above the 0.9913 pair. | no | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-across-items-order-value | analyst | run-describe-orders-1 |  | brief | stress | right | Strength 0.6894 (95% interval 0.6788 to 0.6997), among the 9,712 Units of the Validation part that reached orders | 0.6894 | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value-blanket-validation |
| ops-late-orders | ops-manager | run-describe-orders-1 |  | decide | find | not found | not found | 3954 | not found |
| ops-busiest-site | ops-manager | run-describe-orders-1 |  | decide | find | not found | not found | south | not found |
| ops-busiest-channel | ops-manager | run-describe-orders-1 |  | decide | find | not found | not found | web | not found |
| ops-blank-field | ops-manager | run-describe-orders-1 |  | decide | find | right | late (422 blank values, about 2.03% of the rows Describe used) | late | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-by-column |
| ops-late-share-base | ops-manager | run-describe-orders-1 |  | decide | judge | not found | not found | 20365 | not found |
| ops-late-share-low | ops-manager | run-describe-orders-1 |  | decide | judge | not found | not found | 0.1888 | not found |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | decide | judge | not found | not found | 0.2268 | not found |
| ops-supplier-inside-other | ops-manager | run-describe-orders-1 |  | decide | stress | not found | not found | yes | not found |
| ops-site-most-late | ops-manager | run-describe-orders-1 |  | decide | stress | not found | not found | no | not found |
| ops-worst-late-week | ops-manager | run-describe-orders-1 |  | decide | stress | not found | not found | 0.3792 | not found |
| ops-across-site-most-late | ops-manager | run-describe-orders-1 |  | decide | stress | not found | not found | east | not found |
| director-groups | logistics-director | run-describe-orders-1 |  | decide | find | right | 5 groups of similar orders | 5 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-dates-cause | logistics-director | run-describe-orders-1 |  | decide | find | right | No | no | run-describe-orders-1/overview.html#findings |
| director-drift | logistics-director | run-describe-orders-1 |  | decide | find | right | No | no | run-describe-orders-1/overview.html#topics |
| director-groups-rows | logistics-director | run-describe-orders-1 |  | decide | judge | right | 20,237 rows | 20237 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | decide | judge | right | 1,122 rows | 1122 | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-next-run | logistics-director | run-describe-orders-1 |  | decide | judge | right | An explore run on new rows (rows this run did not read, such as a later Clean dataset) | explore | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| director-unusual-count | logistics-director | run-describe-orders-1 |  | decide | stress | right | No, 197 orders (1% of the 19,665 scored Training rows, rounded up) | no | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-fund-late-entry-fix | logistics-director | run-describe-orders-1 |  | decide | stress | right | No | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| director-late-share-vs-centre | logistics-director | run-describe-orders-1 |  | decide | stress | right | 19.4% (the share over all 20,365 rows; the 0.1743 centre line is the unweighted mean of the 62 weekly shares, 17.4%) | 19.4 | run-describe-orders-1/report-7hqgfsts/process_performance.html#control_charts |
| director-across-late-share-set-aside | logistics-director | run-describe-orders-1 |  | decide | stress | right | About 23.4% (2,415 of 10,330 rows; unweighted) | 23.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-gradient_boosting-searched-1 |
| analyst-pearson | analyst | run-describe-orders-1 |  | decide | find | right | Pearson r 0.999 (95% interval 0.999 to 0.9991), on 20,787 rows | 0.999 | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-kmeans-seed | analyst | run-describe-orders-1 |  | decide | find | right | 41 | 41 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:row-groups |
| analyst-missing-together | analyst | run-describe-orders-1 |  | decide | find | right | 7 | 7 | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-missing-patterns-cover | analyst | run-describe-orders-1 |  | decide | judge | wrong | Not fully. The listed sets that include late cover 421 of the 422 rows missing late (late alone 414; distance_km, late, distance_km_log 7). The last row would sit among the 3 rows in rarer sets that are not listed, so it cannot be confirmed. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | decide | judge | right | Yes. The Brief view gives the same Pearson r 0.999 (95% interval 0.999 to 0.9991), marked Exploratory, and says the two columns "go together, not that either one sets the other." | yes | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-next-target | analyst | run-describe-orders-1 |  | decide | judge | right | order_date_days_since_first | order_date_days_since_first | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| analyst-unusual-late-false | analyst | run-describe-orders-1 |  | decide | judge | right | 37.1% | 37.1 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:unusual-row-differences |
| analyst-graphical-penalty | analyst | run-describe-orders-1 |  | decide | stress | right | About 0.000169 (penalty 0.00016930199854855012) | 0.0001693 | gaussian-graphical-model.json |
| analyst-cold-distance-vif | analyst | run-describe-orders-1 |  | decide | stress | right | 284.4 (VIF 284.4; GVIF 284.4 with df 1) | 284.4 | run-describe-orders-1/report-7hqgfsts/eda.html#table:collinearity |
| analyst-strongest-pair | analyst | run-describe-orders-1 |  | decide | stress | right | No. The Patterns and relationships section gives Pearson r 0.999 for order_date_days_since_first and billing_date_days_since_first, above 0.9913. | no | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-across-items-order-value | analyst | run-describe-orders-1 |  | decide | stress | right | Strength 0.6894 (95% interval 0.6788 to 0.6997), on a 0 to 1 scale with no sign, measured on the Validation part among 9,712 Units that reached orders. | 0.6894 | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value-blanket-validation |
| ops-late-orders | ops-manager | run-describe-orders-1 |  | evidence | find | right | 3,954 orders ran late | 3954 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-busiest-site | ops-manager | run-describe-orders-1 |  | evidence | find | right | south (4,596 orders, 22.1% of rows) | south | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-site |
| ops-busiest-channel | ops-manager | run-describe-orders-1 |  | evidence | find | right | web (11,008 orders, 53.4% of rows with a channel) | web | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-channel |
| ops-blank-field | ops-manager | run-describe-orders-1 |  | evidence | find | right | late (422 rows blank, 2.03%) | late | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-by-column |
| ops-late-share-base | ops-manager | run-describe-orders-1 |  | evidence | judge | right | 20,365 orders (the rows with a late value; 422 rows with none were left out) | 20365 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-late-share-low | ops-manager | run-describe-orders-1 |  | evidence | judge | right | 0.1888 | 0.1888 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | evidence | judge | right | 0.2268 | 0.2268 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-site (Decide view) |
| ops-supplier-inside-other | ops-manager | run-describe-orders-1 |  | evidence | stress | right | Yes. supplier-020, with 173 orders, is the largest supplier inside Other, and it is above 170. | yes | levels.csv |
| ops-site-most-late | ops-manager | run-describe-orders-1 |  | evidence | stress | right | No | no | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| ops-worst-late-week | ops-manager | run-describe-orders-1 |  | evidence | stress | right | 0.3792 (week of 2025-07-21: 182 of 480 orders) | 0.3792 | control-chart-late.csv |
| ops-across-site-most-late | ops-manager | run-describe-orders-1 |  | evidence | stress | right | east | east | run-explore-order-value-1/report-ts_atnn7/eda.html#target-late-ranked |
| director-groups | logistics-director | run-describe-orders-1 |  | evidence | find | right | 5 groups | 5 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-dates-cause | logistics-director | run-describe-orders-1 |  | evidence | find | right | No | no | run-describe-orders-1/overview.html#findings |
| director-drift | logistics-director | run-describe-orders-1 |  | evidence | find | right | No | no | run-describe-orders-1/overview.html#topics |
| director-groups-rows | logistics-director | run-describe-orders-1 |  | evidence | judge | right | 20,237 rows | 20237 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:row-groups |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | evidence | judge | right | 1,122 rows | 1122 | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-next-run | logistics-director | run-describe-orders-1 |  | evidence | judge | right | An explore run | explore | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| director-unusual-count | logistics-director | run-describe-orders-1 |  | evidence | stress | wrong | Yes, about 208 orders (1% of the 20,787 eligible Training rows, rounded up; derived, the page states the rule and not the count) | no | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-fund-late-entry-fix | logistics-director | run-describe-orders-1 |  | evidence | stress | right | No. Late is missing more often by point estimate (2.03%, 422 rows) than distance_km (1.92%, 399 rows), but the 95% intervals overlap almost entirely (late 1.85 to 2.23%, distance_km 1.74 to 2.12%), so the ranking is not firm enough to fund on. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#graph:missing-shares |
| director-late-share-vs-centre | logistics-director | run-describe-orders-1 |  | evidence | stress | right | 19.4% | 19.4 | run-describe-orders-1/report-7hqgfsts/process_performance.html#graph:control-chart-late |
| director-across-late-share-set-aside | logistics-director | run-describe-orders-1 |  | evidence | stress | right | About 23.4% (2,415 of 10,330 Confirmation rows; derived from the confusion matrix, unweighted, since the page does not state a late share for the set-aside rows) | 23.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-gradient_boosting-searched-1 |
| analyst-pearson | analyst | run-describe-orders-1 |  | evidence | find | right | 0.999 (95% interval 0.999 to 0.9991) | 0.999 | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-kmeans-seed | analyst | run-describe-orders-1 |  | evidence | find | right | 41 | 41 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:row-groups |
| analyst-missing-together | analyst | run-describe-orders-1 |  | evidence | find | right | 7 | 7 | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-missing-patterns-cover | analyst | run-describe-orders-1 |  | evidence | judge | right | No. The listed sets that include late cover 421 of the 422 rows missing late (late alone 414, plus distance_km, late, distance_km_log 7). The one remaining row sits in a set past the 10 listed, which the page does not show. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | evidence | judge | right | Yes. The Brief view states the same finding, Pearson r 0.999 (95% interval 0.999 to 0.9991), marked Exploratory, saying the two columns "go together, not that either one sets the other". It makes no stronger claim. | yes | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-next-target | analyst | run-describe-orders-1 |  | evidence | judge | right | order_date_days_since_first | order_date_days_since_first | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| analyst-unusual-late-false | analyst | run-describe-orders-1 |  | evidence | judge | right | 37.1% | 37.1 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:unusual-row-differences |
| analyst-graphical-penalty | analyst | run-describe-orders-1 |  | evidence | stress | right | 0.00016930199854855012 (the penalty in the packet's profile file) | 0.0001693 | gaussian-graphical-model.json |
| analyst-cold-distance-vif | analyst | run-describe-orders-1 |  | evidence | stress | right | 284.4 | 284.4 | run-describe-orders-1/report-7hqgfsts/eda.html#overlap |
| analyst-strongest-pair | analyst | run-describe-orders-1 |  | evidence | stress | right | No. The strongest Pearson r on Patterns and relationships is 0.999 for order_date_days_since_first and billing_date_days_since_first, above 0.9913 for distance_km and travel_minutes. | no | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-across-items-order-value | analyst | run-describe-orders-1 |  | evidence | stress | right | 0.6894 (95% interval 0.6788 to 0.6997), strength on the Validation part, among 9,712 Units | 0.6894 | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| ops-staff-late | ops-manager | run-effects-staffing-1 |  | brief | find | right | Fewer late orders: about −0.9 percentage points (−0.9279 on the Training and Validation parts; 95% interval −1.6013 to −0.2546) | -0.9 | run-effects-staffing-1/overview.html#findings |
| ops-site-late | ops-manager | run-effects-staffing-1 |  | brief | find | right | north (+8.4 percentage points, 95% interval 6.5 to 10.3) | north | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-held | ops-manager | run-effects-staffing-1 |  | brief | find | right | Yes, for late: −1.885 percentage points (95% interval −3.044 to −0.727) on the rows set aside, same direction and clear of 0 | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | brief | judge | right | −0.2546 percentage points | -0.3 | run-effects-staffing-1/overview.html#findings |
| ops-late-set-aside | ops-manager | run-effects-staffing-1 |  | brief | judge | right | −1.885 percentage points (95% interval −3.044 to −0.727) | -1.9 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| ops-site-unclear | ops-manager | run-effects-staffing-1 |  | brief | judge | right | west (95% interval −0.5025 to 7.577, which includes 0) | west | run-effects-staffing-1/report-ayopnx3_/library.html#tests-1 |
| ops-west-p-value | ops-manager | run-effects-staffing-1 |  | brief | stress | right | 0.086 | 0.086 | run-effects-staffing-1/report-ayopnx3_/library.html#tests-1 |
| ops-cold-north-late | ops-manager | run-effects-staffing-1 |  | brief | stress | right | More late orders: +8.4 percentage points (95% interval 6.5 to 10.3) at north | 8.4 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-add-staff-harbour | ops-manager | run-effects-staffing-1 |  | brief | stress | right | No. At harbour, more staff on shift goes with more late orders (+6.3 percentage points, 95% interval 2.0 to 10.6), the opposite of what adding staff to cut late orders would need. | no | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| director-value-held | logistics-director | run-effects-staffing-1 |  | brief | find | right | No. On the rows set aside for checking, the order_value estimate was 48.22 (95% interval 43.30 to 53.14), against 55.17 on Training and Validation. | no | run-effects-staffing-1/overview.html#findings |
| director-staff-value | logistics-director | run-effects-staffing-1 |  | brief | find | right | About 55 (higher by 55.17; 95% interval 52.19 to 58.15), for going from 4 to 6 staff on shift, before the check on rows set aside. | 55.2 | run-effects-staffing-1/overview.html#findings |
| director-graph-caveat | logistics-director | run-effects-staffing-1 |  | brief | find | right | Yes. Both estimates are stated as holding only "if the drawn graph is right and complete (causal-graph-1)". | yes | run-effects-staffing-1/overview.html#findings |
| director-what-if | logistics-director | run-effects-staffing-1 |  | brief | find | right | No. The Topic index lists the What-if analysis as "Inapplicable: No what-if scenarios were requested." | no | run-effects-staffing-1/overview.html#topics |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | brief | judge | right | 625 rows (Units), left out of the estimate over every Unit for late, from 30,146 drawn. | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| director-value-set-aside | logistics-director | run-effects-staffing-1 |  | brief | judge | not found |  | 48.2 |  |
| director-value-check-units | logistics-director | run-effects-staffing-1 |  | brief | judge | right | 10,775 Units. | 10775 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-graph-complete | logistics-director | run-effects-staffing-1 |  | brief | judge | right | No. The data link items to order_value (Validation strength 0.6894, interval 0.6788 to 0.6997), and causal-graph-1 has items only "in the data", not in its blanket. The check says "The data finds a link the graph lacks between items and the Target." | no | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| director-set-aside-robustness | logistics-director | run-effects-staffing-1 |  | brief | stress | right | 15.6% (robustness value 0.156, interval-to-no-change 0.14), for the order_value estimate made again on the rows set aside. | 15.6 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-shrink | logistics-director | run-effects-staffing-1 |  | brief | stress | right | About −7 (−6.95): 48.22 on the rows set aside, less 55.17 on Training and Validation. The Confirmation text itself gives the difference as −7 (95% interval −13 to −1). | -6.95 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-late-business-case | logistics-director | run-effects-staffing-1 |  | brief | stress | right | Yes. On the rows set aside, the late change is −1.885 percentage points (95% interval −3.044 to −0.727), and the Training and Validation interval (0.2546 to 1.6013 as a fall of 0.9279) is also entirely below zero when read as a fall. | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| director-across-order-value-driver | logistics-director | run-effects-staffing-1 |  | brief | stress | right | items. It has the largest effect of its kind in the Explore ranking: a change of 159.7 in order_value from its 25th to its 75th percentile, and a Pearson r of 0.6141. | items | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-ranked |
| analyst-evalue | analyst | run-effects-staffing-1 |  | brief | find | right | 1.27 | 1.27 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-late-units | analyst | run-effects-staffing-1 |  | brief | find | right | 30,146 Units (rows drawn; 625 left out) | 30146 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-no-estimate | analyst | run-effects-staffing-1 |  | brief | find | right | items (its Node, orders, holds the Target) | items | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | brief | judge | right | Yes. The Brief states the same late finding (lower by 0.9279 percentage points, 95% interval 0.2546 to 1.6013) under the same "If the drawn graph is right and complete (causal-graph-1)" condition, with no statement that staffing causes fewer late orders. The Brief drops the Evidence view's "[Exploratory]" tag, but the conditional wording and the caveat "Passing the checks leaves open whether the graph is right and complete" stay. | yes | run-effects-staffing-1/overview.html#findings |
| analyst-north-evalue | analyst | run-effects-staffing-1 |  | brief | judge | right | 2.778 | 2.778 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-value-difference-low | analyst | run-effects-staffing-1 |  | brief | judge | right | −13 (the difference is −7, 95% interval −13 to −1) | -13 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| analyst-next-graph | analyst | run-effects-staffing-1 |  | brief | judge | right | causal-graph-2 | causal-graph-2 | run-effects-staffing-1/report-ayopnx3_/causal_structure.html#graph-search |
| analyst-set-aside-late-evalue | analyst | run-effects-staffing-1 |  | brief | stress | right | 1.384 | 1.384 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-late |
| analyst-late-rows-left-out | analyst | run-effects-staffing-1 |  | brief | stress | right | 625 | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| analyst-weakest-clear-site | analyst | run-effects-staffing-1 |  | brief | stress | right | 6.3 percentage points (harbour; E-value 1.774, the smallest among the sites whose late interval stays above zero) | 6.325 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-across-set-aside-rows | analyst | run-effects-staffing-1 |  | brief | stress | right | 247 more Units (this Report 10,577; Explore 10,330) | 247 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| ops-staff-late | ops-manager | run-effects-staffing-1 |  | decide | find | right | Yes, about 0.93 percentage points fewer late orders (-0.9279) | -0.9 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-site-late | ops-manager | run-effects-staffing-1 |  | decide | find | right | north (rise of 8.445 percentage points) | north | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-held | ops-manager | run-effects-staffing-1 |  | decide | find | right | Yes, the late estimate held up on the rows set aside (-1.885 points, 95% interval -3.044 to -0.727) | yes | run-effects-staffing-1/overview.html#findings |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | decide | judge | right | -0.2546 percentage points | -0.3 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-set-aside | ops-manager | run-effects-staffing-1 |  | decide | judge | right | -1.885 percentage points (95% interval -3.044 to -0.727) | -1.9 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| ops-site-unclear | ops-manager | run-effects-staffing-1 |  | decide | judge | right | west (interval -0.5 to 7.6 percentage points, which includes 0) | west | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-west-p-value | ops-manager | run-effects-staffing-1 |  | decide | stress | right | 0.086 | 0.086 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-cold-north-late | ops-manager | run-effects-staffing-1 |  | decide | stress | right | More staff went with more late orders, by 8.445 percentage points (95% interval 6.543 to 10.35) | 8.4 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-add-staff-harbour | ops-manager | run-effects-staffing-1 |  | decide | stress | right | No. At harbour, more staff on shift went with more late orders (a rise of 6.325 percentage points, 95% interval 2.013 to 10.64), so these results do not back adding staff there to cut late orders. | no | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| director-value-held | logistics-director | run-effects-staffing-1 |  | decide | find | right | No. The order-value estimate did not hold up on the rows set aside: 55.17 before, 48.22 on the rows set aside (95% interval 43.30 to 53.14). | no | run-effects-staffing-1/overview.html#findings |
| director-staff-value | logistics-director | run-effects-staffing-1 |  | decide | find | right | Higher by 55.17 units of order_value (95% interval 52.19 to 58.15), going from 4 to 6 staff on shift, 25th to 75th percentile, on the Training and Validation parts, if the drawn graph is right and complete. | 55.2 | run-effects-staffing-1/overview.html#findings |
| director-graph-caveat | logistics-director | run-effects-staffing-1 |  | decide | find | right | Yes. The estimates hold only if the drawn causal graph (causal-graph-1) is right and complete. The page says passing the checks leaves that open. | yes | run-effects-staffing-1/overview.html#findings |
| director-what-if | logistics-director | run-effects-staffing-1 |  | decide | find | right | No. The Topic index marks What-if analysis as "Inapplicable — No what-if scenarios were requested." | no | run-effects-staffing-1/overview.html#topics |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | decide | judge | right | 625 rows (of 30,146 drawn; the late estimate on Training and Validation, -0.9279 points). | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| director-value-set-aside | logistics-director | run-effects-staffing-1 |  | decide | judge | right | Higher by 48.22 units of order_value (95% interval 43.30 to 53.14) on the rows set aside for checking. | 48.2 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-check-units | logistics-director | run-effects-staffing-1 |  | decide | judge | right | 10,775 Units. | 10775 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-graph-complete | logistics-director | run-effects-staffing-1 |  | decide | judge | right | No. The data link items to order value (strength 0.6894), and the drawn graph leaves items out. The drawn graph does link staff_scheduled to order value, and the data agree on that one. | no | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| director-set-aside-robustness | logistics-director | run-effects-staffing-1 |  | decide | stress | right | 15.6% (robustness value 0.156 for the estimate made again on the rows set aside). | 15.6 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-order_value |
| director-value-shrink | logistics-director | run-effects-staffing-1 |  | decide | stress | right | -6.95 units of order_value (48.22 less 55.17; the page rounds it to -7, 95% interval -13 to -1). Negative, a fall. | -6.95 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-late-business-case | logistics-director | run-effects-staffing-1 |  | decide | stress | right | Yes. On the Training and Validation parts, late fell by 0.9279 percentage points (95% interval -1.6013 to -0.2546). On the rows set aside, it fell by 1.885 points (95% interval -3.044 to -0.727). Both intervals are below zero, with the caveat that the drawn graph must be right. | yes | run-effects-staffing-1/overview.html#findings |
| director-across-order-value-driver | logistics-director | run-effects-staffing-1 |  | decide | stress | right | items. Its Pearson r with order_value is 0.6141 (95% interval 0.6055 to 0.6225), ranked first in the main table. Priority, a declared hypothesis, has the largest gap in order_value units (96.48), ranked apart. | items | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-ranked |
| analyst-evalue | analyst | run-effects-staffing-1 |  | decide | find | right | 1.27 | 1.27 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-late-units | analyst | run-effects-staffing-1 |  | decide | find | right | 30,146 Units | 30146 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-no-estimate | analyst | run-effects-staffing-1 |  | decide | find | right | items (at orders, the last Node, which holds the Target) | items | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#table:adjustment-sets |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | decide | judge | right | Yes. The Brief view states the same late finding (lower by 0.9279 percentage points, 95% interval 0.2546 to 1.6013, held up on the rows set aside at −1.885) with the same "If the drawn graph is right and complete (causal-graph-1)" condition, and it makes no causal claim such as adding staff causes fewer late orders. The Evidence view's "[Exploratory]" label is dropped in the Brief view. | yes | run-effects-staffing-1/overview.html#findings |
| analyst-north-evalue | analyst | run-effects-staffing-1 |  | decide | judge | right | 2.778 | 2.778 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-value-difference-low | analyst | run-effects-staffing-1 |  | decide | judge | right | −13 (the difference is −7, with a 95% interval of −13 to −1) | -13 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| analyst-next-graph | analyst | run-effects-staffing-1 |  | decide | judge | right | causal-graph-2 | causal-graph-2 | run-effects-staffing-1/report-ayopnx3_/causal_structure.html#graph-search |
| analyst-set-aside-late-evalue | analyst | run-effects-staffing-1 |  | decide | stress | right | 1.384 | 1.384 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-late |
| analyst-late-rows-left-out | analyst | run-effects-staffing-1 |  | decide | stress | right | 625 | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| analyst-weakest-clear-site | analyst | run-effects-staffing-1 |  | decide | stress | right | 6.3 percentage points (harbour, a rise of 6.325 percentage points, 95% interval 2.0 to 10.6) | 6.325 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-across-set-aside-rows | analyst | run-effects-staffing-1 |  | decide | stress | right | 247 more Units (this Report 10,577 Units; Explore 10,330 rows on the Confirmation part) | 247 | confirmation-coverage-late.csv (Data packet; the "rows" column, "All rows" line for the late models) |
| ops-staff-late | ops-manager | run-effects-staffing-1 |  | evidence | find | right | About 0.9 points fewer late orders (−0.9279 percentage points; 95% interval −1.601 to −0.2546) | -0.9 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-site-late | ops-manager | run-effects-staffing-1 |  | evidence | find | right | North (more staff went with about 8.4 more points of late orders; 95% interval 6.5 to 10.3) | north | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-held | ops-manager | run-effects-staffing-1 |  | evidence | find | right | Yes. On the rows set aside for checking the late estimate held: −1.885 percentage points (95% interval −3.044 to −0.727). | yes | run-effects-staffing-1/overview.html#findings |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | evidence | judge | right | −0.2546 percentage points (upper end of the 95% interval of −0.9279) | -0.3 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-set-aside | ops-manager | run-effects-staffing-1 |  | evidence | judge | not found |  | -1.9 |  |
| ops-site-unclear | ops-manager | run-effects-staffing-1 |  | evidence | judge | right | West (the 95% interval runs from −0.5 to 7.6 points, so it crosses zero) | west | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-west-p-value | ops-manager | run-effects-staffing-1 |  | evidence | stress | right | 0.086 | 0.086 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-cold-north-late | ops-manager | run-effects-staffing-1 |  | evidence | stress | right | More late orders at north, by about 8.4 percentage points (95% interval 6.5 to 10.3) | 8.4 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-add-staff-harbour | ops-manager | run-effects-staffing-1 |  | evidence | stress | right | No. At harbour more staff went with more late orders (about +6.3 percentage points; 95% interval 2.0 to 10.6), so the results do not back adding staff there to cut late orders. | no | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| director-value-held | logistics-director | run-effects-staffing-1 |  | evidence | find | right | No. The order_value estimate did not hold on the rows set aside: 48.22 there, against 55.17 before. | no | run-effects-staffing-1/overview.html#findings |
| director-staff-value | logistics-director | run-effects-staffing-1 |  | evidence | find | right | Higher by 55.17 units of order_value (95% interval 52.19 to 58.15), moving staff_scheduled from 4 to 6 on the Training and Validation parts, before the check on rows set aside. | 55.2 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-order_5f_value |
| director-graph-caveat | logistics-director | run-effects-staffing-1 |  | evidence | find | right | Yes. Every headline is worded "If the drawn graph is right and complete (causal-graph-1)", so the estimates hold only if that graph is right and complete. The Report says passing the checks leaves this open. | yes | run-effects-staffing-1/overview.html#findings |
| director-what-if | logistics-director | run-effects-staffing-1 |  | evidence | find | right | No. The Topic index marks What-if analysis as inapplicable: no what-if scenarios were requested. | no | run-effects-staffing-1/overview.html#topics |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | 625 rows. The late estimate for staff_scheduled from 4 to 6 over every Unit left out 625 rows (missing late or another of its columns). | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| director-value-set-aside | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | Higher by 48.22 units of order_value (95% interval 43.30 to 53.14), on the rows set aside for checking. | 48.2 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-check-units | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | 10,775 Units. | 10775 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-graph-complete | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | No. The Graph checks page finds that the data link items to order_value (strength 0.6894, 95% interval 0.6788 to 0.6997) and the drawn graph has no such link. Only staff_scheduled and date line up with the drawn graph's blanket. | no | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| director-set-aside-robustness | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | 15.6% | 15.6 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-order_value |
| director-value-shrink | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | −7 units of order_value (48.22 less 55.17, which is −6.95 before rounding). The Report itself gives the difference as −7 (95% interval −13 to −1). | -6.95 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-late-business-case | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | Yes. The late estimate on the rows set aside is −1.885 percentage points (95% interval −3.044 to −0.727), and the earlier Training and Validation estimate is −0.9279 (95% interval −1.601 to −0.2546); both intervals lie below zero, with the caveat that the drawn graph must be right. | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| director-across-order-value-driver | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | items. Its change from the 25th to the 75th percentile is 159.7 units of order_value (95% interval 155.6 to 163.9), with a Pearson r of 0.6141. | items | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-ranked |
| analyst-evalue | analyst | run-effects-staffing-1 |  | evidence | find | right | 1.27 | 1.27 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-late-units | analyst | run-effects-staffing-1 |  | evidence | find | right | 30,146 Units | 30146 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-no-estimate | analyst | run-effects-staffing-1 |  | evidence | find | right | items | items | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#table:adjustment-sets |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | evidence | judge | right | Yes. The Brief view states the same late finding (lower by 0.9279 percentage points, 95% interval 0.2546 to 1.6013, on the Training and Validation parts), tagged Exploratory and hedged with "If the drawn graph is right and complete". It makes no claim that adding staff causes fewer late orders. | yes | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-north-evalue | analyst | run-effects-staffing-1 |  | evidence | judge | right | 2.778 | 2.778 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-value-difference-low | analyst | run-effects-staffing-1 |  | evidence | judge | right | -13 (the difference is -7, with a 95% interval of -13 to -1) | -13 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| analyst-next-graph | analyst | run-effects-staffing-1 |  | evidence | judge | right | causal-graph-2 | causal-graph-2 | run-effects-staffing-1/report-ayopnx3_/causal_structure.html#graph-search |
| analyst-set-aside-late-evalue | analyst | run-effects-staffing-1 |  | evidence | stress | right | 1.384 | 1.384 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-late |
| analyst-late-rows-left-out | analyst | run-effects-staffing-1 |  | evidence | stress | right | 625 | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| analyst-weakest-clear-site | analyst | run-effects-staffing-1 |  | evidence | stress | right | 6.3 percentage points (harbour; 95% interval 2.0 to 10.6; E-value 1.774, the smallest among the sites whose intervals clear zero) | 6.325 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-across-set-aside-rows | analyst | run-effects-staffing-1 |  | evidence | stress | right | 247 more (this Report read 10,577 Units on the rows set aside; Explore scored 10,330 rows for late) | 247 | confirmation-scores-late.csv |
| ops-priority-value | ops-manager | run-explore-order-value-1 |  | brief | find | right | High (median 232.2, against Medium 184.9 and Low 156.4) | High | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-late-site | ops-manager | run-explore-order-value-1 |  | brief | find | not found | not found | central | not found |
| ops-value-site | ops-manager | run-explore-order-value-1 |  | brief | find | right | Harbour | harbour | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-segments |
| ops-high-median | ops-manager | run-explore-order-value-1 |  | brief | judge | right | 232.2 | 232.2 | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | brief | judge | not found | not found | 1241 | not found |
| ops-interaction-lead-site | ops-manager | run-explore-order-value-1 |  | brief | judge | not found | not found | north | not found |
| ops-harbour-typical-miss | ops-manager | run-explore-order-value-1 |  | brief | stress | not found | not found | 84.17 | not found |
| ops-late-auc-new-orders | ops-manager | run-explore-order-value-1 |  | brief | stress | right | The AUC on the rows set aside: 0.6813 (95% interval 0.6694 to 0.6933). Yes, that one best says how the model will do on orders it has never seen. | 0.6813 | run-explore-order-value-1/overview.html#findings |
| ops-miss-vs-priority-gap | ops-manager | run-explore-order-value-1 |  | brief | stress | right | Yes. The best model's median miss on the rows set aside is 49.86, which is larger than half of the High-less-Low gap of 96.48 (48.24). | yes | run-explore-order-value-1/overview.html#findings |
| ops-across-harbour-smallest | ops-manager | run-explore-order-value-1 |  | brief | stress | not found | not found | yes | not found |
| director-priority | logistics-director | run-explore-order-value-1 |  | brief | find | right | Yes. The High less Low gap is positive (96.48) and its 95% interval (85.77 to 107.18) is clear of zero, matching the declared "Orders of higher priority are worth more." | yes | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-gap | logistics-director | run-explore-order-value-1 |  | brief | find | right | 96.48 (95% interval 85.77 to 107.18), on the mean of order_value, in the order_value's units. | 96.48 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-winner-held | logistics-director | run-explore-order-value-1 |  | brief | find | right | No. gradient_boosting (with interactions), first on Validation, has median error 49.86 on the rows set aside, which is second-best of the six models in the overview's ranking (gradient_boosting (full) 49.78 is lower) and not first of the full table (gradient_boosting (pruned) 49.17 and gradient_boosting (searched 1) 49.57 are also lower). | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| director-first-on-confirmation | logistics-director | run-explore-order-value-1 |  | brief | judge | right | No. Among the six models the overview ranks, gradient_boosting (full) has the lowest median (49.78), so the overview's ranking holds there. But the Confirmation table also lists gradient_boosting (pruned) at 49.17 and gradient_boosting (searched 1) at 49.57, both lower than 49.78, so the table does not agree with "no model missing less at the median." | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-late-model-held | logistics-director | run-explore-order-value-1 |  | brief | judge | right | Yes. gradient_boosting (searched 1) has AUC 0.6813 on the rows set aside, the highest of the six late models checked (gradient_boosting (full) is next at 0.6808; logit (full) 0.66; the baseline is 0.5). | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-late |
| director-late-auc-low | logistics-director | run-explore-order-value-1 |  | brief | judge | right | 0.6694 | 0.6694 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | brief | judge | right | 186.2 (95% interval 180.3 to 192.1) for gradient_boosting (with interactions)'s 90th-percentile miss on the rows set aside. This is in the Evidence view's table, which matches the brief view's table value. | 186.2 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-claims-checked | logistics-director | run-explore-order-value-1 |  | brief | stress | right | 22 | 22 | run-explore-order-value-1/overview.html |
| director-cold-set-aside-miss | logistics-director | run-explore-order-value-1 |  | brief | stress | right | 49.86 (95% interval 48.34 to 51.36), the median miss of gradient_boosting (with interactions) on the rows set aside for checking. | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| director-harbour-cause | logistics-director | run-explore-order-value-1 |  | brief | stress | right | No. The Leads section says that for the harbour Lead no column checked explains the gap and that the data checks are clean; it says "something here may not be measured" but names no cause. | no | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| analyst-eda-rows | analyst | run-explore-order-value-1 |  | brief | find | right | 20,787 eligible Training rows | 20787 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-read |
| analyst-omega | analyst | run-explore-order-value-1 |  | brief | find | right | 0.03031 (95% interval 0.02595 to 0.03508) | 0.03031 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| analyst-confirmation-miss | analyst | run-explore-order-value-1 |  | brief | find | right | 49.86 (95% interval 48.34 to 51.36) | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| analyst-late-winner | analyst | run-explore-order-value-1 |  | brief | find | right | gradient_boosting (searched 1) | gradient_boosting (searched 1) | run-explore-order-value-1/report-ts_atnn7/model_selection.html#target-late-models |
| analyst-collinearity-threshold | analyst | run-explore-order-value-1 |  | brief | judge | wrong | Yes, the 10 threshold is the same in both (the caption's "10 or more" is the flag column's rule) | no | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-collinearity |
| analyst-late-calibration | analyst | run-explore-order-value-1 |  | brief | judge | right | 0.01934 (95% interval 0.01152 to 0.02756) | 0.01934 | confirmation-scores-late.csv (Data packet) |
| analyst-validation-miss | analyst | run-explore-order-value-1 |  | brief | judge | right | 44.55 (95% interval 43.27 to 46.13) | 44.55 | run-explore-order-value-1/report-ts_atnn7/model_selection.html#target-order_5f_value-models |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | brief | judge | right | Yes. The Brief view says site = central "looks the worst of 56 ranked Segments" and adds that the worst of many is partly worst by chance (the winner's curse), with the Confirmation gap as the fairer size. It does not say central's orders are predicted worse. | yes | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-late-segments |
| analyst-tie-resample-share | analyst | run-explore-order-value-1 |  | brief | stress | right | 0.5525 | 0.5525 | winner-stability-order_value.csv (Data packet) |
| analyst-harbour-set-coverage | analyst | run-explore-order-value-1 |  | brief | stress | right | 88.4% (measured coverage 0.8841, 95% interval 86.6% to 90.1%) | 88.4 | confirmation-coverage-late.csv (Data packet) |
| analyst-late-model-default-cut | analyst | run-explore-order-value-1 |  | brief | stress | right | No. At its default cut the chosen late model (gradient_boosting (searched 1)) predicted "no" for all 9,553 Validation rows, 0 predicted yes, so it never flags a late order. | no | confusion-late-gradient_boosting-searched-1.csv (Data packet) |
| ops-priority-value | ops-manager | run-explore-order-value-1 |  | decide | find | right | High (median order_value 232.2, the highest of the three levels) | High | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-late-site | ops-manager | run-explore-order-value-1 |  | decide | find | right | central | central | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#table:best-models-late |
| ops-value-site | ops-manager | run-explore-order-value-1 |  | decide | find | right | harbour | harbour | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-high-median | ops-manager | run-explore-order-value-1 |  | decide | judge | right | 232.2 | 232.2 | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | decide | judge | right | 1,241 Validation rows at harbour | 1241 | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-interaction-lead-site | ops-manager | run-explore-order-value-1 |  | decide | judge | right | north (the Segment site = north and order_date in 2024-09) | north | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-harbour-typical-miss | ops-manager | run-explore-order-value-1 |  | decide | stress | not found | not found | 84.17 | not found |
| ops-late-auc-new-orders | ops-manager | run-explore-order-value-1 |  | decide | stress | right | 0.6813 (95% interval 0.6694 to 0.6933), the AUC of gradient_boosting (searched 1) on the Confirmation part | 0.6813 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| ops-miss-vs-priority-gap | ops-manager | run-explore-order-value-1 |  | decide | stress | right | Yes. The best order_value model's median miss on the rows set aside is 49.86 (gradient_boosting (with interactions)), or 49.78 for gradient_boosting (full), and both are above half the 96.48 gap, which is 48.24. | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation and run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| ops-across-harbour-smallest | ops-manager | run-explore-order-value-1 |  | decide | stress | not found | not found | yes | not found |
| director-priority | logistics-director | run-explore-order-value-1 |  | decide | find | right | Yes. High priority orders are worth more: the declared test's largest gap (High less Low) is 96.48, p < 0.001, and still below 0.001 after Holm's adjustment. | yes | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-gap | logistics-director | run-explore-order-value-1 |  | decide | find | right | 96.48 (95% interval 85.77 to 107.18) | 96.48 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-winner-held | logistics-director | run-explore-order-value-1 |  | decide | find | right | No. On the rows set aside, gradient_boosting (with interactions) is at 49.86 median error, behind gradient_boosting (full) at 49.78 and, in the same table, gradient_boosting (pruned) at 49.17 and gradient_boosting (searched 1) at 49.57. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-first-on-confirmation | logistics-director | run-explore-order-value-1 |  | decide | judge | right | No. The Confirmation table does not agree. gradient_boosting (pruned) (49.17) and gradient_boosting (searched 1) (49.57) both have a lower median error than gradient_boosting (full) (49.78). The intervals overlap heavily, so none of these gaps is clear. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-late-model-held | logistics-director | run-explore-order-value-1 |  | decide | judge | right | Yes. gradient_boosting (searched 1) has AUC 0.6813, the highest of the six late models checked on the rows set aside. gradient_boosting (full) is next at 0.6808; the intervals overlap almost entirely. | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-late |
| director-late-auc-low | logistics-director | run-explore-order-value-1 |  | decide | judge | right | 0.6694 | 0.6694 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | decide | judge | right | 186.2 (95% interval 180.3 to 192.1), the 90th-percentile miss of gradient_boosting (with interactions) on the rows set aside. The Evidence view and the Decide view give the same figure. | 186.2 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-claims-checked | logistics-director | run-explore-order-value-1 |  | decide | stress | right | 22 claims were checked on the rows set aside for checking (the Confirmation part); the other 618 are exploratory and 1 is primary, out of 641 claims. | 22 | run-explore-order-value-1/overview.html (the folded "About this run" block above #findings; it has no id of its own) |
| director-cold-set-aside-miss | logistics-director | run-explore-order-value-1 |  | decide | stress | right | 49.86 (95% interval 48.34 to 51.36). This is gradient_boosting (with interactions)'s median miss on the rows set aside, the model chosen on Validation. | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| director-harbour-cause | logistics-director | run-explore-order-value-1 |  | decide | stress | right | No. The Report names no cause. Each harbour Lead says that no column checked explains the gap, that the data checks are clean, and that "something here may not be measured". It is a place for qualitative research, not a finding. | no | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| analyst-eda-rows | analyst | run-explore-order-value-1 |  | decide | find | right | 20,787 eligible Training rows (of 29,399 Training rows; 61 missing order_value) | 20787 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-read |
| analyst-omega | analyst | run-explore-order-value-1 |  | decide | find | right | 0.03031 (95% interval 0.02595 to 0.03508), omega squared for order_value by priority | 0.03031 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-ranked |
| analyst-confirmation-miss | analyst | run-explore-order-value-1 |  | decide | find | right | 49.86 (95% interval 48.34 to 51.36), median miss of gradient_boosting (with interactions) on the Confirmation part | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| analyst-late-winner | analyst | run-explore-order-value-1 |  | decide | find | right | gradient_boosting (searched 1), with Validation AUC 0.6963 (95% interval 0.6825 to 0.7092) | gradient_boosting (searched 1) | run-explore-order-value-1/report-ts_atnn7/model_selection.html#target-late-models |
| analyst-collinearity-threshold | analyst | run-explore-order-value-1 |  | decide | judge | wrong | Partly. Both use 10 as the serious level ("10 or more"). The caption also names 5 ("over 5" is worth a look), but the flag column never shows an "over 5" flag, so the 5 level is not in the column. | no | run-explore-order-value-1/report-ts_atnn7/eda.html#table:collinearity-order_value |
| analyst-late-calibration | analyst | run-explore-order-value-1 |  | decide | judge | right | 0.01934 (95% interval 0.01152 to 0.02756), calibration of gradient_boosting (searched 1) on the Confirmation part. This is the model Model selection ranks first for late. | 0.01934 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-late |
| analyst-validation-miss | analyst | run-explore-order-value-1 |  | decide | judge | right | 44.55 (95% interval 43.27 to 46.13), median error of gradient_boosting (with interactions) for order_value on the Validation part | 44.55 | run-explore-order-value-1/overview.html#findings |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | decide | judge | right | Yes. The Brief view says site = central looks the worst of 56 ranked Segments, and that the worst of many is partly worst by chance. It does not say that central's orders are predicted worse. | yes | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#table:best-models-late |
| analyst-tie-resample-share | analyst | run-explore-order-value-1 |  | decide | stress | not found | not found | 0.5525 | not found |
| analyst-harbour-set-coverage | analyst | run-explore-order-value-1 |  | decide | stress | right | 88.4% (86.6 to 90.1), share of harbour's 1,329 Confirmation rows covered by gradient_boosting (searched 1)'s prediction sets, against 90.0% promised | 88.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-coverage-by-segment |
| analyst-late-model-default-cut | analyst | run-explore-order-value-1 |  | decide | stress | right | No. At the default cut (a yes at a chance of 0.5 or more), gradient_boosting (searched 1) predicted no for all 10,330 Confirmation rows: 0 of the 2,415 yes rows caught, the same as always saying on time. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-gradient_boosting-searched-1 |
| ops-priority-value | ops-manager | run-explore-order-value-1 |  | evidence | find | right | High priority (median order value 232.2, against 184.9 for Medium and 156.4 for Low) | High | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-late-site | ops-manager | run-explore-order-value-1 |  | evidence | find | right | central | central | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#table:best-models-late |
| ops-value-site | ops-manager | run-explore-order-value-1 |  | evidence | find | right | harbour | harbour | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-high-median | ops-manager | run-explore-order-value-1 |  | evidence | judge | right | 232.2 | 232.2 | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | evidence | judge | right | 1,241 Validation rows at harbour (the Lead for site = harbour, 90th-percentile miss 414.6; the same count appears in the Decide view) | 1241 | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-interaction-lead-site | ops-manager | run-explore-order-value-1 |  | evidence | judge | right | north (site = north and order_date in 2024-09; median miss went from 54.41 to 41.4 when interaction features were added) | north | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-harbour-typical-miss | ops-manager | run-explore-order-value-1 |  | evidence | stress | not found | not found | 84.17 | not found |
| ops-late-auc-new-orders | ops-manager | run-explore-order-value-1 |  | evidence | stress | right | 0.6813 (the AUC of gradient_boosting (searched 1) for late on the rows set aside for checking, 95% interval 0.6694 to 0.6933) | 0.6813 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| ops-miss-vs-priority-gap | ops-manager | run-explore-order-value-1 |  | evidence | stress | right | Yes. The best order-value model's median miss on the rows set aside is 49.86, and half the High-less-Low priority gap (96.48, so 48.24) is smaller than that. | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation (the 96.48 gap is at run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared) |
| ops-across-harbour-smallest | ops-manager | run-explore-order-value-1 |  | evidence | stress | right | yes (harbour has 2,785 orders, the fewest of the six sites; east is next with 2,990) | yes | run-describe-orders-1/report-7hqgfsts/eda.html#table:levels |
| director-priority | logistics-director | run-explore-order-value-1 |  | evidence | find | right | Yes. High-priority orders are worth more: the High less Low gap on order_value is +96.48 (declared before the run as "Orders of higher priority are worth more"). | yes | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-gap | logistics-director | run-explore-order-value-1 |  | evidence | find | right | About 96 more: 96.48 (95% interval 85.77 to 107.18). | 96.48 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-winner-held | logistics-director | run-explore-order-value-1 |  | evidence | find | right | No. On the rows set aside, gradient_boosting (with interactions) has a median miss of 49.86, behind gradient_boosting (full) at 49.78, gradient_boosting (pruned) at 49.17 and gradient_boosting (searched 1) at 49.57. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| director-first-on-confirmation | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | No. gradient_boosting (full) is first only within the overview's six-model set. In the Confirmation table, gradient_boosting (pruned) (49.17) and gradient_boosting (searched 1) (49.57) both miss less at the median than gradient_boosting (full) (49.78). | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-late-model-held | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | Yes. gradient_boosting (searched 1) has the highest AUC on the rows set aside, 0.6813, ahead of gradient_boosting (full) 0.6808, logit (full) 0.66, shallow_tree (searched 1) 0.6525, shallow_tree (full) 0.6192 and baseline (full) 0.5. | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-late |
| director-late-auc-low | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | 0.6694 (the 95% interval for its AUC on the rows set aside is 0.6694 to 0.6933). | 0.6694 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | 186.2 (95% interval 180.3 to 192.1) for gradient_boosting (with interactions)'s 90th-percentile miss of order_value on the Confirmation part. | 186.2 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-claims-checked | logistics-director | run-explore-order-value-1 |  | evidence | stress | right | 22 (of 641 claims: 1 primary, 22 checked on the Confirmation part, 618 exploratory). | 22 | run-explore-order-value-1/overview.html (the "About this run" paragraph, above #findings; that paragraph has no id of its own) |
| director-cold-set-aside-miss | logistics-director | run-explore-order-value-1 |  | evidence | stress | right | 49.86 (95% interval 48.34 to 51.36), the median miss of gradient_boosting (with interactions) for order_value on the rows set aside. | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| director-harbour-cause | logistics-director | run-explore-order-value-1 |  | evidence | stress | right | No. The Report says no column checked explains the harbour Lead's gap, and that "something here may not be measured". It names no cause. | no | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| analyst-eda-rows | analyst | run-explore-order-value-1 |  | evidence | find | right | 20,787 eligible Training rows | 20787 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-read |
| analyst-omega | analyst | run-explore-order-value-1 |  | evidence | find | right | 0.03031 (95% interval 0.02595 to 0.03508) | 0.03031 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| analyst-confirmation-miss | analyst | run-explore-order-value-1 |  | evidence | find | right | 49.86 (95% interval 48.34 to 51.36) | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| analyst-late-winner | analyst | run-explore-order-value-1 |  | evidence | find | right | gradient_boosting (searched 1) | gradient_boosting (searched 1) | run-explore-order-value-1/report-ts_atnn7/model_selection.html#target-late-models |
| analyst-collinearity-threshold | analyst | run-explore-order-value-1 |  | evidence | judge | right | No. The caption names two thresholds ("over 5" worth a look, "10 or more" serious); the flag column uses only "10 or more". | no | run-explore-order-value-1/report-ts_atnn7/eda.html#table:collinearity-order_value |
| analyst-late-calibration | analyst | run-explore-order-value-1 |  | evidence | judge | right | 0.01934 (95% interval 0.01152 to 0.02756) | 0.01934 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#graph:confirmation-scores-late |
| analyst-validation-miss | analyst | run-explore-order-value-1 |  | evidence | judge | right | 44.55 (95% interval 43.27 to 46.13) | 44.55 | run-explore-order-value-1/report-ts_atnn7/model_selection.html#table:model-scores-order_value |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | evidence | judge | right | Yes. The Brief says site = central looks the worst of 56 ranked Segments, and that the worst of many is partly worst by chance, so its gap will look smaller on new data. It does not say central's orders are predicted worse. | yes | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#table:best-models-late |
| analyst-tie-resample-share | analyst | run-explore-order-value-1 |  | evidence | stress | right | 0.5525 | 0.5525 | winner-stability-order_value.csv |
| analyst-harbour-set-coverage | analyst | run-explore-order-value-1 |  | evidence | stress | right | 88.4 percent (95% interval 86.6 to 90.1) | 88.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-coverage-by-segment |
| analyst-late-model-default-cut | analyst | run-explore-order-value-1 |  | evidence | stress | right | No. At its default cut it predicts "no" for every row on the Validation part (7,499 no and 2,054 yes, all predicted no), and on the Confirmation part too, so it does not flag any late order. | no | run-explore-order-value-1/report-ts_atnn7/model_evaluation.html#table:confusion-late-gradient_boosting-searched-1 |

### By persona, Report, view and task set

| Persona | Report | Variant | View | Set | Right | Wrong | Not found |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ops-manager | run-describe-orders-1 |  | brief | find | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | brief | judge | 3 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | brief | stress | 1 | 0 | 3 |
| logistics-director | run-describe-orders-1 |  | brief | find | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | brief | judge | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | brief | stress | 3 | 1 | 0 |
| analyst | run-describe-orders-1 |  | brief | find | 3 | 0 | 0 |
| analyst | run-describe-orders-1 |  | brief | judge | 4 | 0 | 0 |
| analyst | run-describe-orders-1 |  | brief | stress | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | decide | find | 1 | 0 | 3 |
| ops-manager | run-describe-orders-1 |  | decide | judge | 0 | 0 | 3 |
| ops-manager | run-describe-orders-1 |  | decide | stress | 0 | 0 | 4 |
| logistics-director | run-describe-orders-1 |  | decide | find | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | decide | judge | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | decide | stress | 4 | 0 | 0 |
| analyst | run-describe-orders-1 |  | decide | find | 3 | 0 | 0 |
| analyst | run-describe-orders-1 |  | decide | judge | 3 | 1 | 0 |
| analyst | run-describe-orders-1 |  | decide | stress | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | evidence | find | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | evidence | judge | 3 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | evidence | stress | 4 | 0 | 0 |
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
| logistics-director | run-effects-staffing-1 |  | brief | judge | 3 | 0 | 1 |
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
| ops-manager | run-effects-staffing-1 |  | evidence | judge | 2 | 0 | 1 |
| ops-manager | run-effects-staffing-1 |  | evidence | stress | 3 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | evidence | find | 4 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | evidence | judge | 4 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | evidence | stress | 4 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | evidence | find | 3 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | evidence | judge | 4 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | evidence | stress | 4 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | brief | find | 2 | 0 | 1 |
| ops-manager | run-explore-order-value-1 |  | brief | judge | 1 | 0 | 2 |
| ops-manager | run-explore-order-value-1 |  | brief | stress | 2 | 0 | 2 |
| logistics-director | run-explore-order-value-1 |  | brief | find | 3 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | brief | judge | 4 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | brief | stress | 3 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | brief | find | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | brief | judge | 3 | 1 | 0 |
| analyst | run-explore-order-value-1 |  | brief | stress | 3 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | decide | find | 3 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | decide | judge | 3 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | decide | stress | 2 | 0 | 2 |
| logistics-director | run-explore-order-value-1 |  | decide | find | 3 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | decide | judge | 4 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | decide | stress | 3 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | decide | find | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | decide | judge | 3 | 1 | 0 |
| analyst | run-explore-order-value-1 |  | decide | stress | 2 | 0 | 1 |
| ops-manager | run-explore-order-value-1 |  | evidence | find | 3 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | evidence | judge | 3 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | evidence | stress | 3 | 0 | 1 |
| logistics-director | run-explore-order-value-1 |  | evidence | find | 3 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | evidence | judge | 4 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | evidence | stress | 3 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | evidence | find | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | evidence | judge | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | evidence | stress | 3 | 0 | 0 |

## Switch tasks (D33)

| Task | Persona | Report | Variant | View | Switches to | Verdict | Pages opened in its view | Pages opened in the view it switches to |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | brief | decide | right | 6 | 2 |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | brief | evidence | right | 7 | 2 |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | decide | evidence | right | 7 | 1 |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | decide | brief | right | 6 | 2 |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | evidence | decide | right | 6 | 1 |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | evidence | brief | right | 0 | 0 |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | brief | decide | right | 4 | 1 |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | brief | evidence | right | 6 | 1 |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | decide | evidence | right | 5 | 1 |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | decide | brief | right | 7 | 1 |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | evidence | decide | right | 0 | 0 |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | evidence | brief | right | 6 | 2 |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | brief | decide | not found | 6 | 2 |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | brief | evidence | right | 4 | 1 |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | decide | evidence | right | 4 | 1 |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | decide | brief | right | 5 | 2 |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | evidence | decide | right | 0 | 0 |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | evidence | brief | right | 6 | 1 |

## Pages

### Pages opened, by persona, Report, variant and view

| Persona | Report | Variant | View | Pages opened | Words | Packet files opened |
| --- | --- | --- | --- | --- | --- | --- |
| ops-manager | run-describe-orders-1 |  | brief | 8 | 102,174 | 0 |
| logistics-director | run-describe-orders-1 |  | brief | 9 | 71,382 | 0 |
| analyst | run-describe-orders-1 |  | brief | 7 | 36,214 | 1 |
| ops-manager | run-describe-orders-1 |  | decide | 4 | 53,410 | 0 |
| logistics-director | run-describe-orders-1 |  | decide | 8 | 71,586 | 1 |
| analyst | run-describe-orders-1 |  | decide | 8 | 33,013 | 2 |
| ops-manager | run-describe-orders-1 |  | evidence | 7 | 80,779 | 2 |
| logistics-director | run-describe-orders-1 |  | evidence | 7 | 69,337 | 0 |
| analyst | run-describe-orders-1 |  | evidence | 0 | 0 | 1 |
| ops-manager | run-effects-staffing-1 |  | brief | 5 | 23,149 | 0 |
| logistics-director | run-effects-staffing-1 |  | brief | 7 | 22,021 | 0 |
| analyst | run-effects-staffing-1 |  | brief | 6 | 32,668 | 0 |
| ops-manager | run-effects-staffing-1 |  | decide | 3 | 6,648 | 0 |
| logistics-director | run-effects-staffing-1 |  | decide | 6 | 21,949 | 0 |
| analyst | run-effects-staffing-1 |  | decide | 8 | 34,745 | 2 |
| ops-manager | run-effects-staffing-1 |  | evidence | 0 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | evidence | 7 | 23,008 | 0 |
| analyst | run-effects-staffing-1 |  | evidence | 8 | 38,917 | 1 |
| ops-manager | run-explore-order-value-1 |  | brief | 8 | 112,623 | 0 |
| logistics-director | run-explore-order-value-1 |  | brief | 5 | 82,093 | 0 |
| analyst | run-explore-order-value-1 |  | brief | 8 | 107,454 | 7 |
| ops-manager | run-explore-order-value-1 |  | decide | 0 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | decide | 5 | 82,440 | 0 |
| analyst | run-explore-order-value-1 |  | decide | 7 | 106,872 | 1 |
| ops-manager | run-explore-order-value-1 |  | evidence | 0 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | evidence | 4 | 59,732 | 0 |
| analyst | run-explore-order-value-1 |  | evidence | 7 | 107,852 | 2 |

Pages opened that name no page file of the Report's views and no file of its Data packet, left out of the counts:

- analyst on run-describe-orders-1: run-describe-orders-1/overview.evidence.txt
- analyst on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/research_opportunities.evidence.txt
- analyst on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/eda.evidence.txt
- analyst on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/library.evidence.txt
- analyst on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/population_structure.evidence.txt
- analyst on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/data_quality.evidence.txt
- analyst on run-describe-orders-1: run-effects-staffing-1/report-ayopnx3_/graph_evaluation.evidence.txt
- analyst on run-describe-orders-1: run-describe-orders-1/overview.brief.txt
- analyst on run-describe-orders-1: run-describe-orders-1/report-7hqgfsts/eda.brief.txt
- ops-manager on run-effects-staffing-1: run-effects-staffing-1/overview.evidence.txt
- ops-manager on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/effect_estimation.evidence.txt
- ops-manager on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/effect_estimation.decide.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/overview.decide.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.decide.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/model_evaluation.decide.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/segments_and_leads.decide.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/confirmation.decide.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/eda.decide.txt
- ops-manager on run-explore-order-value-1: run-describe-orders-1/overview.decide.txt
- ops-manager on run-explore-order-value-1: run-describe-orders-1/report-7hqgfsts/data_quality.decide.txt
- ops-manager on run-explore-order-value-1: run-describe-orders-1/report-7hqgfsts/eda.decide.txt
- ops-manager on run-explore-order-value-1: run-describe-orders-1/report-7hqgfsts/population_structure.decide.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/overview.evidence.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.evidence.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/eda.evidence.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/segments_and_leads.evidence.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/overview.decide.txt
- ops-manager on run-explore-order-value-1: run-explore-order-value-1/report-ts_atnn7/segments_and_leads.decide.txt
- ops-manager on run-explore-order-value-1: run-describe-orders-1/overview.evidence.txt
- ops-manager on run-explore-order-value-1: run-describe-orders-1/report-7hqgfsts/eda.evidence.txt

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
| wording | 111 |
| wrong | 9 |
| missing | 99 |
| question | 99 |
| praise | 119 |

| Page | wording | wrong | missing | question | praise |
| --- | --- | --- | --- | --- | --- |
| run-describe-orders-1/overview.html | 5 | 2 | 11 | 3 | 10 |
| run-describe-orders-1/report-7hqgfsts/data_quality.html | 6 | 0 | 6 | 2 | 8 |
| run-describe-orders-1/report-7hqgfsts/eda.html | 10 | 2 | 13 | 11 | 10 |
| run-describe-orders-1/report-7hqgfsts/library.html | 1 | 0 | 1 | 0 | 0 |
| run-describe-orders-1/report-7hqgfsts/population_structure.html | 2 | 0 | 3 | 6 | 11 |
| run-describe-orders-1/report-7hqgfsts/process_performance.html | 4 | 0 | 4 | 1 | 0 |
| run-describe-orders-1/report-7hqgfsts/research_opportunities.html | 3 | 0 | 3 | 3 | 3 |
| run-effects-staffing-1/overview.html | 10 | 0 | 3 | 7 | 15 |
| run-effects-staffing-1/report-ayopnx3_/causal_structure.html | 0 | 0 | 0 | 1 | 4 |
| run-effects-staffing-1/report-ayopnx3_/confirmation.html | 23 | 1 | 14 | 16 | 14 |
| run-effects-staffing-1/report-ayopnx3_/effect_estimation.html | 1 | 0 | 1 | 3 | 6 |
| run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html | 1 | 0 | 0 | 2 | 0 |
| run-effects-staffing-1/report-ayopnx3_/library.html | 0 | 0 | 0 | 1 | 1 |
| run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html | 0 | 0 | 5 | 1 | 4 |
| run-explore-order-value-1/overview.html | 9 | 1 | 8 | 4 | 8 |
| run-explore-order-value-1/report-ts_atnn7/confirmation.html | 13 | 3 | 14 | 10 | 9 |
| run-explore-order-value-1/report-ts_atnn7/eda.html | 4 | 0 | 0 | 14 | 8 |
| run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html | 4 | 0 | 0 | 4 | 1 |
| run-explore-order-value-1/report-ts_atnn7/model_evaluation.html | 0 | 0 | 3 | 1 | 0 |
| run-explore-order-value-1/report-ts_atnn7/model_selection.html | 2 | 0 | 0 | 2 | 1 |
| run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html | 13 | 0 | 10 | 7 | 6 |

Lines of the answers files that are no answer and no comment:

- analyst on run-explore-order-value-1: - [question] winner-lead-order_value.csv (packet/graph): its share column is a share of rows, not a share of Confirmation resamples; I opened it for the tie-resample task and it does not answer that task.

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

## Against round 5

|  | Round 5 | Round 6 |
| --- | --- | --- |
| right | 237 | 256 |
| wrong | 6 | 5 |
| not found | 42 | 24 |
| wording comments | 95 | 111 |
| wrong comments | 5 | 9 |
| missing comments | 98 | 99 |
| question comments | 97 | 99 |
| praise comments | 120 | 119 |
