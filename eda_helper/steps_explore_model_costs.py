"""The decision explore chooses from the costs the Objective states (`objective.costs`): a
yes/no Target's threshold or a Target of classes' cost-weighted rule, with its table, cost
curve and Claim.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import intervals
from .artifacts import artifact_id_of
from .augmentation import validation_calibration_of
from .error_costs import CostAssessment, CostDecision, DecisionRows, decisions_from_costs
from .records import ArtifactData, Claim, StepInputs, StepResult
from .steps_explore import SEED, _interval_of, _opened_columns, _table_artifact
from .steps_explore_model_rows import _units_at, _weights_at
from .suite_models import CHANCE_TYPES, ModelRows, ModelScores
from .text import number_text
from .wording import inside_sentence


# How the ids of a Target's decision from the stated costs (`objective.costs`) begin: chosen
# on the Validation part, with a yes/no Target's cost curve, then checked once on the
# Confirmation part with its confusion matrix redrawn at it.
COST_DECISION = "table:cost-decision"
COST_CURVE = "table:cost-curve"
COST_CURVE_GRAPH = "graph:cost-curve"
CONFIRMATION_COST_DECISION = "table:confirmation-cost-decision"
CONFIRMATION_COST_CONFUSION = "table:confirmation-cost-confusion"
# The Statistics guide entries of a decision's Claim, by its rule (`_cost_rule_of`).
COST_ENTRIES = {
    "threshold": ("threshold-from-costs", "cost-curve", "calibration-curve",
                  "unit-resampled-interval"),
    "cost-weighted": ("cost-weighted-rule", "unit-resampled-interval"),
}


def _cost_matrix_of(run_file: dict[str, object],
                    rows: ModelRows) -> dict[str, dict[str, float | str]] | None:
    """The Target's stated costs of a decision (`objective.costs`), by actual class and then
    decided class, where the Objective states them for a yes/no or class Target; else None."""
    matrix = run_file["objective"]["costs"].get(rows.target)
    if matrix is None or rows.target_type not in CHANCE_TYPES:
        return None
    return matrix


def _cost_units_of(run_file: dict[str, object]) -> str:
    """The units the Objective states its costs in (`objective.costs.units`); "" where it
    states none."""
    return str(run_file["objective"]["costs"].get("units", ""))


def _cost_units_text(units: str) -> str:
    """The stated costs' units as a caption names them."""
    return units or "the units of your costs"


def _cost_classes_of(rows: ModelRows) -> list[str]:
    """The Target's classes as its stated costs name them: "no" and "yes" for a yes/no
    Target."""
    if rows.target_type == "boolean":
        return ["no", "yes"]
    return list(rows.classes)


def _cost_candidates_of(rows: ModelRows, scores: ModelScores,
                        leaderboards: list[ArtifactData]) -> list[str]:
    """The models a decision from the stated costs may read, best first, each one the
    Confirmation part checks: a yes/no Target's in its leaderboard's order; a Target of
    classes', whose leaderboards are by class, in order of whole-Target log loss."""
    if rows.target_type == "boolean":
        board = leaderboards[0].data
        return [str(model) for model in board.loc[board["checked_on_confirmation"], "model"]]
    checked = set()
    for board in leaderboards:
        checked.update(board.data.loc[board.data["checked_on_confirmation"], "model"])
    table = scores.table[scores.table["model"].isin(checked)].drop_duplicates("model")
    return [str(model) for model in table.sort_values("log_loss", kind="stable")["model"]]


def _decision_rows_of(study_folder: Path, profile: dict[str, object], rows: ModelRows,
                      matrix: dict[str, dict[str, float | str]], positions: np.ndarray,
                      predicted: np.ndarray) -> DecisionRows:
    """One part's rows at `positions` as a decision from the stated costs reads them: each
    row's actual class, the model's chances of each class (`predicted`), its Unit, and the
    columns the costs name for a cost row by row."""
    classes = np.asarray(_cost_classes_of(rows), dtype=object)
    chances = np.asarray(predicted, dtype=float)
    if rows.target_type == "boolean":
        chances = np.column_stack([1 - chances, chances])
    named = []
    for row in matrix.values():
        named += [value for value in row.values() if isinstance(value, str)]
    named = list(dict.fromkeys(named))
    columns = None
    if named:
        columns = {name: series.to_numpy(dtype=float) for name, series in
                   _opened_columns(study_folder, profile, named, positions).items()}
    return DecisionRows(actual=classes[rows.values[positions].astype(np.int64)],
                        chances=chances, units=_units_at(rows, positions), columns=columns)


