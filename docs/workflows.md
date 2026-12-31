# Workflows

The Workflows, drawn from `eda_helper/workflows.py`, where each is defined once: what it
starts from, its end goal, and its steps in order. **To change this page, change
`workflows.py` and run the line below**, from the repo's top folder, which writes the page
again. A test holds the page to what `workflows.py` draws.

```
.venv/Scripts/python -c "from pathlib import Path; from eda_helper.workflows import overview_text; Path('docs/workflows.md').write_text(overview_text(), encoding='utf-8', newline='\n')"
```

- Open the run's `overview.html` for the Report. The Study's `overview.html` lists runs.
  Read warnings before following a question to its Topic and the Citations to its evidence.
  Choose the analysis in `analysis`, pages in `report.topics` and published Topics to share
  in `report.export_topics`. Export with `run.export_topics("review-copy")` and check the
  notes and linked evidence before sharing the whole folder.
- Each step is a plain function in its Workflow's `steps_<workflow>.py` (each of explore's in
  its own `steps_explore_<step>.py`), and the last, which writes the Report, is in
  `report_<workflow>.py`. A step takes what it reads (columns, the Run file sections in its
  row, which `eda_helper/run_file.py` defines, and the results of the steps before it) and
  returns its results; it writes nothing, and the runner writes what it returns. A row that
  names one key of a section, such as `suite.add`, reads that key alone, so a change to the
  rest of the section doesn't run the step again.
- A step marked ◆, drawn as a diamond, is a **Decision**: it makes Proposals, and the run waits
  for a Decision on each before the next step runs.
- explore, effects and periods start with the **Run plan**, a Decision, so none of their suite
  runs before it is decided. describe needs no Target and has no Run plan.
- A Workflow always runs its full list of steps. The Objective frames the results, primary or
  exploratory, and never switches a step off.

## prepare

Starts from:

- Raw data: CSV files, or zips of them, every value a string
- a Cleaning script for each Raw data source that needs one

End goal: a Clean dataset, with the record of every Decision that made it, and its Report.

```mermaid
flowchart TD
    m0(["Raw data: CSV files, or zips of them, every value a string"])
    m1(["a Cleaning script for each Raw data source that needs one"])
    s1["1. Read each Raw data source as strings and profile it"]
    s2["2. Run each Raw data source's Cleaning script"]
    s3{"3. Propose each column's type"}
    s4{"4. Propose a #quot;was missing#quot; column beside a column with gaps, columns to drop, an identifier as the Unit key, and a column of many levels as a Grouping column, with the levels models keep"}
    s5{"5. Check each data quality rule on every row, and propose removing duplicate rows and the rows that repeat a Unit key"}
    s6{"6. Show each number column's shape (its skew), and propose the new columns made from dates and combinations, never reading a Target"}
    s7{"7. Propose the Split into the Training, Validation and Confirmation parts"}
    s8["8. Export the Clean dataset"]
    s9["9. Write the Report"]
    goal(["a Clean dataset, with the record of every Decision that made it, and its Report"])
    m0 --> s1
    m1 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s7
    s7 --> s8
    s8 --> s9
    s9 --> goal
```

| # | Step | Function | Reads from the Run file | Decision |
|---|---|---|---|---|
| 1 | Read each Raw data source as strings and profile it | `steps_prepare.raw_data_profile` | inputs |  |
| 2 | Run each Raw data source's Cleaning script | `steps_prepare.cleaning_scripts` | inputs, cleaning_scripts |  |
| 3 | Propose each column's type | `steps_prepare.type_proposals` | columns | ◆ |
| 4 | Propose a "was missing" column beside a column with gaps, columns to drop, an identifier as the Unit key, and a column of many levels as a Grouping column, with the levels models keep | `steps_prepare.column_proposals` | decisions | ◆ |
| 5 | Check each data quality rule on every row, and propose removing duplicate rows and the rows that repeat a Unit key | `steps_prepare.data_quality` | quality_rules, decisions | ◆ |
| 6 | Show each number column's shape (its skew), and propose the new columns made from dates and combinations, never reading a Target | `steps_prepare.transform_proposals` | objective.confidence, combinations, decisions | ◆ |
| 7 | Propose the Split into the Training, Validation and Confirmation parts | `steps_prepare.split_proposal` | columns, split, decisions | ◆ |
| 8 | Export the Clean dataset | `steps_prepare.clean_dataset_export` | columns, split, decisions |  |
| 9 | Write the Report | `report_prepare.prepare_report` | inputs, compare_with, decisions |  |

