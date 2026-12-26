"""The dictionary of the actions a run log's row can hold (`ACTIONS`), and the log's columns.

An action says what was decided. Its row gives who took it, one of the action's `by`, and fills
the `columns` and `parameters` the action must have; `log.record_action` refuses a row that
doesn't. The runner writes each row's `number` and `step`. The Data packet holds the dictionary
as `run-log-actions.csv`, beside the log."""

from __future__ import annotations

from dataclasses import dataclass

# Who can take an action.
PERSON, TOOLBOX = "person", "toolbox"
# The log's columns, in order.
COLUMNS = ("number", "step", "target", "model", "column", "dataset", "action", "by", "answer",
           "parameters", "reason", "evidence", "replaces")


@dataclass(frozen=True, kw_only=True)
class Action:
    """One action: what it means, in a sentence; who can take it; and which of the log's columns
    and which parameters its row must fill, besides its number, step and reason."""

    meaning: str
    by: tuple[str, ...] = (TOOLBOX,)
    columns: tuple[str, ...] = ()
    parameters: tuple[str, ...] = ()


ACTIONS: dict[str, Action] = {
    # A person's answers, and what they answer.
    "proposal_made": Action(
        meaning="A step proposed a change, which the Run file holds with its evidence.",
        parameters=("proposal",)),
    "proposal_accepted": Action(
        meaning="A person accepted a Proposal as it was made.",
        by=(PERSON,), parameters=("proposal",)),
    "proposal_changed": Action(
        meaning="A person accepted a Proposal with another value than the one proposed.",
        by=(PERSON,), parameters=("proposal", "new_value")),
    "proposal_rejected": Action(
        meaning="A person rejected a Proposal.", by=(PERSON,), parameters=("proposal",)),
    "choice_withdrawn": Action(
        meaning="An earlier row no longer holds, and no other row takes its place.",
        columns=("replaces",)),
    # The data a run reads.
    "dataset_used": Action(
        meaning="The run read a Clean dataset the Run file names.",
        columns=("dataset",),
        parameters=("sources", "has_left_out", "has_weights", "cleaning_scripts",
                    "is_one_of_several")),
    "dataset_left_out": Action(
        meaning="The run goes on without some Predictors, since their dataset can't be linked.",
        parameters=("left_out",)),
    "link_used": Action(
        meaning="Predictors were read from another dataset onto the Target's rows.",
        columns=("dataset", "evidence"), parameters=("keys", "columns")),
    "target_read": Action(
        meaning="Explore read a Target the Run file names, as this type and by this Unit key.",
        columns=("target", "dataset", "evidence"),
        parameters=("target_type", "unit_key", "time_to_event")),
    "levels_kept": Action(
        meaning="A category is read with its most common levels, and the rest as one level.",
        columns=("target", "column", "evidence"), parameters=("levels", "other")),
    "column_read": Action(
        meaning="A column of the Clean dataset is read for a Target's models.",
        columns=("target", "column"),
        parameters=("type", "sources", "is_in_dataset", "changes", "read_as")),
    "cleaning_script_run": Action(
        meaning="A Cleaning script the Run file names changed the Raw data before it was read.",
        parameters=("script", "sha256", "source")),
    "column_changed": Action(
        meaning="A step added or changed a column, as an accepted Proposal said.",
        columns=("column", "evidence"), parameters=("sources", "proposal")),
    # The checks and the plan before any model.
    "leakage_checked": Action(
        meaning="Whether a check for a Predictor that gives the Target away ran, not what it "
                "found.",
        columns=("target", "answer", "evidence"), parameters=("check",)),
    "known_time_read": Action(
        meaning="What is known of when a Predictor's values were recorded.",
        columns=("target", "column", "answer", "evidence")),
    "search_budgeted": Action(
        meaning="The search was planned within its budget.",
        columns=("evidence",), parameters=("budget", "planned_fits")),
    # What the models read.
    "feature_made": Action(
        meaning="A Predictor was made from other columns.",
        columns=("target", "column", "evidence"),
        parameters=("kind", "sources", "settings", "fills_its_source")),
    "fill_chosen": Action(
        meaning="How a Predictor's missing values are filled for the models.",
        columns=("target", "column", "answer", "evidence"), parameters=("filled_rows",)),
    "rows_left_out": Action(
        meaning="Rows of one part of the Split that a Target's models don't read.",
        columns=("target", "evidence"),
        parameters=("part", "left_out", "incomplete", "marked_left_out")),
    "interactions_read": Action(
        meaning="Interactions were tried, and each one kept was offered to the models.",
        columns=("target", "answer", "evidence"), parameters=("kept", "tried")),
    "constants_used": Action(
        meaning="The numbers and software versions that every fit of a Target used.",
        columns=("target",), parameters=("constants", "versions")),
    # The search.
    "target_gate_read": Action(
        meaning="A Target was compared with shuffled copies of itself before its search.",
        columns=("target", "evidence"), parameters=("p", "copies")),
    "search_option_chosen": Action(
        meaning="A stage of the search chose one of its options for a stand-in model.",
        columns=("target", "answer", "evidence"),
        parameters=("stage", "stand_in", "compared_with")),
    "predictor_list_chosen": Action(
        meaning="The search chose a list of Predictors for a model over the lists beside it.",
        columns=("target", "answer", "evidence"), parameters=("compared_with",)),
    "predictor_removed": Action(
        meaning="The search's rounds took a Predictor out of every list after a cycle.",
        columns=("target", "column", "evidence"), parameters=("cycle",)),
    "settings_chosen": Action(
        meaning="The search chose a model's settings.",
        columns=("target", "model", "evidence"), parameters=("settings",)),
    # The models.
    "model_fitted": Action(
        meaning="A model was fitted, on these Predictors, settings and rows.",
        columns=("target", "model"),
        parameters=("row", "predictor_set", "predictors", "settings", "rows_read",
                    "class_balance", "reads_interactions", "filled", "run_made_predictors")),
    "model_scored": Action(
        meaning="A model was scored on one part of the Split.",
        columns=("target", "model", "evidence"), parameters=("part", "scores")),
    "model_refused": Action(
        meaning="A fit was refused, so it has no score.",
        columns=("target", "model", "evidence")),
    "model_kept": Action(
        meaning="The search's rounds kept a model, judged by its best fit.",
        columns=("target", "model", "evidence"), parameters=("gain",)),
    "model_dropped": Action(
        meaning="The search's rounds dropped a model, judged by its best fit.",
        columns=("target", "model", "evidence"), parameters=("gain",)),
    "model_unranked": Action(
        meaning="A fit was scored and left out of the ranking.",
        columns=("target", "model", "evidence")),
    "model_picked": Action(
        meaning="A model came first on a Target's leaderboard.",
        columns=("target", "model", "evidence")),
    "warning_given": Action(
        meaning="The run warned about a Target's models.", columns=("target", "evidence")),
    "node_compared": Action(
        meaning="A dataset got its place in the order that shows what each one adds.",
        columns=("target", "dataset", "evidence"), parameters=("place", "order_set_by")),
    "confirmation_opened": Action(
        meaning="The Confirmation part was read, for the check it was held back for.",
        columns=("target",)),
}
