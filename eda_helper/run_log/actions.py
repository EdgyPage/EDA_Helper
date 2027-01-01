"""The dictionary of the actions a run log's row can hold (`ACTIONS`), and the log's columns.

An action says what was decided. Its row gives who took it, one of the action's `by`, and fills
the `columns` and `parameters` the action must have; `log.record_action` refuses a row that
doesn't. One rule says who took a row's action: the person, wherever the Run file or their
answer to a Proposal settled it, accepted as it was made, accepted in bulk or changed, which the
reason says; the Toolbox, where it chose without asking. The runner writes each row's `number`
and `step`. The Data packet holds the dictionary
as `run-log-actions.csv`, beside the log, and `about_the_log` in its README."""

from __future__ import annotations

from dataclasses import dataclass, field

# Who can take an action.
PERSON, TOOLBOX = "person", "toolbox"
# The log's columns, in order.
COLUMNS = ("number", "step", "target", "model", "column", "dataset", "action", "by", "answer",
           "parameters", "reason", "evidence", "replaces")


@dataclass(frozen=True, kw_only=True)
class Action:
    """One action: what it means, in a sentence; who can take it; which of the log's columns its
    row must fill, besides its number, step and reason; which `parameters` it must fill, and
    which it `may_fill` beside them, each by its name with what it holds."""

    meaning: str
    by: tuple[str, ...] = (TOOLBOX,)
    columns: tuple[str, ...] = ()
    parameters: dict[str, str] = field(default_factory=dict)
    may_fill: dict[str, str] = field(default_factory=dict)


# What parameters of the same name hold, in each action that has them.
_PROPOSAL = {"proposal": "the Proposal's id in the Run file"}
_HOW_MADE = {"kind": "how a script can make it again, such as box_cox, day_of_week or "
                     "combination; not there where a script needs no such step: for a column "
                     "read as it is, or one that says how the Split was drawn",
             "settings": "what that was given, such as box_cox's lambda"}
_SETTINGS_FROM = {
    "settings_from": "whose those settings are: toolbox where a person accepted prepare's "
                     "Proposal as it was made, and person where they gave other values"}
_COMPARED_WITH = "the other options it was compared with; empty where it was the only one"
_LOSSES = ("the Validation loss of each option tried, by its name, where smaller is better, to "
           "4 significant digits")
_WEIGHT_FILES = {"weight_files": "the files that hold the model's weights, by their paths in "
                                 "the run's folder; not there where none were written"}
_DECISION = {"decision": "the id of this choice, which a model_tried row's own `decision` "
                         "gives where the choice kept or rejected that fit"}
_GAIN = {
    "gain": "how much better its best fit scored than the baseline on Validation, to 4 "
            "significant digits; empty where the two couldn't be compared",
    "gain_low": "the lower end of the gain's interval",
    "gain_high": "the upper end of the gain's interval"}
_COLUMNS_LEFT_OUT = {
    "columns_left_out": "the Predictors offered that the choice leaves out, for the models "
                        "that read what it chose"}
_LIST_GAIN = {
    "gain": "how much lower the alternative list's Validation loss is, to 4 significant digits",
    "gain_low": "the lower end of the gain's interval",
    "gain_high": "the upper end of the gain's interval",
    "cycle": "which of the search's passes over its lists compared them, from 1"}
_OF_A_BRANCH = {
    "branch": "the id of the branch it is about",
    "place": "its place in the Target's search, in the order it ran, from 1, across its "
             "branches",
    "cycle": "which of the search's passes over its lists it was in, from 1"}
_AT_A_STAGE = _OF_A_BRANCH | {
    "stage": "what was being tried or chosen, such as predictors, a list of Predictors",
    "option": "the option, by its name at that stage: at interactions, the most it may add; at "
              "the halving, a model's settings, {} where none is set"}
_CONSTANTS = (
    "each number by its name: seed starts every random draw; sample_rows, quantile_sample_rows "
    "and resamples are how many rows a sampled fit reads, how many quantile regression reads "
    "and how many resamples an interval is made from; interval_ends are the two shares of them "
    "it ends at; elastic_net_folds are elastic net's folds; tree_leaf_rows and tree_leaf_share "
    "are the fewest rows, and share of rows, in a tree's leaf; svm_c and svr_c are the weight "
    "of a miss in the kernel SVM for classes and for numbers, and svr_epsilon the miss it "
    "doesn't count; smote_neighbours are the neighbours SMOTE draws between; balance_bytes and "
    "nearest_bytes are the memory SMOTE and k-nearest neighbours work in; power_rows says "
    "which rows a power that straightens a column is fitted on, and a run from before 0.7, "
    "which has none, fitted it on a sample")

_GRAPH = {"graph": "the Causal graph's version, such as causal-graph-1"}
_ESTIMATED_FOR = _GRAPH | {"node": "the exposure's Node"}
_PARTS_READ = {"parts": "the parts of the Split whose Units it reads"}
_HOW_ESTIMATED = {
    "standard_errors": "the kind of standard errors: HC3 or HC0, which allow a spread that "
                       "differs between Units; clustered, for Units that share values; or "
                       "classical, for a category exposure, which take the spread to be the "
                       "same for every Unit and every Unit as independent, even where Units "
                       "share values",
    "clusters": "how many groups they are clustered on; empty where they aren't",
    "held_fixed": "the columns its model holds fixed",
    "rows_read": "how many Units its model read",
    "confidence": "the confidence level of its interval"}
_P_VALUES = {
    "p_value": "the test's p-value; empty where there is none",
    "adjusted_p_value": "the p-value adjusted for the tests beside it"}
_READING = {
    "rows_read": "how many rows it read",
    "confidence": "the confidence level of its intervals"}
_SEED = {"seed": "the number that starts its random draws"}
_ESTIMATE = {
    "estimate": "the estimate; empty where there is none",
    "low": "the lower end of its interval; empty where there is none",
    "high": "the upper end of its interval; empty where there is none"}
_SERIES = {"series": "the weekly series: a level of the Grouping column, Other for the levels "
                     "read together, or all rows"}
_SEARCH = {
    "search": "the search's name, which the ids of its Artifacts hold",
    "segment": "the Segment whose rows it reads, such as site = north; empty for every row"}
_LEAD_FROM = {
    "segment": "the group, such as site = north",
    "models": "the models whose misses were compared, the baseline first",
    "rows_read": "how many Validation rows the group has",
    "confidence": "the confidence level it is judged at"}
_CLEAN_LEFT_OUT = "each column of the Clean dataset it doesn't read, with why"
_PAIR = {"first": "one column of the pair", "second": "the other"}
_MADE_AGAIN = {
    "clustered_by": "what they are clustered by: the day, or the row of a dataset with no "
                    "times, that gave a Node with no Unit key its values. The Node is the "
                    "exposure's. Where the exposure's Node has a Unit key, it is the first "
                    "Node held fixed that has none",
    "verdict": "on the Confirmation part, whether it is consistent with the earlier one: "
               "whether the interval of change_from_earlier holds 0, which doesn't show that "
               "the two are the same; empty where there is no earlier one",
    "change_from_earlier": "on the Confirmation part, this estimate less the earlier one; "
                           "empty where there is no earlier one",
    "change_low": "the lower end of that change's interval",
    "change_high": "the upper end of that change's interval"}

# Which rows of another dataset a row of the Target's reads, by time.
CUTOFF_RULE = ("only rows known before the cutoff are read, and rows dated the cutoff's own "
               "day where either has no hour, since the order can't be told")