def _cost_decision_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                      matrix: dict[str, dict[str, float | str]], positions: np.ndarray,
                      predicted: np.ndarray) -> CostDecision:
    """The decision from the stated costs, chosen on the Validation rows at `positions` from
    one model's chances (`predicted`): a yes/no Target's threshold, only where its chances
    pass the Validation calibration check, or a Target of classes' cost-weighted rule."""
    yes_no = rows.target_type == "boolean"
    validation = _decision_rows_of(inputs.study_folder, profile, rows, matrix, positions,
                                   predicted)
    calibration = None
    if yes_no:
        chances = validation.chances[:, 1]
        weights = _weights_at(rows, positions)
        calibration = validation_calibration_of(
            rows.values[positions].astype(np.int64), chances, chances, validation.units,
            seed=SEED, level=rows.level, weights=weights)
    return decisions_from_costs(validation, matrix, classes=_cost_classes_of(rows),
                                units=_cost_units_of(inputs.run_file),
                                yes_no=yes_no, calibration=calibration, level=rows.level,
                                seed=SEED)


def _cost_decision_table_of(model: str, rule: str, decision: CostDecision,
                            assessed: CostAssessment | None) -> pd.DataFrame:
    """One row: the decision `rule` from the stated costs for `model`, its threshold where it
    has one, the expected cost per row of deciding by it and by the most likely class, each
    with its interval, as `assessed` on one part, and any warning."""
    missing = (float("nan"), float("nan"))
    threshold = float("nan") if decision.threshold is None else decision.threshold
    threshold_low, threshold_high = decision.threshold_interval or missing
    cost, (cost_low, cost_high) = float("nan"), missing
    most_likely, (most_likely_low, most_likely_high) = float("nan"), missing
    if assessed is not None:
        cost, (cost_low, cost_high) = assessed.cost, assessed.cost_interval
        most_likely = assessed.most_likely_cost
        most_likely_low, most_likely_high = assessed.most_likely_interval
    warning = " ".join(text for text in (decision.warning, *decision.warnings) if text)
    return pd.DataFrame([{
        "model": model, "rule": rule, "threshold": threshold, "threshold_low": threshold_low,
        "threshold_high": threshold_high, "cost": cost, "cost_low": cost_low,
        "cost_high": cost_high, "most_likely_cost": most_likely,
        "most_likely_low": most_likely_low, "most_likely_high": most_likely_high,
        "warning": warning}])


def _cost_rule_of(rows: ModelRows) -> str:
    """How a decision from the stated costs decides a row: by a threshold on the chance of a
    yes, or as the class of least expected cost."""
    return "threshold" if rows.target_type == "boolean" else "cost-weighted"


def _cost_caption_of(rows: ModelRows, model: str, units: str, part: str) -> str:
    """What a decision's table from the stated costs holds, on `part`."""
    if rows.target_type == "boolean":
        rule = ("the threshold on the chance of a yes whose expected cost is least, chosen on "
                "the Validation part, with its interval from choosing it again in each "
                "resample of whole Units")
    else:
        rule = ("each row decided as the class whose expected cost, from its chances, is "
                "least")
    reads = (f" {model} is the first model in the leaderboard's order whose chances pass "
             "the calibration check (the best model where none does)."
             if rows.target_type == "boolean" else "")
    return (f"The decision {model} makes from your costs of each kind of miss: {rule}; and "
            f"the expected cost per row, in {_cost_units_text(units)}, of deciding "
            f"by it and by the most likely class, on the {part} part's complete rows, each "
            f"with its {intervals.level_text(rows.level)} interval resampling whole Units "
            f"({number_text(intervals.resamples_of(rows.level))} resamples, seed {SEED}). "
            "The most_likely columns are the cost of deciding by the most likely class, and "
            "each _low and _high an interval's ends; a warning, where there is one, says why "
            f"the decision is in doubt. Each row counts once, with no weights.{reads}")


