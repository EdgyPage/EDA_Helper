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
_CONSTANTS = (
    "each number by its name: seed starts every random draw; sample_rows, quantile_sample_rows "
    "and resamples are how many rows a sampled fit reads, how many quantile regression reads "
    "and how many resamples an interval is made from; interval_ends are the two shares of them "
    "it ends at; elastic_net_folds are elastic net's folds; tree_leaf_rows and tree_leaf_share "
    "are the fewest rows, and share of rows, in a tree's leaf; svm_c and svr_c are the weight "
    "of a miss in the kernel SVM for classes and for numbers, and svr_epsilon the miss it "
    "doesn't count; smote_neighbours are the neighbours SMOTE draws between; balance_bytes and "
    "nearest_bytes are the memory SMOTE and k-nearest neighbours work in")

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

# What each Workflow's log leaves out: the choices its steps make and don't log.
_NOT_LOGGED = {
    "describe": "the choices inside describe's steps, such as the family of distributions it "
                "fitted to a column",
    "periods": "the choices inside periods' steps, such as which Periods it kept",
    "forecast": "the choices inside forecast's steps, such as which method it kept"}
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
models read, the search's choices, and each model fitted, scored, kept, dropped or picked. It
doesn't hold each group of settings the search tried and didn't take, or what the steps on
tests, Segments and Leads chose. A column that prepare left out isn't in the Clean dataset: the
prepare run's own log says who left it out."""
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
_HELD_BY_OTHERS = """\
{strong}It isn't the whole list of what this run decided.{strong} It holds the
Proposals and your answers, the columns a Proposal changed, the Cleaning scripts run, and that
Confirmation was opened, where the run had them. It doesn't hold {left_out}.
The Report describes what came of those."""


def log_contents_text(workflow: str, strong: str = "") -> str:
    """What the log of a run of `workflow` holds and what it doesn't, with the mark `strong` on
    each side of its warning."""
    if workflow == "explore":
        return _HELD_BY_EXPLORE
    if workflow == "prepare":
        return _HELD_BY_PREPARE
    if workflow == "effects":
        return _HELD_BY_EFFECTS
    if workflow == "experiment":
        return _HELD_BY_EXPERIMENT
    return _HELD_BY_OTHERS.format(left_out=_NOT_LOGGED[workflow], strong=strong)


def about_the_log(workflow: str) -> str:
    """The README's section on the log of a run of `workflow`: how to read it, what is in it
    and what isn't."""
    return _ABOUT_THE_LOG.format(held=log_contents_text(workflow, strong="**"))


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
    "levels_kept": Action(
        meaning="A category is read with its most common levels, and the rest as one level.",
        by=(PERSON,), columns=("target", "column", "evidence"), parameters={
            "levels": "the levels kept",
            "other": "the name the rest are read as"}),
    "column_read": Action(
        meaning="A column of the Clean dataset is read for a Target's models: as a Predictor, "
                "to make one, to match it to another dataset's rows, or as the Target or the "
                "Unit key. For effects it can also measure a Node, and for experiment it can "
                "be a Factor or a column the groups are compared on.",
        columns=("target", "column"),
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
            "kept": "the interactions kept", "tried": "how many were tried"}),
    "constants_used": Action(
        meaning="The numbers and software versions that every fit of a Target used.",
        columns=("target",), parameters={
            "constants": f"{_CONSTANTS}. Empty for effects and experiment, whose own rows give "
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
        may_fill={"losses": _LOSSES} | _COLUMNS_LEFT_OUT),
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
            } | _COLUMNS_LEFT_OUT | _LIST_GAIN),
    "predictor_removed": Action(
        meaning="The search's rounds took a Predictor out of every list after a cycle.",
        columns=("target", "column", "evidence"), parameters={
            "cycle": "which of the search's passes over its lists it was removed after, from "
                     "1"}),
    "settings_chosen": Action(
        meaning="A searched model's settings: the search's choice, or the Run file's.",
        by=(TOOLBOX, PERSON), columns=("target", "model", "evidence"),
        parameters={"settings": "each setting's value, by its name"},
        may_fill={
            "tried": "how many groups of settings the search tried; 0 where the Run file set "
                     "them",
            "loss": "the Validation loss it was chosen by, to 4 significant digits, where "
                    "smaller is better"}),
    # The models.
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
            "reads_components": "whether k-nearest neighbours read principal components"
            } | _WEIGHT_FILES),
    "model_scored": Action(
        meaning="A model was scored on one part of the Split. A Replay script is checked "
                "against these scores, so they keep every digit, and a fit made again can add "
                "a row whose scores differ from the earlier row's only by rounding.",
        columns=("target", "model", "evidence"), parameters={
            "part": "the part of the Split",
            "scores": "each score with its interval's ends, by its measure, at every digit"}),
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
                "its models.", columns=("target", "evidence")),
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
}