## explore

Starts from:

- a Clean dataset
- an Objective: its question, its Targets each with the Predictors offered for it, and any declared hypotheses

End goal: what relates to each Target, and where the models of each Target predict worse, in a Report.

The diagram shows the default Run file setting `analysis.explore = "full"`. For EDA alone, set `analysis.explore = "eda"`. Explore uses eligible Training rows, skips the unusual rows and drift step and writes the Report after measuring Predictor overlap. It skips pruning, predictive models and Confirmation.

"Find unusual rows and measure drift" fits an unusual-row scorer on Training, compares Predictor distributions across the Split and across years, and checks whether a model can tell the parts apart from their Predictors. The Predictor-only comparison does not count as an opening of the Confirmation part.

The models step adds date parts for configured dates, missing indicators and levels, Training category frequencies, and Training counts for named Grouping columns. In the Run file, use `columns.features.date_pairs` for days between dates, `columns.features.holidays` for a holiday file, or `columns.features.lags` for the previous value and rolling windows. For an optional change such as clipping, bins or target encoding, read the Proposal's evidence and accept it to include the feature. Each fitted model's Report section links its Predictors to Lineage and fitted settings.

Where a finished run goes on from after you change one of these Run file keys:

- `suite.search`, `suite.rounds`, `suite.budget`, `suite.interaction_models`, `suite.only`, `suite.fit_weights`, `suite.routing`: After a change here in a finished explore run, the Run plan is made again and the run goes on from the models step, keeping the steps between.
- `suite.add`: After a change here in a finished explore run, the Run plan is made again and the run goes on from the models step, keeping the steps between. For a control chart (or its run rules) or a capability study, it goes on from the distributions step. For mahalanobis, it goes on from the unusual rows and drift step. For a test, it goes on from the predictors against targets step.

If the new Run plan changes a Proposal you decided on, the run waits for your Decision again. The steps between are not kept where the changed Proposal is to leave out a Predictor: every step after the Run plan then runs again.

```mermaid
flowchart TD
    m0(["a Clean dataset"])
    m1(["an Objective: its question, its Targets each with the Predictors offered for it, and any declared hypotheses"])
    s1{"1. Propose the Run plan: what the run will make for each Target, Grouping column and Period, with a check of each column's use, for your Decision before any of it runs"}
    s2["2. Read the Clean dataset and the Objective"]
    s3["3. Show each Predictor's whole distribution, with fits before and after its transform"]
    s4["4. Find unusual rows and measure drift"]
    s5["5. Test each Predictor against each Target, with its effect size"]
    s6{"6. Measure how much the Predictors overlap (collinearity), and propose which to prune by their variance inflation factor (VIF)"}
    s7{"7. Fit the models on every Predictor offered and on those kept after pruning, scored on the Validation part, and propose models beyond those always run (such as the Gamma model or log-OLS) where the model checks find a reason"}
    s8["8. Find Segments and compare the top five models in each Validation ranking, or all if fewer. With at least two models, look for Leads where each of these models misses by measurably more than it does overall"]
    s9["9. Score the best models, chosen on the Validation part, once on the Confirmation part"]
    s10["10. Write the Report"]
    goal(["what relates to each Target, and where the models of each Target predict worse, in a Report"])
    m0 --> s1
    m1 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s7
    s7 --> s8
    s8 --> s9
    s9 --> s10
    s10 --> goal
```

