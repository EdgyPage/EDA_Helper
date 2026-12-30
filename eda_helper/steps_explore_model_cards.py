"""The Model card of each of explore's fits, with its permutation importance, and the best
model's curves and the learning curves.
"""

from __future__ import annotations

from dataclasses import asdict, replace

from . import bayesian_network, understanding
from .artifacts import artifact_id_of, artifact_of, json_number_of
from .run_log.lineage import lineage_of, read_lineage
from .model_cards import (
    FittedWith, conformal_of, decisions_of, design_record_of, model_card_of,
)
from .records import ArtifactData, LineageEntry, StepInputs, StepResult
from .segments import leaderboard_slots_of
from .steps_explore_model_costs import COST_DECISION
from .steps_explore import _branch_of
from .steps_explore_model_details import _pooled_levels_id
from .steps_explore_model_rows import _ExploreNetwork, _named_network_of
from .suite_models import (
    EXPLANATORY_ROWS, NUMBER_TYPES, FittedModel, ModelFits, ModelRows, model_name_of,
    model_row,
)


MODEL_CURVE_DATA = "test:model-curve"
LEARNING_CURVE_DATA = "test:learning-curve"


def _fitted_with_of(profile: dict[str, object], setup: dict[str, object], decided: StepResult,
                    calibrated: ArtifactData) -> dict[str, FittedWith]:
    """What each fit was fitted with, by its name, for its Model card: the Target's design,
    the fit's search choices and how its Predictor list and its preparation were chosen, the
    decision rule from the stated costs where `decided` chose it, and its calibrated intervals
    or sets from the table `calibrated`."""
    design = design_record_of(profile, setup, setup["weights"])
    decision_id = artifact_id_of(COST_DECISION, str(setup["target"]))
    decision = artifact_of(decided, decision_id, missing_ok=True)
    decisions = {} if decision is None else decisions_of(decision.data)
    conformal = conformal_of(calibrated.data)
    list_choices = setup["search"].get("list_choices", {})
    preparation_reasons = {item["name"]: item.get("preparation_choice", "")
                           for item in setup["search"]["candidates"]}
    return {name: FittedWith(dataset=str(profile["dataset"]), design=design, choices=choices,
                             decision=decisions.get(name), conformal=conformal.get(name),
                             list_choice=list_choices.get(name, ""),
                             preparation_choice=preparation_reasons.get(name, ""))
            for name, choices in setup["search"]["choices"].items()}


def _measure_model_evidence(
        inputs: StepInputs, profile: dict[str, object], rows: ModelRows, fits: ModelFits, *,
        refusals: dict[str, str], chosen: list[str] | None, entries: list[LineageEntry],
        leaderboard: ArtifactData, shown: set[str], clusters: list[list[str]],
        fitted_with: dict[str, FittedWith], searched: dict[str, dict[str, object]],
        network: _ExploreNetwork, importances: dict[str, understanding.Importances],
        measured_then_dropped: set[str], refused_by_neighbour_check: set[str]
        ) -> list[ArtifactData]:
    """Build the cards and best model's curves. The importance of each of the `shown` models is
    put in `importances`, by the fit's name, where the search's rounds didn't measure it;
    every other card says why it has none, and where an earlier cycle measured one all the
    same (`measured_then_dropped`), and where k-nearest neighbours' own check refused the fit
    (`refused_by_neighbour_check`).
    Each card records what `fitted_with` holds for its fit, and a searched candidate's card
    its own settings, `searched` by its name."""
    lineage = [*read_lineage(inputs.study_folder / str(profile["dataset"]))[0], *entries]
    graph_pool = _pooled_levels_id(rows.target, bayesian_network.MODEL)
    suite_pool = _pooled_levels_id(rows.target)
    artifacts = []
    board = leaderboard.data
    best = "" if board.empty else str(board.iloc[0]["model"])
    for fit in fits.fits:
        if fit.name in refusals and fit.name not in fitted_with:
            continue
        fitted_rows, excluded, nodes = rows, graph_pool, None
        if fit.row == bayesian_network.MODEL:
            fitted_rows, excluded, nodes = rows.graph_rows, suite_pool, network.network
        steps = {}
        for name in fit.predictors:
            steps[name] = [entry.reason for entry in lineage_of(lineage, name)
                           if entry.artifact_id != excluded]
        refusal = refusals.get(fit.name)
        if refusal is None and fit.name in shown:
            _measure_importance(fit, rows, clusters, importances)
        importance = importances.get(fit.name)
        not_measured = None
        if refusal is None and importance is None:
            not_measured = (
                f"This fit ranks below the top {leaderboard_slots_of(inputs.run_file)} slots "
                f"on every leaderboard of {rows.target}, and the search didn't need its "
                "importance. To measure it, raise suite.leaderboard and run explore again.")
        card_rows = fitted_rows
        if fit.name in searched:
            card_rows = replace(fitted_rows, settings={**fitted_rows.settings,
                                                       fit.row: searched[fit.name]})
        artifacts.append(model_card_of(
            fit, card_rows, chosen_by_only=chosen is not None and fit.row in chosen,
            lineage=steps, transforms=profile["transform_changes"], importances=importance,
            fitted_with=fitted_with[fit.name], network=nodes, refusal=refusal,
            not_measured=not_measured,
            measured_earlier=fit.name in measured_then_dropped,
            refused_by_neighbour_check=fit.name in refused_by_neighbour_check))
        if fit.name == best and importance is not None:
            artifacts.extend(_model_curves_of(fit, fitted_rows, importance))
    return artifacts


