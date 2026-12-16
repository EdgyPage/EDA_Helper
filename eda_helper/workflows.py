"""The one place the Workflows are defined (prepare, explore, effects, periods, describe,
experiment and forecast), and the overview drawn from them, `docs/workflows.md`.

Each Workflow says what it starts from, its end goal, and its steps in order. Each step is one
row of its Workflow's table: the plain function that does it, in the Workflow's
`steps_<workflow>.py` (each of explore's in its own `steps_explore_<step>.py`); its title,
as the Report and the Workflow notebook show it; the Run file sections it reads, each
whole, as the one key it reads, such as `suite.add`, or as the keys starting with a prefix
ending in a colon, such as `decisions.leave_out:`; and whether it is a Decision (◆ on the
overview): a step whose Proposals the run waits on, so no later step runs until each has a
Decision. After the last step, the Workflow's Report function, in `report_<workflow>.py`,
writes the Report.

A Workflow always runs its full list: nothing here switches a step off, and the Objective
only frames the results. explore, effects and periods start with the Run plan, a Decision, so
none of their suite runs before it is decided. explore's models step is a Decision too, so its
model Proposals are answered before Segments are found and the Confirmation part is scored: a
model added after that would score the Confirmation part a second time. effects checks each
drawn graph and searches the data for one on every run; the searched graph is a Proposal of the
next Causal graph version, for a later run, so this run doesn't wait on it. describe needs
no Target and no Run plan: it describes each column and how the columns relate. experiment
and forecast each read their own Run file section, which no other Workflow reads. experiment
reads every row of one Clean dataset, since its Factors were assigned at random, and cuts no
Split; it runs its checks before it reads any effect. forecast reads every row of one dated
Clean dataset and cuts its own Split from the weeks.

A step reads a key rather than its whole section where a change to the rest of the section
must not run it again: explore reads the models' choices (`suite.only`, `suite.settings`,
`suite.leaderboard`) and `columns.fills` from its models step on, so a change to them keeps
every step before. explore reads the Decisions on its Run plan's `leave_out:` Proposals
(`decisions.leave_out:`) from its second step on, so a Predictor left out is never read, and a
later Decision, such as on pruning, keeps every step before it. Graph requests (`graphs`) and
`compare_with` are read by no step, only by the Report (every Workflow's Report can compare
with an earlier run of its Workflow; prepare draws no Graph requests), and every step that
judges an interval or a test reads the confidence level, `objective.confidence`.
`run_file_sections` gives a step what its reads name.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import NoReturn

from . import (
    report_describe,
    report_effects,
    report_experiment,
    report_explore,
    report_forecast,
    report_periods,
    report_prepare,
    steps_describe,
    steps_effects,
    steps_experiment,
    steps_explore_confirmation,
    steps_explore_dataset,
    steps_explore_distributions,
    steps_explore_drift,
    steps_explore_grid,
    steps_explore_models,
    steps_explore_pruning,
    steps_explore_run_plan,
    steps_explore_segments,
    steps_forecast,
    steps_periods,
    steps_prepare,
)
from .records import StepInputs, StepResult
from .refusals import refuse
from .report import ReportPage, ReportPlan
from .report_topics import Contribution
from .run_file import RUN_FOLDER_PATTERN as RUN_FOLDER_PATTERN
from .run_file import RunFolder as RunFolder
from .run_file import eda_only
from .run_file import runs_of as runs_of


@dataclass(frozen=True, kw_only=True)
class Step:
    """One step of a Workflow: the function that does it, its title as the Report and the
    Workflow notebook show it, the Run file sections it reads, each by its name or as one of
    its keys (`section.key`), and whether it is a Decision, whose Proposals the run waits on
    before the next step runs. A rejected Decision whose id begins with a prefix in
    `reuse_on_rejection` leaves this step's computed inputs as they were. A step with
    `per_target=False` reads the whole Objective together."""

    function: Callable[[StepInputs], StepResult]
    title: str
    reads: tuple[str, ...]
    decision: bool = False
    per_target: bool = True
    reuse_on_rejection: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class Workflow:
    """A Workflow: its name, what it starts from, its end goal, its steps in order, and the
    function that writes its Report after the last step (its page and the graphs it drew,
    which the runner writes into the Data packet), with the Run file sections the Report
    reads."""

    name: str
    start_materials: tuple[str, ...]
    end_goal: str
    steps: tuple[Step, ...]
    report: Callable[[StepInputs], ReportPage | ReportPlan]
    report_reads: tuple[str, ...]
    topics: tuple[Contribution, ...] = ()
    # Set when the Workflow switches to ReportPlan. Remove after the last migration.
    publishes_overview: bool = False


# The title of every Workflow's last step, the one that writes its Report.
REPORT_TITLE = "Write the Report"

# The first step of explore, effects and periods: each Workflow's own function, with the same
# title.
RUN_PLAN_TITLE = ("Propose the Run plan: what the run will make for each Target, Grouping "
                  "column and Period, with a check of each column's use, for your Decision "
                  "before any of it runs")
# What the Run plan reads: the Objective, the inputs and the columns' roles, never the fills,
# which only a step that fits on the data reads.
OBJECTIVE_READS = ("objective.question", "objective.targets", "objective.hypotheses",
                   "objective.confidence", "objective.notes")
RUN_PLAN_READS = (*OBJECTIVE_READS, "inputs", "columns.grouping_columns",
                  "columns.period_columns", "columns.kinds")
EFFECTS_READS = ("effects.outcome_time_column", "effects.follow_up_days",
                 "effects.keyless_lag_days", "effects.search_time_limit_minutes",
                 "effects.notes")
UNUSUAL_ROWS_AND_DRIFT_TITLE = "Find unusual rows and measure drift"
UNUSUAL_ROWS_AND_DRIFT_NOTE = (
    f'"{UNUSUAL_ROWS_AND_DRIFT_TITLE}" fits an unusual-row scorer on Training, compares '
    "Predictor distributions across the Split and across years, and checks whether a model "
    "can tell the parts apart from their Predictors. The Predictor-only comparison does "
    "not count as an opening of the Confirmation part.")
EXPLORE_FEATURES_NOTE = (
    "The models step adds date parts for configured dates, missing indicators and levels, "
    "Training category frequencies, and Training counts for named Grouping columns. In the "
    "Run file, use `columns.features.date_pairs` for days between dates, "
    "`columns.features.holidays` for a holiday file, or `columns.features.lags` for the "
    "previous value and rolling windows. For an optional change such as clipping, bins or "
    "target encoding, read the Proposal's evidence and accept it to include the feature. "
    "Each fitted model's Report section links its Predictors to Lineage and fitted settings.")


def _has_declared_hypotheses(run_file: dict[str, object]) -> bool:
    return bool(run_file["objective"]["hypotheses"])


PREPARE = Workflow(
    publishes_overview=True,
    name="prepare",
    start_materials=("Raw data: CSV files, or zips of them, every value a string",
                     "a Cleaning script for each Raw data source that needs one"),
    end_goal="a Clean dataset, with the record of every Decision that made it, and its Report",
    steps=(
        Step(function=steps_prepare.raw_data_profile,
             title="Read each Raw data source as strings and profile it",
             reads=("inputs",)),
        Step(function=steps_prepare.cleaning_scripts,
             title="Run each Raw data source's Cleaning script",
             reads=("inputs", "cleaning_scripts")),
        Step(function=steps_prepare.type_proposals,
             title="Propose each column's type",
             reads=("columns",), decision=True),
        Step(function=steps_prepare.column_proposals,
             title='Propose which values mean missing, a "was missing" column beside a '
                   "column with gaps, columns to drop, and which columns are constant or "
                   "identifiers",
             reads=("decisions",), decision=True),
        Step(function=steps_prepare.data_quality,
             title="Check each data quality rule on every row, and propose removing duplicate "
                   "rows and the rows that repeat a Unit key",
             reads=("quality_rules", "decisions"), decision=True),
        Step(function=steps_prepare.transform_proposals,
             title="Propose transforms, each a new column beside its raw one, judged on "
                   "each column's own shape (its skew), never on a Target",
             reads=("objective.confidence", "combinations", "decisions"), decision=True),
        Step(function=steps_prepare.split_proposal,
             title="Propose the Split into the Training, Validation and Confirmation parts",
             reads=("columns", "split", "decisions"), decision=True),
        Step(function=steps_prepare.clean_dataset_export,
             title="Export the Clean dataset",
             reads=("columns", "split", "decisions")),
    ),
    report=report_prepare.prepare_report,
    topics=(
        Contribution(key="data_quality", renderer=report_prepare.data_quality,
                     required=("data_quality",),
                     optional=("raw_data_profile",)),
        Contribution(key="data_preparation", renderer=report_prepare.data_preparation,
                     uses_links=True,
                     required=("column_proposals", "cleaning_scripts"),
                     optional=("type_proposals", "transform_proposals")),
        Contribution(key="population_and_sampling",
                     renderer=report_prepare.population_and_sampling,
                     required=("split_proposal",),
                     optional=("clean_dataset_export",)),
        Contribution(key="preparation_impact", renderer=report_prepare.preparation_impact,
                     uses_links=True,
                     required=("raw_data_profile", "clean_dataset_export"),
                     optional=("cleaning_scripts",)),
    ),
    report_reads=("inputs", "compare_with", "decisions"),
)

EXPLORE = Workflow(
    publishes_overview=True,
    name="explore",
    start_materials=("a Clean dataset",
                     "an Objective: its question, its Targets each with the Predictors offered "
                     "for it, and any declared hypotheses"),
    end_goal="what relates to each Target, and where the models of each Target predict "
             "worse, in a Report",
    steps=(
        Step(function=steps_explore_run_plan.run_plan_proposal,
             title=RUN_PLAN_TITLE,
             reads=(*RUN_PLAN_READS, "columns.features", "suite.search", "suite.budget",
                    "suite.interaction_models"),
             decision=True),
        Step(function=steps_explore_dataset.clean_dataset_and_objective,
             title="Read the Clean dataset and the Objective",
             reads=(*OBJECTIVE_READS, "inputs", "decisions.leave_out:"), per_target=False),
        Step(function=steps_explore_distributions.distributions,
             title="Show each Predictor's whole distribution, with fits before and after its "
                   "transform",
             reads=(*OBJECTIVE_READS, "suite.add")),
        Step(function=steps_explore_drift.unusual_rows_and_drift,
             title=UNUSUAL_ROWS_AND_DRIFT_TITLE,
             reads=("objective.confidence", "objective.targets", "inputs", "suite.add"),
             per_target=False),
        Step(function=steps_explore_grid.predictors_against_targets,
             title="Test each Predictor against each Target, with its effect size",
             reads=(*OBJECTIVE_READS, "suite.add")),
        Step(function=steps_explore_pruning.collinearity_and_pruning,
             title="Measure how much the Predictors overlap (collinearity), and propose which "
                   "to prune by their variance inflation factor (VIF)",
             reads=OBJECTIVE_READS, decision=True),
        Step(function=steps_explore_models.models,
             title="Fit the models on every Predictor offered and on those kept after pruning, "
                   "scored on the Validation part, and propose models beyond those always run "
                   "(such as the Gamma model or log-OLS) where the model checks find a reason",
             reads=("objective", "columns.fills", "columns.features", "columns.locations",
                    "columns.grouping_columns", "columns.period_columns",
                    "effects.outcome_time_column", "suite.add",
                    "suite.only", "suite.settings", "suite.leaderboard", "suite.search",
                    "suite.pin", "suite.budget", "suite.fit_weights", "suite.interactions",
                    "suite.interaction_models",
                    "suite.coverage", "combinations", "decisions"),
             decision=True,
             reuse_on_rejection=steps_explore_models.OPTIONAL_MODEL_PROPOSAL_PREFIXES),
        Step(function=steps_explore_segments.segments_and_leads,
             title="Find the Segments, groups of Units the models predict worse than the "
                   "rest, and the Leads: Segments where every model does, pointing to "
                   "something the data doesn't measure",
             reads=("objective", "columns")),
        Step(function=steps_explore_confirmation.confirmation,
             title="Score the best models, chosen on the Validation part, once on the "
                   "Confirmation part",
             reads=("objective",)),
    ),
    report=report_explore.explore_report,
    topics=(
        Contribution(key="data_quality", renderer=report_explore.data_quality,
                     uses_links=True, required=("run_plan_proposal",)),
        Contribution(key="eda", renderer=report_explore.eda,
                     uses_links=True, required=("distributions",)),
        Contribution(key="data_stability", renderer=report_explore.data_stability,
                     uses_links=True, required=("unusual_rows_and_drift",)),
        Contribution(key="process_performance", renderer=report_explore.process_performance,
                     uses_links=True, required=("distributions",)),
        Contribution(key="hypothesis_testing", renderer=report_explore.hypothesis_testing,
                     uses_links=True, required=("predictors_against_targets",),
                     applies=_has_declared_hypotheses),
        Contribution(key="feature_engineering", renderer=report_explore.feature_engineering,
                     uses_links=True, required=("collinearity_and_pruning",),
                     optional=("models",)),
        Contribution(key="model_selection", renderer=report_explore.model_selection,
                     uses_links=True, required=("models",)),
        Contribution(key="model_evaluation", renderer=report_explore.model_evaluation,
                     uses_links=True, required=("models",)),
        Contribution(key="diagnostics", renderer=report_explore.diagnostics,
                     uses_links=True, required=("models",)),
        Contribution(key="segments_and_leads", renderer=report_explore.segments_and_leads,
                     uses_links=True, required=("segments_and_leads",)),
        Contribution(key="confirmation", renderer=report_explore.confirmation,
                     uses_links=True, required=("confirmation",)),
    ),
    report_reads=("objective", "inputs", "suite", "graphs", "compare_with", "decisions",
                  "analysis.compare_preparation"),
)

EFFECTS = Workflow(
    publishes_overview=True,
    name="effects",
    start_materials=("one or more Causal graphs, each named by its version",
                     "the Clean dataset attached to each Node it measures",
                     "an Objective naming the Target at the last Node"),
    end_goal="how each Node affects the Target under each graph, in a Report that opens on "
             "the graph",
    steps=(
        Step(function=steps_effects.run_plan_proposal,
             title=RUN_PLAN_TITLE,
             reads=(*RUN_PLAN_READS, "effects.outcome_time_column"), decision=True),
        Step(function=steps_effects.graphs_and_units,
             title="Read the Causal graphs and their datasets, built into one row per Unit",
             reads=("objective", "inputs", "columns.fills", *EFFECTS_READS)),
        Step(function=steps_effects.graph_checks,
             title="Compare each graph with the data: time order, Unit keys, coverage, and "
                   "whether the pairs it leaves unjoined are unrelated once others are held "
                   "fixed",
             reads=("objective.confidence", *EFFECTS_READS)),
        Step(function=steps_effects.graph_search,
             title="Search the data for a graph, proposed as the next Causal graph version "
                   "for a later run",
             reads=("objective.confidence", *EFFECTS_READS)),
        Step(function=steps_effects.adjustment_sets,
             title="Find what each Node's effect must be adjusted for (its adjustment set), "
                   "or why it can't be estimated",
             reads=("objective",)),
        Step(function=steps_effects.node_effects,
             title="If the drawn graph is right, estimate how much each Node changes the "
                   "Target in total, directly and through the Nodes after it: one model per "
                   "Node",
             reads=("objective", "effects")),
        Step(function=steps_effects.robustness,
             title="Measure how strong something unmeasured would have to be to explain each "
                   "estimate away (its E-value or robustness value)",
             reads=("objective.confidence",)),
        Step(function=steps_effects.confirmation,
             title="Re-check each Node's estimate on the Confirmation part",
             reads=("objective",)),
    ),
    report=report_effects.effects_report,
    topics=(
        Contribution(key="causal_structure", renderer=report_effects.causal_structure,
                     uses_links=True,
                     required=("graphs_and_units", "graph_checks", "node_effects",
                               "run_plan_proposal", "graph_search")),
        Contribution(key="graph_evaluation", renderer=report_effects.graph_evaluation,
                     uses_links=True,
                     required=("graphs_and_units", "graph_checks", "node_effects"),
                     optional=("graph_search",)),
        Contribution(key="effect_estimation", renderer=report_effects.effect_estimation,
                     uses_links=True,
                     required=("graphs_and_units", "graph_checks", "node_effects",
                               "adjustment_sets"),
                     question="If the graph is right, how much might changing a business "
                              "quantity in the graph affect the Target?"),
        Contribution(key="robustness_and_sensitivity",
                     renderer=report_effects.robustness_and_sensitivity,
                     uses_links=True,
                     required=("robustness",),
                     optional=("node_effects",)),
        Contribution(key="what_if_analysis", renderer=report_effects.what_if_analysis,
                     uses_links=True,
                     required=("node_effects", "graphs_and_units", "graph_checks")),
        Contribution(key="confirmation", renderer=report_effects.confirmation,
                     uses_links=True,
                     required=("confirmation", "graphs_and_units"),
                     optional=("node_effects",),
                     question="Which estimates held up on independent data?"),
    ),
    report_reads=("objective", "inputs", "effects.what_if", "graphs", "compare_with",
                  "decisions"),
)

PERIODS = Workflow(
    publishes_overview=True,
    name="periods",
    start_materials=("a dated Clean dataset",
                     "an Objective: its Targets each with the Predictors offered for it"),
    end_goal="Periods found in the Predictors and tested against shuffled weeks or on "
             "held-out time, in a Report, and a Period column for later runs",
    steps=(
        Step(function=steps_periods.run_plan_proposal,
             title=RUN_PLAN_TITLE,
             reads=RUN_PLAN_READS, decision=True),
        Step(function=steps_periods.dated_clean_dataset,
             title="Read a dated Clean dataset",
             reads=("objective", "inputs", "columns")),
        Step(function=steps_periods.weekly_distances,
             title="Measure how far apart the Predictors' distributions are, week by week (day "
                   "by day when the Run file asks)",
             reads=("objective", "periods")),
        Step(function=steps_periods.found_periods,
             title="Find Periods: one-off spans along the timeline, spans that recur from "
                   "year to year, and day-of-week patterns",
             reads=("objective.confidence", "periods")),
        Step(function=steps_periods.held_out_tests,
             title="Test the Periods: the timeline's against shuffled weeks, recurring "
                   "Periods on a held-out year, day-of-week groups on later weeks",
             reads=("objective.confidence", "periods")),
        Step(function=steps_periods.period_column_proposal,
             title="Propose a Period column, written as a Derived set for later runs",
             reads=("objective.confidence", "decisions"), decision=True),
    ),
    report=report_periods.periods_report,
    topics=(
        Contribution(key="temporal_structure", renderer=report_periods.temporal_structure,
                     uses_links=True,
                     required=("dated_clean_dataset", "weekly_distances")),
        Contribution(key="change_detection", renderer=report_periods.change_detection,
                     uses_links=True,
                     required=("weekly_distances", "found_periods", "held_out_tests")),
        Contribution(key="period_comparisons", renderer=report_periods.period_comparisons,
                     uses_links=True,
                     required=("found_periods", "held_out_tests")),
        Contribution(key="recurrence_and_validation",
                     renderer=report_periods.recurrence_and_validation,
                     uses_links=True,
                     required=("found_periods", "held_out_tests")),
        Contribution(key="segments_and_leads", renderer=report_periods.segments_and_leads,
                     uses_links=True,
                     required=("dated_clean_dataset",),
                     optional=("period_column_proposal",),
                     question="Where do prediction errors differ across Periods?"),
    ),
    report_reads=("objective", "inputs", "graphs", "compare_with", "decisions"),
)

DESCRIBE = Workflow(
    publishes_overview=True,
    name="describe",
    start_materials=("a Clean dataset, with no Target needed",),
    end_goal="each column's shape and how the columns relate to each other, in a Report",
    steps=(
        Step(function=steps_describe.distributions,
             title="Show each column's whole distribution, with the family of distributions "
                   "that fits it best",
             reads=("objective.confidence", "inputs")),
        Step(function=steps_describe.missingness,
             title="Profile where values are missing: how many in each column, and which "
                   "columns go missing together",
             reads=()),
        Step(function=steps_describe.associations,
             title="Measure how strongly each pair of columns is associated, ranked by effect "
                   "size, the strongest with intervals",
             reads=("objective.confidence", "columns.fills", "inputs")),
        Step(function=steps_describe.collinearity,
             title="Find clusters of columns that overlap (collinearity), with each column's "
                   "variance inflation factor (VIF)",
             reads=("columns.fills", "inputs")),
        Step(function=steps_describe.row_groups,
             title="Find groups of rows alike, each described by how it differs from the rest",
             reads=("objective.confidence", "columns.grouping_columns", "inputs")),
        Step(function=steps_describe.unusual_rows_and_drift,
             title=UNUSUAL_ROWS_AND_DRIFT_TITLE,
             reads=("objective.confidence", "inputs", "suite.add")),
        Step(function=steps_describe.weekly_charts,
             title="Chart each column week by week (control charts), when the data has a date",
             reads=("objective.confidence", "columns.period_columns", "inputs", "suite.add")),
    ),
    report=report_describe.describe_report,
    topics=(
        Contribution(key="data_quality", renderer=report_describe.data_quality,
                     uses_links=True, required=("missingness",)),
        Contribution(key="eda", renderer=report_describe.eda,
                     uses_links=True,
                     required=("distributions", "associations", "collinearity")),
        Contribution(key="data_stability", renderer=report_describe.data_stability,
                     uses_links=True, required=("unusual_rows_and_drift",)),
        Contribution(key="process_performance", renderer=report_describe.process_performance,
                     uses_links=True, required=("weekly_charts",)),
        Contribution(key="population_structure", renderer=report_describe.population_structure,
                     uses_links=True, required=("row_groups", "unusual_rows_and_drift")),
        Contribution(key="research_opportunities",
                     renderer=report_describe.research_opportunities,
                     uses_links=True, required=("associations", "collinearity"),
                     optional=("distributions",)),
    ),
    report_reads=("objective", "inputs", "graphs", "compare_with",
                  "analysis.compare_preparation"),
)


def _refuse_not_built(inputs: StepInputs) -> NoReturn:
    """Refuse a step or Report of a Workflow whose steps are still to come: the run can be
    set up but not yet run."""
    workflow = inputs.run_file["workflow"]
    refuse(f"The {workflow} Workflow's steps aren't in this version of the Toolbox yet, so "
           "its Run file passes its check but the run can't start.")


EXPERIMENT = Workflow(
    publishes_overview=True,
    name="experiment",
    start_materials=("a Clean dataset of a planned experiment",
                     "the experiment's Factors and its design, in the Run file's experiment "
                     "section"),
    end_goal="how much each Factor changes each Target, with the experiment's checks, in a "
             "Report",
    steps=(
        Step(function=steps_experiment.experiment_design,
             title="Read the Clean dataset, every row of it, and the experiment's design",
             reads=("inputs", "experiment")),
        Step(function=steps_experiment.experiment_checks,
             title="Run the experiment's checks first: the sample ratio against the plan and "
                   "each Factor's groups' balance before treatment",
             reads=("inputs", "experiment")),
        Step(function=steps_experiment.experiment_effects,
             title="Read each Factor's effects, Target by Target, with the ANOVA: each "
                   "declared hypothesis tested once, adjusted by Holm's method, the rest "
                   "exploratory",
             reads=("objective.targets", "objective.hypotheses", "objective.confidence",
                    "inputs", "experiment")),
        Step(function=steps_experiment.best_levels,
             title="Compare each Factor's levels with the best level, each level's spread "
                   "adjusted by the other Factors",
             reads=("objective.targets", "objective.hypotheses", "objective.confidence",
                    "inputs", "experiment")),
    ),
    report=report_experiment.experiment_report,
    topics=(
        Contribution(key="experimental_design", renderer=report_experiment.experimental_design,
                     uses_links=True, required=("experiment_design",)),
        Contribution(key="design_integrity", renderer=report_experiment.design_integrity,
                     uses_links=True, required=("experiment_design", "experiment_checks")),
        Contribution(key="hypothesis_testing", renderer=report_experiment.hypothesis_testing,
                     uses_links=True, required=("experiment_effects",)),
        Contribution(key="effect_estimation", renderer=report_experiment.effect_estimation,
                     uses_links=True, required=("experiment_effects",),
                     optional=("best_levels",)),
        Contribution(key="interactions", renderer=report_experiment.interactions,
                     uses_links=True, required=("experiment_effects",)),
        Contribution(key="diagnostics", renderer=report_experiment.diagnostics,
                     uses_links=True, required=("experiment_effects",)),
    ),
    report_reads=("objective", "inputs", "experiment", "compare_with", "decisions"),
)

FORECAST = Workflow(
    publishes_overview=True,
    name="forecast",
    start_materials=("a dated Clean dataset",
                     "the measures to forecast, in the Run file's forecast section"),
    end_goal="each measure's forecast for the weeks ahead, with its intervals, in a Report",
    steps=(
        Step(function=steps_forecast.dated_clean_dataset,
             title="Read the dated Clean dataset and the measures to forecast",
             reads=("inputs", "forecast")),
        Step(function=steps_forecast.weekly_series,
             title="Build each measure's weekly series, one for each level of the Grouping "
                   "column, and cut its weeks into Training, Validation and Confirmation "
                   "(the forecast's own Split)",
             reads=("inputs", "forecast")),
        Step(function=steps_forecast.forecasts,
             title="Compare the methods on the Validation weeks, score the kept one once on "
                   "the Confirmation weeks, and forecast it forward with its intervals",
             reads=("forecast",)),
    ),
    report=report_forecast.forecast_report,
    topics=(
        Contribution(key="temporal_structure", renderer=report_forecast.temporal_structure,
                     uses_links=True, required=("dated_clean_dataset", "weekly_series"),
                     question="Which historical patterns inform the forecast?"),
        Contribution(key="model_selection", renderer=report_forecast.model_selection,
                     uses_links=True, required=("forecasts",),
                     optional=("weekly_series",),
                     question="How did the methods compare on Validation weeks?"),
        Contribution(key="forecast_results", renderer=report_forecast.forecast_results,
                     uses_links=True, required=("forecasts",),
                     optional=("weekly_series",)),
        Contribution(key="confirmation", renderer=report_forecast.confirmation,
                     uses_links=True, required=("forecasts",),
                     optional=("weekly_series",),
                     question="How accurately did the selected method predict unseen weeks?"),
    ),
    report_reads=("objective", "inputs", "forecast", "compare_with", "decisions"),
)

# Every Workflow, by name, in the order the overview draws them.
WORKFLOWS = {workflow.name: workflow
             for workflow in (PREPARE, EXPLORE, EFFECTS, PERIODS, DESCRIBE, EXPERIMENT,
                              FORECAST)}
# Every Workflow whose steps are built, by name: all but those whose Report refuses as still to
# come (`_refuse_not_built`). Only these run, so only these have stated costs and run times.
BUILT_WORKFLOWS = {name: workflow for name, workflow in WORKFLOWS.items()
                   if workflow.report is not _refuse_not_built}

# The top of `docs/workflows.md`, above the Workflows.
OVERVIEW_HEAD = """\
# Workflows