| # | Step | Function | Reads from the Run file | Decision |
|---|---|---|---|---|
| 1 | Propose the Run plan: what the run will make for each Target, Grouping column and Period, with a check of each column's use, for your Decision before any of it runs | `steps_explore_run_plan.run_plan_proposal` | objective.question, objective.targets, objective.hypotheses, objective.confidence, objective.notes, inputs, columns.grouping_columns, columns.period_columns, columns.kinds, links, split.unit_key, effects.outcome_time_column, columns.features, columns.known_times, suite.search, suite.rounds, suite.budget, suite.interaction_models, suite.add, suite.only, suite.fit_weights, suite.routing | ◆ |
| 2 | Read the Clean dataset and the Objective | `steps_explore_dataset.clean_dataset_and_objective` | objective.question, objective.targets, objective.hypotheses, objective.confidence, objective.notes, inputs, links, split.unit_key, effects.outcome_time_column, decisions.leave_out: |  |
| 3 | Show each Predictor's whole distribution, with fits before and after its transform | `steps_explore_distributions.distributions` | objective.question, objective.targets, objective.hypotheses, objective.confidence, objective.notes, suite.add |  |
| 4 | Find unusual rows and measure drift | `steps_explore_drift.unusual_rows_and_drift` | objective.confidence, objective.targets, inputs, suite.add |  |
| 5 | Test each Predictor against each Target, with its effect size | `steps_explore_grid.predictors_against_targets` | objective.question, objective.targets, objective.hypotheses, objective.confidence, objective.notes, suite.add |  |
| 6 | Measure how much the Predictors overlap (collinearity), and propose which to prune by their variance inflation factor (VIF) | `steps_explore_pruning.collinearity_and_pruning` | objective.question, objective.targets, objective.hypotheses, objective.confidence, objective.notes | ◆ |
| 7 | Fit the models on every Predictor offered and on those kept after pruning, scored on the Validation part, and propose models beyond those always run (such as the Gamma model or log-OLS) where the model checks find a reason | `steps_explore_models.models` | objective, columns.fills, columns.features, columns.locations, columns.grouping_columns, columns.period_columns, effects.outcome_time_column, suite.add, suite.only, suite.settings, suite.leaderboard, suite.search, suite.rounds, suite.pin, suite.budget, suite.fit_weights, suite.interactions, suite.interaction_models, suite.coverage, suite.routing, combinations, decisions | ◆ |
| 8 | Find Segments and compare the top five models in each Validation ranking, or all if fewer. With at least two models, look for Leads where each of these models misses by measurably more than it does overall | `steps_explore_segments.segments_and_leads` | objective, columns |  |
| 9 | Score the best models, chosen on the Validation part, once on the Confirmation part | `steps_explore_confirmation.confirmation` | objective |  |
| 10 | Write the Report | `report_explore.explore_report` | objective, inputs, suite, graphs, compare_with, decisions, analysis.compare_preparation |  |

## effects

Starts from:

- one or more Causal graphs, each named by its version
- the Clean dataset attached to each Node it measures
- an Objective naming the Target at the last Node

End goal: how each Node affects the Target under each graph, in a Report.

