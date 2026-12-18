# Persona sweep, round 5

Scored by `tools/review_output.py score 5` from the answers in `.eval-local/report-readability/5/`.

## Tasks

| Task | Persona | Report | Variant | View | Set | Verdict | Answer | Right answer | Found at |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ops-late-orders | ops-manager | run-describe-orders-1 |  | brief | find | right | 3,954 orders (19.4% of the rows with a late value) | 3954 | run-describe-orders-1/report-7hqgfsts/eda.html#table:levels |
| ops-busiest-site | ops-manager | run-describe-orders-1 |  | brief | find | right | south (4,596 orders, 22.1%) | south | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-site |
| ops-busiest-channel | ops-manager | run-describe-orders-1 |  | brief | find | right | web (11,008 orders, 53.4%) | web | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-channel |
| ops-blank-field | ops-manager | run-describe-orders-1 |  | brief | find | right | late (422 rows blank, 2.03%) | late | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| ops-late-share-base | ops-manager | run-describe-orders-1 |  | brief | judge | right | 20,365 orders (the rows with a late value) | 20365 | run-describe-orders-1/report-7hqgfsts/eda.html#table:levels |
| ops-late-share-low | ops-manager | run-describe-orders-1 |  | brief | judge | not found | not found | 0.1888 | not found |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | brief | judge | right | 0.2268 | 0.2268 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-site |
| ops-supplier-inside-other | ops-manager | run-describe-orders-1 |  | brief | stress | right | Yes, supplier-020 (173 orders), the largest supplier in the Other bar | yes | run-describe-orders-1/report-7hqgfsts/packet/table/levels.csv (levels.csv) |
| ops-site-most-late | ops-manager | run-describe-orders-1 |  | brief | stress | not found | not found | no | not found |
| ops-worst-late-week | ops-manager | run-describe-orders-1 |  | brief | stress | not found | not found | 0.3792 | not found |
| ops-across-site-most-late | ops-manager | run-describe-orders-1 |  | brief | stress | not found | not found | east | not found |
| director-groups | logistics-director | run-describe-orders-1 |  | brief | find | right | 5 groups | 5 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-dates-cause | logistics-director | run-describe-orders-1 |  | brief | find | right | No | no | run-describe-orders-1/overview.html#findings |
| director-drift | logistics-director | run-describe-orders-1 |  | brief | find | right | No | no | run-describe-orders-1/overview.html#topics |
| director-groups-rows | logistics-director | run-describe-orders-1 |  | brief | judge | right | 20,237 rows | 20237 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | brief | judge | right | 1,122 rows | 1122 | run-describe-orders-1/report-7hqgfsts/population_structure.evidence.txt#unusual_rows |
| director-next-run | logistics-director | run-describe-orders-1 |  | brief | judge | right | An explore run on rows this run didn't read, such as a later Clean dataset | explore | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| director-unusual-count | logistics-director | run-describe-orders-1 |  | brief | stress | not found | not found | no | not found |
| director-fund-late-entry-fix | logistics-director | run-describe-orders-1 |  | brief | stress | right | No. Late is missing on 2.03% of rows (interval 1.847 to 2.231) and distance_km on 1.919% (interval 1.742 to 2.115). The two intervals overlap, so the ranking is not firm enough to fund one fix ahead of the other. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| director-late-share-vs-centre | logistics-director | run-describe-orders-1 |  | brief | stress | right | 19.4% | 19.4 | run-explore-order-value-1/report-ts_atnn7/process_performance.html#target-late-control |
| director-across-late-share-set-aside | logistics-director | run-describe-orders-1 |  | brief | stress | not found | not found | 23.4 | not found |
| analyst-pearson | analyst | run-describe-orders-1 |  | brief | find | right | 0.999 (95% interval 0.999 to 0.9991) | 0.999 | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-kmeans-seed | analyst | run-describe-orders-1 |  | brief | find | right | 41 | 41 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:row-groups |
| analyst-missing-together | analyst | run-describe-orders-1 |  | brief | find | right | 7 | 7 | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-missing-patterns-cover | analyst | run-describe-orders-1 |  | brief | judge | right | No, not fully. The listed sets that include late cover 421 of the 422 rows missing late (late alone 414, distance_km with late and distance_km_log 7). The last row sits in the "3 more rows" past the 10 listed sets, which the page does not show. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns and run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-by-column |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | brief | judge | right | Yes. The Brief view says the pair is Exploratory, found by ranking every pair, and that it says the two columns go together, not that either one sets the other. It states no stronger claim. | yes | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-next-target | analyst | run-describe-orders-1 |  | brief | judge | right | order_date_days_since_first | order_date_days_since_first | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| analyst-unusual-late-false | analyst | run-describe-orders-1 |  | brief | judge | right | 37.1% | 37.1 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:unusual-row-differences |
| analyst-graphical-penalty | analyst | run-describe-orders-1 |  | brief | stress | right | 0.00016930199854855012 | 0.0001693 | run-describe-orders-1/report-7hqgfsts/packet/profile/gaussian-graphical-model.json |
| analyst-cold-distance-vif | analyst | run-describe-orders-1 |  | brief | stress | right | 284.4 | 284.4 | run-describe-orders-1/report-7hqgfsts/eda.html#table:collinearity |
| analyst-eta-outside-interval | analyst | run-describe-orders-1 |  | brief | stress | not found | not found | no | not found |
| analyst-across-items-order-value | analyst | run-describe-orders-1 |  | brief | stress | right | 0.6894 (95% interval 0.6788 to 0.6997), a strong link on the Validation part | 0.6894 | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| ops-late-orders | ops-manager | run-describe-orders-1 |  | decide | find | wrong | About 3,955 (derived, not stated on any page: 19.4% of the 20,365 Training rows with a late value) | 3954 | run-explore-order-value-1/report-ts_atnn7/process_performance.html#target-late-control |
| ops-busiest-site | ops-manager | run-describe-orders-1 |  | decide | find | not found | not found | south | not found |
| ops-busiest-channel | ops-manager | run-describe-orders-1 |  | decide | find | not found | not found | web | not found |
| ops-blank-field | ops-manager | run-describe-orders-1 |  | decide | find | right | late | late | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| ops-late-share-base | ops-manager | run-describe-orders-1 |  | decide | judge | right | 20,365 rows | 20365 | run-explore-order-value-1/report-ts_atnn7/process_performance.html#target-late-control |
| ops-late-share-low | ops-manager | run-describe-orders-1 |  | decide | judge | not found | not found | 0.1888 | not found |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | decide | judge | not found | not found | 0.2268 | not found |
| ops-supplier-inside-other | ops-manager | run-describe-orders-1 |  | decide | stress | not found | not found | yes | not found |
| ops-site-most-late | ops-manager | run-describe-orders-1 |  | decide | stress | not found | not found | no | not found |
| ops-worst-late-week | ops-manager | run-describe-orders-1 |  | decide | stress | right | 0.3792 (week of 2025-07-21, in the explore run's late chart) | 0.3792 | run-explore-order-value-1/report-ts_atnn7/process_performance.html#target-late-control |
| ops-across-site-most-late | ops-manager | run-describe-orders-1 |  | decide | stress | not found | not found | east | not found |
| director-groups | logistics-director | run-describe-orders-1 |  | decide | find | right | 5 groups | 5 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-dates-cause | logistics-director | run-describe-orders-1 |  | decide | find | right | No | no | run-describe-orders-1/overview.html#findings |
| director-drift | logistics-director | run-describe-orders-1 |  | decide | find | right | No | no | run-describe-orders-1/overview.html#topics |
| director-groups-rows | logistics-director | run-describe-orders-1 |  | decide | judge | right | 20,237 rows | 20237 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | decide | judge | right | 1,122 rows | 1122 | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-next-run | logistics-director | run-describe-orders-1 |  | decide | judge | right | An explore run on new rows, such as a later Clean dataset (the Report says these questions are best asked of rows this run did not read) | explore | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| director-unusual-count | logistics-director | run-describe-orders-1 |  | decide | stress | wrong | Not stated on the page. Derived: 208 (1% of 20,787 eligible rows, rounded up), so yes, more than 200. | no | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-fund-late-entry-fix | logistics-director | run-describe-orders-1 |  | decide | stress | right | No. The intervals overlap: late is missing on 2.03% (95% interval 1.85 to 2.23), distance_km on 1.92% (1.74 to 2.12). Late is higher by count, but not firmly. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| director-late-share-vs-centre | logistics-director | run-describe-orders-1 |  | decide | stress | not found | not found | 19.4 | not found |
| director-across-late-share-set-aside | logistics-director | run-describe-orders-1 |  | decide | stress | not found | not found | 23.4 | not found |
| analyst-pearson | analyst | run-describe-orders-1 |  | decide | find | right | Pearson r 0.999 (95% interval 0.999 to 0.9991) | 0.999 | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-kmeans-seed | analyst | run-describe-orders-1 |  | decide | find | right | 41 | 41 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:row-groups |
| analyst-missing-together | analyst | run-describe-orders-1 |  | decide | find | right | 7 | 7 | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-missing-patterns-cover | analyst | run-describe-orders-1 |  | decide | judge | right | No, not shown. The listed sets that include late hold 421 of the 422 rows missing late (late alone 414; distance_km, late, distance_km_log 7). The last row missing late falls in one of the 3 rows past the 10 listed sets, which the page does not show. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | decide | judge | right | Yes. The Brief view states the same finding, Pearson r 0.999 (95% interval 0.999 to 0.9991), marked Exploratory, found by ranking every pair, and says the two columns go together, not that either one sets the other. | yes | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-next-target | analyst | run-describe-orders-1 |  | decide | judge | right | order_date_days_since_first | order_date_days_since_first | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| analyst-unusual-late-false | analyst | run-describe-orders-1 |  | decide | judge | right | 37.1% | 37.1 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:unusual-row-differences |
| analyst-graphical-penalty | analyst | run-describe-orders-1 |  | decide | stress | right | 0.00016930199854855012 | 0.0001693 | gaussian-graphical-model.json |
| analyst-cold-distance-vif | analyst | run-describe-orders-1 |  | decide | stress | right | 284.4 (VIF 284.4, GVIF 284.4, flagged "10 or more") | 284.4 | run-describe-orders-1/report-7hqgfsts/eda.html#table:collinearity |
| analyst-eta-outside-interval | analyst | run-describe-orders-1 |  | decide | stress | not found | not found (the Report gives supplier and billing_date_days_since_first an eta of 0.02154 with no interval; the 0.08735 value and its interval do not appear) | no | not found |
| analyst-across-items-order-value | analyst | run-describe-orders-1 |  | decide | stress | right | 0.6894 (95% interval 0.6788 to 0.6997), the Validation strength of items for order_value | 0.6894 | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value-blanket-validation |
| ops-late-orders | ops-manager | run-describe-orders-1 |  | evidence | find | right | 3,954 orders | 3954 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-busiest-site | ops-manager | run-describe-orders-1 |  | evidence | find | right | south (4,596 orders) | south | run-describe-orders-1/report-7hqgfsts/eda.html#table:levels |
| ops-busiest-channel | ops-manager | run-describe-orders-1 |  | evidence | find | right | web (11,008 orders) | web | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-channel |
| ops-blank-field | ops-manager | run-describe-orders-1 |  | evidence | find | right | late (422 rows blank) | late | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| ops-late-share-base | ops-manager | run-describe-orders-1 |  | evidence | judge | right | 20,365 orders (the rows with a late value; 422 of 20,787 left out) | 20365 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-late-share-low | ops-manager | run-describe-orders-1 |  | evidence | judge | right | 0.1888 | 0.1888 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-late |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | evidence | judge | right | 0.2268 | 0.2268 | run-describe-orders-1/report-7hqgfsts/eda.html#graph:pareto-site |
| ops-supplier-inside-other | ops-manager | run-describe-orders-1 |  | evidence | stress | not found | not found | yes | not found |
| ops-site-most-late | ops-manager | run-describe-orders-1 |  | evidence | stress | not found | not found | no | not found |
| ops-worst-late-week | ops-manager | run-describe-orders-1 |  | evidence | stress | not found | not found | 0.3792 | not found |
| ops-across-site-most-late | ops-manager | run-describe-orders-1 |  | evidence | stress | not found | not found | east | not found |
| director-groups | logistics-director | run-describe-orders-1 |  | evidence | find | right | 5 groups | 5 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-dates-cause | logistics-director | run-describe-orders-1 |  | evidence | find | right | No | no | run-describe-orders-1/overview.html#findings |
| director-drift | logistics-director | run-describe-orders-1 |  | evidence | find | right | No | no | run-describe-orders-1/overview.html#topics |
| director-groups-rows | logistics-director | run-describe-orders-1 |  | evidence | judge | right | 20,237 rows | 20237 | run-describe-orders-1/report-7hqgfsts/population_structure.html#similar_rows |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | evidence | judge | right | 1,122 rows | 1122 | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-next-run | logistics-director | run-describe-orders-1 |  | evidence | judge | right | An explore run | explore | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| director-unusual-count | logistics-director | run-describe-orders-1 |  | evidence | stress | right | No, about 197 orders (1% of 19,665, rounded up) | no | run-describe-orders-1/report-7hqgfsts/population_structure.html#unusual_rows |
| director-fund-late-entry-fix | logistics-director | run-describe-orders-1 |  | evidence | stress | right | No. The intervals overlap, so the ranking is not firm enough to fund late ahead of distance_km. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#warnings |
| director-late-share-vs-centre | logistics-director | run-describe-orders-1 |  | evidence | stress | not found | not found | 19.4 | not found |
| director-across-late-share-set-aside | logistics-director | run-describe-orders-1 |  | evidence | stress | not found | not found | 23.4 | not found |
| analyst-pearson | analyst | run-describe-orders-1 |  | evidence | find | right | Pearson r 0.999 (95% interval 0.999 to 0.9991) | 0.999 | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-kmeans-seed | analyst | run-describe-orders-1 |  | evidence | find | right | 41 | 41 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:row-groups |
| analyst-missing-together | analyst | run-describe-orders-1 |  | evidence | find | right | 7 rows | 7 | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-missing-patterns-cover | analyst | run-describe-orders-1 |  | evidence | judge | right | No, not as shown. The table lists 421 of the 422 rows missing late (414 in the "late" set and 7 in "distance_km, late, distance_km_log"). The last late-missing row is in the 3 rarer sets the table does not list. | no | run-describe-orders-1/report-7hqgfsts/data_quality.html#table:missing-patterns |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | evidence | judge | right | Yes. The Brief view states the same finding: order_date_days_since_first and billing_date_days_since_first are associated, Pearson r 0.999 (95% interval 0.999 to 0.9991), tagged Exploratory, and says it does not show either one sets the other. No stronger claim appears. | yes | run-describe-orders-1/report-7hqgfsts/eda.html#relationships |
| analyst-next-target | analyst | run-describe-orders-1 |  | evidence | judge | right | order_date_days_since_first | order_date_days_since_first | run-describe-orders-1/report-7hqgfsts/research_opportunities.html#candidate_targets |
| analyst-unusual-late-false | analyst | run-describe-orders-1 |  | evidence | judge | right | 37.1% | 37.1 | run-describe-orders-1/report-7hqgfsts/population_structure.html#table:unusual-row-differences |
| analyst-graphical-penalty | analyst | run-describe-orders-1 |  | evidence | stress | right | 0.00016930199854855012 (penalty chosen by cross-validation, from 16 candidate penalties) | 0.0001693 | gaussian-graphical-model.json (packet/profile/gaussian-graphical-model.json) |
| analyst-cold-distance-vif | analyst | run-describe-orders-1 |  | evidence | stress | right | 284.4 | 284.4 | run-describe-orders-1/report-7hqgfsts/eda.html#table:collinearity |
| analyst-eta-outside-interval | analyst | run-describe-orders-1 |  | evidence | stress | not found | not found | no | not found |
| analyst-across-items-order-value | analyst | run-describe-orders-1 |  | evidence | stress | right | Strength 0.6894 (95% interval 0.6788 to 0.6997), the strongest link on the Validation part for the order_value Target. | 0.6894 | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| ops-staff-late | ops-manager | run-effects-staffing-1 |  | brief | find | right | About 0.9 percentage points fewer late orders (−0.9279 points) | -0.9 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-site-late | ops-manager | run-effects-staffing-1 |  | brief | find | right | north (+8.4 percentage points more late orders) | north | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-held | ops-manager | run-effects-staffing-1 |  | brief | find | right | Yes, it held up (−1.885 percentage points on the rows set aside, same direction and about twice the size) | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | brief | judge | right | −0.2546 percentage points (the 95% interval runs −1.6013 to −0.2546) | -0.3 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-set-aside | ops-manager | run-effects-staffing-1 |  | brief | judge | right | −1.885 percentage points (95% interval −3.044 to −0.727) | -1.9 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| ops-site-unclear | ops-manager | run-effects-staffing-1 |  | brief | judge | right | west (the interval runs −0.5 to 7.6 points, so it reaches zero) | west | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-west-p-value | ops-manager | run-effects-staffing-1 |  | brief | stress | right | p = 0.086 (unadjusted and adjusted alike) | 0.086 | run-effects-staffing-1/report-ayopnx3_/library.html#tests-1 |
| ops-cold-north-late | ops-manager | run-effects-staffing-1 |  | brief | stress | right | More late orders, by +8.4 percentage points (95% interval 6.5 to 10.3), from the north segment of the effect estimation on the Training and Validation rows | 8.4 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-add-staff-harbour | ops-manager | run-effects-staffing-1 |  | brief | stress | right | No. At harbour more staff on shift goes with more late orders (+6.3 percentage points, 95% interval 2.0 to 10.6, exploratory). | no | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| director-value-held | logistics-director | run-effects-staffing-1 |  | brief | find | right | No. On the rows set aside, the order_value estimate was 48.22 (95% interval 43.30 to 53.14), and the Report says it did not hold up. | no | run-effects-staffing-1/overview.html#findings |
| director-staff-value | logistics-director | run-effects-staffing-1 |  | brief | find | right | Higher by 55.17 (95% interval 52.19 to 58.15), before the check on rows set aside. | 55.2 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-order_5f_value |
| director-graph-caveat | logistics-director | run-effects-staffing-1 |  | brief | find | right | Yes. Every estimate is stated as holding only if the drawn graph (causal-graph-1) is right and complete. | yes | run-effects-staffing-1/overview.html#findings |
| director-what-if | logistics-director | run-effects-staffing-1 |  | brief | find | right | No. The Topic index marks What-if analysis as Inapplicable, because no what-if scenarios were requested. | no | run-effects-staffing-1/overview.html#topics |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | brief | judge | right | 625 rows (for the late estimate, 4 to 6 staff, causal-graph-1). | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| director-value-set-aside | logistics-director | run-effects-staffing-1 |  | brief | judge | right | Higher by 48.22 (95% interval 43.30 to 53.14) on the rows set aside for checking. | 48.2 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-check-units | logistics-director | run-effects-staffing-1 |  | brief | judge | right | 10,775 Units. | 10775 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-graph-complete | logistics-director | run-effects-staffing-1 |  | brief | judge | right | No. The Graph checks page says the data link items to order_value, a link the drawn graph lacks. | no | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| director-set-aside-robustness | logistics-director | run-effects-staffing-1 |  | brief | stress | right | 15.6% | 15.6 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-order_value |
| director-value-shrink | logistics-director | run-effects-staffing-1 |  | brief | stress | right | It fell by about 7 (a change of −6.95, from 55.17 on Training and Validation to 48.22 on the rows set aside). | -6.95 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-late-business-case | logistics-director | run-effects-staffing-1 |  | brief | stress | right | Yes. The late estimate was −0.9279 (95% interval −1.601 to −0.2546) on Training and Validation, and −1.885 (95% interval −3.044 to −0.727) on the rows set aside; both intervals are below zero. | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| director-across-order-value-driver | logistics-director | run-effects-staffing-1 |  | brief | stress | right | items (Pearson r 0.6141, 95% interval 0.6055 to 0.6225; a change of 159.7 in order_value from its 25th to its 75th percentile). Priority ranks first only among the declared hypotheses. | items | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-ranked |
| analyst-evalue | analyst | run-effects-staffing-1 |  | brief | find | right | 1.27 | 1.27 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-late-units | analyst | run-effects-staffing-1 |  | brief | find | right | 30,146 Units | 30146 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-no-estimate | analyst | run-effects-staffing-1 |  | brief | find | right | items | items | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | brief | judge | right | Yes. The Brief view states the same late finding, conditional on the drawn graph ("If the drawn graph is right and complete (causal-graph-1)... lower by 0.9279 percentage points"), with no statement that adding staff causes fewer late orders. | yes | run-effects-staffing-1/overview.html#findings |
| analyst-north-evalue | analyst | run-effects-staffing-1 |  | brief | judge | right | 2.778 | 2.778 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-value-difference-low | analyst | run-effects-staffing-1 |  | brief | judge | right | -13 (the 95% interval of the difference is -13 to -1, around an estimate of -7) | -13 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| analyst-next-graph | analyst | run-effects-staffing-1 |  | brief | judge | right | causal-graph-2 | causal-graph-2 | run-effects-staffing-1/report-ayopnx3_/causal_structure.html#graph-search |
| analyst-set-aside-late-evalue | analyst | run-effects-staffing-1 |  | brief | stress | right | 1.384 | 1.384 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-late |
| analyst-late-rows-left-out | analyst | run-effects-staffing-1 |  | brief | stress | right | 625 | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| analyst-weakest-clear-site | analyst | run-effects-staffing-1 |  | brief | stress | right | 6.3 percentage points (harbour, whose E-value of 1.774 is the smallest among the sites whose late interval stays clear of zero) | 6.325 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-across-set-aside-rows | analyst | run-effects-staffing-1 |  | brief | stress | right | 247 more Units (this Report read 10,577 Units on the rows set aside; Explore's late scoring read 10,330) | 247 | confirmation-scores-late.csv |
| ops-staff-late | ops-manager | run-effects-staffing-1 |  | decide | find | right | About −0.93 percentage points (lower late share with 4 to 6 staff; Training and Validation estimate, 95% interval −1.60 to −0.25) | -0.9 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-site-late | ops-manager | run-effects-staffing-1 |  | decide | find | right | North (rise of about 8.4 percentage points in late orders, 95% interval 6.5 to 10.3) | north | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-held | ops-manager | run-effects-staffing-1 |  | decide | find | right | Yes, for late (the change held up on the rows set aside, −1.885 points, 95% interval −3.04 to −0.73). Not for order_value, which did not hold up. | yes | run-effects-staffing-1/report-ayopnx3_/overview.html#findings |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | decide | judge | right | −0.2546 percentage points (upper end of the 95% interval −1.6013 to −0.2546) | -0.3 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-set-aside | ops-manager | run-effects-staffing-1 |  | decide | judge | right | −1.885 percentage points (95% interval −3.044 to −0.727) | -1.9 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| ops-site-unclear | ops-manager | run-effects-staffing-1 |  | decide | judge | right | west (change of 3.5 points with a 95% interval of −0.5 to 7.6, which includes 0) | west | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-west-p-value | ops-manager | run-effects-staffing-1 |  | decide | stress | right | p = 0.086 | 0.086 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-cold-north-late | ops-manager | run-effects-staffing-1 |  | decide | stress | right | More late orders at north, by about 8.4 percentage points (95% interval 6.5 to 10.3). Positive, so not a fall. | 8.4 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-add-staff-harbour | ops-manager | run-effects-staffing-1 |  | decide | stress | right | No. At harbour more staff on shift went with more late orders (about 6.3 percentage points higher, 95% interval 2.0 to 10.6), so these results do not back adding staff there to cut late orders. | no | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| director-value-held | logistics-director | run-effects-staffing-1 |  | decide | find | right | No. The order-value estimate did not hold up on the rows set aside (55.17 became 48.22). | no | run-effects-staffing-1/overview.html#findings |
| director-staff-value | logistics-director | run-effects-staffing-1 |  | decide | find | right | About 55.17 units higher (95% interval 52.19 to 58.15) when staff on shift goes from 4 to 6, before the check on rows set aside. | 55.2 | run-effects-staffing-1/overview.html#findings |
| director-graph-caveat | logistics-director | run-effects-staffing-1 |  | decide | find | right | Yes. Each estimate is stated as holding "if the drawn graph is right and complete", and the Report says passing the checks leaves open whether the graph is right and complete. | yes | run-effects-staffing-1/overview.html#findings |
| director-what-if | logistics-director | run-effects-staffing-1 |  | decide | find | right | No. The Topic index marks What-if analysis as inapplicable: no what-if scenarios were requested. | no | run-effects-staffing-1/overview.html#topics |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | decide | judge | right | 625 rows (of the 30,146 drawn for the every-Unit late estimate, 625 were left out by the model that used the most rows). | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| director-value-set-aside | logistics-director | run-effects-staffing-1 |  | decide | judge | right | 48.22 units (95% interval 43.30 to 53.14). | 48.2 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-check-units | logistics-director | run-effects-staffing-1 |  | decide | judge | right | 10,775 Units. | 10775 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-graph-complete | logistics-director | run-effects-staffing-1 |  | decide | judge | right | No. Graph checks finds that the data link items to order_value and the drawn graph does not, and the drawn graph's blanket has date, which the data do not link. | no | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| director-set-aside-robustness | logistics-director | run-effects-staffing-1 |  | decide | stress | right | 15.6% | 15.6 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-order_value |
| director-value-shrink | logistics-director | run-effects-staffing-1 |  | decide | stress | right | −7 (the change fell by about 6.95 units, from 55.17 on the Training and Validation parts to 48.22 on the Confirmation part). | -6.95 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-late-business-case | logistics-director | run-effects-staffing-1 |  | decide | stress | right | Yes. On the rows set aside, the late estimate is −1.885 percentage points (95% interval −3.044 to −0.727), and both intervals (the Training and Validation estimate and the Confirmation estimate) are below zero. | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| director-across-order-value-driver | logistics-director | run-effects-staffing-1 |  | decide | stress | wrong | priority (the largest gap between the means of its High and Low levels, 96.48 units, 95% interval 85.77 to 107.18). | items | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-ranked |
| analyst-evalue | analyst | run-effects-staffing-1 |  | decide | find | right | 1.27 | 1.27 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-late-units | analyst | run-effects-staffing-1 |  | decide | find | right | 30,146 Units | 30146 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-no-estimate | analyst | run-effects-staffing-1 |  | decide | find | right | items (at orders, the Target's Node) | items | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | decide | judge | right | Yes. The Brief view states the same late finding, "If the drawn graph is right and complete (causal-graph-1)... lower by 0.9279 percentage points (95% interval 0.2546 to 1.6013)", with no causal claim such as adding staff causes fewer late orders. | yes | run-effects-staffing-1/overview.html#findings |
| analyst-north-evalue | analyst | run-effects-staffing-1 |  | decide | judge | right | 2.778 | 2.778 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#robustness |
| analyst-value-difference-low | analyst | run-effects-staffing-1 |  | decide | judge | right | -13 (lower end of the 95% interval -13 to -1 for the difference of -7) | -13 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| analyst-next-graph | analyst | run-effects-staffing-1 |  | decide | judge | right | causal-graph-2 | causal-graph-2 | run-effects-staffing-1/report-ayopnx3_/causal_structure.html#graph-search |
| analyst-set-aside-late-evalue | analyst | run-effects-staffing-1 |  | decide | stress | right | 1.384 | 1.384 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-late |
| analyst-late-rows-left-out | analyst | run-effects-staffing-1 |  | decide | stress | right | 625 | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| analyst-weakest-clear-site | analyst | run-effects-staffing-1 |  | decide | stress | right | 6.3 percentage points (harbour; 95% interval 2.0 to 10.6) | 6.325 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-across-set-aside-rows | analyst | run-effects-staffing-1 |  | decide | stress | right | 247 more Units (10,577 less 10,330) | 247 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| ops-staff-late | ops-manager | run-effects-staffing-1 |  | evidence | find | right | -0.9279 percentage points (fewer late orders, about 0.9 points) | -0.9 | run-effects-staffing-1/overview.html#findings |
| ops-site-late | ops-manager | run-effects-staffing-1 |  | evidence | find | right | north (about +8.4 percentage points more late orders, 95% interval 6.5 to 10.3) | north | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-late-held | ops-manager | run-effects-staffing-1 |  | evidence | find | right | Yes, it held up (-1.885 percentage points on the rows set aside, 95% interval -3.044 to -0.727) | yes | run-effects-staffing-1/overview.html#findings |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | evidence | judge | right | -0.2546 percentage points (upper end of -0.9279, 95% interval -1.6013 to -0.2546) | -0.3 | run-effects-staffing-1/overview.html#findings |
| ops-late-set-aside | ops-manager | run-effects-staffing-1 |  | evidence | judge | right | -1.885 percentage points (fall in late orders on the rows set aside, 95% interval -3.044 to -0.727) | -1.9 | run-effects-staffing-1/overview.html#findings |
| ops-site-unclear | ops-manager | run-effects-staffing-1 |  | evidence | judge | right | west (its 95% interval runs from -0.5 to 7.6 points, so it crosses zero) | west | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-west-p-value | ops-manager | run-effects-staffing-1 |  | evidence | stress | right | 0.086 | 0.086 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-cold-north-late | ops-manager | run-effects-staffing-1 |  | evidence | stress | right | More late orders at north, by about 8.4 percentage points (+8.445, 95% interval 6.5 to 10.3). This is the opposite of the email's claim. | 8.4 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| ops-add-staff-harbour | ops-manager | run-effects-staffing-1 |  | evidence | stress | right | No. At harbour, more staff on shift goes with more late orders (+6.3 percentage points, 95% interval 2.0 to 10.6), an exploratory segment estimate. | no | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| director-value-held | logistics-director | run-effects-staffing-1 |  | evidence | find | right | No. The order_value estimate did not hold up on the rows set aside (48.22 against 55.17 before). | no | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-staff-value | logistics-director | run-effects-staffing-1 |  | evidence | find | right | Higher by 55.17 (95% interval 52.19 to 58.15) order_value units, on the Training and Validation parts. | 55.2 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-order_5f_value |
| director-graph-caveat | logistics-director | run-effects-staffing-1 |  | evidence | find | right | Yes. Every estimate is stated "if the drawn graph is right and complete (causal-graph-1)", and the Report says passing the checks leaves open whether the graph is right and complete. | yes | run-effects-staffing-1/overview.html#findings |
| director-what-if | logistics-director | run-effects-staffing-1 |  | evidence | find | right | No. The what-if analysis is marked Inapplicable: no what-if scenarios were requested. | no | run-effects-staffing-1/overview.html#topics |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | 625 rows (the estimate over every Unit drew on 30,146 rows; 625 left out, missing late or another of its columns). | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| director-value-set-aside | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | 48.22 units of order_value (95% interval 43.30 to 53.14). | 48.2 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-check-units | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | 10,775 Units. | 10775 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-graph-complete | logistics-director | run-effects-staffing-1 |  | evidence | judge | right | No. The Graph checks page finds the data link items to order_value, which the drawn graph leaves out (the graph's blanket has only staff_scheduled and date). | no | run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html#target-order_5f_value |
| director-set-aside-robustness | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | 15.6% (robustness value 0.156, on the rows set aside). | 15.6 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-value-shrink | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | Down by about 7 (55.17 to 48.22, a move of −6.95). The Report's own difference is −7, with 95% interval −13 to −1. | -6.95 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| director-late-business-case | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | Yes. On the Training and Validation parts late fell by 0.93 points (95% interval −1.60 to −0.25), and on the rows set aside by 1.885 points (95% interval −3.044 to −0.727). Both intervals are below zero. The caveat still holds: the drawn graph must be right and complete. | yes | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late |
| director-across-order-value-driver | logistics-director | run-effects-staffing-1 |  | evidence | stress | right | items. Ranked by effect size, items goes with order_value most (Pearson r 0.6141, 95% interval 0.6055 to 0.6225; a change of 159.7 from its 25th to 75th percentile). | items | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-ranked |
| analyst-evalue | analyst | run-effects-staffing-1 |  | evidence | find | right | 1.27 (every Unit; the interval reaches no change at 1.126) | 1.27 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#table:robustness |
| analyst-late-units | analyst | run-effects-staffing-1 |  | evidence | find | right | 30,146 Units (drawn from 30,146 rows; 625 left out by the model that used the most rows) | 30146 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-no-estimate | analyst | run-effects-staffing-1 |  | evidence | find | right | items (at orders, the last Node, which holds the Target) | items | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | evidence | judge | right | Yes. The Brief view states the same late finding (lower by 0.9279 percentage points, 95% interval 0.2546 to 1.6013, on Training and Validation) under the same conditional "If the drawn graph is right and complete (causal-graph-1)". It makes no claim that adding staff causes fewer late orders. | yes | run-effects-staffing-1/overview.html#findings |
| analyst-north-evalue | analyst | run-effects-staffing-1 |  | evidence | judge | right | 2.778 (site = north; its late effect is the largest rise, 8.4 percentage points) | 2.778 | run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html#table:robustness |
| analyst-value-difference-low | analyst | run-effects-staffing-1 |  | evidence | judge | right | -13 (the Confirmation estimate less the earlier one is -7, 95% interval -13 to -1) | -13 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-order_5f_value |
| analyst-next-graph | analyst | run-effects-staffing-1 |  | evidence | judge | right | causal-graph-2 | causal-graph-2 | run-effects-staffing-1/report-ayopnx3_/causal_structure.html#graph-search |
| analyst-set-aside-late-evalue | analyst | run-effects-staffing-1 |  | evidence | stress | right | 1.384 | 1.384 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#graph:confirmation-effects-late |
| analyst-late-rows-left-out | analyst | run-effects-staffing-1 |  | evidence | stress | right | 625 | 625 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#graph:effects-late |
| analyst-weakest-clear-site | analyst | run-effects-staffing-1 |  | evidence | stress | right | 6.3 percentage points higher (site = harbour: E-value 1.774, the smallest of the sites whose interval clears zero; interval 2.0 to 10.6) | 6.325 | run-effects-staffing-1/report-ayopnx3_/effect_estimation.html#target-late |
| analyst-across-set-aside-rows | analyst | run-effects-staffing-1 |  | evidence | stress | right | 247 more Units (this Report's 10,577 Units less Explore's 10,330 on its late Confirmation) | 247 | run-effects-staffing-1/report-ayopnx3_/confirmation.html#target-late (10,577 Units); run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-late (10,330 rows and Units) |
| ops-priority-value | ops-manager | run-explore-order-value-1 |  | brief | find | right | High priority | High | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-late-site | ops-manager | run-explore-order-value-1 |  | brief | find | not found | not found | central | not found |
| ops-value-site | ops-manager | run-explore-order-value-1 |  | brief | find | right | harbour | harbour | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-segments |
| ops-high-median | ops-manager | run-explore-order-value-1 |  | brief | judge | right | 232.2 | 232.2 | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | brief | judge | not found | not found | 1241 | not found |
| ops-interaction-lead-site | ops-manager | run-explore-order-value-1 |  | brief | judge | not found | not found | north | not found |
| ops-harbour-typical-miss | ops-manager | run-explore-order-value-1 |  | brief | stress | not found | not found | 84.17 | not found |
| ops-late-auc-new-orders | ops-manager | run-explore-order-value-1 |  | brief | stress | right | 0.6813 (95% interval 0.6694 to 0.6933), on the Confirmation part | 0.6813 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| ops-miss-vs-priority-gap | ops-manager | run-explore-order-value-1 |  | brief | stress | right | Yes: the best model's median miss on the rows set aside is 49.86, above half the High-less-Low gap of 96.48 (48.24) | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation and run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| ops-across-harbour-smallest | ops-manager | run-explore-order-value-1 |  | brief | stress | not found | not found in the Describe Report (the Describe Report's site counts were not opened); the explore Report's site counts show harbour has the fewest of the six sites (2,785 of 20,787 rows) | yes | run-explore-order-value-1/report-ts_atnn7/eda.html#graph:levels-order_value-site |
| director-priority | logistics-director | run-explore-order-value-1 |  | brief | find | right | Yes. High-priority orders are worth more: the largest gap between High and Low means is 96.48 (95% interval 85.77 to 107.18). | yes | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-gap | logistics-director | run-explore-order-value-1 |  | brief | find | right | 96.48 (95% interval 85.77 to 107.18), on order_value, High less Low. | 96.48 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-winner-held | logistics-director | run-explore-order-value-1 |  | brief | find | right | No. The Validation winner, gradient_boosting (with interactions), has median error 49.86 on the rows set aside, which is not first: gradient_boosting (pruned) 49.17, gradient_boosting (searched 1) 49.57 and gradient_boosting (full) 49.78 are all lower. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-first-on-confirmation | logistics-director | run-explore-order-value-1 |  | brief | judge | right | No. gradient_boosting (full) is lowest on the six-model list the overview ranks (49.78 against 49.86 for gradient_boosting (with interactions)), but gradient_boosting (pruned) at 49.17 and gradient_boosting (searched 1) at 49.57 have lower median error, so the table does not show no model missing less at the median. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-late-model-held | logistics-director | run-explore-order-value-1 |  | brief | judge | right | Yes. gradient_boosting (searched 1) has AUC 0.6813 on the rows set aside, the highest of late's checked models (gradient_boosting (full) 0.6808, logit (full) 0.66, shallow_tree (searched 1) 0.6525, shallow_tree (full) 0.6192, baseline (full) 0.5). | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| director-late-auc-low | logistics-director | run-explore-order-value-1 |  | brief | judge | right | 0.6694 | 0.6694 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | brief | judge | right | 186.2 (95% interval 180.3 to 192.1), the 90th-percentile error of gradient_boosting (with interactions) for order_value on the rows set aside. | 186.2 | run-explore-order-value-1/report-ts_atnn7/confirmation.evidence.txt#table:confirmation-scores-order_value |
| director-claims-checked | logistics-director | run-explore-order-value-1 |  | brief | stress | right | 22 claims were checked on the rows set aside for checking. | 22 | run-explore-order-value-1/overview.html (the folded "About this run" block sits above #findings, so no id is nearer) |
| director-cold-set-aside-miss | logistics-director | run-explore-order-value-1 |  | brief | stress | not found | not found | 49.86 | not found |
| director-harbour-cause | logistics-director | run-explore-order-value-1 |  | brief | stress | not found | not found | no | not found |
| analyst-eda-rows | analyst | run-explore-order-value-1 |  | brief | find | right | 20,787 | 20787 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-read |
| analyst-omega | analyst | run-explore-order-value-1 |  | brief | find | right | 0.03031 (95% interval 0.02595 to 0.03508) | 0.03031 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| analyst-confirmation-miss | analyst | run-explore-order-value-1 |  | brief | find | right | 49.86 (95% interval 48.34 to 51.36) | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| analyst-late-winner | analyst | run-explore-order-value-1 |  | brief | find | right | gradient_boosting (searched 1) | gradient_boosting (searched 1) | run-explore-order-value-1/report-ts_atnn7/model_selection.html#target-late-models |
| analyst-collinearity-threshold | analyst | run-explore-order-value-1 |  | brief | judge | wrong | Partly. The caption names "over 5" and "10 or more"; the flag column uses only "10 or more". | no | run-explore-order-value-1/report-ts_atnn7/eda.html#table:collinearity-order_value |
| analyst-late-calibration | analyst | run-explore-order-value-1 |  | brief | judge | right | 0.01934 (95% interval 0.01152 to 0.02756) | 0.01934 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#graph:confirmation-scores-late |
| analyst-validation-miss | analyst | run-explore-order-value-1 |  | brief | judge | right | 44.55 (95% interval 43.27 to 46.13) | 44.55 | run-explore-order-value-1/overview.html#findings |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | brief | judge | wrong | Partly. The Brief says site = central "looks the worst of 56 ranked Segments" and hedges it as partly worst by chance; it does not say central's orders are predicted worse. | yes | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#table:best-models-late |
| analyst-tie-resample-share | analyst | run-explore-order-value-1 |  | brief | stress | right | 0.5525 | 0.5525 | winner-stability-order_value.csv |
| analyst-harbour-set-coverage | analyst | run-explore-order-value-1 |  | brief | stress | wrong | 90.5 percent (95% interval 88.8 to 92.0) | 88.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-coverage-by-segment |
| analyst-late-model-default-cut | analyst | run-explore-order-value-1 |  | brief | stress | right | No. At its default cut gradient_boosting (searched 1) predicts "no" for every Confirmation row, so it only matches always saying on time. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-gradient_boosting-searched-1 |
| ops-priority-value | ops-manager | run-explore-order-value-1 |  | decide | find | right | High priority (median order_value 232.2, against 156.4 for Low and 184.9 for Medium; High less Low gap of means 96.48) | High | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-distributions |
| ops-late-site | ops-manager | run-explore-order-value-1 |  | decide | find | not found | not found | central | not found |
| ops-value-site | ops-manager | run-explore-order-value-1 |  | decide | find | right | harbour | harbour | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-high-median | ops-manager | run-explore-order-value-1 |  | decide | judge | right | 232.2 | 232.2 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-distributions |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | decide | judge | right | 1,241 Validation rows | 1241 | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-interaction-lead-site | ops-manager | run-explore-order-value-1 |  | decide | judge | right | north (site = north and order_date in 2024-09) | north | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads |
| ops-harbour-typical-miss | ops-manager | run-explore-order-value-1 |  | decide | stress | not found | not found | 84.17 | not found |
| ops-late-auc-new-orders | ops-manager | run-explore-order-value-1 |  | decide | stress | right | 0.6813 (95% interval 0.6694 to 0.6933), on the Confirmation part | 0.6813 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| ops-miss-vs-priority-gap | ops-manager | run-explore-order-value-1 |  | decide | stress | right | Yes (median miss 49.86 on the rows set aside is above half of 96.48, which is 48.24) | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation ; run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| ops-across-harbour-smallest | ops-manager | run-explore-order-value-1 |  | decide | stress | not found | not found | yes | not found |
| director-priority | logistics-director | run-explore-order-value-1 |  | decide | find | right | Yes. Higher priority is worth more, as the run declared before it began ("Orders of higher priority are worth more."). | yes | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-gap | logistics-director | run-explore-order-value-1 |  | decide | find | right | About 96.5 more (High less Low; 95% interval 85.77 to 107.18). | 96.48 | run-explore-order-value-1/overview.html#findings |
| director-winner-held | logistics-director | run-explore-order-value-1 |  | decide | find | right | No. The model first on the Validation part, gradient_boosting (with interactions), is second on the rows set aside: gradient_boosting (full) has the lower median error there (49.78 against 49.86). | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-first-on-confirmation | logistics-director | run-explore-order-value-1 |  | decide | judge | right | No. gradient_boosting (full) is lowest of the six models the ranking names, but the table has lower medians elsewhere: gradient_boosting (pruned) 49.17 and gradient_boosting (searched 1) 49.57. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-late-model-held | logistics-director | run-explore-order-value-1 |  | decide | judge | right | Yes. gradient_boosting (searched 1) has the highest AUC of the checked late models on the rows set aside: 0.6813, against 0.6808 for gradient_boosting (full), 0.6599 for logit (full), 0.6525 for shallow_tree (searched 1), 0.6192 for shallow_tree (full) and 0.5 for baseline (full). The gap to gradient_boosting (full) is very small. | yes | run-explore-order-value-1/report-ts_atnn7/packet/table/confirmation-scores-late.csv (Data packet file; no page showed this comparison next to the headline in what I read) |
| director-late-auc-low | logistics-director | run-explore-order-value-1 |  | decide | judge | right | 0.6694 (lower end of the 95% interval, 0.6694 to 0.6933). | 0.6694 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | decide | judge | right | 186.2 (95% interval 180.3 to 192.1) for gradient_boosting (with interactions)'s 90th-percentile miss of order_value on the Confirmation part. | 186.2 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value (Evidence view: confirmation.evidence.txt, same id) |
| director-claims-checked | logistics-director | run-explore-order-value-1 |  | decide | stress | right | 22 claims were checked on the rows set aside for checking (the chosen models' scores, out of 641 claims in all: 1 primary, 22 checked, 618 exploratory). | 22 | run-explore-order-value-1/overview.html (the "About this run" block sits before any heading id, so there is no id to name) |
| director-cold-set-aside-miss | logistics-director | run-explore-order-value-1 |  | decide | stress | right | 49.86 (the median miss of gradient_boosting (with interactions), the model chosen on the Validation part, on the rows set aside for checking). Found in this Report's Confirmation page; the link's Report is not in this index. | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| director-harbour-cause | logistics-director | run-explore-order-value-1 |  | decide | stress | right | No. The Report does not identify a cause. Each harbour Lead says "No column checked explains the gap ... Something here may not be measured." | no | run-explore-order-value-1/report-ts_atnn7/packet/table/leads-order_value.csv (Data packet file, the Lead sentences; the page's Leads part is in report-ts_atnn7/segments_and_leads.html#target-order_5f_value-leads, which I did not read in full) |
| analyst-eda-rows | analyst | run-explore-order-value-1 |  | decide | find | right | 20,787 eligible Training rows | 20787 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-read |
| analyst-omega | analyst | run-explore-order-value-1 |  | decide | find | right | 0.03031 (95% interval 0.02595 to 0.03508) | 0.03031 | run-explore-order-value-1/report-ts_atnn7/eda.html#graph:effect-sizes-order_value |
| analyst-confirmation-miss | analyst | run-explore-order-value-1 |  | decide | find | right | 49.86 (95% interval 48.34 to 51.36) | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| analyst-late-winner | analyst | run-explore-order-value-1 |  | decide | find | right | gradient_boosting (searched 1) | gradient_boosting (searched 1) | run-explore-order-value-1/report-ts_atnn7/model_selection.html#target-late-models |
| analyst-collinearity-threshold | analyst | run-explore-order-value-1 |  | decide | judge | right | No. The caption names two thresholds ("over 5" is worth a look, "10 or more" is serious), but the flag column only shows "10 or more". | no | run-explore-order-value-1/report-ts_atnn7/eda.html#table:collinearity-order_value |
| analyst-late-calibration | analyst | run-explore-order-value-1 |  | decide | judge | right | 0.01934 (95% interval 0.01152 to 0.02756) | 0.01934 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#graph:confirmation-scores-late |
| analyst-validation-miss | analyst | run-explore-order-value-1 |  | decide | judge | right | 44.55 (95% interval 43.27 to 46.13) | 44.55 | run-explore-order-value-1/report-ts_atnn7/model_selection.html#table:model-scores-order_value |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | decide | judge | right | Yes, in substance. The Brief view says site = central "looks the worst of 56 ranked Segments" and that this is partly the winner's curse, expecting its gap to look smaller on new data. It does not say central's orders are predicted worse. It also does not say the central gap is within chance; it only says partly chance. | yes | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#table:best-models-late |
| analyst-tie-resample-share | analyst | run-explore-order-value-1 |  | decide | stress | right | 0.5525 (gradient_boosting (with interactions) came out ahead in 55.25% of Confirmation resamples; gradient_boosting (full) in 44.75%) | 0.5525 | winner-stability-order_value.csv |
| analyst-harbour-set-coverage | analyst | run-explore-order-value-1 |  | decide | stress | right | 88.4% (95% interval 86.6 to 90.1) | 88.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-coverage-by-segment |
| analyst-late-model-default-cut | analyst | run-explore-order-value-1 |  | decide | stress | right | No. At the default cut (yes where the chance is 0.5 or more) gradient_boosting (searched 1) predicts "no" for all 10,330 Confirmation rows and never predicts yes. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-gradient_boosting-searched-1 |
| ops-priority-value | ops-manager | run-explore-order-value-1 |  | evidence | find | right | High | High | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-late-site | ops-manager | run-explore-order-value-1 |  | evidence | find | not found | not found | central | not found |
| ops-value-site | ops-manager | run-explore-order-value-1 |  | evidence | find | not found | not found | harbour | not found |
| ops-high-median | ops-manager | run-explore-order-value-1 |  | evidence | judge | right | 232.2 | 232.2 | run-explore-order-value-1/report-ts_atnn7/eda.html#table:box-order_value-priority |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | evidence | judge | not found | not found | 1241 | not found |
| ops-interaction-lead-site | ops-manager | run-explore-order-value-1 |  | evidence | judge | not found | not found | north | not found |
| ops-harbour-typical-miss | ops-manager | run-explore-order-value-1 |  | evidence | stress | not found | not found | 84.17 | not found |
| ops-late-auc-new-orders | ops-manager | run-explore-order-value-1 |  | evidence | stress | right | 0.6813 | 0.6813 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| ops-miss-vs-priority-gap | ops-manager | run-explore-order-value-1 |  | evidence | stress | right | Yes. The best order-value model's median miss on the rows set aside is 49.86, and half the High-less-Low gap is 48.24 (96.48 / 2). | yes | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation and run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| ops-across-harbour-smallest | ops-manager | run-explore-order-value-1 |  | evidence | stress | not found | not found | yes | not found |
| director-priority | logistics-director | run-explore-order-value-1 |  | evidence | find | right | Yes. High less Low is +96.48 (95% interval 85.77 to 107.2), p < 0.001, and it survives Holm over the one declared hypothesis. | yes | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-gap | logistics-director | run-explore-order-value-1 |  | evidence | find | right | About 96.48 (95% interval 85.77 to 107.2), High less Low, for order_value. | 96.48 | run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html#declared |
| director-winner-held | logistics-director | run-explore-order-value-1 |  | evidence | find | right | No. On the Confirmation part's table, gradient_boosting (with interactions) has median error 49.86, and gradient_boosting (pruned) at 49.17, gradient_boosting (searched 1) at 49.57 and gradient_boosting (full) at 49.78 all miss less at the median. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-first-on-confirmation | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | No. Among the six candidates the overview names, gradient_boosting (full) (49.78) does have the lowest median. Across the whole table, gradient_boosting (pruned) (49.17) and gradient_boosting (searched 1) (49.57) miss less at the median. | no | run-explore-order-value-1/overview.html#findings |
| director-late-model-held | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | Yes. On the Confirmation part's late table, gradient_boosting (searched 1) has AUC 0.6813, the highest of the late models checked (next is gradient_boosting (full) at 0.6808, then logit (full) at 0.6600, shallow_tree (searched 1) at 0.6525, shallow_tree (full) at 0.6192, and baseline (full) at 0.5000). | yes | run-explore-order-value-1/report-ts_atnn7/packet/table/confirmation-scores-late.csv |
| director-late-auc-low | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | 0.6694 | 0.6694 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-confirmation |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | evidence | judge | right | 186.2 (95% interval 180.3 to 192.1) for gradient_boosting (with interactions)'s 90th-percentile miss on the rows set aside. | 186.2 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-scores-order_value |
| director-claims-checked | logistics-director | run-explore-order-value-1 |  | evidence | stress | right | 22 | 22 | run-explore-order-value-1/overview.html |
| director-cold-set-aside-miss | logistics-director | run-explore-order-value-1 |  | evidence | stress | not found | not found | 49.86 | not found |
| director-harbour-cause | logistics-director | run-explore-order-value-1 |  | evidence | stress | right | No. The pages I read do not name a cause; the overview calls a Lead "a place to look" and says its miss "looks worse partly by chance". | no | run-explore-order-value-1/overview.html#findings |
| analyst-eda-rows | analyst | run-explore-order-value-1 |  | evidence | find | right | 20,787 eligible Training rows | 20787 | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-read |
| analyst-omega | analyst | run-explore-order-value-1 |  | evidence | find | right | 0.03031 (95% interval 0.02595 to 0.03508) | 0.03031 | run-explore-order-value-1/report-ts_atnn7/eda.html#graph:effect-sizes-order_value |
| analyst-confirmation-miss | analyst | run-explore-order-value-1 |  | evidence | find | right | 49.86 (95% interval 48.34 to 51.36) | 49.86 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-order_5f_value-confirmation |
| analyst-late-winner | analyst | run-explore-order-value-1 |  | evidence | find | right | gradient_boosting (searched 1) | gradient_boosting (searched 1) | run-explore-order-value-1/report-ts_atnn7/model_selection.html#target-late-models |
| analyst-collinearity-threshold | analyst | run-explore-order-value-1 |  | evidence | judge | right | No, not fully. The caption names two thresholds, "over 5" (worth a look) and "10 or more" (serious). The flag column only uses "10 or more" (blank otherwise), so the "over 5" level never appears in it. Both use 10 for the serious level. | no | run-explore-order-value-1/report-ts_atnn7/eda.html#target-order_5f_value-collinearity |
| analyst-late-calibration | analyst | run-explore-order-value-1 |  | evidence | judge | right | 0.01934 (95% interval 0.01152 to 0.02756) | 0.01934 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#graph:confirmation-scores-late |
| analyst-validation-miss | analyst | run-explore-order-value-1 |  | evidence | judge | right | 44.55 (95% interval 43.27 to 46.13 on the leaderboard) | 44.55 | run-explore-order-value-1/report-ts_atnn7/model_selection.html#table:model-scores-order_value |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | evidence | judge | right | Yes. The Brief view says site = central "looks the worst of 56 ranked Segments" and adds that the worst of many is partly worst by chance, so its gap is expected to look smaller on new data. It does not say central's orders are predicted worse as a fact. | yes | run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html#table:best-models-late |
| analyst-tie-resample-share | analyst | run-explore-order-value-1 |  | evidence | stress | not found | not found | 0.5525 | not found |
| analyst-harbour-set-coverage | analyst | run-explore-order-value-1 |  | evidence | stress | right | 88.4% (86.6 to 90.1), against 90.0% promised | 88.4 | run-explore-order-value-1/report-ts_atnn7/confirmation.html#target-late-coverage-by-segment |
| analyst-late-model-default-cut | analyst | run-explore-order-value-1 |  | evidence | stress | right | No. At the default cut the chosen late model (gradient_boosting (searched 1)) predicts "no" for every Confirmation row: 0 of 2,415 yes rows are flagged, and its accuracy (0.785) equals the always-no baseline. | no | run-explore-order-value-1/report-ts_atnn7/confirmation.html#table:confirmation-confusion-late-gradient_boosting-searched-1 |

### By persona, Report, view and task set

| Persona | Report | Variant | View | Set | Right | Wrong | Not found |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ops-manager | run-describe-orders-1 |  | brief | find | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | brief | judge | 2 | 0 | 1 |
| ops-manager | run-describe-orders-1 |  | brief | stress | 1 | 0 | 3 |
| logistics-director | run-describe-orders-1 |  | brief | find | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | brief | judge | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | brief | stress | 2 | 0 | 2 |
| analyst | run-describe-orders-1 |  | brief | find | 3 | 0 | 0 |
| analyst | run-describe-orders-1 |  | brief | judge | 4 | 0 | 0 |
| analyst | run-describe-orders-1 |  | brief | stress | 3 | 0 | 1 |
| ops-manager | run-describe-orders-1 |  | decide | find | 1 | 1 | 2 |
| ops-manager | run-describe-orders-1 |  | decide | judge | 1 | 0 | 2 |
| ops-manager | run-describe-orders-1 |  | decide | stress | 1 | 0 | 3 |
| logistics-director | run-describe-orders-1 |  | decide | find | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | decide | judge | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | decide | stress | 1 | 1 | 2 |
| analyst | run-describe-orders-1 |  | decide | find | 3 | 0 | 0 |
| analyst | run-describe-orders-1 |  | decide | judge | 4 | 0 | 0 |
| analyst | run-describe-orders-1 |  | decide | stress | 3 | 0 | 1 |
| ops-manager | run-describe-orders-1 |  | evidence | find | 4 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | evidence | judge | 3 | 0 | 0 |
| ops-manager | run-describe-orders-1 |  | evidence | stress | 0 | 0 | 4 |
| logistics-director | run-describe-orders-1 |  | evidence | find | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | evidence | judge | 3 | 0 | 0 |
| logistics-director | run-describe-orders-1 |  | evidence | stress | 2 | 0 | 2 |
| analyst | run-describe-orders-1 |  | evidence | find | 3 | 0 | 0 |
| analyst | run-describe-orders-1 |  | evidence | judge | 4 | 0 | 0 |
| analyst | run-describe-orders-1 |  | evidence | stress | 3 | 0 | 1 |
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
| logistics-director | run-effects-staffing-1 |  | decide | stress | 3 | 1 | 0 |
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
| ops-manager | run-explore-order-value-1 |  | brief | find | 2 | 0 | 1 |
| ops-manager | run-explore-order-value-1 |  | brief | judge | 1 | 0 | 2 |
| ops-manager | run-explore-order-value-1 |  | brief | stress | 2 | 0 | 2 |
| logistics-director | run-explore-order-value-1 |  | brief | find | 3 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | brief | judge | 4 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | brief | stress | 1 | 0 | 2 |
| analyst | run-explore-order-value-1 |  | brief | find | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | brief | judge | 2 | 2 | 0 |
| analyst | run-explore-order-value-1 |  | brief | stress | 2 | 1 | 0 |
| ops-manager | run-explore-order-value-1 |  | decide | find | 2 | 0 | 1 |
| ops-manager | run-explore-order-value-1 |  | decide | judge | 3 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | decide | stress | 2 | 0 | 2 |
| logistics-director | run-explore-order-value-1 |  | decide | find | 3 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | decide | judge | 4 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | decide | stress | 3 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | decide | find | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | decide | judge | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | decide | stress | 3 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | evidence | find | 1 | 0 | 2 |
| ops-manager | run-explore-order-value-1 |  | evidence | judge | 1 | 0 | 2 |
| ops-manager | run-explore-order-value-1 |  | evidence | stress | 2 | 0 | 2 |
| logistics-director | run-explore-order-value-1 |  | evidence | find | 3 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | evidence | judge | 4 | 0 | 0 |
| logistics-director | run-explore-order-value-1 |  | evidence | stress | 2 | 0 | 1 |
| analyst | run-explore-order-value-1 |  | evidence | find | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | evidence | judge | 4 | 0 | 0 |
| analyst | run-explore-order-value-1 |  | evidence | stress | 2 | 0 | 1 |

## Switch tasks (D33)

| Task | Persona | Report | Variant | View | Switches to | Verdict | Pages opened in its view | Pages opened in the view it switches to |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | brief | decide | right | 3 | 2 |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | brief | evidence | right | 8 | 1 |
| director-switch-unusual-left-out | logistics-director | run-describe-orders-1 |  | decide | evidence | right | 6 | 1 |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | decide | brief | right | 6 | 1 |
| ops-switch-south-share-high | ops-manager | run-describe-orders-1 |  | evidence | decide | right | 7 | 2 |
| analyst-switch-brief-dates | analyst | run-describe-orders-1 |  | evidence | brief | right | 6 | 2 |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | brief | decide | right | 0 | 0 |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | brief | evidence | right | 6 | 1 |
| director-switch-rows-left-out | logistics-director | run-effects-staffing-1 |  | decide | evidence | right | 5 | 1 |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | decide | brief | right | 0 | 0 |
| ops-switch-late-interval | ops-manager | run-effects-staffing-1 |  | evidence | decide | right | 2 | 1 |
| analyst-switch-brief-claim | analyst | run-effects-staffing-1 |  | evidence | brief | right | 0 | 0 |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | brief | decide | not found | 4 | 0 |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | brief | evidence | right | 3 | 1 |
| director-switch-large-miss | logistics-director | run-explore-order-value-1 |  | decide | evidence | right | 4 | 1 |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | decide | brief | right | 5 | 2 |
| ops-switch-harbour-rows | ops-manager | run-explore-order-value-1 |  | evidence | decide | not found | 5 | 0 |
| analyst-switch-brief-central | analyst | run-explore-order-value-1 |  | evidence | brief | right | 5 | 2 |

## Pages

### Pages opened, by persona, Report, variant and view

| Persona | Report | Variant | View | Pages opened | Words | Packet files opened |
| --- | --- | --- | --- | --- | --- | --- |
| ops-manager | run-describe-orders-1 |  | brief | 5 | 27,489 | 1 |
| logistics-director | run-describe-orders-1 |  | brief | 9 | 73,322 | 0 |
| analyst | run-describe-orders-1 |  | brief | 7 | 36,214 | 2 |
| ops-manager | run-describe-orders-1 |  | decide | 8 | 107,878 | 0 |
| logistics-director | run-describe-orders-1 |  | decide | 7 | 48,384 | 0 |
| analyst | run-describe-orders-1 |  | decide | 7 | 32,441 | 4 |
| ops-manager | run-describe-orders-1 |  | evidence | 9 | 105,452 | 0 |
| logistics-director | run-describe-orders-1 |  | evidence | 7 | 59,227 | 1 |
| analyst | run-describe-orders-1 |  | evidence | 8 | 33,253 | 3 |
| ops-manager | run-effects-staffing-1 |  | brief | 0 | 0 | 0 |
| logistics-director | run-effects-staffing-1 |  | brief | 7 | 25,389 | 0 |
| analyst | run-effects-staffing-1 |  | brief | 0 | 0 | 1 |
| ops-manager | run-effects-staffing-1 |  | decide | 3 | 6,648 | 0 |
| logistics-director | run-effects-staffing-1 |  | decide | 6 | 21,949 | 0 |
| analyst | run-effects-staffing-1 |  | decide | 0 | 0 | 0 |
| ops-manager | run-effects-staffing-1 |  | evidence | 3 | 6,014 | 0 |
| logistics-director | run-effects-staffing-1 |  | evidence | 0 | 0 | 0 |
| analyst | run-effects-staffing-1 |  | evidence | 0 | 0 | 0 |
| ops-manager | run-explore-order-value-1 |  | brief | 4 | 48,886 | 0 |
| logistics-director | run-explore-order-value-1 |  | brief | 4 | 47,159 | 0 |
| analyst | run-explore-order-value-1 |  | brief | 7 | 106,158 | 1 |
| ops-manager | run-explore-order-value-1 |  | decide | 6 | 62,781 | 0 |
| logistics-director | run-explore-order-value-1 |  | decide | 5 | 82,440 | 2 |
| analyst | run-explore-order-value-1 |  | decide | 7 | 106,872 | 2 |
| ops-manager | run-explore-order-value-1 |  | evidence | 5 | 62,959 | 0 |
| logistics-director | run-explore-order-value-1 |  | evidence | 3 | 24,648 | 1 |
| analyst | run-explore-order-value-1 |  | evidence | 7 | 107,949 | 0 |

Pages opened that name no page file of the Report's views and no file of its Data packet, left out of the counts:

- ops-manager on run-effects-staffing-1: run-effects-staffing-1/overview.brief.txt
- ops-manager on run-effects-staffing-1: run-effects-staffing-1/overview.decide.txt
- ops-manager on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/effect_estimation.brief.txt
- ops-manager on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/confirmation.brief.txt
- ops-manager on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/library.brief.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/overview.brief.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/effect_estimation.brief.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.brief.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/confirmation.brief.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/causal_structure.brief.txt
- analyst on run-effects-staffing-1: run-explore-order-value-1/report-ts_atnn7/confirmation.brief.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/overview.decide.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/effect_estimation.decide.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.decide.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/confirmation.decide.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/overview.brief.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/causal_structure.decide.txt
- analyst on run-effects-staffing-1: run-explore-order-value-1/report-ts_atnn7/confirmation.decide.txt
- logistics-director on run-effects-staffing-1: run-effects-staffing-1/overview.html (file: <user folder>/.eval-local\report-readability\5\pages\run-effects-staffing-1\overview.evidence.txt)
- logistics-director on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/confirmation.html (file: <user folder>/.eval-local\report-readability\5\pages\run-effects-staffing-1\report-ayopnx3_\confirmation.evidence.txt)
- logistics-director on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html (file: <user folder>/.eval-local\report-readability\5\pages\run-effects-staffing-1\report-ayopnx3_\graph_evaluation.evidence.txt)
- logistics-director on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/effect_estimation.html (file: <user folder>/.eval-local\report-readability\5\pages\run-effects-staffing-1\report-ayopnx3_\effect_estimation.evidence.txt)
- logistics-director on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html (file: <user folder>/.eval-local\report-readability\5\pages\run-effects-staffing-1\report-ayopnx3_\robustness_and_sensitivity.evidence.txt)
- logistics-director on run-effects-staffing-1: run-explore-order-value-1/overview.html (file: <user folder>/.eval-local\report-readability\5\pages\run-explore-order-value-1\overview.evidence.txt)
- logistics-director on run-effects-staffing-1: run-explore-order-value-1/report-ts_atnn7/eda.html (file: <user folder>/.eval-local\report-readability\5\pages\run-explore-order-value-1\report-ts_atnn7\eda.evidence.txt)
- analyst on run-effects-staffing-1: run-effects-staffing-1/overview.evidence.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/overview.brief.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/effect_estimation.evidence.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.evidence.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/confirmation.evidence.txt
- analyst on run-effects-staffing-1: run-effects-staffing-1/report-ayopnx3_/causal_structure.evidence.txt
- analyst on run-effects-staffing-1: run-explore-order-value-1/report-ts_atnn7/confirmation.evidence.txt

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
| wording | 95 |
| wrong | 5 |
| missing | 98 |
| question | 97 |
| praise | 120 |

| Page | wording | wrong | missing | question | praise |
| --- | --- | --- | --- | --- | --- |
| run-describe-orders-1/overview.html | 5 | 0 | 13 | 6 | 9 |
| run-describe-orders-1/report-7hqgfsts/data_quality.html | 2 | 0 | 5 | 1 | 8 |
| run-describe-orders-1/report-7hqgfsts/eda.html | 7 | 1 | 13 | 8 | 7 |
| run-describe-orders-1/report-7hqgfsts/population_structure.html | 3 | 1 | 3 | 5 | 9 |
| run-describe-orders-1/report-7hqgfsts/process_performance.html | 1 | 0 | 2 | 1 | 0 |
| run-describe-orders-1/report-7hqgfsts/research_opportunities.html | 3 | 0 | 2 | 2 | 3 |
| run-effects-staffing-1/overview.html | 11 | 0 | 2 | 2 | 14 |
| run-effects-staffing-1/report-ayopnx3_/causal_structure.html | 2 | 0 | 0 | 2 | 3 |
| run-effects-staffing-1/report-ayopnx3_/confirmation.html | 16 | 0 | 11 | 15 | 16 |
| run-effects-staffing-1/report-ayopnx3_/effect_estimation.html | 2 | 0 | 1 | 5 | 1 |
| run-effects-staffing-1/report-ayopnx3_/graph_evaluation.html | 0 | 0 | 0 | 2 | 1 |
| run-effects-staffing-1/report-ayopnx3_/library.html | 0 | 0 | 1 | 0 | 0 |
| run-effects-staffing-1/report-ayopnx3_/robustness_and_sensitivity.html | 0 | 0 | 1 | 3 | 3 |
| run-explore-order-value-1/overview.html | 9 | 3 | 13 | 8 | 7 |
| run-explore-order-value-1/report-ts_atnn7/confirmation.html | 10 | 0 | 10 | 11 | 19 |
| run-explore-order-value-1/report-ts_atnn7/eda.html | 9 | 0 | 2 | 10 | 7 |
| run-explore-order-value-1/report-ts_atnn7/hypothesis_testing.html | 2 | 0 | 0 | 4 | 4 |
| run-explore-order-value-1/report-ts_atnn7/model_selection.html | 4 | 0 | 3 | 1 | 3 |
| run-explore-order-value-1/report-ts_atnn7/process_performance.html | 0 | 0 | 2 | 3 | 2 |
| run-explore-order-value-1/report-ts_atnn7/segments_and_leads.html | 9 | 0 | 14 | 8 | 4 |

Comments on an id no page of the persona's views shows, left out of the comments file:

- ops-manager on run-describe-orders-1: #overview: The Describe Report says it cannot tell which site runs late most often, and the explore Report's segment pages were too long for my time to find that site.
- ops-manager on run-explore-order-value-1: #overview: I did not open the Decide view pages in this round, so the Validation row count at harbour is not established here. The Brief's Segments table gives effects but not row counts for a site-level harbour Segment.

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

## Against the last round

This is the first round.