The Workflows, drawn from `eda_helper/workflows.py`, where each is defined once: what it
starts from, its end goal, and its steps in order. **To change this page, change
`workflows.py` and run the line below**, from the repo's top folder, which writes the page
again. A test holds the page to what `workflows.py` draws.

```
.venv/Scripts/python -c "from pathlib import Path; from eda_helper.workflows import \
overview_text; Path('docs/workflows.md').write_text(overview_text(), encoding='utf-8', \
newline='\\n')"
```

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
"""


def workflow_of(content: dict[str, object]) -> Workflow:
    """The steps this run takes, with the analysis choice in their Checkpoints."""
    workflow = WORKFLOWS[content["workflow"]]
    if workflow.name not in ("explore", "describe"):
        return workflow
    scope = f"analysis.{workflow.name}"
    steps = []
    for step in workflow.steps:
        if eda_only(content):
            if step.function == steps_explore_drift.unusual_rows_and_drift:
                continue
            if step.function == steps_explore_models.models:
                break
            if step.function == steps_explore_pruning.collinearity_and_pruning:
                step = replace(step, title="Measure how much the Predictors overlap",
                               decision=False)
        steps.append(replace(step, reads=(*step.reads, scope)))
    return replace(workflow, steps=tuple(steps), report_reads=(*workflow.report_reads, scope))


def run_file_sections(reads: tuple[str, ...], run_file: dict[str, object]
                  ) -> dict[str, object]:
    """What a step or Report whose reads are `reads` sees of `run_file`: each section it
    names whole; of each section it names by key, such as `suite.add`, those keys alone; and of
    each it names by a prefix ending in a colon, such as `decisions.leave_out:`, the keys
    starting with it; in the order `reads` names them."""
    read: dict[str, object] = {}
    for name in reads:
        section, _, key = name.partition(".")
        if key == "":
            read[section] = run_file[section]
        elif key.endswith(":"):
            read.setdefault(section, {}).update(
                {found: value for found, value in run_file[section].items()
                 if found.startswith(key)})
        else:
            read.setdefault(section, {})[key] = run_file[section][key]
    return read


def overview_text() -> str:
    """`docs/workflows.md`, as drawn from the Workflows: for each, what it starts from, its
    end goal, a flowchart of its steps, and a table of them."""
    lines = [OVERVIEW_HEAD]
    for workflow in WORKFLOWS.values():
        lines += _workflow_overview_lines(workflow)
    return "\n".join(lines)


def _workflow_overview_lines(workflow: Workflow) -> list[str]:
    """One Workflow's part of the overview, each line without its line end."""
    lines = [f"## {workflow.name}", "", "Starts from:", ""]
    lines += [f"- {material}" for material in workflow.start_materials]
    lines += ["", f"End goal: {workflow.end_goal}.", ""]
    if workflow.name == "explore":
        lines += [
            'The diagram shows the default Run file setting `analysis.explore = "full"`. '
            'For EDA alone, set `analysis.explore = "eda"`. Explore uses eligible Training '
            'rows, skips the unusual rows and drift step and writes the Report after '
            'measuring Predictor overlap. It skips pruning, predictive models and '
            'Confirmation.', ""]
        lines += [UNUSUAL_ROWS_AND_DRIFT_NOTE, "", EXPLORE_FEATURES_NOTE, ""]
    elif workflow.name == "describe":
        lines += [
            'By default, Describe finds unusual rows on eligible Training rows only and '
            'skips drift. To measure drift, set `analysis.describe = "whole_population"` '
            'in the Run file. This includes eligible Validation and Confirmation rows '
            'throughout Describe.', ""]
    lines += _flowchart_lines(workflow)
    lines += [""]
    lines += _table_lines(workflow)
    lines += [""]
    return lines