```mermaid
flowchart TD
    m0(["one or more Causal graphs, each named by its version"])
    m1(["the Clean dataset attached to each Node it measures"])
    m2(["an Objective naming the Target at the last Node"])
    s1{"1. Propose the Run plan: what the run will make for each Target, Grouping column and Period, with a check of each column's use, for your Decision before any of it runs"}
    s2["2. Read the Causal graphs and their datasets, built into one row per Unit"]
    s3["3. Compare each graph with the data: time order, Unit keys, coverage, and whether the pairs it leaves unjoined are unrelated once others are held fixed"]
    s4["4. Search the data for a graph, proposed as the next Causal graph version for a later run"]
    s5["5. Find what each Node's effect must be adjusted for (its adjustment set), or why it can't be estimated"]
    s6["6. If the drawn graph is right, estimate how much each Node changes the Target in total, directly and through the Nodes after it: one model per Node"]
    s7["7. Measure how strong something unmeasured would have to be to explain each estimate away (its E-value or robustness value)"]
    s8["8. Re-check each Node's estimate on the Confirmation part"]
    s9["9. Write the Report"]
    goal(["how each Node affects the Target under each graph, in a Report"])
    m0 --> s1
    m1 --> s1
    m2 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s7
    s7 --> s8
    s8 --> s9
    s9 --> goal
```

| # | Step | Function | Reads from the Run file | Decision |
|---|---|---|---|---|
| 1 | Propose the Run plan: what the run will make for each Target, Grouping column and Period, with a check of each column's use, for your Decision before any of it runs | `steps_effects.run_plan_proposal` | objective.question, objective.targets, objective.hypotheses, objective.confidence, objective.notes, inputs, columns.grouping_columns, columns.period_columns, columns.kinds, columns.known_times, effects.outcome_time_column | ◆ |
| 2 | Read the Causal graphs and their datasets, built into one row per Unit | `steps_effects.graphs_and_units` | objective, inputs, links, columns.fills, effects.outcome_time_column, effects.follow_up_days, effects.keyless_lag_days, effects.search_time_limit_minutes, effects.notes |  |
| 3 | Compare each graph with the data: time order, Unit keys, coverage, and whether the pairs it leaves unjoined are unrelated once others are held fixed | `steps_effects.graph_checks` | objective.confidence, effects.outcome_time_column, effects.follow_up_days, effects.keyless_lag_days, effects.search_time_limit_minutes, effects.notes |  |
| 4 | Search the data for a graph, proposed as the next Causal graph version for a later run | `steps_effects.graph_search` | objective.confidence, effects.outcome_time_column, effects.follow_up_days, effects.keyless_lag_days, effects.search_time_limit_minutes, effects.notes |  |
| 5 | Find what each Node's effect must be adjusted for (its adjustment set), or why it can't be estimated | `steps_effects.adjustment_sets` | objective |  |
| 6 | If the drawn graph is right, estimate how much each Node changes the Target in total, directly and through the Nodes after it: one model per Node | `steps_effects.node_effects` | objective, effects |  |
| 7 | Measure how strong something unmeasured would have to be to explain each estimate away (its E-value or robustness value) | `steps_effects.robustness` | objective.confidence |  |
| 8 | Re-check each Node's estimate on the Confirmation part | `steps_effects.confirmation` | objective |  |
| 9 | Write the Report | `report_effects.effects_report` | objective, inputs, effects.what_if, graphs, compare_with, decisions |  |

## periods

Starts from:

- a dated Clean dataset
- an Objective: its Targets each with the Predictors offered for it

End goal: Periods found in the Predictors and tested against shuffled weeks or on held-out time, in a Report, and a Period column for later runs.

```mermaid
flowchart TD
    m0(["a dated Clean dataset"])
    m1(["an Objective: its Targets each with the Predictors offered for it"])
    s1{"1. Propose the Run plan: what the run will make for each Target, Grouping column and Period, with a check of each column's use, for your Decision before any of it runs"}
    s2["2. Read a dated Clean dataset"]
    s3["3. Measure how far apart the Predictors' distributions are, week by week (day by day when the Run file asks)"]
    s4["4. Find Periods: one-off spans along the timeline, spans that recur from year to year, and day-of-week patterns"]
    s5["5. Test the Periods: the timeline's against shuffled weeks, recurring Periods on a held-out year, day-of-week groups on later weeks"]
    s6{"6. Propose a Period column, written as a Derived set for later runs"}
    s7["7. Write the Report"]
    goal(["Periods found in the Predictors and tested against shuffled weeks or on held-out time, in a Report, and a Period column for later runs"])
    m0 --> s1
    m1 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s7
    s7 --> goal
```

