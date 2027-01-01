# Standards

What the code reviewer judges on `dev`: what no test can check. A rule a test can hold lives
in `pytest` instead; this file names those rules only so the reviewer knows what to skip. The
`code-review` skill reads this file as the repo's coding standards. Ported from SQL-Composer's
standards and rewritten for EDA Helper.

The file is in two parts: the Python part, for the code and the words it writes (docstrings,
messages, Report sentences), and the HTML part, for the pages the Toolbox writes. Each part
opens with which of its rules a test holds and which the reviewer judges.

## The Python part

### What a test holds here, and what the reviewer judges

A test holds these, so the reviewer skips them:

- **"Simple over short"'s shape rules:** ruff, as `pyproject.toml` selects, and
  `tests/repo/test_standard.py` (listed at the end of that section).
- **Layers:** a module imports its own layer or a lower one, and no import cycle
  (`tests/repo/test_toolbox_registry.py`, "Layers" below).
- **The one-way rows marked "Test":** `tests/repo/test_one_way.py` ("One way per recurring
  choice" below marks each row).
- **The row-loop forms:** the forms "No Python loop over rows" lists as the test's,
  `tests/repo/test_row_loops.py`.
- **Memory at size's budget:** `tests/toolbox/test_memory_budget.py` ("Memory at size").
- **The planning words a test can find:** `tests/repo/test_no_planning_references.py` and the
  export's `check_tree` ("What ships names no planning record").
- **Network code:** the offline policy's test and hook ("Nothing reaches the network").

The reviewer judges the rest of this part: one function per recurring task, the one-way rows
marked "Reviewer", the row loops no test can see, names, plain expressions, readability for the
Green Belt reader, the glossary's words, the planning words a test can't find, type hints, no
machinery to study first, lists for everything a Workflow takes in, memory at size beyond the
budget test, Lineage, guide entries, public names, and the offline policy's new entries.

### Simple over short

Write the version a reader follows in one pass, even when it takes more lines. Share a function
only when the same job recurs and the function's name says the whole job; otherwise repeat the
plain code. Where fewer lines and plainer code pull apart, plainer wins: the aim is less code to
review that the reviewer understands, not less code.

Which code follows what:

- **Code a user reads and copies** (the Workflow notebooks, the Cleaning script template, the
  examples and the Copilot files' code) keeps "No abstraction to study first" below,
  repetition and all.
- **The Toolbox's insides and `tools/`** follow "One function per recurring task" too: a task
  done in two places is done by one function.

ruff (as `pyproject.toml` selects) and `tests/repo/test_standard.py` hold every rule of this
section that a test can: a function body of at most 50 lines, its docstring left out; no
conditional expression inside another; no `next(...)` with a default; a comprehension with one
`for`, at most one `if` and no comprehension inside it; no walrus; a lambda only as a `key=`.
What follows here is what only a reader can judge.

### One function per recurring task

Each recurring task of the Toolbox has one function, and every place that does the task calls
it. v1's build ticket 01 seeded the table with every recurring task the v1 build plan knows of,
each function stubbed with its signature in its file until the v1 build ticket in brackets wrote
it. 0.2's build ticket 01 moved three of them down a layer, as the brackets say:

| Task | The one function |
|---|---|
| Refusing | `refusals.refuse` |
| Escaping text a page shows | `page.escaped_text` (08) |
| Escaping JSON inside a page's `<script>` | `page.json_in_script` (08) |
| Writing an Artifact into the Data packet | `artifacts.write_artifact` (06) |
| Adding a Lineage entry | `run_log.lineage.add_lineage_entry` (06) |
| Reading and writing the Run file | `run_file.read_run_file`, `run_file.write_run_file` (05) |
| A Run file's hash | `run_file.hash_of` (05) |
| A step's fingerprint | `checkpoints.fingerprint_of` (07) |
| Checking the saved arrays of a Checkpoint against their digest | `checkpoints._arrays_intact` |
| Decided Proposals that a step no longer makes | `run_file.retained_proposals` |
| Streaming Raw data in chunks | `read.raw_chunks` (02) |
| Streaming Raw data through its Cleaning scripts | `cleaning.cleaned_raw_chunks` (33) |
| A Cleaning script's hash | `run_log.lineage.script_hash_of` (06) |
| Opening a Clean dataset, a Derived set or a column cache, or some of its columns | `clean_dataset.open_clean_dataset` (04, 40) |
| A Unit key read as numbers, none of its text kept | `clean_dataset.read_unit_key`; as explore's model column, `clean_dataset.unit_key_codes_column_of` (0.5's 20) |
| Each row's Unit as a number in the key's code order | `clean_dataset.unit_numbers_in_code_order_of` (0.5's 20) |
| Each row's Unit as a number in the key's text order | `clean_dataset.unit_numbers_in_text_order_of`; at some rows, read from the folder, `clean_dataset.unit_key_text_ranks_of` (0.5's 20) |
| Opening a cached column | `cache.cached_column` (04) |
| Exact quantiles | `cache.exact_quantiles` (04) |
| A seeded, stated sample | `cache.stated_sample` (04) |
| A fixed-edge histogram | `cache.histogram_of` (04) |
| Reading a column folder's index or a column's entry | `cache.read_column_index`, `cache.read_column_entry` (04) |
| Reading a value as a number the column cache's way | `cache.measure_values` (04, 40) |
| Whether a column is an identifier | `column_types.is_identifier` (03) |
| A bootstrap interval | `intervals.bootstrap_interval` (11) |
| A block-bootstrap interval | `intervals.block_bootstrap_interval` (11) |
| A block length from the autocorrelation | `intervals.block_length_of` (11) |
| An interval that resamples whole Units | `intervals.unit_resampled_interval` (11) |
| Holm's adjustment | `intervals.holm_adjusted` (11) |
| The Benjamini–Hochberg adjustment | `intervals.benjamini_hochberg_adjusted` (11) |
| Finding banned wording | `wording.banned_phrases_in` (21) |
| Writing a count with its noun ("1 Proposal", "3 Proposals") | `wording.count_of` (38) |
| A table of numbers and text in a page | `page.data_table` (08) |
| An Artifact's Data packet files, as a page links them | `artifacts.packet_path_of` (06) |
| A caption's sentence on the rows a graph left out | `charts_distributions.left_out_sentence` (23) |
| Whether a group is small or skewed for its mean to be near normal | `effect_sizes.is_small_or_skewed` (11) |
| A run's Run plan, the first step of explore, effects and periods | `run_plan.run_plan_result` (31) |
| A Decision on the Run plan | `run_plan.check_run_plan_decision` (31) |
| The next version name in a Study | `paths.next_version_name` (32; moved from `study` by 0.2's 01) |
| A run's step fingerprints | `run.step_fingerprints_of` (0.2) |
| A Segment's error measures | `segments.error_measures_of` (28) |
| Which Validation rows are large misses | `segments.large_misses_of` (28) |
| A 90th-percentile miss | `segments.p90_miss_of` (41) |
| A statistic with its Unit-resampled interval, the estimate alone with one Unit | `intervals.estimate_with_unit_interval_of` (41) |
| The Unit keys a Clean dataset's prepare run marked | `run_plan.unit_keys_of` (31, 41) |
| Writing a number in text a person reads (a page, a caption, a message) | `text.number_text` (45; moved from `page` by 0.2's 01) |
| Writing a numeric literal a person can copy into code or a formula | `text.number_text(value, pastable=True)` |
| Writing a p-value | `text.p_value_text`. Use `label=False` where the heading or adjacent text names it. |
| Writing a percentage from a proportion | `text.percent_text` |
| Writing a duration with its unit | `text.duration_text(value, unit)`. Choose the unit before formatting. |
| A run's elapsed time, in the largest of hours, minutes and seconds it reaches | `run_summary.time_text` |
| An Artifact id's name, from a column's or a dataset's name | `artifacts.id_name_of` (06, 40) |
| An explore Artifact's id, from its prefix and the names in it | `artifacts.artifact_id_of` (41, 45) |
| A number as an Artifact's JSON holds it (None where missing or endless) | `artifacts.json_number_of` (16, 41) |
| Writing a list in words ("a, b and c") | `wording.joined_as_list` (21, 40) |
| A Node effect's estimate with its interval and n, in words | `effects_models.estimate_text` (30) |
| A streamed fit's design, chunk by chunk, for predictions | `streamed_fits.design_chunks` (10) |
| Whether a column folder is written (its `columns.json` exists) | `cache.is_column_folder` (04, 40) |
| A run's Lineage, from its steps' results and Decisions | `run_log.lineage.run_lineage_of` (06, 44) |
| A Decision, from a Run file's `decisions` | `run_log.lineage.decision_in` (06) |
| Whether a Decision lets its change go ahead (there, not stale, an answer named) | `run_log.lineage.stands` (06) |
| The Proposals under an id prefix whose Decisions go ahead | `run_log.lineage.standing_ids_under` (06) |
| The JSON of a `lineage.json` | `run_log.lineage.lineage_json_of` (06, 40) |
| A level-counts chart from counts per level | `charts_distributions.level_counts_chart_of_counts` (23, 44) |
| A histogram chart from a fixed-edge histogram's bins | `charts_distributions.histogram_chart_of` (23, 40) |
| Each row's Unit as a code | `intervals.unit_codes_of` (11, 28) |
| Unit-resampled intervals of several statistics, every resample at once | `intervals.unit_resampled_intervals_of` (11, 28) |
| Quantiles in each Unit resample | `intervals.resampled_quantiles_of` (11, 28) |
| A weighted quantile, such as by the Split's stratum weights | `intervals.weighted_quantiles_of` (11, 27) |
| Refusing weights a weighted measure can't read | `intervals.check_weights` (11, 27) |
| A found Segment's note beside its p-value, by the part it is scored on | `segments.found_note_of` (28, 36) |
| Each week's mean of many rows on an I-MR chart | `suite_control_charts.i_mr_chart_of_means` (19, 41, 42) |
| A column charted week by week, each week's mean as one point on an I-MR chart | `suite_control_charts.weekly_chart_of` (0.2's 31; moved from the steps) |
| A control chart as a table: its points, centre lines, limits and run rules | `suite_control_charts.chart_table_of` (0.2's 31) |
| Each measure's exact quantiles, each category's levels, a measure's distribution fits, as tables | `suite_distributions.quantiles_table_of`, `levels_table_of`, `fits_table_of` (0.2's 31) |
| A graph a Report draws, as a figure whose files the runner writes into the Data packet | `report_figures.add_figure` (38) |
| A control chart's rows left out and notes, read back from its table | `report_figures.chart_notes_of` (45, 46) |
| Whether a column's dtype holds numbers (not True and False) | `suite_transforms.is_number_dtype` (13, 20, 28) |
| A Clean dataset's column as numbers: floats, a missing value NaN, a category's (a yes/no's) as its codes | `suite_transforms.numbers_of` (28; moved from `missing_data`) |
| A Segment's rows, found again from its rule | `segments.rows_meeting` (28) |
| Dates as day numbers (days since 1970-01-01) | `period_search.days_of` (16, 42) |
| The Monday starting each day's week | `period_search.mondays_of` (16, 41, 42) |
| A Period's cost, the distances within its groups of weeks | `period_search.cost_of_groups` (16, 29) |
| An Artifact of an earlier step's result | `artifacts.artifact_of` (41, 42; moved from `run_plan` by 0.2's 01) |
| Gathering one step's results into another | `run_plan.add_result` (37, 41, 42) |
| Each column's type, from a column folder's index | `run_plan.column_types_of` (31, 42) |
| The units the Objective names for each Target | `run_file.target_units_of` (56, 61) |
| Several statistics with their Unit-resampled intervals, all on the same resamples, each estimate from every Unit once | `intervals.estimates_with_unit_intervals_of` (62) |
| A Segment's error measures on a batch of Unit resamples, for a caller that measures more on them | `segments.error_statistics_of` (62) |
| Each row's predicted class, its most likely one | `suite_models.predicted_classes_of` (62) |
| The Toolbox version read from version.txt | `paths.toolbox_version` (01) |
| Each run folder in a Study | `run_file.runs_of` (01) |
| Run file sections and keys read by a step or Report | `workflows.run_file_sections` (11) |
| Warnings on a valid Run file | `run_file.warnings_in_run_file` (11) |
| The Study's Causal graph files, in version order | `graph.causal_graph_files` (22) |
| The most common patterns of columns missing together, with their rows | `missing_data.missing_patterns` (28, 31) |
| A Target's difference where each Predictor is missing, with its Unit-resampled interval and p-value | `missing_data.missing_differences` (28, 31) |
| One missingness finding as a sentence | `missing_data.missing_difference_sentence` (28, 31) |
| The latest finished run of a Workflow | `run_plan._latest_finished_run` (30) |
| The best of each family from the latest finished Explore run, by Target | `run_plan.best_of_latest_run` (30) |
| The models a Run file's suite.only chooses, for a branch of a Target's rows | `steps_explore_search.chosen_models_of` (30) |
| The models the Toolbox offers for a set of Target types | `run_plan.models_offered_for` (30) |
| A model's missing values filled, worked out on Training | `missing_data.fitted_fill` (35) |
| A fill's indicator column name | `missing_data.indicator_name` (35) |
| A filled Predictor's Lineage sentence | `missing_data.fill_lineage_sentence` (35) |
| A model's n with its filled rows | `missing_data.filled_n_text` (35) |
| The Training rows each Predictor costs the models | `missing_data.fill_costs_of` (35) |
| The Training rows a fill is worked out on | `suite_models.fill_training_rows_of` (35) |
| A Model card's Artifact id | `model_cards.card_id_of` (38) |
| A Model card | `model_cards.model_card_of` (38) |
| The shallow tree's rules | `suite_models.tree_rules_of` (38) |
| Permutation importance | `understanding.permutation_importances_of` (38) |
| A row's log loss | `suite_models._log_losses_of` (38) |
| The smearing factor for log-OLS | `suite_models.log_ols_smearing_of` (38) |
| Reading Analyst notes from notes.md | `notes.read_notes` (39) |
| Adding a run's missing Analyst note headings | `notes.add_note_headings` (39) |
| Showing an Analyst note in a Report | `notes.note_html` |
| A Topic's section ids and contents links | `report_pages.Section.content` supplies the key that `page.article` uses for both the section id and the link. |
| A graph's Source line, from what it is drawn for | `charts_distributions.source_line_of` (03, 10) |
| A column's axis title, with a Target's units | `charts_distributions.axis_title_of` (10) |
| Any axis title in a column's units ("mean, in minutes") | `charts_distributions.in_units_of` (10) |
| An axis title turned up a graph's side | `charts_distributions.side_title` (10) |
| A graph's legend, one mark and its words a line | `charts_distributions.legend_marks` (10) |
| What a graph drawn from a step's Artifact is drawn for | `report_figures.drawn_from` (10) |
| A graph drawn from a step's table, as a figure whose caption names that table | `report_figures.figure_drawn_from` |
| Rows counted at each level, as a figure of bars whose caption says where they were counted | `report_figures.counts_figure` |
| A table Artifact shown whole, or collapsed where it is long | `report_figures.table_or_collapsed_html` |
| A sentence's closing links to the Statistics guide's entries, or to just those the guide holds | `report.guide_links`, `report.available_guide_links` |
| A paragraph of the Citation chips of some Artifacts | `report.evidence_html` |
| A weekly control chart drawn again from its table, and a sentence for each week beyond its limits | `report_explore_control_charts.control_chart_of`, `report_explore_control_charts.unusual_weeks_html` |
| A measure's process capability on a page: its guide link, graph, Citation chip and table | `report_explore_control_charts.capability_reading_html` |
| The run's name a Source line gives | `report.run_name_of` (10) |
| A Workflow's ReportPlan opened by one paragraph of scope, which is also its one qualification | `report.plan_of` (report-consolidation 02) |
| A section of a Workflow's Topic, or of one Target or dataset, keyed by its anchor | `report.section` (report-consolidation 02) |
| An index of the Targets, then each Target's section | `report.target_sections` (report-consolidation 02) |
| The steps' results without the runner's record | `report_results.results_of` (report-consolidation 02) |
| The Lineage a Report shows: its folders', its steps', or the run's as the runner writes it | `report_results.folder_lineage`, `report_results.steps_lineage`, `report_results.decided_lineage` (report-consolidation 02) |
| Each Decision's reason, among the names a page shows | `report_results.reasons_of` (report-consolidation 02) |
| A link in a page, its href and label escaped | `page.link_html` (report-consolidation 03) |
| A link to a Data packet file, named by its file name | `page.packet_link` |
| A file's hash, block by block | `run_file.hash_of_file` (report-consolidation 03) |
| A published generation's record, and the generation the overview links | `report_history.publication_of`, `report_history.published_folder` (25) |
| The published Report's measurements | `report_history.report_metrics` (25) |
| Writing a generation's record once its pages and packet are final | `report_history.write_publication` (report-consolidation 05) |
| A Topic's saved pages and hashes, read from and written to a generation's record | `TopicRecord.read`, `TopicRecord.written` (report-consolidation 05) |
| The Topics and the Evidence a generation's record holds | `report_history.saved_topics`, `report_history.saved_evidence` (report-consolidation 05) |
| The rows eligible in any of some parts of the Split | `clean_dataset.rows_in_parts` (report-consolidation 06) |
| The profile saved with a Clean dataset | `clean_dataset.read_profile` (report-consolidation 06) |
| The folder of the one Clean dataset a Report's Lineage reads | `report_results.clean_folder_of` (report-consolidation 10) |
| The one Clean dataset an experiment or forecast run reads, refused otherwise | `run_file.one_clean_dataset` (report-consolidation 10) |
| A Topic or library page's file name, and the pattern matching every page of one | `report_pages.page_filename`, `report_pages.page_pattern` (report-consolidation 03) |
| The Report settings | `report_pages.REPORT_DEFAULTS` (report-consolidation 03) |
| Whether an older run folder holds a Report | `report_exposure.has_historical_report` (report-consolidation 03) |
| A shared Topic's sections, from each Workflow's evidence as `Part`s | `report_shared_topics.data_quality`, `report_shared_topics.eda`, `report_shared_topics.data_stability`, `report_shared_topics.process_performance`, `report_shared_topics.confirmation`, `report_shared_topics.effect_estimation`, `report_shared_topics.temporal_structure`, `report_shared_topics.model_selection`, `report_shared_topics.segments_and_leads` (0.5's 09) |
| The Raw and Clean comparison, from the preparation history saved with a Clean dataset, in words and as its graph | `report_shared_topics.impact_html`, `report_shared_topics.impact_graph` (0.5's 09; moved from `report_prepare`) |
| A table cell given as HTML, with its class | `page.HtmlCell` (07, 10) |
| The run's confidence level, from its Run file | `intervals.confidence_of` (13) |
| An interval's two end shares at a level | `intervals.interval_ends_of` (13) |
| A normal interval's reach in standard errors at a level | `intervals.normal_reach_of` (13) |
| The p-value a claim is judged by at a level | `intervals.significance_level_of` (13) |
| How many resamples a bootstrap draws at a level | `intervals.resamples_of` (13) |
| A bootstrap's percentile interval from its replicates | `intervals.percentile_interval_of` (13) |
| 1 minus a level as a chance in words ("1 in 20") | `period_tests.one_in_text` (13) |
| Why a column's counts are of its first rows only, in a sentence | `column_types.sample_sentence` (17) |
| The Types form's sentence naming the columns checked on their first rows | `column_types.sampled_columns_sentence` (17) |
| Each step's count of operations at a run's sizes, before or after it runs | `run_summary.step_operations_of` (18) |
| Each step's seconds per operation in a Workflow's last finished runs | `run_summary.earlier_rates` (18) |
| The Run plan's time estimate in words ("about 25 minutes (15 to 40)") | `run_summary.estimate_text` (18) |
| The Run plan's time estimate table | `run_plan._estimate_artifact` (18) |
| The confidence level a one-sided bound's interval is made at (2L-1) | `effect_sizes.two_sided_level_of` (24) |
| An effect's interval as a one-sided bound in a declared direction | `effect_sizes.one_sided_of` (24) |
| The direction a one-sided interval looks, read from its open end | `effect_sizes.direction_of` (24) |
| A one-sided interval's bound, its end and value, and as text ("95% lower bound 4") | `effect_sizes.bound_of`, `effect_sizes.bound_text` (24) |
| A one-sided interval as a Report writes it, with its direction | `report_claims.one_sided_text` (24) |
| A single coefficient's one-sided p-value and bound | `streamed_fits.one_sided_coefficient` (24) |
| Predictors that, alone, predict their Target too well, or identifiers that predict it | `leakage.one_column_findings` (25) |
| Date Predictors recorded after the outcome | `leakage.after_outcome_findings` (25) |
| Predictors measured by a child of the Target's Node | `leakage.child_of_target_findings` (25) |
| A model's row of the Model library, from the shared rule data | `suite_models.MODELS` / `suite_models.model_row` (26) |
| The Model library's table on the Statistics guide page | `build_guide.model_library_html` (26) |
| The models a run may fit, from its Run file's `suite` | `run_file.models_fitted_by` (32) |
| A model's vetted settings its fit reads, the Run file's or each default | `suite_models.settings_of` (32) |
| The settings a fit really uses on its Training rows, the kernel SVM's column cap applied | `suite_models.effective_settings_of` (0.5) |
| The Training rows a fit reads after the search's class balance | `augmentation.balanced_row_count_of` (0.5) |
| A model's stated cost with the Run file's settings filled in | `costs.model_cost_of` (32) |
| The settings that lower a model's stated memory most | `costs.settings_to_lower` (32) |
| Whether a setting changes a model's stated cost | `costs.reads_setting` (32) |
| The Run plan's warnings of each fit's memory | `run_plan.memory_warnings_of` (32) |
| A category's levels grouped for a graph: the most rows, then "Other (k levels)" | `charts_distributions.groups_of` (23, 33) |
| A graph with nothing to draw, saying so in its frame | `charts_distributions.no_values_chart` (23, 33) |
| The key of a graph shaded by counts | `charts_distributions.count_key` (23, 33) |
| The lowest count of each shade of a count scale, from its fullest mark's count | `charts_distributions.count_steps` (23, 33) |
| The scale's steps for some number of shades, spread as far apart as it allows | `charts_distributions.spread_steps` (23, 33) |
| About five round numbers inside a range, for an axis's labels | `charts_distributions.ticks_of` (23, 33) |
| The rows at each level of a category and the rows left out, counted a slice at a time | `cache.rows_per_level` (23, 33; moved by report-consolidation 10) |
| How many of a coded column's levels occur on chosen rows, read a slice at a time | `cache.count_levels` (report-consolidation 07) |
| A histogram's bars, drawn in a frame from its zero line | `charts_distributions.histogram_bar_marks` (23, 33) |
| SciPy's frozen distribution of a distributions-suite `Fit` | `suite_distributions.shape_of` (18) |
| The Wilson score interval of a share of yes | `charts_findings.wilson_interval` (24, 33; public since report-readability 14) |
| Drawing a Graph request of any kind of the menu | `graph_menu.graph_chart` (33) |
| A view's leaderboard: every candidate best first, its ties with the winner, each family's best, and the ones the Confirmation part checks | `segments.leaderboard_of` (48) |
| The measures a model is ranked by when choosing the best (the leading one, then its tie-breaker), and that rule in words | `segments.ranking_measures_of`, `segments.ranking_rule_of` (48) |
| How many leaderboard slots the Run file's `suite.leaderboard` names | `segments.leaderboard_slots_of` (48) |
| A level as a sentence writes it | `intervals.level_text` (13) |
| A model's vetted settings with defaults and ranges | `run_file.SETTINGS` (26) |
| A method's stated cost at a run's sizes | `costs.method_cost_of` (12) |
| A Workflow step's stated cost at a run's sizes | `costs.step_cost_of` (12) |
| A method's big O as text | `costs.big_o_of` (12) |
| Naming a Test ledger row within a shared Artifact | `suite_tests.ledger_id_of` (0.3's 05) |
| A rote feature's defaults, leakage rules and guide entries | `features.FEATURE_CATALOG` (0.3's 07) |
| Fitting and saving a rote feature's parameters | `features.fit_features` (0.3's 07) |
| Replaying a fitted rote feature | `features.apply_feature` (0.3's 07) |
| A category level's Training count at each row | `encodings.frequency_encoding_of` (0.3's 08) |
| Whether a model tries target encoding at a given level count | `encodings.uses_target_encoding` (0.3's 08) |
| A category level's Training Target mean at each row, outside that row's Unit | `encodings.target_encoding_of` (0.3's 08) |
| Those means with their distinct outside Unit support and fallback use | `encodings.target_encoding_evidence_of` (0.3's 08) |
| A decided category order as integer codes, or as an indicator at or above a threshold | `encodings.ordered_codes_of`, `encodings.threshold_indicator_of` (0.3's 08) |
| The character count or the first characters of an identifier or text value | `encodings.identifier_length_of`, `encodings.identifier_prefix_of` (0.3's 08) |
| A numeric value's Training group mean and deviation from it | `group_features.training_group_means_and_deviations` (0.3's 09) |
| Placing boxes and connecting arcs in a diagram | `charts_findings._diagram_layout` (0.3's 10) |
| Drawing one calibration panel and its curves | `charts_findings._calibration_panel` (0.3's 10) |
| Fitting a Training balance variant, with grouped scoring for resampled fits | `augmentation.training_fit_of`, `augmentation.out_of_fold_repair_of` (0.3's 11) |
| Checking the calibration of repaired chances (each curve by `suite_models.calibration_curve_of`, whole-Unit intervals by `intervals.unit_resampled_intervals_of`) | `augmentation.validation_calibration_of` (0.3's 11) |
| Present values on the normal scale by rank, tied values taking their mean rank | `graph_data.normal_scores_of` (0.3's 12) |
| Comparing a partial correlation with its own threshold, only when measured | `graph_data.PartialCorrelation.reaches_threshold`, `falls_below_threshold` (0.3's 12) |
| Screening and ranking Training interaction candidates | `interactions.screen_of` (0.3's 13) |
| Which rows match a fitted interaction rule | `interactions.rule_indicator_of` (0.3's 13) |
| The mean and individual prediction lines when a number Predictor varies | `understanding.model_curve_of` (0.3's 14) |
| Validation scores at increasing Training sizes and the paired last-step change | `understanding.learning_curve_of` (0.3's 14) |
| Comparing an added numeric shape with its original model on matched Validation rows | `suite_models.feature_validation_of`, `suite_models.compare_feature_on_validation` (0.3's 15) |
| Independent generated terms for an explanatory model | `streamed_fits.independent_generated_terms` (0.3's 15) |
| Replaying a saved pointwise feature on row-aligned source columns | `model_cards.pointwise_feature_columns` (0.3's 15) |
| The Guided search's stages and runner-up checks | `search.run_search` (0.3's 17) |
| A Checkpoint for work inside a step | `checkpoints.write_nested_checkpoint`, `checkpoints.nested_result` (0.3's 17) |
| Warnings for named Model library rows that are out | `run_file.out_model_warnings` (0.3's 18) |
| How one set of rows differs from the rest, with medians and shares | `segments.row_group_contrasts_of` (0.3's 19) |
| Predictor distributions compared with the reference part or year by PSI | `drift.psi_between_parts`, `drift.psi_between_years` (both through `drift._stability_table`) (0.3's 20) |
| Fitting and scoring each adversarial comparison of Split parts | `drift.adversarial_validation_of` (0.3's 20) |
| A fitted combination's values in input row order | `suite_transforms.training_combination_values_of` (0.3's 21) |
| A category's level order from Training row counts | `suite_transforms.ranked_training_levels_of` (0.3's 21) |
| A Validation gain and its paired interval over whole Units | `interactions._paired_gain_of` (0.3's 21) |
| The draw count and cutoff resolution before testing interaction candidates | `interactions.validation_interaction_draws_of` (0.3's 21) |
| The guided search's first-round model settings | `halving.candidates_of` (0.3's 23) |
| A stated sample of rows that keeps each Unit whole | `halving.stated_row_sample` (0.5's 76) |
| The fits the search's budget pays for in each round | `halving.round_charges` (0.5's 64) |
| Comparing model settings on successively larger Training samples | `halving.run_halving` (0.3's 23) |
| Fingerprinting row positions or Unit codes | `checkpoints.rows_fingerprint` (0.3's 23) |
| Reading and writing a Target's nested Models Checkpoints | `checkpoints.ModelsCheckpoints` (0.3's 23) |
| A seeded row order whose prefixes give nested samples | `cache.nested_sample_positions` (0.3's 23) |
| The Predictors the test grid's own tests keep for a Target | `screens.grid` (0.5's 69) |
| The Predictors whose mutual information with a Target beats its shuffled copies | `screens.mutual_information` (0.5's 69) |
| The Predictors whose ReliefF score beats its shuffled copies | `screens.relief` (0.5's 69) |
| The Predictors a lasso keeps choosing on halves of the Training rows | `screens.stability` (0.5's 69) |
| The stand-in model whose stage choices a model takes | `search.stand_in_of` (0.5's 60) |
| Whether a guided search compared Predictor lists | `run_summary.predictor_lists_compared` (0.5's 60) |
| The names of the columns a Node's events can make, by what each holds | `graph.event_columns_of` (0.5's 74) |
| Which of some columns are made from a Node's events | `graph.event_columns_among` (0.5's 74) |
| What a graph's column holds where it is made from a Node's events | `graph.event_column_named` (0.5's 74) |
| How a claim says a column made from events moves | `graph.event_step_text` (0.5's 74) |
| A graph's column as a sentence names it, measured or made from events | `graph.column_text` (0.5's 74) |
| Whether a Proposal is open (no Decision, or a stale one) | `run_log.lineage.is_open` (0.5's 77) |
| The few-Units warning in an estimate's saved sentences | `effects_models.nearly_alike_warning_in` (0.5's 77) |
| What a run found of every Predictor offered for a Target, the class of each one left out, and the partner of one that tells about the Target only with another | `predictor_record.predictor_record_of` (0.5's 76) |
| Name the interactions stage's options, for the Run plan and the search | `run_plan.interaction_options_of` (0.5's 73) |
| Say whether a Target's smallest class is rare enough for class balance to be tried | `run_plan.has_rare_class` (0.5's 73) |
| Take the Training rows the search's stages fit on | `search.stage_rows_of` (0.5's 73) |
| What a step sees of the Run file, in its fingerprint and when it runs | `workflows.Step.sections_of` (0.5's 78), which reads through `workflows.run_file_sections` |
| Say where a finished run goes on from after a change to a Run file key | `workflows.rerun_text` (0.5's 78) |
| The Predictors a fit reads, those only through an interaction too | `steps_explore_model_rows._columns_read_by` (0.5's 53) |
| A ranking key on some rows, every Unit counted once | `steps_explore_search_fits._loss_on_every_unit` (0.5's 53) |
| How many Predictors a fit reads | `steps_explore_model_sizes._predictor_count_of` (0.5's 55) |
| The size group of a count of Predictors | `steps_explore_model_sizes._size_group_of` (0.5's 55) |
| Ranked models' losses less the best's, paired on the same resamples | `steps_explore_model_sizes._loss_less_best_intervals` (0.5's 55) |
| A search fit's loss on each Unit resample, to pair with another's | `steps_explore_model_sizes._loss_draws_of` (0.5's 55) |
| The slots of a leaderboard a Report shows | `segments.shown_rows_of` (0.5's 80) |
| The rows of one part a Target's models read, by position | `steps_explore_model_rows._part_positions_of` (0.5's 80) |
| Each row's Unit, or its stratum weight, at some positions | `steps_explore_model_rows._units_at`, `steps_explore_model_rows._weights_at` (0.5's 80) |
| The models step's rows made again for a later step | `steps_explore_model_replay._plain_rows_again_of` (0.5's 80) |
| Whether a column of times holds only whole days | `cache.holds_only_dates` (0.5's 84) |
| Whether two simple models show a Target can be predicted, checked before a search | `target_gate.target_gate_of` (0.5's 70) |
| Whether a row's nearest rows show a Target can be predicted, in the space kNN reads, checked before kNN's settings are searched | `target_gate.target_gate_of(neighbours_alone=True)` (0.5's 54) |
| Why kNN is refused for a Target, in words | `target_gate.TargetGate.neighbour_refusal` (0.5's 54) |
| The Target gate's decision and evidence in words | `target_gate.TargetGate.sentences` (0.5's 70) |
| Which reduction variants a model can try | `reduction.reduction_choices` (0.3's 24) |
| Fitting a Predictor reduction on given Training rows | `reduction.fit_reduction` (0.3's 24) |
| Fitting supervised Predictor reductions in Training Unit folds | `reduction.reduction_folds_of` (0.3's 24) |
| Fitting the space kNN reads, its full design (`reduce=False`) or its principal components, and putting new rows through it | `reduction.fit_neighbour_space`, `reduction.NeighbourSpace.transform` (0.5's 71 and 30) |
| Whether a design is too wide to reduce for kNN | `reduction.exceeds_neighbour_memory` (0.5's 30) |
| Whether stage choices have kNN read its principal components | `search.reads_reduced` (0.5's 30) |
| The stage that compares a model's Predictor lists | `search.list_stage_of` (0.5's 30) |
| Whether kNN compared its own Predictor lists in a guided search | `run_summary.neighbour_lists_compared` (0.5's 30) |
| Calibrating number prediction intervals and class prediction sets on the Validation part | `conformal.calibrate_intervals`, `conformal.calibrate_sets` (0.3's 25) |
| Fitting and replaying both Training quantile ends for a skewed Target | `conformal.quantile_ends_of`, `conformal.QuantileEnds.predict` (0.3's 25) |
| Prediction coverage overall and by Segment on Confirmation | `conformal.coverage_by_segment` (0.3's 25) |
| Choosing and assessing decisions from business costs | `error_costs.decisions_from_costs` (0.3's 26) |
| Applying a saved Validation decision rule to Confirmation | `error_costs.decision_with_confirmation` (0.3's 26) |
| The fills a search may try | `missing_data.fill_choices` (0.3's 29) |
| Fitting and replaying one search fill | `missing_data.fitted_search_fill` (0.3's 29) |
| Comparing search fills with dropping rows on paired Validation rows | `missing_data.compare_fill_choices` (0.3's 29) |
| Whether a Target's models predict an interval or a set | `steps_explore_model_intervals._interval_kind` (0.3's 35) |
| A `suite.budget`'s minutes, or the default's | `search.budget_minutes_of` (0.3's 36) |
| A budget in words, with its hours from an hour up | `search.budget_text` (0.3's 36) |
| A budget as the search spends it, operations or a first run's fits | `search.allowance_of` (0.3's 36) |
| Splitting an allowance over stages by stated cost | `search.split_allowance` (0.3's 36) |
| The past-budget warning | `search.past_budget_warning` (0.3's 36) |
| Each search stage's options for a Target type | `moves.stage_options_of` (0.3's 36) |
| This run's seconds per operation from its lines so far | `run_summary.seconds_per_operation_of` (0.3's 36) |
| The rate a plan spends its budget at, from the latest finished run | `run_plan._latest_step_rate` (0.3's 36) |
| The Search plan Artifact | `run_plan.search_plan_artifact` (0.3's 36) |
| Which Run summary lines are the run as it is now, every sitting kept | `run_summary.latest_of` (0.5's 03) |
| The pieces' own lines of the run as it is now | `run_summary.latest_piece_lines` (0.5's 03) |
| A Run summary line's step, piece and sitting, read back from its Data packet | `run_summary.packet_line_key` (0.5's 03) |
| A line's Progress line, as the runner prints it | `run_summary.progress_line` (0.5's 03) |
| Marking one part inside a long step, for its line | `checkpoints.inner_part` (0.5's 03) |
| The units the Objective states its costs in | `steps_explore_model_costs._cost_units_of` (0.3's 37) |
| The Validation rows two runs' Splits share, None where they differ | `comparing.paired_rows_of` (0.3's 45) |
| The models a paired difference compares: each run's chosen, then each shared name and Predictor list | `comparing.models_compared` (0.3's 45) |
| Each error measure's paired difference between two runs, newer less earlier, on the same Unit resamples | `comparing.paired_differences_of` (0.3's 45) |
| A Target's name, from a column or a time-to-event Target's columns | `run_file.target_name` (0.4's 03) |
| Whether a Target is time-to-event | `run_file.is_time_to_event` (0.4's 03) |
| A capability request's specification limits and target | `run_file.capability_limits` (the Dashboard's twin is `capabilityLimits`) (0.4's 03) |
| Comparing a category's levels with the best level (Hsu's MCB), with each level's spread and shift and spread reading | `best_level.comparison_with_best` (0.4's 06) |
| A standardized mean difference between two groups | `split.standardized_mean_difference` (0.4's 15) |
| Lenth's pseudo standard error of unreplicated effects | `designs.lenth_pse` (0.4's 15) |
| Reading an experiment's design (kind, aliases, cells) | `designs.design_of` (0.4's 15) |
| A designed experiment's effects on a Target | `designs.effects_of` (0.4's 15) |
| The level of the other Factors at which a Factor's effect is read, in words | `designs.read_at_text` (0.5's 89) |
| Words as a sentence or a heading begins, first letter a capital | `wording.sentence_start` (report-readability 14) |
| A graph caption's sentence on the step Artifact it was read from | `report_figures.source_sentence` (report-readability 14) |
| A section's line in its graph's place, saying why it has nothing to draw | `report_pages.nothing_to_draw_note` (report-readability 14) |
| An estimate and its interval's ends written at one precision | `report_claims.estimate_and_interval_texts` (report-readability 14) |
| Whether a number and its interval can be stated as a claim | `report_claims.is_stateable` (report-readability 14) |
| A graph's caption stating its section's Headline number | `report_claims.caption_stating` (report-readability 14) |
| A Lead's saved sentence as a Report shows it | `wording.shown_lead_sentence` (report-readability 14) |
| The key columns, known-at column and fixed values that link a dataset to the Target's | `links.link_of` (0.6's 16) |
| Each Target row's cutoff | `links.cutoffs_of` (0.6's 16) |
| The rows of a linked dataset known before each Target row's cutoff | `links.matches_of` (0.6's 16) |
| What a link's evidence shows, and its marks | `links.evidence_of` (0.6's 16) |
| Keys numbered alike across datasets | `units.event_codes_and_keys_of` (0.6's 16) |
| Keys two datasets write two ways | `units.keys_written_two_ways_of` (0.6's 16) |
| Keys one dataset writes a second way, beside one that matches | `units.second_spellings_of` (0.6's 16) |
| The name in a Clean dataset's folder name, without its version | `paths.dataset_name_of` (0.6's 17) |
| The next version's name for the Derived set a run writes for each Clean dataset | `paths.derived_set_names` (0.6's 17) |
| The Unit key prepare used for a Clean dataset | `run_plan.unit_key_of` (0.6's 17) |
| The date a Clean dataset's Split cut on, else its first date column | `links.date_column_of` (0.6's 17) |
| The dataset that gives a Target its rows, and the Predictors it lacks | `links.home_of` (0.6's 17) |
| Where each Predictor a Target's dataset lacks is read from, by which link, known when and before what | `links.linked_reads_of` (0.6's 17) |
| Which of a Node's two date columns is its start and which its end | `units.start_and_end_of` (0.6's 17) |
| Text escaped for a Report, its names in backticks set as code | `report_explore_shared._escaped_with_code` (0.6's 17) |
| The columns a saved model was offered, from its Clean dataset and Derived sets | `predictions._columns_offered_to` (0.6's 17) |
| Whether a linked dataset has several rows to sum up | `links.has_summaries` (0.6's 18) |
| The Predictor lists a linked dataset's summaries give | `links.summary_lists_of` (0.6's 18) |
| The mean, lowest, highest, count and time since the last of a linked dataset's rows | `links.summaries_of` (0.6's 18) |
| Whether the time to a cutoff is known only in whole days | `links.is_timed_by_day` (0.6's 18) |
| What a summary's column is called on the Target's rows | `run_plan.summary_column_name_of` (0.6's 18) |
| Number columns added to a model's rows without leaving a row out | `suite_models.with_numbers_beside` (0.6's 18) |
| What the summary lists that were tried hold, in words | `report_explore_leaderboards.summary_lists_text` (0.6's 18) |
| How long before its cutoff a linked dataset's value was typically known | `links.typical_lead_of` (0.6's 19) |
| The orders, each Causal graph's and time's, in which the datasets linked to a Target's can be added as Nodes | `links.node_orders_of` (0.6's 19) |
| The order for the datasets one model reads, and what set it | `links.node_order_of` (0.6's 19) |
| The dataset each Predictor offered for a Target is read from | `steps_explore_node_gains.nodes_of_predictors` (0.6's 19) |
| A stretch of seconds in words, in days or in hours up to two days | `links.time_text` (0.6's 19) |
| Each Raw data file's size and hash | `read.raw_file_records` (0.6's 21) |
| Each row's place in the Raw data, its Split part and whether a Target's models read it, as `rows.csv` | `report_publish._write_rows` (0.6's 21) |
| The trace of a Data packet's files, back to the Raw data | `report_publish._write_trace` (0.6's 21) |
| Writing a model's weights beside its saved model file | `model_weights.write_weights` (0.6's 23) |
| The numpy code that predicts from a model's weights, as text | `model_weights.predicting_code_of` (0.6's 23) |
| What prepare saved with a Clean dataset of where it came from | `clean_dataset.read_clean_origin` (0.6's 24) |
| Each Target explore modelled, with its profile and models record | `replay_recipe.modelled_targets` (0.6's 24) |
| The recipes and Replay scripts of a run, in its Data packet | `replay_recipe.write_replay_scripts` (0.6's 24) |
| A Replay script from its recipe | `replay_script.write_script` (0.6's 24) |
| Each column behind a Predictor, in turn | `run_log.log.names_behind` (0.6's 25) |
| The Split's Units where the Unit key doesn't give them | `steps_explore_run_log.units_with_copies_of` (0.6's 25) |
| In a Replay script, which rows are unmarked Training rows | `replay_functions.training_rows_of` (0.6's 25) |
| In a Replay script, each row's Target and Unit | `replay_functions.targets_and_units_of` (0.6's 25) |
| Categories joined into one, their commonest pairs a level each | `suite_transforms._commonest_joined_of` (0.6's 25) |
| Each model of the run log, from its own rows | `replay_recipe._replayed_models_in` (0.6's 25) |
| How prepare made each column it made, with the Proposal behind it | `steps_prepare._changes_made_of` (0.6's 25) |
| A number by a Box–Cox transform of a given λ | `suite_transforms._box_cox_of` (0.6's 25) |
| A number by a Yeo–Johnson transform of a given λ | `suite_transforms._yeo_johnson_of` (0.6's 25) |
| Each date as days since a first date | `suite_transforms._days_since` (0.6's 25) |
| Each column read from another dataset, with the column it comes from | `run_log.log.sources_of_link` (0.6's 25) |
| Two or more datasets' Unit keys in one numbering | `units._codes_shared_by` (0.6's 25) |
| A link's keys as one code in both datasets | `links.link_codes_of` (0.6's 25) |
| Whether any of some times are dates with no hour | `links.any_holds_only_dates` (0.6's 25) |
| A column's values at given rows, missing where there is none | `links.rows_at` (0.6's 25) |
| The columns that match a row to another dataset's | `run_log.log.columns_matched_by`, `run_log.log.linked_columns_matched_by` (0.6's 25) |
| The predicting scripts of a run, in its Data packet | `predict_script.write_predict_scripts` (0.6's 26) |
| A predicting script from its recipe | `predict_script_text.write_predict_script` (0.6's 26) |
| The paragraph naming a model's scripts, on its card and its life | `predict_script.scripts_html` (0.6's 26) |
| Each row's level of a category as text, None where missing | `predict_functions.level_texts_of` (0.6's 26) |
| One reason for each cause of what is unusual about a new row | `predict_notes.settle_notes` (0.6's 26) |
| A skewed Target's quantile fits, shared and the network's own | `steps_explore_model_intervals._ends_fitted_on` (0.6's 26) |
| Another dataset's rows for a predicting script, from a file, the Study or both | `predict_linked.read_linked_dataset` (0.6's 26) |
| A file's rows that the Study doesn't have, added to its own | `predict_linked.with_given_rows` (0.6's 26) |
| The power of each number a pair is made from | `replay_functions.pair_powers_of` (0.6's 26) |
| A new row's number read through the power a pair's step gives it | `predict_functions.numbers_through` (0.6's 26) |
| The smallest value above zero, which Box-Cox raises a lower one to | `suite_transforms.lowest_above_zero_of` (0.6's 26) |
| Which rows of a given file prepare would leave out | `predict_linked.left_out_rows_of` (0.6's 26) |
| Another dataset's rows read onto the rows by the one rule, with nothing printed | `replay_functions.join_linked_columns` (0.6's 26) |
| What was made, or why the Toolbox refused it, where a refusal costs that part alone | `refusals.made_or_reason` (0.6's 27) |
| A model's scripts of both kinds, or a script of estimates, built again from the packet's recipes | `predict_script.build_scripts` (0.6's 27) |
| What a run prints of the scripts it couldn't write | `predict_script.no_script_lines` (0.6's 27) |
| Which scripts a model lacks, for its leaderboard row | `predict_script.no_script_text` (0.6's 27) |
| Whether each exposure's effect depends on each column settled before it | `effects_models.effect_dependences_of` (0.6's 28) |
| The dependences found, estimated again on other rows | `effects_models.dependences_again_of` (0.6's 28) |
| The pairs tried for a dependence, as a table | `effects_models.dependences_table_of` (0.6's 28) |
| The dependences found, read back from that table | `effects_models.dependences_found_in` (0.6's 28) |
| Whether a graph draws a path from one Node to another | `graph.comes_before` (0.6's 28) |
| Whether a Node reaches the Target's without passing through another Node | `graph.reaches_target_without` (0.6's 28) |
| What a model holds fixed to test an exposure's effect by a modifier | `graph.adjustment_set_with` (0.6's 28) |
| Whether an estimate made again agrees with the earlier one | `effects_models.verdict_of` (0.6's 28) |
| The standard error behind an interval, normal or clustered by day | `intervals.standard_error_of` (0.6's 28) |
| When each row was known, a date with no hour at the end of its day | `units.seconds_known_of` (0.6's 32) |
| A linked dataset's rows by key and then time | `units.keyed_rows_of` (0.6's 32) |
| The one row last known before each Target row's cutoff | `links.last_rows_of` (0.6's 32) |
| How each of the datasets wanted is read, by which link, known when and before what | `links.reads_of_datasets` (0.6's 32) |
| The name of the Replay script of effects' estimates on a Target | `replay_estimates.script_name_of` (0.6's 34) |
| The Report's sentence on one script of a run's estimates | `replay_recipe.script_text_of` (0.6's 34) |
| The Report's paragraphs on every script of a run's estimates | `replay_recipe.scripts_text_of` (0.6's 34) |
| A dataset's events from its columns, with when each row was known | `steps_effects._events_of_columns` (0.6's 34) |
| A Node's events from their table | `steps_effects._node_events_from` (0.6's 34) |
| An experiment's p-values adjusted by family, declared or not | `steps_experiment._adjusted_by_family` (0.6's 34) |
| A list of items ending in a full stop, for a script or a README | `replay_script.listed` (0.6's 34) |
| Where a script starts, the Raw data or the Clean dataset, in words | `replay_recipe._where_it_starts` (0.6's 34) |
| Whether an experiment's runs tell its Factors apart | `designs.tells_factors_apart` (0.6's 34) |
| The pairs describe leads with, and the stronger ones it leaves out | `steps_describe._headline_pairs` (0.6's 35) |
| A run log's row for a weekly control chart | `steps_describe_run_log.log_chart` (0.6's 35) |
| Whether the models miss a group measurably more than overall | `leads.is_measurably_worse` (0.6's 35) |
| A measure's weekly series with the levels merged into "Other" | `forecasting.weekly_series_and_merged_levels` (0.6's 35) |
| A Clean dataset's columns that hold the data | `clean_dataset.data_columns_of` (0.6's 35) |
| How strong a pair is, in words | `associations.strength_sentence_of` (0.6's 35) |
| The key columns and cutoffs of a dataset's rows that its links are matched by | `run_plan.link_rows_and_cutoffs_of` (0.6's 36) |
| What a column read from another dataset is called | `run_plan.linked_column_name_of` (0.6's 36) |
| How many Training rows a date shows to be before the outcome | `leakage.rows_known_before` (0.6's 36) |
| Putting the Reader notes' overlay on a page | `reader_notes.with_overlay` (0.6's 40) |
| The name a run's page keeps its Reader notes by | `reader_notes.page_name_in`; read back from a page, `reader_notes.page_name_of` (0.6's 40) |
| Copying a published Report, checked against its record | `report_history.copy_publication` (0.6's 40) |
| The size of every page in an overview's notice | `report_publish.with_page_total` (0.6's 40) |
| Saving a copy of a Report as a new folder, whole or not at all | `report_share._save_copy` (0.6's 40) |
| The power that straightens a skewed column, or none | `suite_transforms.straightening_power_of` (0.6's 42) |
| Numbers read through such a power, in a fit, a pair, the weights and a Replay script | `suite_transforms.straightened_values_of` (0.6's 42) |
| Whether a model has a preparation to choose | `moves.can_straighten` (0.6's 42) |
| A power in words, and how to work it by hand | `suite_transforms.power_text_of`, `suite_transforms.power_by_hand_text_of` (0.6's 42) |
| An interval's end that must show which side of 0 it is on | `search_comparisons.interval_end_text` (0.6's 42) |
| A row of the run log | `run_log.log.record_action` (0.6's 44) |
| A model's one identifier | `model_cards.model_id_of` (0.6's 44) |
| Every row of the run log on one model | `run_log.log.follow_model` (0.6's 44) |
| Writing the trace | `run_log.trace.write_trace` (0.6's 44) |
| A link to a model's life in the run log | `report_decided.life_link` (0.6's 45) |
| Those links pointed at their pages, or left as words, in a page made or shared | `report_decided.resolve_life_links` (0.6's 45) |
| The columns that count the days since a date's first, by a Lineage | `suite_control_charts.day_count_columns_of` (0.7's 49) |
| How many weeks after the first each week is | `suite_control_charts.week_places` (0.7's 49) |
| A control chart whose subgroups are weeks, with their dates, places and how many it holds | `suite_control_charts.chart_of_weeks` (0.7's 49) |
| Why weeks are missing from a weekly chart, as a sentence | `suite_control_charts.missing_weeks_sentence` (0.7's 49) |
| The column of a chart's table that holds a run rule's flags for a panel | `suite_control_charts.flag_column_of` (0.7's 49) |
| A control chart's rows with no value, as a sentence | `charts_findings.no_value_sentence` (0.7's 49) |
| Why a count of days has no weekly chart, on a page | `report_explore_control_charts.day_counts_html` (0.7's 49) |
| A weekly control chart as its table Artifact, describe's or explore's | `steps_describe._weekly_chart_artifact` (0.7's 49) |
| The weeks a dataset's rows fall in, read or kept back by the Split | `steps_describe._weeks_by_part_of` (0.7's 49) |
| The rows a distribution fit read, in a caption | `steps_describe._fitted_on_text` (0.7's 49) |
| A noun with the list of Predictors it is of ("pruned models", "models with interactions") | `wording.noun_of_list` (0.7's 50) |
| Words as they read inside a sentence, the first letter small | `wording.inside_sentence` (0.7's 50) |
| A measure that is only rounding, as exactly 0 | `suite_models.zero_where_rounding` (0.7's 50) |
| Permutation importances with rounding as 0 | `suite_models.importances_without_rounding` (0.7's 50) |
| Which 0s of a coefficients table stand for a term that couldn't be estimated | `suite_models.placeholder_zeros_of` (0.7's 50) |
| The Run file's combinations for a Target | `steps_explore_interactions.combinations_for` (0.7's 50) |
| The caption of a calibration curve's table | `steps_explore_model_details.calibration_caption_of` (0.7's 50) |
| Which Segment is the worst-looking, and by which model | `steps_explore_segments._worst_segment_sentence` (0.7's 50) |
| Adding what the search offered, fitted or chose to its record | `moves.Record.add` (0.7's 52) |
| The stages of a search, from its record | `moves.Record.stages` (0.7's 52) |
| The candidate a search took for each model | `moves.Record.candidates_taken` (0.7's 52) |
| What a candidate of the search reads at its choices | `steps_explore_search_fits._SearchRows.reads_of` (0.7's 52) |
| Which columns a Target may use by its Causal graphs, with why not | `graph.usable_columns_of` (0.7's 42) |
| An explore Run file without the Predictors its Causal graphs bar | `run_plan.without_columns_the_graph_bars` (0.7's 42) |
| A column with those it was made from, each with its dataset | `run_plan._graph_column_of` (0.7's 42) |
| The branch of every row, with the columns its Target may read | `steps_explore._branch_of` (0.7's 42) |
| The Grouping and Period columns that may make a Target's Segments | `steps_explore._segment_columns_of` (0.7's 42) |
| The Nodes of a Causal graph a model reads, and which help it | `steps_explore_node_gains.graph_nodes_table_of` (0.7's 42) |
| Numbering a fit of the models step as it begins | `fit_numbers.begin_on_rows`, or `fit_numbers.begin` for one not on `ModelRows` (0.7's 05) |
| Making again, under its number, a fit a stopped run no longer holds | `fit_numbers.reuse_number` (0.7's 05) |
| The fingerprint of what a fit reads | `fit_numbers.DesignFingerprints.of` (0.7's 05, moved from `steps_explore_model_rows`) |
| A fit's full name in plain words | `model_cards.full_name_of`, and `model_cards.full_name_of_fit` for a `FittedModel` (0.7's 05) |
| A fit's number with its full name, as a page names it | `run_log.log.number_and_name_of` (0.7's 05) |
| The name of a numbered fit's files, and the number in it | `run_log.log.numbered_name_of`, `run_log.log.number_in_name` (0.7's 05) |
| The name of each saved fit's files in a run, by its number | `predictions._saved_files_of` (0.7's 05) |
| The register of a run's fits, from its log | `run_log.register.register_of` (0.7's 05) |
| The rows of many Segments of one Clean dataset, each column searched once and kept with the run | `segments.RowIndex.rows_of` (0.7's 12); one rule's rows in any table stay `segments.rows_meeting`'s |
| A column's rows sorted by level, and kept for a later sitting | `cache.rows_by_level_of`, `cache.write_rows_by_level`, `cache.read_rows_by_level` (0.7's 12) |
| Each level's row count and its slice of the rows sorted by code | `cache.code_slices_of` (0.7's 12, moved from `segments`) |
| The rows that models trained on different rows are compared on, and why each other row is left out | `steps_explore_model_rows.comparison_rows_of` (0.7's 12) |
| What a search for each category of a Grouping column would cost | `run_plan._category_searches_artifact` (0.7's 12) |
| A run's searches as a tree of branches, from its log | `run_log.search_record.search_of` (0.7's 30) |
| Writing a branch, its steps and its set to the log | `steps_explore_run_log_search.log_branch`, `steps_explore_run_log_search.log_steps`, `steps_explore_run_log_search.log_set` (0.7's 30) |
| The feature a fit was made to check | `fit_numbers.feature_check_of`, `fit_numbers.checked_feature_of` (0.7's 30) |
| The transforms a person asks prepare for, as Proposals | `suite_transforms.asked_transform_proposals` (0.7's 06) |
| The counts, sums and measures of a model's predictions, of parts pooled, of two models paired, and of a set as it served | `raw_statistics.statistics_of`, `raw_statistics.pooled_statistics_of`, `raw_statistics.paired_statistics_of`, `raw_statistics.served_statistics_of` (0.7's 31) |
| What the log holds of a fit's statistics on a part | `steps_explore_model_statistics.fit_statistics_of` (0.7's 31) |
| A run's raw statistics and kept predictions, read back | `statistics.statistics_of`, `statistics.kept_predictions_of`, in `run_log` (0.7's 31) |
| Each category's Training and Validation rows, and why it has no search of its own | `branch.category_rows_and_support_of` (0.7's 13) |
| A branch's number or label, from its identifier | `branch.number_of_branch`, `branch.label_of_branch` (0.7's 13) |
| The column the Run file routes by, and why a column can't be | `run_plan.routing_column_of`, `run_plan.routing_refusal_of` (0.7's 13) |
| Whether each row is in a saved category | `steps_explore_model_replay.is_in_category` (0.7's 13) |
| The ranking loss of predictions already made, on some rows | `steps_explore_search_fits.loss_of_predictions` (0.7's 13) |
| Writing each Target's picks to the log | `steps_explore_run_log_search.log_picks` (moved by 0.7's 13) (0.7's 13) |
| Writing a split to the log | `steps_explore_run_log_search.log_split` (0.7's 13) |
| The raw statistics of a category's own fits, on its rows alone | `steps_explore_model_statistics.add_category_statistics` (0.7's 13 and 31) |
| What a flag of a number column is, at zero, its median or any cut, and as a model reads it | `features.number_flag_of`, `features.flag_read_of` (0.7's 08) |
| Where a number column is cut for its median flag, and whether a flag has enough rows a side | `features.median_cut_of`, `moves.has_both_sides` (0.7's 08) |
| Two or three flags that count only together, and the category they make | `features.flags_together_of`, `features.flag_cells_of` (0.7's 08) |
| What a flag says, in words, for the log and the Report | `features.flag_text_of` (0.7's 08) |
| What each Predictor alone leaves unsaid of a Target | `interactions.missed_by_each_alone_of` (0.7's 08) |
| Every flag a search offered, from its record | `moves.flags_made_by` (0.7's 08) |
| Adding flags to the rows a model reads, for the search, a Model card and a later step | `model_cards.with_flags` (0.7's 08) |
| Whether a Clean dataset's column is typed yes/no | `suite_transforms.is_yes_no_column` (0.7's 08) |
| Every model's measures, gains and signal recovered, from a run's log | `performance_log.log_of` (0.7's 45) |
| How much of a known truth a model caught | `performance_log.caught_of` (0.7's 45) |
| The share of the ceiling, from rows that repeat their Predictor values | `performance_log.ceilings_of` (0.7's 45) |
| Each row's squared miss, of a number or of chances | `raw_statistics.squared_misses_of` (0.7's 45) |

A new recurring task gets a row here and its function in the Toolbox, in the same change.
Before writing a helper, look here: "use the table's function" is a finding.

While a build runs, a ticket that adds a recurring task doesn't edit this table, which
several tickets would otherwise change at once: it writes the task's row, in this table's
form, under "Rows for the one-function table" in its own Comments, beside the function it adds.
The build's release check (0.2's 47, 0.3's 48, 0.4's 35) adds every such row here. Until then, a builder
looking for a task's function reads this table and those Comments
(`.scratch/<build>/issues/`); "use the function a ticket's Comments name" is a finding too.

### One way per recurring choice

Where the Toolbox makes the same choice again and again, there is one allowed way to make it,
so a reader learns it once. "Test" marks a row `tests/repo/test_one_way.py` holds, reading
the Toolbox's code (its docstrings left out), so the reviewer skips it; "Reviewer" marks a row
only a reader can judge. The HTML part has the rows for pages.

| Choice | The one way | Who holds it |
|---|---|---|
| Writing a record | `@dataclass(frozen=True, kw_only=True)`, imported as `from dataclasses import dataclass`. Frozen, so a record isn't changed after it is made; `kw_only`, so a field without a default may follow one with a default, and every record is built by name. | Test |
| A record or a dict | A record, as above. A plain `dict` only where JSON is read or written: a Run file's section, a saved checkpoint, an Artifact's JSON. | Reviewer |
| An error | `refusals.refuse(...)` for anything a person can fix, its message saying what to change; `raise ValueError(...)` only for a bug in the code, which no person's input can reach. No other `raise`, but the one `raise Refused` inside `refuse` and a bare `raise` that re-raises after cleaning up. | Test: `raise` only through `refuse` or `ValueError`. Reviewer: which of the two. |
| A number in text a person reads | The appropriate formatter in the one-function table above, for pages, captions, Proposals, refusal messages and Report sentences. | Reviewer |
| A path | `pathlib`. The Toolbox's own folder, the Study's folder names and the fixed file names (`run.json`, `lineage.json`, `packet`, `version.txt`) are written only in `paths.py`, and every other file uses its names. | Test: `__file__` and each name `paths.py` holds (but `RUN_PREFIX`, the word "run") as a whole string, only in `paths.py`. |
| A text file | `path.read_text(encoding="utf-8")` and `path.write_text(text, encoding="utf-8", newline="\n")`. | Reviewer |
| A JSON file | Written as `path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")`, read as `json.loads(path.read_text(encoding="utf-8"))`; never `json.dump` or `json.load` on an open file. JSON that isn't a file (a hash's input, JSON in a page's script) leaves out `indent`. | Reviewer |
| Building a string | An f-string. `.format()` only for a template filled in later, such as `notebooks.QUESTION`; no `%` formatting and no `+` joining text. | Reviewer |
| A random generator | `np.random.default_rng(seed)`, with a list `[seed, draw]` where one seed needs several streams; scikit-learn is given `random_state=seed`. Never numpy's global `np.random.*` functions. | Reviewer |
| A random draw in chunked work | Drawn by row or by Unit, never by chunk: the seed and the draws a row gets don't depend on which chunk holds it, so a different chunk size gives the same draws and the byte check passes. 0.5's 01 read every chunked reader (`read.raw_chunks` and `cleaning.cleaned_raw_chunks` and their callers) and every loop over a `*_CHUNK_ROWS` or a memory-sized slice; none draws by chunk: the samples are drawn once over all rows (`cache.stated_sample`), and the chunk loops only score, transform or sum what is already fitted. | Reviewer |
| Each row's Unit as a code | `intervals.unit_codes_of`; no private Unit-code maker beside it. | Reviewer |
| An Artifact id | `artifacts.artifact_id_of`; no f-string, `+` or `.format` starting `table:`, `graph:`, `test:` or `check:` anywhere else. A whole id written as one string, such as `"table:run-plan"`, builds nothing. | Test |

### No Python loop over rows

The Toolbox works on 1,000,000 rows, so no Python loop or list steps over them: a job done on
every row is a numpy or pandas operation. A loop over columns, models or pieces (a chunk of
streamed rows, a step's piece) is fine, as long as each pass inside it is a numpy or pandas
operation.

A test, `tests/repo/test_row_loops.py`, refuses these anywhere in the Toolbox:

- `.iterrows()`;
- `apply(axis=1)`;
- `applymap` and `DataFrame.map`;
- `np.vectorize` and `np.frompyfunc`;
- `Series.map` with a callable: a lambda, a function the file defines or imports, a method
  such as `str.strip`, a `partial` (with a dict or a Series, pandas looks each value up, not a Python call per row;
  a dict reached through an attribute is given a name first, since the test reads any
  attribute as a method);
- a comprehension or a `for` loop straight over a Series or a column, as the code's hints name
  them: a name hinted `pd.Series`, a column of a name hinted `pd.DataFrame` (`table["value"]`,
  `table[name]`), or a name set to such a column, alone, through `zip` or `enumerate`, or as
  its `.values`, `.array`, `.to_numpy()`, `.tolist()`, `.to_list()` or `.items()`;
- `.itertuples()`.

`page.py` and the two chart modules step over summary tables (a table's rows written into a
page, a mark drawn for each bin or pair), so `.itertuples()` and a loop over a column pass in
those three files alone.

What no test can see, the reviewer judges. Each of these is a finding:

- **A loop over a column the hints don't name.** A column of a table read back from an
  Artifact, a `groupby` group or a filtered table, and a Series a method returns
  (`.dropna()`, `.loc[...]`), are columns the test can't see: `[str(v) for v in
  rows["level"]]` is a row loop when the table is long. A summary table whose rows are a
  count (models, Segments, bins) may be stepped over, as a loop over that count is.

- **`.str` on every value.** A pandas `.str` method calls Python once per value. Work on the
  distinct values (or a Categorical's categories) and map the answer back.
- **A loop over distinct values that could be rows.** Levels, Units or keys look small, but a
  column of a million distinct values makes the loop a row loop.
- **`.tolist()` feeding a loop.** It turns an array back into one Python object per row.

A change that adds a loop over a count, or changes a hot path, adds a scaling test: doubling
the rows from 250,000 to 500,000, and doubling the count, each takes at most 2.5 times as long.
A loop over a count with no such test is a finding, as "Memory at size" says of its memory.
Choose evidence for the change using `tests/toolbox/performance.md`, beside the scaling tests.

### Layers

A test holds this rule, so the reviewer skips it. `tools/toolbox_registry.py`'s `LAYERS`
table puts each Toolbox file in a layer: L0 foundation, L1 storage and reading, L2 statistics,
L3 pages and graphs, L4 steps, L5 Workflow Reports, L6 running and the Study. A module imports its own layer or a lower one, never a higher one, and
no import makes a cycle. `tests/repo/test_toolbox_registry.py` holds both, with no list of known
breaks; a function two layers need lives in the lower one.

### Names

- A function that only returns a value is named for what it returns: `skew_of`,
  `proposal_text`, `quantiles_of`. One that acts (writes a file, refuses, changes what it
  is given) starts with a verb: `write_report`, `refuse`, `add_proposal`.
- A name says what its value is, with no word left to guess: not `_held`, `_said`, `_plain`,
  `_kept` or `_ran`, but what is held, said or kept.
- A prefix means one thing everywhere: `read_` reads a file; `check_` returns nothing and
  refuses on a failure; `is_` and `has_` return a bool.
- Public names keep theirs; renaming one is a ticket's decision ("No new public name without a
  ticket").

### Plain expressions

- `or` and `and` join bools. For a default where a value may be None or empty, write an `if`,
  not `value or default`. No test can tell a bool from a value, so this one is the reader's.
- A conditional expression a reader must stop to unpick is an `if`, even one the test passes.

### Reader readability

The Toolbox's user knows Python and pandas well, and statistics at Six Sigma Green Belt level.
Read every change as they would, on first contact: a docstring, a Proposal's wording, a refusal
message, a sentence a Report writes, a Workflow notebook's text. A change passes when they could
follow it without stopping to study it. An idea past Green Belt (VIF, Box–Cox λ, an adjustment
set) is named in plain words where it appears and explained in its Statistics guide entry,
which the text links.

A doc a person or Copilot follows step by step (a Copilot file, the README template, a
Workflow notebook's text cell, the Cleaning script template) is written to
`docs/agents/instruction-rules.md`: steps with a goal, an action and a transition, explicit
if/then decision rules, an output contract, more than one example, and a final self-check.

### Glossary words

Code, docstrings, refusal messages and Report sentences use the words in `CONTEXT.md`, and none
of the words it says to avoid. A new domain word is added to the glossary in the same change, or
not used.

### What ships names no planning record and no "work computer"

A person who gets `main` has none of this repo's planning records, so nothing the export puts
there (the Toolbox, the Statistics guide, the Copilot files, the README template, `CHANGES.md`,
`requirements.txt`) cites one: no ticket or build ticket, question id (Q57), `v1-<n>` id, gap or
reading of a map, ADR, wayfinder, whiteboard or build map. A decision's citation is deleted; where
the reason matters to the code, the reason itself is written in plain words. Another module is
named by its name, never by the ticket that wrote it. "The work computer" is written as the
plain thing meant: "your computer", "the computer you run the Toolbox on", or, for memory, "the
1 GB (2 GB at peak) the Toolbox is built to stay within". `tests/repo/test_no_planning_references.py`
and the export's `check_tree` find the words they can; the reviewer judges the rest, such as a
citation in other words ("as decided in round 3") or a gap's bare id ("(G3)"). Dev-only files
(`AGENTS.md`, `.scratch/`, `docs/agents/`, `tools/`, `tests/`, `.claude/`) keep their planning
words.

### No abstraction to study first

No class hierarchy, decorator, metaclass, registry or other machinery the user has to learn
before they can run a Workflow. A plain function with plain arguments wins over a cleverer
shape, and in code a user copies, even at the cost of some repetition ("Simple over short" says
where the Toolbox's insides share a function instead). Inside the Toolbox, machinery is allowed
only where an ADR in `docs/adr/` records why; a user never has to study it.

### Type hints

Every function hints each argument (but `self` and `cls`) and its return, `-> None` included:
in the Toolbox first, and in its tools, hooks and tests, and in the code a user reads and
copies. The hints are there to explain the code, so each one is true and as precise as the
code allows. No test or type checker holds them: the reviewer does.

- Modern built-ins: `list[str]`, `dict[str, int]`, `X | None`, never `Optional`, `List` or
  `Union`. A container names what it holds: `list[Predictor]`, not `list`.
- Plain types only: no TypeVar, Protocol, overload, Generic, ParamSpec or type alias, which are
  machinery to study first. `Callable`, `Iterator` and their like come from `collections.abc`.
- `*args` and `**kwargs` hint the type of one item: `*columns: str`.
- A function that never returns, such as a refusal, is `-> NoReturn`.
- `object` only where any value is fine, or for a value the user passed that a private helper
  then checks; after the check, the code hints the checked type.
- A public function hints what the user should pass, by its public name where it has one:
  `help()` shows the signature to the user.
- Code a user copies names only public names, imported from `eda_helper` itself, and has no
  `from __future__ import annotations`.
- An import used only by a hint goes under `if TYPE_CHECKING:` only to break an import cycle,
  with a comment saying so. Each Toolbox file imports only what `tools/toolbox_registry.py`
  allows it.

### Everything a Workflow takes in is a list

Everything a Workflow takes in is a list, even of one: Targets, Predictors, Nodes, datasets,
Segments. Code is written for the general case; one Target, one Node or one dataset is the
list-of-one case of it, never a branch of its own.

### Memory at size

The Toolbox is built to stay within 1 GB, and 2 GB at peak, at 1,000,000 rows by 40 columns. Rows are
not the only thing that grows: so do the counts a step loops over (Predictors, Targets, models,
Segments, Periods), and a cost that multiplies by one of them stays hidden in a test that grows
only the rows. Each of these is a finding:

- **A fixed row count for loading data.** Stream Raw data through `read.raw_chunks`, which
  sizes each chunk from sampled row width and available memory. When a chunk expands in
  memory, bound the working batch too. Size it from the estimated working bytes per row
  and a memory budget, as `predictions._prediction_chunks` does for encoded columns and
  outputs. Keep any algorithm-specific caps and make the budget or chunk size injectable
  where tests need to exercise different sizes. Check that chunk boundaries preserve row
  order and results within the method's numerical tolerance. For performance changes,
  report how work and peak memory grow with rows, width and any other relevant count.
  State the assumptions when projecting to larger inputs.
- **Many full-size items held at once.** A step that loops over pairs, models or Segments
  builds, uses and lets go of each before the next, keeping only what is small (counts,
  estimates, a table's rows). A list of every item's rows, built before any is used, is the
  pattern to look for.
- **A row-length array copied per item.** A column as long as the data is shared, never copied
  into each pair or model; a text key is shared as its integer codes (a pandas Categorical's
  `.codes`), never as strings. A key of about a million distinct strings is the worst case.
- **A fitted model that keeps its data.** What is kept of a fit is what is read later, such as
  its coefficients. A statsmodels results object holds its design and Target until
  `results.remove_data()` is called, once the fit's own tables are read.
- **A Report part drawn once per item with no bound.** A table or chart repeated for each
  Segment, Predictor or Period grows the page with that count. The page keeps a bound part (the
  every-row search's, the chosen models') and cites each item's full detail from its Data packet
  file, with a sentence saying where it is; "Nothing hidden", under "Reports are honest", still
  holds for what it lists.

What a test can hold: `tests/toolbox/test_memory_budget.py` runs each Workflow on a Study 40
columns wide and holds each step's peak under 1 GB and each run's under 2 GB. A Report's size
has no bound (the user, 2026-12-09). A change that adds a loop over one of those counts adds a
test that the step's peak stays nearly flat as the count grows, as `tests/toolbox/test_suite_tests.py` holds `grid_of` with 8
Predictors against 1. A loop over a count with no such test is a finding.

### Lineage

No step changes a Predictor without adding to its Lineage: the step, its reason, the Artifact
that is its evidence, and the Decision that accepted it. Leaving a Predictor as it was, where a
Proposal offered a change, is recorded too. A change that alters a Predictor and leaves its
Lineage short is a finding, however small the change.

### Every method has a Statistics guide entry

Each test, transform, model and measure the Toolbox can run has an entry in the Statistics
guide, and a Report section that uses it links to that entry. A change that adds a method adds
its entry in the same change; a change to what a method does (its assumptions, its effect size,
when it is proposed) changes its entry in the same change.

### No new public name without a ticket

The Toolbox's public names are decided in the tracker. A change that adds, removes or renames
one points at the ticket that decided it.

### Nothing reaches the network

A new entry in `ALLOWED`, in `tools/offline_policy.py`, gives its reason and has the user's OK,
asked for in the session or the ticket. A change that adds an entry without both fails review,
however local the site looks.

## The HTML part

### What a test holds here, and what the reviewer judges

A test holds these, so the reviewer skips them:

- **Colours and `style=` in the code:** `tests/repo/test_colours_and_styles.py` reads every
  Toolbox file and `tools/build_guide.py`, which builds the Statistics guide, and refuses,
  anywhere but the colour table (`text.COLOURS`, read as `page.COLOURS`): a hex colour, a colour function such as `rgb()`, or a colour
  name given to a colour property, attribute or keyword; a `style=` attribute; and a script's
  `element.style` for anything but `.left` and `.top`. It reads the code's string literals,
  docstrings and comments left out. `tools/claude_usage.py` is left out by name: it keeps its
  own palette for the dev-only usage report, which never ships.
- **Colours and `style=` in each built page:** `page.problems_in_page`, which the page tests
  run on the pages they build: each Workflow's Report, the Dashboard, the Study overview, the
  charts and the Statistics guide.
- **Offline:** `tools/offline_policy.py`'s `external_references`, run on the pages, and the
  offline policy's test and hook on the code.
- **The Dashboard's rule logic, written twice:** the parity tests in
  `tests/toolbox/test_dashboard.py` and `test_dashboard_graph_and_plan.py` hold the page's
  script to the Python it restates.
- **"Reports are honest"'s checks:** `tests/toolbox/report_checks.py`, as that section lists.
- **The page rows of "One way" marked "Test":** `tests/repo/test_one_way.py`, below.

The reviewer judges the rest of this part: one page module, text escaped, no build step, plain
words, the page rows marked "Reviewer", and what only a reader of a rendered Report sees.

### HTML pages

A Report, the Dashboard and every other page the Toolbox writes are written to the same
care as its Python.

- **One page module.** Each page is built by one page module in the Toolbox, from its colour
  tokens, its base CSS and each kind's CSS. A page adds its own CSS and script as pieces after
  the module's; a piece two pages need moves into the module, never copied into a second page.
- **Colours only through named tokens.** A colour is written once, in the colour table
  `text.COLOURS`, which `page` re-exports as `page.COLOURS`; CSS names it as `var(--name)`. A palette change is an edit to that
  table alone.
- **No inline `style=`.** A look is a class and a CSS rule. A script may set a position it
  works out, through `element.style.left` and `element.style.top` in px, and nothing else
  through `element.style`: never a colour, never a size.
- **Offline.** A page loads nothing from outside its own file: no font, script, stylesheet or
  image fetched. Data a page shows is embedded in it.
- **Text escaped.** Every text a page shows from the user's data or Run file goes through
  `html.escape`, or a JSON escape inside a `<script>`; a script escapes what it writes into
  markup.
- **No build step.** A script is plain JavaScript a browser runs as written: no library, no
  bundler, no framework, nothing to install. "Names" and "One function per recurring task"
  hold for it.
- **Plain words.** What a page says is as plain as the Python's messages, in the glossary's
  words.

### One way per recurring choice, in a page

The page rows of the one-way table, marked as the Python part's are.

| Choice | The one way | Who holds it |
|---|---|---|
| An HTML table | `page.data_table`, the one table builder; `<table` is written only in `page.py`. | Test |
| An element a script builds | One element builder, a script piece in `page.py` (the Dashboard's `make(tag, properties, children)` and `svgElement`, moved there by 0.2's build ticket 04), which every page's script uses; no `createElement` outside it. | Reviewer |
| The Dashboard's rule data | The field lists, limits and sentences the Dashboard restates from Python live in one JSON file, `eda_helper/rules.json`, read in Python only through `rules.py` and embedded in the Dashboard for its script. The rule logic stays written twice, in Python and in the script, held together by the parity tests. | Reviewer (the logic: the parity tests) |

### Reports are honest

Every Workflow publishes its Report through `report_publish.publish`. Use
`report_overview.render_overview` for the overview, `report_pages.render_topic` for Topic
pages, `report.py` for the plan, links, sections and notices, `report_results.py` for the
run's results, Lineage and Decisions, `report_statements.py` for Claims and Proposals, and
`report_figures.py` for figures and tables. Build from the steps' results and Artifacts
and compute only what the Report shows (v1-13, v1-18). What a test can hold,
`tests/toolbox/report_checks.py` holds on each Workflow's Report: every Citation opens a Data
packet file; every claim, figure, Artifact table and Test ledger row says its n; no banned
wording (`wording.banned_phrases_in`), the user's data names left out; bars and areas start on
their zero line; bars keep their values' proportions (a lie factor within 0.95 to 1.05); every
method links its Statistics guide entry; every Predictor the Report uses has its Lineage on the
page and is linked to it wherever the Report lists it. Flag any Report that bypasses
the shared publisher and its checks.

What only a reader can judge, the reviewer judges, reading a rendered Report as the Green Belt
reader would:

- **Plainness.** Each sentence says one thing in the glossary's words; an idea past Green Belt
  links its guide entry. A claim's text says what was found, in business units, before any
  standardized measure.
- **Overclaiming.** No claim says more than its estimate and interval do: no "clear",
  "strong" or "confirms" the numbers don't carry, no exploratory finding worded as a primary
  one, no model praised on the data it was chosen on, no causal reading outside effects'
  "If the drawn graph is right". A failed assumption is said where the claim is, and a claim
  where none hold is shown greyed with its reason, never dropped.
- **Honest captions.** A caption says what is drawn, how it was binned or sampled (n of N,
  the seed), and what was left out and why; a graph's title never states a finding its marks
  don't show.
- **Nothing hidden.** What every Report shows (rows dropped, every Decision, every sample,
  the Confirmation part's openings, run times, versions, the Test ledger) is never trimmed
  for length; a long part is collapsed, not cut.