def _cost_decision_result(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                          scores: ModelScores, leaderboards: list[ArtifactData]) -> StepResult:
    """Where the Objective states the Target's costs: the decision chosen from them on the
    Validation part, from the best model the Confirmation part checks (a yes/no Target's,
    the best whose chances pass the calibration check), with a yes/no Target's cost curve,
    and its exploratory Claim, greyed where no decision could be chosen, such as when no
    model's chances pass the calibration check."""
    result = StepResult()
    matrix = _cost_matrix_of(inputs.run_file, rows)
    candidates = [] if matrix is None else _cost_candidates_of(rows, scores, leaderboards)
    if not candidates:
        return result
    target = rows.target
    units = _cost_units_of(inputs.run_file)
    model, decision = _cost_decision_chosen_of(inputs, profile, rows, matrix, scores,
                                               candidates)
    decision_id = artifact_id_of(COST_DECISION, target)
    result.artifacts.append(_table_artifact(
        decision_id,
        f"The decision from your costs for {target}, chosen on the Validation part",
        _cost_decision_table_of(model, _cost_rule_of(rows), decision, decision.validation),
        _cost_caption_of(rows, model, units, "Validation")))
    citations = [decision_id]
    if decision.curve is not None:
        curve = decision.curve
        lows, highs = zip(*curve.intervals, strict=True)
        curve_id = artifact_id_of(COST_CURVE, target)
        citations.append(curve_id)
        result.artifacts.append(_table_artifact(
            curve_id, f"The expected cost per row of {target} at each decision threshold",
            pd.DataFrame({"threshold": curve.thresholds, "expected_cost": curve.expected_costs,
                          "low": lows, "high": highs}),
            f"{model}'s expected cost per row on the Validation part, in "
            f"{_cost_units_text(units)}, at each threshold on the chance of a yes, "
            f"with its {intervals.level_text(rows.level)} interval resampling whole Units: "
            "one line at each percentile of the Validation chances from the 1st to the "
            "99th, at the threshold chosen and at 0.5."))
    result.claims.append(_cost_claim_of(rows, decision, decision.validation, citations, units,
                                        len(scores.positions)))
    return result


def _cost_decision_chosen_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                             matrix: dict[str, dict[str, float | str]], scores: ModelScores,
                             candidates: list[str]) -> tuple[str, CostDecision]:
    """The model a decision from the stated costs reads, and its decision on the Validation
    part: the first of `candidates` (best first) whose decision could be chosen, which for a
    yes/no Target means its chances pass the calibration check; where none could, the best
    model's, which holds the warning that greys it."""
    best = None
    for model in candidates:
        decision = _cost_decision_of(inputs, profile, rows, matrix, scores.positions,
                                     scores.predictions[model])
        if decision.validation is not None:
            return model, decision
        if best is None:
            best = (model, decision)
    return best


def _cost_claim_of(rows: ModelRows, decision: CostDecision, assessed: CostAssessment | None,
                   citations: list[str], units: str, n: int) -> Claim:
    """The exploratory Claim of a decision from the stated costs as `assessed` on one part,
    its estimate the expected cost per row; greyed, with the warning, where there is none."""
    entries = list(COST_ENTRIES[_cost_rule_of(rows)])
    if assessed is None:
        warning = decision.warning or "No decision could be chosen from the costs."
        return Claim(text=f"No decision was chosen from your costs for {rows.target}.", n=n,
                     primary=False, citations=citations, target=rows.target, units=units,
                     guide_entries=entries,
                     greyed_reason=inside_sentence(warning))
    return Claim(text=decision.sentence, n=n, primary=False,
                 citations=citations, target=rows.target, estimate=assessed.cost,
                 interval=_interval_of(*assessed.cost_interval),
                 effect_in_units=assessed.cost, units=units,
                 guide_entries=entries)