| # | Step | Function | Reads from the Run file | Decision |
|---|---|---|---|---|
| 1 | Propose the Run plan: what the run will make for each Target, Grouping column and Period, with a check of each column's use, for your Decision before any of it runs | `steps_periods.run_plan_proposal` | objective.question, objective.targets, objective.hypotheses, objective.confidence, objective.notes, inputs, columns.grouping_columns, columns.period_columns, columns.kinds | ◆ |
| 2 | Read a dated Clean dataset | `steps_periods.dated_clean_dataset` | objective, inputs, columns |  |
| 3 | Measure how far apart the Predictors' distributions are, week by week (day by day when the Run file asks) | `steps_periods.weekly_distances` | objective, periods |  |
| 4 | Find Periods: one-off spans along the timeline, spans that recur from year to year, and day-of-week patterns | `steps_periods.found_periods` | objective.confidence, periods |  |
| 5 | Test the Periods: the timeline's against shuffled weeks, recurring Periods on a held-out year, day-of-week groups on later weeks | `steps_periods.held_out_tests` | objective.confidence, periods |  |
| 6 | Propose a Period column, written as a Derived set for later runs | `steps_periods.period_column_proposal` | objective.confidence, decisions | ◆ |
| 7 | Write the Report | `report_periods.periods_report` | objective, inputs, graphs, compare_with, decisions |  |

## describe

Starts from:

- a Clean dataset, with no Target needed

End goal: each column's shape and how the columns relate to each other, in a Report.

By default, Describe finds unusual rows on eligible Training rows only and skips drift. To measure drift, set `analysis.describe = "whole_population"` in the Run file. This includes eligible Validation and Confirmation rows throughout Describe.

```mermaid
flowchart TD
    m0(["a Clean dataset, with no Target needed"])
    s1["1. Show each column's whole distribution, with the family of distributions that fits it best"]
    s2["2. Profile where values are missing: how many in each column, and which columns go missing together"]
    s3["3. Measure how strongly each pair of columns is associated, ranked by effect size, the strongest with intervals"]
    s4["4. Find clusters of columns that overlap (collinearity), with each column's variance inflation factor (VIF)"]
    s5["5. Find groups of rows alike, each described by how it differs from the rest"]
    s6["6. Find unusual rows and measure drift"]
    s7["7. Chart each column week by week (control charts), when the data has a date"]
    s8["8. Write the Report"]
    goal(["each column's shape and how the columns relate to each other, in a Report"])
    m0 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5
    s5 --> s6
    s6 --> s7
    s7 --> s8
    s8 --> goal
```

| # | Step | Function | Reads from the Run file | Decision |
|---|---|---|---|---|
| 1 | Show each column's whole distribution, with the family of distributions that fits it best | `steps_describe.distributions` | objective.confidence, inputs |  |
| 2 | Profile where values are missing: how many in each column, and which columns go missing together | `steps_describe.missingness` | nothing |  |
| 3 | Measure how strongly each pair of columns is associated, ranked by effect size, the strongest with intervals | `steps_describe.associations` | objective.confidence, columns.fills, inputs |  |
| 4 | Find clusters of columns that overlap (collinearity), with each column's variance inflation factor (VIF) | `steps_describe.collinearity` | columns.fills, inputs |  |
| 5 | Find groups of rows alike, each described by how it differs from the rest | `steps_describe.row_groups` | objective.confidence, columns.grouping_columns, inputs |  |
| 6 | Find unusual rows and measure drift | `steps_describe.unusual_rows_and_drift` | objective.confidence, inputs, suite.add |  |
| 7 | Chart each column week by week (control charts), when the data has a date | `steps_describe.weekly_charts` | objective.confidence, columns.period_columns, inputs, suite.add |  |
| 8 | Write the Report | `report_describe.describe_report` | objective, inputs, graphs, compare_with, analysis.compare_preparation |  |