def _flowchart_lines(workflow: Workflow) -> list[str]:
    """A Workflow as a Mermaid flowchart: its start materials, each step in order, a Decision
    as a diamond, the Report, and its end goal."""
    report_number = len(workflow.steps) + 1
    lines = ["```mermaid", "flowchart TD"]
    for number, material in enumerate(workflow.start_materials):
        lines.append(f"    m{number}([{_label(material)}])")
    for number, step in enumerate(workflow.steps, start=1):
        label = _label(f"{number}. {step.title}")
        if step.decision:
            lines.append(f"    s{number}{{{label}}}")
        else:
            lines.append(f"    s{number}[{label}]")
    lines.append(f"    s{report_number}[{_label(f'{report_number}. {REPORT_TITLE}')}]")
    lines.append(f"    goal([{_label(workflow.end_goal)}])")
    lines += [f"    m{number} --> s1" for number in range(len(workflow.start_materials))]
    lines += [f"    s{number} --> s{number + 1}" for number in range(1, report_number)]
    lines += [f"    s{report_number} --> goal", "```"]
    return lines


def _table_lines(workflow: Workflow) -> list[str]:
    """A Workflow's steps as a Markdown table: number, title, function, the Run file sections
    it reads, and ◆ for a Decision. The Report is the last row."""
    lines = ["| # | Step | Function | Reads from the Run file | Decision |",
             "|---|---|---|---|---|"]
    for number, step in enumerate(workflow.steps, start=1):
        mark = ""
        if step.decision:
            mark = "◆"
        lines.append(f"| {number} | {step.title} | `{_function_name(step.function)}` | "
                     f"{_sections_text(step.reads)} | {mark} |")
    report_number = len(workflow.steps) + 1
    lines.append(f"| {report_number} | {REPORT_TITLE} | `{_function_name(workflow.report)}` | "
                 f"{_sections_text(workflow.report_reads)} |  |")
    return lines


def _function_name(function: Callable[[StepInputs], object]) -> str:
    """A step's function as its file names it, such as `steps_prepare.raw_data_profile`."""
    file_name = function.__module__.rsplit(".", 1)[-1]
    return f"{file_name}.{function.__name__}"


def _sections_text(sections: tuple[str, ...]) -> str:
    """The Run file sections a step reads, joined by commas, or "nothing"."""
    if not sections:
        return "nothing"
    return ", ".join(sections)


def _label(text: str) -> str:
    """Text as a Mermaid label holds it: in double quotes, any of its own written as Mermaid's
    code for one."""
    quoted = text.replace('"', "#quot;")
    return f'"{quoted}"'