def _measure_importance(fit: FittedModel, rows: ModelRows, clusters: list[list[str]],
                        importances: dict[str, understanding.Importances]) -> None:
    """Put `fit`'s permutation importance in `importances`, by its name, where it isn't yet."""
    if fit.name in importances:
        return
    fitted_rows = rows.graph_rows if fit.row == bayesian_network.MODEL else rows
    importances[fit.name] = understanding.permutation_importances_of(fit, fitted_rows,
                                                                     clusters=clusters)


def _model_curves_of(fit: FittedModel, rows: ModelRows,
                    importance: understanding.Importances) -> list[ArtifactData]:
    """Rank supported single Predictors by score drop, keeping their order on a tie."""
    if rows.target_type not in NUMBER_TYPES and rows.target_type != "boolean":
        return []
    ranked = importance.table.sort_values("importance", ascending=False, kind="stable")
    singles = ranked.loc[ranked["predictors"].str.len() == 1]
    eligible = [names[0] for names in singles["predictors"]]
    names = [name for name in eligible if name not in rows.levels]
    n = min(importance.sample.population, understanding.MODEL_CURVE_ROWS)
    curves = []
    for name in names[:understanding.MODEL_CURVE_PREDICTORS]:
        curve = understanding.model_curve_of(fit, rows, name)
        curves.append(ArtifactData(
            id=artifact_id_of(MODEL_CURVE_DATA, rows.target, fit.name, name),
            kind="test result",
            title=f"{fit.name}'s predictions by {name}",
            caption="Predictions on the same Validation sample at each Predictor value.",
            n=n, data={"target": rows.target, "curve": asdict(curve),
                       "population": importance.sample.population, "seed": rows.seed}))
    return curves


def _learning_evidence_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                          fits: ModelFits, network: _ExploreNetwork) -> list[ArtifactData]:
    """Use one existing fit per default or requested model, or fit just the named curve."""
    added = inputs.run_file["suite"]["add"]
    requested = [name.removeprefix("learning_curve:") for name in added
                 if name.startswith("learning_curve:")]
    defaults = [EXPLANATORY_ROWS[rows.target_type], "gradient_boosting"]
    wanted = dict.fromkeys([*defaults, *requested])
    selected = {}
    for fit in fits.fits:
        if fit.row in wanted and (fit.row not in selected or fit.predictor_set == "full"):
            selected[fit.row] = fit
    artifacts = []
    for name in wanted:
        fit = selected.get(name)
        if fit is not None and name != bayesian_network.MODEL:
            artifacts.append(_learning_curve_artifact(fit, rows, profile["units"]))
        elif name in requested:
            artifacts.append(_named_learning_curve(inputs, profile, rows, network, name))
    return artifacts


def _named_learning_curve(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                          network: _ExploreNetwork, name: str) -> ArtifactData:
    """Fit an extra curve on Training while leaving the compared models as chosen."""
    model = model_row(name)
    if model.out_reason is not None:
        return _unavailable_learning_curve(rows.target, name, model.out_reason)
    if rows.target_type not in model.target_types:
        reason = f"{model.title} does not fit Targets of type {rows.target_type}."
        return _unavailable_learning_curve(rows.target, name, reason)
    if name != bayesian_network.MODEL:
        return _learning_curve_artifact(name, rows, profile["units"])
    if network.fit is None and not network.warnings:
        network = _named_network_of(inputs.study_folder, profile, [name], None,
                                    rows.level, inputs.run_file["suite"]["settings"],
                                    _branch_of(profile))
    if network.fit is None or network.rows is None:
        reason = " ".join(network.warnings) or "The graph's Target regression was unavailable."
        return _unavailable_learning_curve(rows.target, name, reason)
    fit = replace(network.fit, name=model_name_of(name, "full"))
    return _learning_curve_artifact(fit, network.rows, profile["units"])


def _unavailable_learning_curve(target: str, model: str, reason: str) -> ArtifactData:
    """Keep the reason a named curve could not be drawn with the requested Target."""
    title = f"Learning curve for {model}"
    return ArtifactData(id=artifact_id_of(LEARNING_CURVE_DATA, target, model),
                        kind="test result", title=title, caption=reason, n=0,
                        data={"target": target, "unavailable_reason": f"{title}. {reason}"})


def _learning_curve_artifact(fit: FittedModel | str, rows: ModelRows,
                             units: str) -> ArtifactData:
    """Save the scores and paired reading from refits, including unavailable intervals."""
    read = understanding.learning_curve_of(fit, rows, unit=units)
    curve = asdict(read.curve)
    curve["validation_intervals"] = [[json_number_of(low), json_number_of(high)]
                                     for low, high in read.curve.validation_intervals]
    curve["validation_scores"] = [
        json_number_of(score) for score in read.curve.validation_scores]
    interval = None
    if read.last_step_interval is not None:
        interval = [json_number_of(bound) for bound in read.last_step_interval]
    return ArtifactData(
        id=artifact_id_of(LEARNING_CURVE_DATA, rows.target, read.curve.model),
        kind="test result",
        title=f"{read.curve.model}'s Validation scores by Training size",
        caption="Validation scores and intervals from the Training sizes fitted.",
        n=read.validation_rows,
        data={"target": rows.target, "curve": curve, "measure": read.measure,
              "validation_rows": read.validation_rows,
              "training_population": read.training_population,
              "planned_training_rows": read.planned_training_rows, "training_seed": read.seed,
              "last_step_gain": json_number_of(read.last_step_gain),
              "last_step_interval": interval, "sentence": read.sentence,
              "warnings": read.warnings})