_ABOUT_THE_LOG = """
## What was decided in this run

`run-log.csv` has a row for each decision the run logs: who took it (`by`), what was decided
(`action`, `answer`), why (`reason`), and the result behind it (`evidence`). `by` is the person
wherever their answer to a Proposal or the Run file settled it, in bulk or not, and the toolbox
where it chose without asking. Steps come in the order they ran, and the rows of one step are
grouped by kind. A row is never changed. Where a later row overrules an earlier one, its
`replaces` gives the earlier row's `number`.
`run-log-actions.csv` says what each action means and what each of its parameters is.

{held}

The log holds no row of the data. It can hold levels of a category, such as the order of an
ordinal's levels, the values that mean missing, and any value or reason you typed. Read it
before you share it.
"""
_HELD_BY_EXPLORE = """\
It holds the Proposals and your answers, the checks and the plan before the search, what the
models read, the search's choices, each fit tried, by its number, and each model fitted,
scored, kept, dropped or picked. It holds the counts and sums behind each fit's scores. It
holds the search step by step too: each branch, each option offered, refused, scored or taken,
with why, and the set of fits that is each Target's answer. It doesn't hold what the steps on
tests, Segments and Leads chose. A column that prepare left out isn't in the Clean dataset: the
prepare run's own log says who left it out. `model-register.csv` holds one row for each fit,
made from the log: its full name, what it read, its scores and whether the run kept it. Its
columns are the parameters of `model_tried`, but `number` is the log's `fit`, `model` its `row`
and `rows` its `rows_read`; `kept` is true for a fit that has a Model card, `sets` names each
set of fits it is in, and `stands` is false for a fit that the run's models no longer use since
you changed the run.

`performance-log.csv` sets the models side by side, made from the log too: a row for each fit
and each set of fits, on each part of the Split it was scored on, with its measures, its gain
over the baseline and over the all-rows model, and how much of the signal it recovered. Its
measures have the names of `statistics_kept`: `recall` is the sensitivity, `mean_error` the mean
bias and `bias` the median one. `size` counts the different Predictors read. `search` says
which models the search could use: `both` is those a person can read and the black-box ones.
`branch` is the id of the rows scored, and `segment` the rule that picks them. `policy` is how a
chance becomes a class: `standard`, or `error_costs` for the costs you stated. A set has a row
for all it served, with `route` empty, and one for each branch that served some, with that
branch's id in `route`. With one branch the two have the same numbers.

The gains and shares are percents of squared misses. The all-rows model is the one the run
settled on from every row.
`share_of_best` is an estimate that tends to read too high, so above 0 read it as "at most";
below 0, the model did worse than the baseline. The share of the ceiling is an estimate too,
given as a range. `reasons` says why a gain, a share or a measure is missing, and is silent on
the measures of another kind of Target. None of it chooses a model.

**Three kinds of table beside the log do hold your data, row by row:** those in `table/` whose
names start with `kept-predictions-`, `confirmation-kept-predictions-` and
`category-kept-predictions-` have each row's actual value and what a kept model predicted for
it. Leave them out of a packet that goes to anyone who mustn't see the data."""
_HELD_BY_PREPARE = """\
It holds the Proposals and your answers, the type each column was read as, what each Cleaning
script changed, each column made and what it was made from, each column left out, how many rows
were left out for each reason, and the Split: how it was drawn and the rows of each part.
Prepare fills no missing value: explore does, and its own log says how. It doesn't hold what
prepare's checks measured, such as how skewed a number is: the Report does."""
_HELD_BY_EFFECTS = """\
It holds the Proposals and your answers, each Clean dataset, link and Causal graph read, how
each column was read, the software versions, the Nodes no model reads, and each pair of Nodes a
graph was checked on, or why that pair couldn't be checked. For each exposure it holds what the
estimate holds fixed and why, and then each estimate, with its model, its standard errors, what
it compared and its interval, or why there is no estimate. It holds each test of whether an
effect depends on another column, each question the data ask of a graph, how far the graph
search went, and each estimate made again on the Confirmation part. It doesn't hold what the
Bayesian network worked out, its what-if answers among them, or the Markov blankets: the Report
does."""
_HELD_BY_EXPERIMENT = """\
It holds the Proposals and your answers, the Clean dataset read, how each column was read, the
software versions, the design and its Factors, each check of the randomization, and for each
Target the model fitted, the terms it kept, the terms it left out and why, each effect with its
interval, each term's test, each warning, and each Factor's levels compared: with the best
level, and which others aren't shown to be worse, or, where the Run file doesn't say which way
is better, with the one with the most rows. It doesn't hold the ANOVA table's sums of squares,
or how many rows ran each combination of the Factors' levels: the Report does."""
_HELD_BY_FORECAST = """\
It holds the Proposals and your answers, the Clean dataset read, and for each measure its
weekly series, the levels read together as Other, and the weeks held out to choose a method
and to check it. For each series it holds each method tried with its score, the one kept and
why, why another wasn't tried, the kept method's score on the Confirmation weeks, the first
week ahead with its intervals and how they were made, and each warning. It doesn't hold each
week's value, the later weeks ahead, or the numbers fitted inside a method: the Report has the
weeks."""
_HELD_BY_PERIODS = """\
It holds the Proposals and your answers, the Clean dataset read, and each search for Periods,
or why one wasn't searched. For each search it holds how many Periods it found and where each
begins, each test of them with whether they were kept and why, and the changes in each
Predictor from one kept Period to the next. It holds each group that is a Lead or isn't, with
the reason, each control chart drawn, and each Period column a Proposal made. It doesn't hold
how far apart each two weeks are, each week's values, or the models fitted to find the Leads:
the Report has the first two."""
_HELD_BY_DESCRIBE = """\
It holds the Proposals and your answers, the Clean dataset, the columns and the rows read, the
distribution kept for each measure with the others it was compared with, how the pairs of
columns were ranked and which columns were left out, each Headline pair, which the Report
leads with, and each stronger pair that isn't one, with the reason. It holds the columns that
overlap, how the adjusted graph was fitted, how many rows each group of rows alike has, how
many rows were marked as unusual, what drift compared, each weekly chart, each capability you
asked for, and how many top terms (words that set a category's levels apart) a text column
has. It doesn't hold the missing values, the quantiles, a category's levels, every pair's
strength, the graph's links or any word of a text: the Report has those."""
_HELD_BY = {"explore": _HELD_BY_EXPLORE, "prepare": _HELD_BY_PREPARE,
            "effects": _HELD_BY_EFFECTS, "experiment": _HELD_BY_EXPERIMENT,
            "forecast": _HELD_BY_FORECAST, "periods": _HELD_BY_PERIODS,
            "describe": _HELD_BY_DESCRIBE}


# What a Target's search did, step by step: a row for each, a thousand or more in a run.
SEARCH_STEPS = ("branch_opened", "option_offered", "option_refused", "option_scored",
                "option_chosen")
# What else a Target's first search logs of its rows, columns and choices, with no model named.
OF_ONE_SEARCH = ("feature_made", "interaction_made", "fill_chosen", "rows_left_out",
                 "interactions_read", "target_gate_read", "search_option_chosen",
                 "predictor_list_chosen", "predictor_removed", "warning_given",
                 "node_compared")


def log_contents_text(workflow: str) -> str:
    """What the log of a run of `workflow` holds and what it doesn't."""
    return _HELD_BY[workflow]


def about_the_log(workflow: str) -> str:
    """The README's section on the log of a run of `workflow`: how to read it, what is in it
    and what isn't."""
    return _ABOUT_THE_LOG.format(held=log_contents_text(workflow))