## experiment

Starts from:

- a Clean dataset of a planned experiment
- the experiment's Factors and its design, in the Run file's experiment section

End goal: how much each Factor changes each Target, with the experiment's checks, in a Report.

```mermaid
flowchart TD
    m0(["a Clean dataset of a planned experiment"])
    m1(["the experiment's Factors and its design, in the Run file's experiment section"])
    s1["1. Read the Clean dataset, every row of it, and the experiment's design"]
    s2["2. Run the experiment's checks first: the sample ratio against the plan and each Factor's groups' balance before treatment"]
    s3["3. Read each Factor's effects, Target by Target, with the ANOVA: each declared hypothesis tested once, adjusted by Holm's method, the rest exploratory"]
    s4["4. Compare each Factor's levels with the best level, each level's spread adjusted by the other Factors"]
    s5["5. Write the Report"]
    goal(["how much each Factor changes each Target, with the experiment's checks, in a Report"])
    m0 --> s1
    m1 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> s5
    s5 --> goal
```

| # | Step | Function | Reads from the Run file | Decision |
|---|---|---|---|---|
| 1 | Read the Clean dataset, every row of it, and the experiment's design | `steps_experiment.experiment_design` | inputs, experiment |  |
| 2 | Run the experiment's checks first: the sample ratio against the plan and each Factor's groups' balance before treatment | `steps_experiment.experiment_checks` | inputs, experiment |  |
| 3 | Read each Factor's effects, Target by Target, with the ANOVA: each declared hypothesis tested once, adjusted by Holm's method, the rest exploratory | `steps_experiment.experiment_effects` | objective.targets, objective.hypotheses, objective.confidence, inputs, experiment |  |
| 4 | Compare each Factor's levels with the best level, each level's spread adjusted by the other Factors | `steps_experiment.best_levels` | objective.targets, objective.hypotheses, objective.confidence, inputs, experiment |  |
| 5 | Write the Report | `report_experiment.experiment_report` | objective, inputs, experiment, compare_with, decisions |  |

## forecast

Starts from:

- a dated Clean dataset
- the measures to forecast, in the Run file's forecast section

End goal: each measure's forecast for the weeks ahead, with its intervals, in a Report.

```mermaid
flowchart TD
    m0(["a dated Clean dataset"])
    m1(["the measures to forecast, in the Run file's forecast section"])
    s1["1. Read the dated Clean dataset and the measures to forecast"]
    s2["2. Build each measure's weekly series, one for each level of the Grouping column, and cut its weeks into Training, Validation and Confirmation (the forecast's own Split)"]
    s3["3. Compare the methods on the Validation weeks, score the kept one once on the Confirmation weeks, and forecast it forward with its intervals"]
    s4["4. Write the Report"]
    goal(["each measure's forecast for the weeks ahead, with its intervals, in a Report"])
    m0 --> s1
    m1 --> s1
    s1 --> s2
    s2 --> s3
    s3 --> s4
    s4 --> goal
```

| # | Step | Function | Reads from the Run file | Decision |
|---|---|---|---|---|
| 1 | Read the dated Clean dataset and the measures to forecast | `steps_forecast.dated_clean_dataset` | inputs, forecast |  |
| 2 | Build each measure's weekly series, one for each level of the Grouping column, and cut its weeks into Training, Validation and Confirmation (the forecast's own Split) | `steps_forecast.weekly_series` | inputs, forecast |  |
| 3 | Compare the methods on the Validation weeks, score the kept one once on the Confirmation weeks, and forecast it forward with its intervals | `steps_forecast.forecasts` | forecast |  |
| 4 | Write the Report | `report_forecast.forecast_report` | objective, inputs, forecast, compare_with, decisions |  |
