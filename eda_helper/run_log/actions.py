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


# What each Workflow's log leaves out: the choices its steps make and don't log.
_NOT_LOGGED = {
    "effects": "the choices inside effects' steps, such as which columns an estimate adjusts "
               "for",
    "experiment": "the choices inside experiment's steps, such as how it fitted each effect",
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
        meaning="The run goes on without some Predictors, since their dataset can't be linked.",
        parameters={"left_out": "what the run left out, and why"}),
    "link_used": Action(
        meaning="Predictors were read from another dataset onto the Target's rows.",
        by=(TOOLBOX, PERSON), columns=("dataset", "evidence"), parameters={
            "keys": "the columns its rows are matched by",
            "columns": "the Predictors read from it: by each column's name there, the name "
                       "it has on the Target's rows"},
        may_fill={
            "onto": "the Clean dataset whose rows they were read onto",
            "summaries": "the summaries read from it, each with its kind and the column it is "
                         "of; no column where it is of the rows themselves: their count, or "
                         "the time since the last",
            "levels_kept": "for each category read with its most common levels alone, those "
                           "levels and the name the rest are read as",
            "known_at": "the column that says when a value was known; empty where the "
                        "Run file says that its values never change",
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
                "Unit key.",
        columns=("target", "column"),
        parameters={
            "type": "its type as prepare kept it, with the order of an ordinal's levels or a "
                    "date's format",
            "sources": "the columns prepare made it from; empty where it comes straight from "
                       "the Raw data",
            "is_in_dataset": "whether the Clean dataset holds it; one read from another "
                             "dataset isn't in the Target's",
            "changes": "what else was done to it, a sentence each",
            "read_as": "the type explore read it as; empty where no model was offered it"},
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
            "settings": "the numbers and levels it was given, such as a rule's thresholds; "
                        "centers with no value are learned on Training rows, and for joined "
                        "categories, is_target_mean says whether they met in too many ways for "
                        "a level each, so it is a mean of the Target",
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
            "constants": _CONSTANTS,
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
                "model, which tries them for the models that take its choice.",
        columns=("target", "answer", "evidence"),
        parameters={
            "stage": "what was being chosen",
            "stand_in": "the model that tried the options, for the models that take its choice",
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
        meaning="The run warned about a Target's models.", columns=("target", "evidence")),
    "node_compared": Action(
        meaning="A dataset got its place in the order that shows what each one adds.",
        columns=("target", "dataset", "evidence"), parameters={
            "place": "its place in the order, from 1",
            "order_set_by": "what set the order"}),
    "confirmation_opened": Action(
        meaning="The Confirmation part was read, for the check it was held back for.",
        columns=("target",)),
}