ACTIONS: dict[str, Action] = {
    # A person's answers, and what they answer.
    "proposal_made": Action(
        meaning="A step proposed a change, which the Run file holds with its evidence.",
        parameters=_PROPOSAL,
        may_fill={"columns": "the columns it is about"}),
    "proposal_accepted": Action(
        meaning="A person accepted a Proposal as it was made.",
        by=(PERSON,), parameters=_PROPOSAL,
        may_fill={"columns_dropped": "for a Proposal about a group of overlapping columns, "
                                     "those of the group it drops from the pruned Predictors"}),
    "proposal_changed": Action(
        meaning="A person accepted a Proposal with another value than the one proposed.",
        by=(PERSON,), parameters=_PROPOSAL | {"new_value": "the value the person gave "
                                                           "instead"}),
    "proposal_rejected": Action(
        meaning="A person rejected a Proposal.", by=(PERSON,), parameters=_PROPOSAL),
    "choice_withdrawn": Action(
        meaning="An earlier row no longer holds, and no other row takes its place.",
        columns=("replaces",)),
    # The data a run reads.
    "dataset_used": Action(
        meaning="The run read a Clean dataset the Run file names.",
        by=(PERSON,), columns=("dataset",),
        parameters={
            "sources": "each Raw data source it was made from, with each file's SHA-256 hash; "
                       "empty where prepare saved too little to make a Replay script",
            "has_left_out": "whether it marks rows the Split left out",
            "has_weights": "whether it holds each row's stratum weight",
            "cleaning_scripts": "for each Raw data source prepare ran a Cleaning script on, "
                                "the script's file name and SHA-256 hash",
            "is_one_of_several": "whether the Run file names more than one Clean dataset"}),
    "dataset_left_out": Action(
        meaning="The run goes on without a dataset it can't link: for explore, without its "
                "Predictors, and for effects, without what it measures.",
        parameters={"left_out": "what the run left out, and why"}),
    "link_used": Action(
        meaning="Columns were read from another dataset: for explore, Predictors, onto the "
                "Target's rows; for effects, columns that measure a Node, onto the Units.",
        by=(TOOLBOX, PERSON), columns=("dataset", "evidence"), parameters={
            "keys": "the columns its rows are matched by",
            "columns": "the columns read from it; for explore, by each one's name there, the "
                       "name it has on the Target's rows"},
        may_fill={
            "onto": "the Clean dataset whose rows they were read onto",
            "summaries": "the summaries read from it, each with its kind and the column it is "
                         "of; no column where it is of the rows themselves: their count, or "
                         "the time since the last",
            "levels_kept": "for each category read with its most common levels alone, those "
                           "levels and the name the rest are read as",
            "known_at": "the column that says when a value was known; empty where the "
                        "Run file says that its values never change",
            "is_known_at_named": "for effects, whether the Run file names that column. Where "
                                 "it doesn't, a value counts as known no earlier than the "
                                 "first date its Node attaches",
            "rows_that_read": "how many of the Target's rows read at least one row of it",
            "rows_on_a_date": "how many of those read one dated the cutoff's own day, where "
                              "either has no hour",
            "outcome_time": "the column of the Target's dataset that says when the outcome was "
                            f"recorded, which is the cutoff: {CUTOFF_RULE}; empty where "
                            "nothing is read by time",
            "earlier_cutoff": "the column of the Target's dataset that gives an earlier "
                              "cutoff, where the Run file names one"}),
    "target_read": Action(
        meaning="Explore read a Target the Run file names, as this type and by this Unit key.",
        by=(PERSON,), columns=("target", "dataset", "evidence"),
        parameters={
            "target_type": "the type it is modelled as",
            "unit_key": "the column that says which Unit a row is; empty where there is none",
            "time_to_event": "the columns that give the time until the event, by what each "
                             "says; empty for any other Target"}),
    "columns_not_offered": Action(
        meaning="The Run file doesn't offer these columns to a Target, so no model of it reads "
                "them as they are. A Predictor can still be made from one.",
        by=(PERSON,), columns=("target", "dataset"),
        parameters={"columns": "the columns of the Target's Clean dataset that the Run file "
                               "doesn't offer it as Predictors"}),
    "repeated_mark_left_out": Action(
        meaning="No model reads this Predictor. Prepare made it to mark where another one "
                "offered is missing, and explore marks that itself.",
        columns=("target", "column"),
        parameters={"marks": "the Predictor whose missing rows it marks"}),
    "left_out_by_graph": Action(
        meaning="No model of the Target reads this Predictor, since the Causal graph the Run "
                "file names puts it at a Node that is neither the Target's own nor upstream of "
                "it, or doesn't say which Node it is at.",
        columns=("target", "column", "evidence")),
    "levels_kept": Action(
        meaning="A category is read with its most common levels, and the rest as one level.",
        by=(PERSON,), columns=("target", "column", "evidence"), parameters={
            "levels": "the levels kept",
            "other": "the name the rest are read as"}),
    "column_read": Action(
        meaning="A column of the Clean dataset is read for a Target's models: as a Predictor, "
                "to make one, to match it to another dataset's rows, or as the Target or the "
                "Unit key. For effects it can also measure a Node, and for experiment it can "
                "be a Factor or a column the groups are compared on. For forecast the Target "
                "is the measure forecast, and for periods it can be a date or a Grouping "
                "column. describe has no Target, and reads every column.",
        columns=("column",),
        parameters={
            "type": "its type as prepare kept it, with the order of an ordinal's levels or a "
                    "date's format",
            "sources": "the columns prepare made it from; empty where it comes straight from "
                       "the Raw data",
            "is_in_dataset": "whether the Clean dataset holds it; one read from another "
                             "dataset isn't in the Target's",
            "changes": "what else was done to it, a sentence each",
            "read_as": "the type the run read it as; empty where explore offered it to no "
                       "model"},
        may_fill=_HOW_MADE | _SETTINGS_FROM | {
            "derived_set": "the Derived set that holds it, for a column made after prepare "
                           "that wasn't read by a link of this run"}),
    "cleaning_script_run": Action(
        meaning="A Cleaning script the Run file names changed the Raw data before it was read.",
        by=(PERSON,), parameters={
            "script": "the script's file name", "sha256": "the script's SHA-256 hash",
            "source": "the Raw data it changed", "rows_in": "how many rows it was given",
            "rows_out": "how many of them it kept", "columns_added": "the columns it added",
            "columns_removed": "the columns it removed",
            "columns_changed": "the columns it changed a value of"}),
    "type_chosen": Action(
        meaning="Prepare read a column's text as this type.",
        by=(PERSON,), columns=("column", "evidence"), parameters=_PROPOSAL | {
            "type": "the type, with what it was read by: a date's format, the characters "
                    "removed, the values that mean missing, or the order of an ordinal's "
                    "levels"}),
    "column_left_out": Action(
        meaning="A column of the Raw data isn't in the Clean dataset.",
        by=(PERSON,), columns=("column", "evidence"),
        may_fill={"proposal": "the id of the Proposal that was accepted; not there where a "
                              "Cleaning script removed the column"}),
    "rows_removed": Action(
        meaning="Rows of the Raw data aren't in the Clean dataset, for this reason. A row with "
                "several reasons is counted under each. Rows that a Cleaning script dropped "
                "are in its own row, as rows_in less rows_out.",
        by=(PERSON,), columns=("evidence",), parameters={
            "cause": "the data quality rule they fail; duplicate_rows for exact copies of an "
                     "earlier row; or repeated_unit_key and the Unit key they repeat",
            "rows": "how many rows it was"}),
    "split_drawn": Action(
        meaning="Prepare divided the rows into Training, Validation and Confirmation parts.",
        by=(PERSON,), columns=("evidence",), parameters={
            "method": "how the parts were drawn, such as blocked_season, whole weeks (or "
                      "another block) held out throughout the year; the Run file's split "
                      "section names each",
            "seed": "the number that starts the draw",
            "shares": "the share of the rows each part was to get: Training, Validation, then "
                      "Confirmation",
            "date_column": "the date the parts were drawn by; empty where there is none",
            "unit_key": "the Unit key the draw read; empty where there is none",
            "strata": "the columns whose mix each part keeps alike",
            "block": "the stretch of time drawn whole, where it was drawn by date",
            "hold_out_units": "whether Validation and Confirmation hold only Units that "
                              "Training doesn't",
            "rows": "how many rows each part got",
            "left_out": "how many of those rows are in the Clean dataset but left out of "
                        "fitting and scoring"}),
    "column_changed": Action(
        meaning="A step added or changed a column, as an accepted Proposal said.",
        by=(PERSON,), columns=("column", "evidence"), parameters={
            "sources": "the columns it was made from",
            "proposal": "the id of the Proposal that was accepted"},
        may_fill=_HOW_MADE),
    # The checks and the plan before any model.
    "leakage_checked": Action(
        meaning="Whether a check for a Predictor that gives the Target away ran, not what it "
                "found.",
        columns=("target", "answer", "evidence"), parameters={"check": "which check it was"}),
    "known_time_read": Action(
        meaning="What is known of when a Predictor's values were recorded.",
        columns=("target", "column", "answer", "evidence")),
    "search_budgeted": Action(
        meaning="The search was planned within its budget.",
        columns=("evidence",), parameters={
            "budget": "the time the Run file allows for each Target",
            "planned_fits": "how many fits were planned at each stage of the search"}),
    # What the models read.
    "feature_made": Action(
        meaning="A Predictor was made from other columns.",
        by=(TOOLBOX, PERSON), columns=("target", "column", "evidence"),
        parameters={
            "kind": "how it was made", "sources": "the columns it was made from",
            "names": "every Predictor made with it, in order",
            "settings": "what a script needs to make it again and can't learn from the "
                        "Training rows, such as how many bins",
            "fills_its_source": "whether the missing values of its source were filled first"}),
    "interaction_made": Action(
        meaning="A Predictor was made from several others, as the Run file or the search says.",
        by=(TOOLBOX, PERSON), columns=("target", "column", "evidence"),
        parameters={
            "operation": "how it was made", "sources": "the columns it was made from, in order",
            "name": "the interaction's name. Where it is made as several Predictors, the "
                    "name of each starts with it, such as amount by channel=web",
            "settings": "the numbers and levels it was given, such as a rule's thresholds. "
                        "Where `centers` has no value, the centers are learned on Training "
                        "rows. `straightened` lists each number column read through a power "
                        "first, such as a log; a column listed there with no power has its "
                        "power learned on Training rows. For joined categories, "
                        "`is_target_mean` says whether they met in too many ways for a level "
                        "each, so it is a mean of the Target",
            "tried_by_the_search": "whether the search added it, which keeps every level of it",
            "run_made_features": "whether the run had made any Predictor before it, which "
                                 "changes how levels are numbered"}),
    "fill_chosen": Action(
        meaning="How a Predictor's missing values are filled for the models.",
        by=(TOOLBOX, PERSON), columns=("target", "column", "answer", "evidence"),
        parameters={"filled_rows": "how many rows had a value filled"},
        may_fill={"indicator": "the column that marks the rows filled; empty where none does"}),
    "rows_left_out": Action(
        meaning="Rows of one part of the Split that a Target's models don't read.",
        columns=("target", "evidence"),
        parameters={
            "part": "the part of the Split", "left_out": "how many rows were left out in all",
            "incomplete": "how many of them lack a value a model needs",
            "marked_left_out": "how many of them the Split marked as left out"}),
    "interactions_read": Action(
        meaning="Interactions were tried, and each one kept was offered to the models.",
        columns=("target", "answer", "evidence"), parameters={
            "kept": "the interactions kept", "tried": "how many were tried"},
        may_fill={"not_straightened": "each skewed column that no power could be fitted to, "
                                      "with why; its pairs were tried from it as it is"}),
    "constants_used": Action(
        meaning="The numbers and software versions that every fit of a Target used.",
        parameters={
            "constants": f"{_CONSTANTS}. Empty for any run but explore's, whose own rows give "
                         "each number their fits used",
            "versions": "the version of each piece of software the run used"}),
    # The search.
    "target_gate_read": Action(
        meaning="A Target was compared with shuffled copies of itself before its search.",
        columns=("target", "evidence"), parameters={
            "p": "the share of shuffled copies that did at least as well as the real values, "
                 "with the real values counted as one of them; empty where the gate didn't run",
            "copies": "how many shuffled copies it was compared with"},
        may_fill={"p_within": "the same share where values were shuffled only within each "
                              "Unit; empty where that wasn't tried"}),
    "search_option_chosen": Action(
        meaning="A stage of the search chose one of its options, on the scores of a stand-in "
                "model, which tries them for the models that take its choice, or of the model "
                "itself, for whether its skewed number columns are straightened first.",
        columns=("target", "answer", "evidence"),
        parameters={
            "stage": "what was being chosen",
            "stand_in": "the model that tried the options, for the models that take its "
                        "choice; for the preparation stage, for itself alone",
            "compared_with": _COMPARED_WITH},
        may_fill={"losses": _LOSSES} | _COLUMNS_LEFT_OUT | _DECISION),
    "predictor_list_chosen": Action(
        meaning="The search chose a list of Predictors, for a model or for the models of a "
                "Family, over the lists beside it. A Family's models read the Family's list, "
                "whatever a stand-in chose.",
        columns=("target", "answer", "evidence"), parameters={"compared_with": _COMPARED_WITH},
        may_fill={
            "stage": "the stage of the search that chose it",
            "stand_in": "the model that tried the lists, for the models that take its choice",
            "losses": _LOSSES,
            "family": "the Family whose models read the list",
            "model": "the model fitted on both lists, where the row compares two by an interval"
            } | _COLUMNS_LEFT_OUT | _LIST_GAIN | _DECISION),
    "predictor_removed": Action(
        meaning="The search's rounds took a Predictor out of every list after a cycle.",
        columns=("target", "column", "evidence"), parameters={
            "cycle": "which of the search's passes over its lists it was removed after, from "
                     "1"}),
    # The search as a tree of branches, which `run_log.search_of` reads.
    "branch_opened": Action(
        meaning="A search of a Target opened a branch: some rows, with the columns and models "
                "it may use there. The first one is every row, and a split opens others under "
                "the branch it splits. A search with no split has the first one alone.",
        columns=("target",), parameters=_OF_A_BRANCH | {
            "parent": "the id of the branch it was split from; empty for a first one",
            "depth": "how many splits are above it; 0 for a first one",
            "rule": "which rows it holds, in words, such as all rows",
            "rows": "how many of its rows are in each part of the Split",
            "measure": "the loss its fits are compared by, where smaller is better",
            "columns": "the columns its models may read; empty where that is every one offered",
            "graphs": "each Causal graph that limits those columns, by its version",
            "models": "the models it may fit, by their names in the models table",
            "models_left_out": "why each other model can't be the answer there, by its name; "
                               "one of them can still be fitted as a stand-in"},
        may_fill={"units": "the units of that loss, where it is in the Target's own and the "
                           "Objective names them",
                  "not_searched": "true where the search passed the branch by, and the reason "
                                  "says why",
                  "unsupported": "why a category has no search of its own: too_few_rows or "
                                 "too_few_outcomes on Training; no_validation_rows; unseen, "
                                 "where no Training row has it; or missing, for the rows with "
                                 "no category",
                  "routing": "for a first branch, the Run file's suite.routing: auto, or the "
                             "column whose categories each get a search; left out where it is "
                             "off"}),
    "option_offered": Action(
        meaning="A stage of the search offered an option. An offer is no fit: the models that "
                "tried it have rows of their own. Where several lists give a model the same "
                "Predictors, it is fitted on them once, under one list's name: the search's "
                "table of stages gives the others as `same_list_as`.",
        columns=("target",), parameters=_AT_A_STAGE | {
            "score": "its score by a cheap measure, before any fit; empty where it has none"}),
    "option_refused": Action(
        meaning="The search refused a model an option before its fit, so none took a number. "
                "An empty option is the whole model, refused before its settings were tried. "
                "An empty model is every model: the option couldn't be made for the column the "
                "reason names.",
        columns=("target",), parameters=_AT_A_STAGE | {
            "model": "the kind of model, as the models table names it"}),
    "option_scored": Action(
        meaning="The search asked for a model's score with an option, from a fit it made then "
                "or one it had made.",
        columns=("target",), parameters=_AT_A_STAGE | {
            "model": "the kind of model, as the models table names it. One in the branch's "
                     "`models_left_out` can be here as a stand-in, which tries options for "
                     "other models",
            "fit": "the fit's number in the run. One option can have several fits, and the "
                   "model_tried row of each says what it read",
            "read_back": "true where an earlier row of the search is about the same fit",
            "score": "its Validation loss, at every digit, where smaller is better; empty "
                     "where it has none",
            "low": "the lower end of the loss's interval; empty where the step kept none",
            "high": "the upper end of the loss's interval; empty where the step kept none"}),
    "option_chosen": Action(
        meaning="A stage of the search took one of its options, for a model, for the models of "
                "a Family, or for the branch. The same choice can have a row of "
                "search_option_chosen, predictor_list_chosen or settings_chosen too, which "
                "says more of what it was compared with.",
        columns=("target",), parameters=_AT_A_STAGE | {
            "model": "the kind of model or the Family it was chosen for; empty for the branch "
                     "itself",
            "decision": "the id of this choice among the search's steps. The register's "
                        "`decision` is the id of a row of another action, such as "
                        "search_option_chosen",
            "fit": "the number of the fit whose score it had; empty where it rests on none",
            "score": "that fit's Validation loss, at every digit; empty where there is none"},
        may_fill={
            "gain": "how much lower the other option's Validation loss was than that of the "
                    "option the search had, on the same rows, so below 0 where it was "
                    "higher; empty where only its interval was kept",
            "gain_low": "the lower end of the gain's interval",
            "gain_high": "the upper end of the gain's interval",
            "tolerance": "what the lower end had to be above for the other option to be taken",
            "opens": "the ids of the branches a split opened",
            "closes": "the ids of the branches it took away, each with those under it"}),
    "set_frozen": Action(
        meaning="A whole answer for a Target was settled: which fit serves which rows.",
        columns=("target",), parameters={
            "set": "the set's id",
            "branches": "the number of the fit that serves each branch, by the branch's id",
            "fits": "the number of every fit in the set",
            "fallback": "the number of the fit that serves a row no branch does"}),
    "settings_chosen": Action(
        meaning="A searched model's settings: the search's choice, or the Run file's.",
        by=(TOOLBOX, PERSON), columns=("target", "model", "evidence"),
        parameters={"settings": "each setting's value, by its name"},
        may_fill={
            "tried": "how many groups of settings the search tried; 0 where the Run file set "
                     "them",
            "loss": "the Validation loss it was chosen by, to 4 significant digits, where "
                    "smaller is better"} | _DECISION),
    # The models.
    "model_tried": Action(
        meaning="A fit began, and took the run's next number. There is a row for each: the "
                "models of the leaderboard, each fit the search compared, and those that only "
                "help, such as a learning curve's. The Data packet's model-register.csv is "
                "made from these rows.",
        columns=("target", "model"),
        parameters={
            "fit": "the fit's number in the run",
            "full_name": "its name in plain words",
            "row": "the kind of model, as the models table names it",
            "predictors": "each Predictor it reads, in order",
            "settings": "each setting's value, by its name",
            "segment_rule": "which rows its models are for, such as all rows",
            "branch": "the id of the search it is part of: one Target's, on the rows of its "
                      "rule",
            "sample": "how to draw the rows it was fitted on: how many, of how many, how and "
                      "by which seed, with a hash of the Training rows it was offered",
            "rows_read": "how many rows it was fitted on",
            "scores": "its loss on the Validation rows the search scored it on, with the "
                      "interval's ends; empty where it has none. The loss is the measure the "
                      "Target's leaderboard ranks by first, such as the median miss, counted "
                      "so that smaller is better. Its training loss is the same measure on the "
                      "rows it was fitted on, or on a random sample of them where they are "
                      "more than the Validation rows",
            "hash": "a hash of all it was fitted on and with: the same in two runs that made "
                    "the same fit with the same version"},
        may_fill={
            "predicts": "the column it predicts, where that isn't the Target: a Causal graph's "
                        "Node",
            "failed": "true where the fit came to nothing, and the reason says why",
            "stands": "false for a fit from before a change of the run that the models step "
                      "neither made nor read when it last ran; not there for any other",
            "decision": "the id of the choice that kept it or passed it over, which can be the "
                        "one that kept another fit in its place; the other row with the same "
                        "`decision` gives the reason"}),
    "model_fitted": Action(
        meaning="A model was fitted, on these Predictors, settings and rows.",
        columns=("target", "model"),
        parameters={
            "row": "the kind of model, as the models table names it",
            "predictor_set": "the name of its set of Predictors, which ends its identifier: "
                             "full is every Predictor offered, and searched, with a number, "
                             "one the search chose",
            "predictors": "each Predictor it reads, in order",
            "settings": "each setting's value, by its name",
            "rows_read": "how many rows of each part of the Split it read",
            "class_balance": "how the classes were balanced for the fit",
            "straightened": "the number Predictors read through a power first, such as a log; "
                            "each power is learned on Training rows",
            "preparation": "how its number columns are prepared: as_is reads them as they "
                           "are, which a model that scales then scales by mean and spread, "
                           "and straightened puts each skewed one through a power first",
            "reads_interactions": "whether it reads interactions",
            "filled": "its Predictors that had missing values filled",
            "run_made_predictors": "whether explore made any Predictor for this Target, "
                                   "whether or not this model reads one"},
        may_fill={
            "search_list": "the search's name for the Predictor list it was fitted on",
            "causal_graph": "the Causal graph it was fitted on; empty for any other model",
            "kernel_columns": "how many columns the kernel SVM made, where the rows allowed "
                              "fewer than its setting",
            "reads_components": "whether k-nearest neighbours read principal components",
            "fit": "the fit's number in the run, which names its files",
            "full_name": "its name in plain words",
            "branch": "the id of the category's own search that made it; not there for a model "
                      "of every row",
            "segment_rule": "which rows that search read, and the model is for, such as site "
                            "is north; there where `branch` is"} | _WEIGHT_FILES | _DECISION),
    "model_scored": Action(
        meaning="A model was scored on one part of the Split. A Replay script is checked "
                "against these scores, so they keep every digit, and a fit made again can add "
                "a row whose scores differ from the earlier row's only by rounding.",
        columns=("target", "model", "evidence"), parameters={
            "part": "the part of the Split",
            "scores": "each score with its interval's ends, by its measure, at every digit"}),
    "statistics_kept": Action(
        meaning="The counts and sums behind a score were kept: a row for each fit on each part "
                "of the Split it was scored on, and for each set of fits, all it served and "
                "then each branch that served. A search has one branch today, so those two "
                "rows of a set differ only in route. A fit that has a Model card has its "
                "predictions in the Data packet's kept-predictions tables. Any other fit's "
                "aren't kept: its own row, model_tried, says how to fit it again.",
        columns=("target",), parameters={
            "fit": "the fit's number; empty for a set",
            "set": "the set's id; empty for a fit",
            "part": "the part of the Split",
            "population": "which rows were scored: those of the branch with this id",
            "route": "for a set, the id of the branch that served the rows counted here; empty "
                     "where all that the set served are counted, and for a fit",
            "policy": "how a chance becomes a class: its name; the threshold on the chance of "
                      "yes, and at_threshold, the class of a chance equal to it; and the "
                      "stated costs, by actual class and then decided class, in cost_units. "
                      "With costs and no threshold, a row gets the class with the least "
                      "expected cost",
            "rows": "counts of the part's rows. eligible: could be scored. scored: were. "
                    "predicted: had a prediction. excluded: the rest, each under one reason. "
                    "no_target: no known outcome. incomplete: no Unit, or no value in a column "
                    "a model of this comparison needs. not_in_sample: left out of the random "
                    "sample that was read to score the fit. no_prediction: the model gave "
                    "none. scored_weight: the summed weight of the rows scored, empty where "
                    "they have none",
            "units": "how many Units the rows scored are of",
            "raw": "the counts and sums, each row counted once. A sum is over the rows, where "
                   "measures has the mean of the same thing: log_loss of log_loss, and brier "
                   "(of classes) or mean_squared_error (of a number) of squared_error. For "
                   "classes: matrix, a list for each actual class of how many rows were "
                   "predicted as each; the summed "
                   "log_loss and squared_error of the chances; and, with costs, the summed "
                   "cost and cost_by_error, laid out as matrix. For a number: the summed "
                   "error, actual less predicted, absolute_error and squared_error; "
                   "mean_actual; and variation, the summed squared distances of the actual "
                   "values from it",
            "weighted": "the same with each row counted by its stratum weight; empty where the "
                        "rows have none",
            "measures": "each measure worked out from these rows, weighted where they are, by "
                        "its name; empty where it has no value. What each is a share of is in "
                        "rows and in raw, or weighted. For a number, a miss is the actual "
                        "value less the predicted one, and its size leaves out the sign. bias: "
                        "the median miss. mean_error: the mean miss, which can have the other "
                        "sign. median_error: the median size of a miss. p90_error: the size "
                        "that 90% of the misses are within. interval_coverage: the share of "
                        "rows inside their prediction interval. For classes, prevalence: the "
                        "share of rows of the class. recall: the share of those predicted as "
                        "it. specificity: the share of the other rows not predicted as it. "
                        "precision: the share of the rows predicted as it that are. f1: recall "
                        "and precision in one number, their harmonic mean. balanced_accuracy: "
                        "the mean recall of the classes. auc: how often a row of the class has "
                        "a higher chance of it than a row of another, a tie counted as half. "
                        "calibration: the share of rows of the class less its mean chance, so "
                        "0 is best. brier: the mean squared miss of the chances. log_loss: the "
                        "mean of minus the log of the chance given to the actual class. cost: "
                        "the mean cost of a row",
            "reasons": "why each measure without a value has none, by its name",
            "interval": "what a measure's interval is worked out from, since its ends aren't "
                        "kept here: whole Units drawn at random, resamples times, from this "
                        "seed, at this confidence level. raw_statistics.statistics_of takes "
                        "the three. The published scores' intervals are in model_scored",
            "rows_hash": "a hash of the rows scored: the same for two fits scored on the same "
                         "rows"},
        may_fill={
            "classes": "a Target of classes' own, in the order of matrix",
            "positive": "a yes/no Target's positive class, which its rates are of",
            "by_class": "each class's own measures, for a Target of several classes",
            "ceiling": "on Confirmation, an estimate of how much of the predictable part of "
                       "the Target the model predicts: the low and high ends of a range, in "
                       "percent, or the reason there is none. performance-log.csv has it as "
                       "share_of_ceiling_low and share_of_ceiling_high",
            "beside_all_rows": "for a category's leading model, its summed squared_error on "
                               "the Validation rows that it and the all-rows model can both "
                               "predict, and that model's, all_rows_squared_error, weighted "
                               "where the rows are"}),
    "model_refused": Action(
        meaning="A check of k-nearest neighbours refused that model for a Target. The fit was "
                "made, and was then left out of the scores, the ranking and the saved models. "
                "A score in the reason is the check's own, on a sample or a list that can "
                "differ from the fit's.",
        columns=("target", "model", "evidence")),
    "model_not_scored": Action(
        meaning="A model was fitted but couldn't be scored on Validation, so it has no score "
                "and no rank.",
        columns=("target", "model", "evidence")),
    "model_kept": Action(
        meaning="The search's rounds kept a model, judged by its best fit.",
        columns=("target", "model", "evidence"), parameters=_GAIN, may_fill=_WEIGHT_FILES),
    "model_dropped": Action(
        meaning="The search's rounds dropped a model, judged by its best fit.",
        columns=("target", "model", "evidence"), parameters=_GAIN, may_fill=_WEIGHT_FILES),
    "model_unranked": Action(
        meaning="A fit was scored and left out of the ranking.",
        columns=("target", "model", "evidence")),
    "model_picked": Action(
        meaning="A model came first on a Target's leaderboard, or on the one of its class.",
        columns=("target", "model", "evidence"),
        may_fill={"class": "the class whose leaderboard it is, where a Target of several has "
                           "one for each"}),
    "warning_given": Action(
        meaning="The run warned about something that a Target's results rest on: its data or "
                "its models.", columns=("target", "evidence"),
        may_fill={"series": "the weekly series it is about, for a forecast"}),
    "node_compared": Action(
        meaning="A dataset got its place in the order that shows what each one adds.",
        columns=("target", "dataset", "evidence"), parameters={
            "place": "its place in the order, from 1",
            "order_set_by": "what set the order"}),
    "confirmation_opened": Action(
        meaning="The Confirmation part was read, for the check it was held back for.",
        columns=("target",)),
    # What effects read and chose.
    "graph_read": Action(
        meaning="Effects read a Causal graph the Run file names. The graph is assumed, not "
                "shown: each estimate under it is the exposure's effect only if the graph is "
                "right.",
        by=(PERSON,), columns=("evidence",), parameters=_GRAPH | {
            "nodes": "each Node in time order, the Target's last: whether it can be measured, "
                     "its datasets with their columns and Unit key, its exposures, and the "
                     "columns recorded before them",
            "edges": "each arrow, as the Node it leaves and the Node it points into",
            "nodes_left_out": "the Nodes no model reads, since they can't be measured or their "
                              "dataset was left out",
            "found_by_search": "whether the graph search found it, so that it is estimated on "
                               "the Confirmation part only"}),
    "units_built": Action(
        meaning="Effects built one row for each Unit from every Node's dataset.",
        by=(PERSON,), columns=("evidence",), parameters={
            "outcome_time": "the column that says when a Unit's outcome was known; empty where "
                            "there is none",
            "cutoff_column": "the column of the earlier time that values must be known by; "
                             "empty where that is the outcome's own",
            "follow_up_days": "how many days a Unit was given to reach its outcome; empty for "
                              "no limit",
            "keyless_lag_days": "how many days earlier a Node with no Unit key is read",
            "units": "how many Units there are"},
        may_fill={
            "units_left_out": "how many Units were left out",
            "units_without_outcome_time": "how many Units have an outcome and no time for it"}),
    "graph_checked": Action(
        meaning="Two Nodes a graph leaves unjoined were measured on the Validation part: once "
                "the Nodes drawn into either are held fixed, they should be unrelated.",
        columns=("evidence",), parameters=_GRAPH | {
            "first_node": "the earlier Node", "second_node": "the later Node",
            "given": "the Nodes held fixed",
            "contradicted": "whether the data contradict the graph on this pair"},
        may_fill={
            "strength": "how related the two stay, from 0 to 1; empty where it couldn't be "
                        "measured",
            "low": "the lower end of the strength's interval",
            "high": "the upper end of the strength's interval",
            "threshold": "the strength that contradicts the graph",
            "rows_read": "how many Units it read, or days where a Node has no Unit key"}),
    "graph_not_checked": Action(
        meaning="Two Nodes a graph leaves unjoined couldn't be checked against the data, for "
                "this reason.",
        columns=("evidence",), parameters=_GRAPH | {
            "first_node": "the earlier Node", "second_node": "the later Node",
            "given": "the Nodes that would be held fixed"}),
    "graph_searched": Action(
        meaning="Effects searched the Training part for a graph.",
        columns=("evidence",), parameters={
            "ran": "whether the search ran at all",
            "stopped_early": "whether its time limit stopped it before its last round",
            "tests": "how many tests it made",
            "time_limit_minutes": "the time the Run file allows it",
            "found": "each link it found, as the earlier Node and the later one"},
        may_fill={"largest_set_tested": "the most columns it held fixed at once; empty where "
                                        "it didn't run"}),
    "adjustment_set_chosen": Action(
        meaning="The graph says what the estimate of an exposure's effect holds fixed. A route "
                "is a chain of arrows that joins two Nodes, whichever way each arrow points. "
                "It is open where it can make the two look related. What it says holds only "
                "if the graph is right.",
        columns=("column", "evidence"), parameters=_ESTIMATED_FOR | {
            "held_fixed": "the columns its model holds fixed; empty for none. Within a "
                          "Segment, one that takes a single value there is left out",
            "reasons": "why each of them is held fixed",
            "minimal_held_fixed": "the fewest columns the graph allows, for a second estimate "
                                  "that checks the first; empty where the graph needs none "
                                  "held fixed",
            "left_out": "the other columns of its own Node, which aren't held fixed"},
        may_fill={"reaches_target": "whether the graph draws a path from its Node to the "
                                    "Target. Where not, the estimate checks the graph"}),
    "effect_estimated": Action(
        meaning="An exposure's effect was estimated for a Target under a graph. It is the "
                "effect only if the graph is right. The row keeps every digit, for a script to "
                "be checked against.",
        columns=("target", "column", "evidence"),
        parameters=_ESTIMATED_FOR | _PARTS_READ | _HOW_ESTIMATED | {
            "segment": "the Segment it is for, or every Unit",
            "model": "OLS for a number Target, Logit for a yes/no one, or MCB for a category "
                     "exposure, whose levels are each compared with one of them",
            "contrast": "the two values the exposure moves between; empty for a category",
            "estimate": "the change in the Target across that contrast, in the Target's own "
                        "units, or in percentage points for a yes/no one",
            "low": "the lower end of its interval", "high": "the upper end of its interval"},
        may_fill=_P_VALUES | _MADE_AGAIN | {
            "p_value": "the test's p-value; empty where there is none. For a category "
                       "exposure it is of one test of whether its levels differ at all, and "
                       "the interval is of the two levels in contrast_text, so the two can "
                       "disagree",
            "contrast_text": "what was compared, in words: for a category, the two levels, "
                             "the estimate being the first's less the second's",
            "levels_compared": "for a category, those two levels: the one the estimate is of, "
                               "then the one it is compared with. They are the best level, or "
                               "the one with the most Units where the Run file says neither "
                               "way is better, and the level furthest from it, never Other. "
                               "On the Confirmation part they are the earlier estimate's two. "
                               "Empty for any other exposure",
            "better": "the direction the Run file says is better; empty where it names none",
            "units": "the units of the estimate; empty where the Run file names none",
            "rows_left_out": "how many Units lack a value it needs",
            "reaches_target": "whether the graph draws a path from the exposure's Node to the "
                              "Target. Where not, the estimate checks the graph",
            "risk_ratio": "for a yes/no Target, the share of yes at the contrast's high end "
                          "over that at its low end",
            "risk_ratio_low": "the lower end of the ratio's interval",
            "risk_ratio_high": "the upper end of the ratio's interval",
            "minimal_held_fixed": "the columns the second estimate holds fixed, the fewest the "
                                  "graph allows",
            "minimal_estimate": "the second estimate",
            "minimal_low": "the lower end of the second estimate's interval",
            "minimal_high": "the upper end of the second estimate's interval",
            "sensitivity": "how strong something not measured would have to be to explain the "
                           "estimate away. For a yes/no Target it is the E-value, a ratio "
                           "from 1 up, where 1 means very little would do. For a number it "
                           "is the robustness value, a share from 0 to 1, where 0 means very "
                           "little would do. The Statistics guide explains both",
            "interval_sensitivity": "the same, for its interval to reach no change"}),
    "effect_not_estimated": Action(
        meaning="An exposure's effect couldn't be estimated for a Target, for this reason.",
        columns=("target", "column", "evidence"), parameters=_ESTIMATED_FOR | _PARTS_READ | {
            "segment": "the Segment it was for, every Unit, or the column whose every Segment "
                       "the graph rules out"}),
    "dependence_tested": Action(
        meaning="Whether an exposure's effect depends on another column was tested.",
        columns=("target", "column", "evidence"),
        parameters=_ESTIMATED_FOR | _PARTS_READ | _HOW_ESTIMATED | {
            "modifier_node": "the other column's Node",
            "modifier": "the other column",
            "cuts": "the values a number is cut into groups at; empty for a category",
            "groups": "the two groups compared, the one with the larger effect first",
            "contrast": "the two values the exposure moves between",
            "found": "whether the test found that the effect depends on it",
            "difference": "the first group's effect less the second's",
            "low": "the lower end of the difference's interval",
            "high": "the upper end of the difference's interval"},
        may_fill=_P_VALUES | _MADE_AGAIN | {
            "group_effects": "the effect in each group, by the group's name",
            "detectable": "the smallest true difference the test would find at least 80% of "
                          "the time",
            "listed_with": "a closely related column whose stronger find this one is read "
                           "with; empty for none"}),
    "dependence_not_tested": Action(
        meaning="Whether an exposure's effect depends on another column wasn't tested, for "
                "this reason.",
        columns=("target", "column", "evidence"), parameters=_ESTIMATED_FOR | _PARTS_READ | {
            "modifier_node": "the other column's Node", "modifier": "the other column"}),
    "graph_question_asked": Action(
        meaning="The data disagree with a graph, which asks the person one question about it. "
                "The row's column is the exposure whose estimate the answer could change, and "
                "the question is about the columns in its parameters. The second estimate "
                "shows what the answer could change.",
        columns=("target", "column", "evidence"), parameters=_GRAPH | {
            "node": "the Node in question",
            "columns": "its columns in question",
            "question": "the question",
            "depends_on_answer": "whether the second estimate is outside the first's interval, "
                                 "or compares other levels",
            "held_fixed_with_column": "what the second estimate holds fixed; empty where none "
                                      "was made",
            "estimate_with_column": "the second estimate, with the columns in question held "
                                    "fixed too; empty where none was made",
            "low_with_column": "the lower end of its interval",
            "high_with_column": "the upper end of its interval"}),
    # What experiment read and chose.
    "design_read": Action(
        meaning="Experiment read the design of the Factors the Run file names.",
        by=(PERSON,), columns=("evidence",), parameters={
            "factors": "the columns set at random",
            "levels": "each Factor's levels, in order",
            "kind": "the kind of design",
            "replicated": "whether any combination of levels, or any level of a single "
                          "Factor, was run more than once",
            "aliases": "each pair of terms the design can't tell apart, the one kept first"},
        may_fill={"empty_cells": "the combinations of levels with no rows"}),
    "randomization_checked": Action(
        meaning="Experiment checked that the groups look as random assignment would leave "
                "them. A check warns and stops nothing.",
        columns=("evidence",), parameters={
            "check": "sample_ratio for the groups' sizes, or balance for a column measured "
                     "before treatment",
            "warnings": "what it warned of; empty for nothing"},
        may_fill={
            "factors": "for the groups' sizes, the Factors whose levels make the groups",
            "planned_shares": "the share of rows each group was to get; empty where the Run "
                              "file plans none, which reads as equal shares",
            "p_value": "the chi-square test's p-value",
            "rows": "how many rows each group got",
            "factor": "for balance, the Factor whose groups were compared",
            "differences": "for balance, each two groups' standardized mean difference: the "
                           "first-named group's mean less the second's, in standard "
                           "deviations"}),
    "design_fitted": Action(
        meaning="Every effect was read from one model for each Target. It keeps every digit, "
                "for a script to be checked against.",
        columns=("target", "evidence"), parameters={
            "model": "OLS for a number Target, or Logit for a yes/no one",
            "terms": "the terms fitted: each Factor, and the interactions",
            "terms_left_out": "why each other term wasn't fitted, by its name",
            "clustered_by": "the column that was assigned at random, which the standard errors "
                            "are clustered by; empty where each row was",
            "intent_to_treat": "whether the effects are of being assigned, since some rows "
                               "didn't get their assignment",
            "rows_read": "how many rows the model read",
            "confidence": "the confidence level of the intervals",
            "effects": "each effect with its interval's ends, lower and upper, by its name "
                       "in the effects table, in the Target's own units, or in percentage "
                       "points for a yes/no one"},
        may_fill={
            "randomized_by": "the column the Run file says was assigned at random, whose "
                             "missing values leave a row out; empty where it names none",
            "lenth_pse": "Lenth's pseudo standard error, where no combination was run twice; "
                         "empty for any other design",
            "lenth_margin": "the size an effect must pass to be told from the noise, worked "
                            "out from lenth_pse; empty where that is"}),
    "term_tested": Action(
        meaning="A term of the design was tested once.",
        columns=("target", "evidence"), parameters=_P_VALUES | {
            "term": "the term: a Factor, or an interaction of several",
            "method": "the test",
            "declared": "whether a hypothesis in the Run file names it. A declared term is "
                        "adjusted by Holm, and any other by Benjamini-Hochberg"}),
    "levels_compared": Action(
        meaning="A Factor's levels were each compared with the best one, or, where the Run "
                "file doesn't say which way is better, with the one with the most rows.",
        columns=("target", "column", "evidence"), parameters={
            "better": "the direction the Run file says is better; empty where it names none",
            "best": "the level that did best here; empty where no direction is better. "
                    "Another level can be as good: read tied_for_best",
            "held_fixed": "the other Factors, which adjusted_spread takes out; empty for a "
                          "yes/no Target",
            "rows_read": "how many rows it read"},
        may_fill={
            "reference": "the level each is compared with",
            "tied_for_best": "the other levels not shown to be worse than the best; empty for "
                             "none, or where no direction is better",
            "folded_into_other": "the levels read together as one level, Other, most rows "
                                 "first; empty where each level was read by itself",
            "warnings": "what it warned of; empty for nothing",
            "levels": "each level's estimate, its difference from the reference with the "
                      "interval's ends (low and high), its spread with the interval's ends "
                      "(spread_low and spread_high), and its adjusted_spread, with the "
                      "other Factors held fixed. For a yes/no Target the estimate, the "
                      "difference and its interval are shares of 1, so 0.139 here is 13.9 "
                      "percentage points in design_fitted"}),
    # What forecast read, chose and forecast.
    "series_built": Action(
        meaning="Forecast made a measure's weekly series and held out its last weeks.",
        by=(PERSON,), columns=("target", "dataset", "evidence"), parameters={
            "how": "how a week totals the measure: sum, mean or count",
            "date_column": "the date whose weeks, starting on Monday, it goes by",
            "grouping_column": "the column whose levels each get a series; empty for one "
                               "series of all rows",
            "series": "each series, in order",
            "read_as_other": "the levels read together as one series, named Other with how "
                             "many they are, most rows first; empty for none",
            "horizon": "how many weeks ahead are forecast",
            "parts": "how many weeks each part has, and its first and last week by its Monday: "
                     "training, which the methods are fitted to; validation, which chooses the "
                     "method; and confirmation, held out to check it once",
            "unit_key": "the column that says which Unit each row is of, by which the Replay "
                        "script tells a newer row from one the run already counted; empty for "
                        "none"}),
    "forecast_method_kept": Action(
        meaning="A method was kept for a series: the one with the lowest error over the "
                "Validation weeks where it beats seasonal naive (the same week a year before) "
                "and the weeks show a pattern, and seasonal naive otherwise.",
        columns=("target", "evidence"), parameters=_SERIES | {
            "kept": "the method kept",
            "scores": "each method tried, by its name, with its error over the Validation "
                      "weeks: mae, the mean absolute error in the measure's units, and mase, "
                      "that error over the one seasonal naive makes across all the weeks "
                      "before Confirmation, so seasonal naive's own mase need not be 1",
            "left_out": "each method not tried or not fitted, with why; empty for none. The "
                        "Report warns of each too, so a warning_given row says it again",
            "pattern_p_value": "the p-value of the test for a pattern in the weeks before "
                               "Confirmation. At 0.05 or more, seasonal naive is kept whatever "
                               "the scores",
            "shape": "the kept method's shape. For ETS, and for STL once its yearly shape is "
                     "taken out: the trend, add for a straight one or empty for none, and "
                     "whether it is damped. For ARIMA: how many earlier weeks it reads, how "
                     "many times the weeks are differenced and how many earlier errors it "
                     "reads. Empty for seasonal naive",
            "fourier_pairs": "how many pairs of a sine and a cosine of the year ARIMA reads; 0 "
                             "for none",
            "refits_failed": "where the method couldn't be fitted again to the later weeks, so "
                             "its earlier fit was used: confirmation, forecast or both; empty "
                             "for neither"}),
    "forecast_scored": Action(
        meaning="The kept method was fitted again to the weeks before Confirmation and scored "
                "once on the Confirmation weeks.",
        columns=("target", "evidence"), parameters=_SERIES | {
            "method": "the kept method", "weeks": "how many weeks it was scored on",
            "mae": "its mean absolute error there, in the measure's units",
            "mase": "that error over the one seasonal naive makes across all the weeks before "
                    "Confirmation; empty where that is 0",
            "inside_80": "how many of the weeks fell inside its 80% interval",
            "inside_95": "how many of the weeks fell inside its 95% interval"}),
    "forecast_made": Action(
        meaning="The kept method was fitted again to every week and forecast the weeks ahead.",
        columns=("target", "evidence"), parameters=_SERIES | {
            "method": "the kept method", "horizon": "how many weeks ahead it forecast",
            "interval_multiples": "how many of the method's standard errors its 80% and 95% "
                                  "intervals reach each way: what held that share of its "
                                  "misses over the Validation weeks. With few such weeks the "
                                  "two can be nearly equal, and far from the 1.28 and 1.96 of "
                                  "a normal curve",
            "first_week_ahead": "the first week ahead, by its Monday, with its forecast, its "
                                "intervals, and the model's own intervals (model_), which take "
                                "its misses to follow a normal curve"}),
    # What periods searched, tested and compared.
    "periods_searched": Action(
        meaning="Periods searched a Clean dataset along a date, from one Target's Predictors "
                "and never from the Target.",
        by=(PERSON,), columns=("target", "dataset", "evidence"), parameters=_SEARCH | {
            "date_column": "the date it searches along",
            "predictors": "the columns whose changes it looks for",
            "grouping_column": "the column whose group it searches apart; empty for every row",
            "derived_sets": "the Derived sets of the Clean dataset it reads too",
            "rows": "how many rows it reads"}),
    "periods_not_searched": Action(
        meaning="A search had too few weeks (or days) to find Periods in, so its rows are "
                "taken as one Period.",
        columns=("target", "evidence"), parameters=_SEARCH | {
            "grain": "whether it goes by week or by day",
            "weeks": "how many weeks it has with rows, or days where grain is day"}),
    "period_count_chosen": Action(
        meaning="A search found how many Periods fit its dates best: where more Periods stop "
                "making the weeks inside each much more alike. Whether they are real is the "
                "test's to say (periods_tested).",
        columns=("target", "evidence"), parameters=_SEARCH | {
            "grain": "whether it goes by week or by day",
            "count": "how many Periods it found",
            "runner_up": "the next best count",
            "marked_by_bic": "the count another score, a modified BIC, picks; for comparison "
                             "only: where it differs, count is still the one tested",
            "first_steps": "the first day of each Period",
            "uncertain_first_steps": "those of them that a second way of searching puts more "
                                     "than one week (or day) away; empty for none"}),
    "periods_tested": Action(
        meaning="What a search found was kept or not, by a test against shuffled weeks where "
                "one could be made (tested).",
        columns=("target", "evidence"), parameters=_SEARCH | _SEED | {
            "kind": "what was tested: timeline, Periods one after another; recurring, Periods "
                    "that come back each year; or day_group, days of the week that are alike",
            "tested": "whether a test could be made; reason says why not",
            "kept": "whether they were kept, so a Period column can be made of them. Recurring "
                    "Periods seen in only two years are kept with no test (exploratory_only)",
            "share_removed": "how much nearer the weeks are to those of their own Period than "
                             "to all weeks, as a share; empty where there is no test",
            "p_value": "the share of shuffles, the data's own order counted as one, that show "
                       "Periods as clear; empty where there is no test",
            "shuffles": "how many shuffles a test draws; none were drawn where tested is false",
            "confidence": "the confidence level it is judged at: kept only where p_value is at "
                          "most 1 less this"},
        may_fill={
            "block_length": "how many weeks (or days) in a row are shuffled together; empty "
                            "where there is no test",
            "periods": "for a timeline, the Periods kept, by their labels; empty for none",
            "first_weeks": "for recurring Periods, the week of the year each begins; empty "
                           "where none was found",
            "years": "for recurring Periods, the full years of the data",
            "held_out_year": "for recurring Periods, the year they were tested on and not "
                             "found on; empty with fewer than three full years",
            "exploratory_only": "for recurring Periods, whether they were seen in only two "
                                "years and never tested",
            "day_groups": "for days of the week, the days in each group"}),
    "period_change_measured": Action(
        meaning="A Predictor was compared between two Periods in a row.",
        columns=("target", "column", "evidence"), parameters=_SEARCH | _ESTIMATE | _P_VALUES | {
            "earlier": "the earlier Period's number, from 1",
            "later": "the later Period's number",
            "measure": "what the estimate is: the later Period less the earlier one, in the "
                       "Predictor's own units",
            "interval_method": "how its interval was made",
            "rows_read": "how many rows the two Periods have",
            "weeks_or_days": "how many weeks (or days) they have, which the interval rests on",
            "label": "in-sample where the same weeks found the Periods, so it looks larger "
                     "than on new data; held out where it was measured on another year",
            "p_value": "the test's p-value; empty where label is in-sample, as the weeks that "
                       "found the Periods can't test them",
            "adjusted_p_value": "the p-value adjusted for the tests beside it; empty where "
                                "p_value is",
            "confidence": "the confidence level of its interval"}),
    "lead_offered": Action(
        meaning="A group is a Lead: every model misses it measurably more than the rows "
                "overall (each model's adjusted p-value is below 1 less the confidence "
                "level), so it is worth asking people about. It is no finding.",
        columns=("target", "column", "evidence"), parameters=_LEAD_FROM | _SEED | {
            "unit_key": "the column that says which rows are of one Unit; empty for none",
            "error_here": "the miss, in the Target's units, that 90% of the group's rows are "
                          "within",
            "error_overall": "the same for every Validation row",
            "large_miss_share": "the share of the group's rows missed by more than "
                                "error_overall, by the model shown, which is what measurably "
                                "more rests on",
            "low": "the lower end of that share's interval",
            "high": "the upper end of that share's interval",
            "large_miss_share_overall": "the same share of every Validation row",
            "largest_adjusted_p_value": "the largest, over the models, of the p-values that "
                                        "the group's share is above the share overall, each "
                                        "adjusted for the groups tested",
            "gap_closed_by_columns": "the share of the gap between the two that the Predictors "
                                     "explain. Below 0, they predict the misses worse than the "
                                     "group's median miss does, so they explain none of it",
            "not_passed": "the checks it didn't pass or that couldn't be made, for which "
                          "reason calls it a Partial Lead; empty for none. columns: a column "
                          "checked may explain the gap. not_persisted: the gap didn't last "
                          "into later data. persistence_not_testable: under 3 years of data, "
                          "too few to check that. data_checks: a problem was found in its data",
            "data_problems": "what may be wrong with its data; empty for nothing"}),
    "lead_left_out": Action(
        meaning="A group isn't a Lead: too few rows to rank, or not missed measurably more by "
                "every model.",
        columns=("target", "column", "evidence"), parameters=_LEAD_FROM),
    "leads_not_sought": Action(
        meaning="No group of a Grouping column could be a Lead in this run.",
        columns=("target", "column", "evidence")),
    "column_charted": Action(
        meaning="A column was drawn week by week on a control chart.",
        columns=("column", "dataset", "evidence"), parameters={
            "chart": "the chart's kind. i_mr is each week's mean, with limits from how far the "
                     "means move from week to week",
            "date_column": "the date whose weeks it goes by",
            "rows_read": "how many rows it read",
            "outside_within_limits": "for i_mr, how many weeks' means would fall outside "
                                     "limits made from the spread within weeks instead; empty "
                                     "where there are no such limits, or for another chart"}),
    # What describe read and chose.
    "columns_described": Action(
        meaning="Describe read these columns of the Clean dataset, on the rows of these parts.",
        by=(PERSON,), columns=("dataset", "evidence"), parameters=_PARTS_READ | {
            "parts": "the parts of the Split whose rows it reads",
            "rows": "how many rows that is",
            "types": "each column's type, by its name"}),
    "distribution_chosen": Action(
        meaning="Distributions were fitted to a measure, and the one with the lowest AIC (a "
                "score of the fit that counts its parameters against it) was ranked first.",
        columns=("column", "evidence"), parameters=_SEED | {
            "kept": "the distribution ranked first, which can still fit badly, by its name, "
                    "with its parameters and its aic. Continuous distributions and those of "
                    "counts are ranked apart, so a "
                    "column of counts can have two; empty where none was fitted",
            "compared_with": "the other distributions fitted",
            "not_fitted": "each distribution not fitted, with why",
            "rows_read": "how many rows with a value it was fitted to",
            "sample_rows": "how many rows were drawn, those with no value among them",
            "skew": "how lopsided the values are: 0 for even, above 0 for a long tail of large "
                    "values; empty where none was fitted"}),
    "pairs_ranked": Action(
        meaning="Every pair of number and category columns was measured and ranked by how "
                "strongly the two go together.",
        columns=("evidence",), parameters=_SEED | {
            "columns": "the columns paired", "left_out": _CLEAN_LEFT_OUT,
            "pairs": "how many pairs were measured",
            "with_intervals": "how many of the strongest have an interval",
            "interval_rows": "how many rows were drawn to make the intervals",
            "confidence": "the confidence level of the intervals"}),
    "headline_chosen": Action(
        meaning="The Report leads with this pair of columns, as one of the strongest found. A "
                "pair can rank among them and still be weak: read its estimate and its "
                "interval, which can reach 0.",
        columns=("evidence",), parameters=_PAIR | _ESTIMATE | _READING | {
            "place": "its place among the pairs the Report leads with, from 1. The reason says "
                     "whether it is strong: only where all of its interval is 0.5 or more from "
                     "0",
            "measure": "how the two were measured, by their types"}),
    "headline_left_out": Action(
        meaning="A pair is stronger than one the Report leads with and isn't one of them. How "
                "strong it is, with its interval, is in the table that evidence names.",
        columns=("evidence",), parameters=_PAIR),
    "collinearity_measured": Action(
        meaning="How much the number and category columns overlap was measured by each one's "
                "variance inflation factor (VIF): how many times larger the variance of its "
                "effect in a linear model is for that overlap, 1 for none. The table that "
                "evidence names has each one.",
        columns=("evidence",), parameters={
            "columns": "the columns measured", "left_out": _CLEAN_LEFT_OUT,
            "clusters": "each cluster of columns that overlap; empty for none",
            "rows_read": "how many rows it read: those with a value in every column"}),
    "adjusted_graph_fitted": Action(
        meaning="The graph of which number columns go together once the others are held fixed "
                "was fitted, or couldn't be.",
        columns=("evidence",), parameters=_SEED | {
            "columns": "the columns it was fitted to",
            "rows_read": "how many rows it read",
            "sample_rows": "how many rows were drawn, those it couldn't read among them",
            "penalty": "how hard weak links are pulled to 0, chosen by cross-validation; empty "
                       "where it wasn't fitted",
            "links": "how many links it has"}),
    "row_groups_found": Action(
        meaning="Rows alike in their measures were grouped by k-means.",
        parameters=_SEED | {
            "columns": "the measures it read",
            "group_rows": "how many rows each group has; empty where none was made",
            "sample_rows": "how many rows were drawn to find the groups"}),
    "unusual_rows_marked": Action(
        meaning="The 1% of rows that differ most from the others were marked. They stay in the "
                "data.",
        by=(TOOLBOX, PERSON), columns=("evidence",), parameters=_SEED | {
            "method": "how a row was scored: isolation_forest or mahalanobis",
            "columns": "the columns it read", "rows_scored": "how many rows it scored",
            "rows_left_out": "how many rows it couldn't score, for a value they miss",
            "rows_marked": "how many rows it marked"}),
    "drift_compared": Action(
        meaning="The parts of the Split, and the years where there is a date, were compared "
                "for columns whose values moved: by PSI (how far a column's spread of values "
                "has shifted), and the parts also by adversarial validation (how well a model "
                "tells each part from Training).",
        columns=("evidence",), parameters=_SEED | {
            "confidence": "the confidence level of adversarial validation's intervals",
            "columns": "the columns compared", "parts": "the parts compared",
            "date_column": "the date the years are read from; empty for none"}),
    "capability_read": Action(
        meaning="A measure was compared with the spec limits the Run file gives.",
        by=(PERSON,), columns=("column", "evidence"), parameters=_READING | _SEED | {
            "lower": "the lower limit; empty for none", "upper": "the upper limit; empty for "
                                                                 "none",
            "target": "the value aimed for; empty for none",
            "date_column": "the date whose weeks tell a short spread from a long one; empty "
                           "for none",
            "readings": "each measure of capability, in the Report's order, with its method, "
                        "its estimate and its interval's low and high ends",
            "has_split_units": "whether the interval of the share outside the limits draws "
                               "whole Units, those the Split kept in one part, and not rows"}),
    "top_terms_found": Action(
        meaning="The words that set the levels of a category apart in a text column were "
                "looked for. The log holds none of them.",
        columns=("column", "evidence"), parameters=_READING | {
            "grouping_column": "the category whose levels are compared",
            "terms": "how many words were found"}),
}
