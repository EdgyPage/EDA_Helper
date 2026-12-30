"""What each Node adds in turn to a Target's chosen model, where its Predictors are read from
several datasets: the model fitted again on the first Node's columns, then on the first two
Nodes', and so on, each scored on the Validation part. A Node here is one dataset. It chooses
nothing: the last step is the chosen model, already fitted and scored.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from itertools import chain

import numpy as np
import pandas as pd

from . import intervals
from .artifacts import artifact_id_of, artifact_of
from .clean_dataset import TRAINING
from .links import node_order_of
from .model_cards import fitted_on_list
from .records import ArtifactData, LineageEntry, StepInputs
from .run_plan import BASELINE_ROW
from .segments import ranked_rows_of
from .steps_explore import NODE_GAINS, SEED, STEP_TWO
from .steps_explore_dataset import LINKS_RECORD
from .steps_explore_model_rows import _part_positions_of, _units_at
from .steps_explore_model_sizes import _leading_measure_of
from .steps_explore_search_fits import _loss_of
from .suite_models import (
    CLASS_TYPES, FittedModel, ModelRows, ModelScores, ScoreRefusal, predictions_of,
)
from .text import number_text
from .wording import count_of, joined_as_list


# What the table names as setting the order where no Causal graph did.
ORDERED_BY_TIME = "time"


@dataclass(frozen=True, kw_only=True)
class _ScoredStep:
    """One step's Validation loss (smaller is better) with its interval, and its loss on each
    Unit resample (`draws`), the same resamples for every step. `changes_predictions` says
    whether any Validation row's prediction differs from the step before's; None where there is
    no step before to compare with."""

    loss: float
    low: float
    high: float
    draws: np.ndarray
    changes_predictions: bool | None = None


def _node_gains_of(inputs: StepInputs, profile: dict[str, object], rows: ModelRows,
                   fits: list[FittedModel], scores: ModelScores, boards: list[ArtifactData],
                   setup: dict[str, object], entries: list[LineageEntry]
                   ) -> list[ArtifactData]:
    """The table of what each Node adds in turn to the chosen model of `fits`, a row for each
    Node the model reads (NODE_GAINS). None for a Target whose Predictors are all in its own
    dataset, where the baseline was chosen, or where Validation holds one Unit. `entries` are
    the models step's Lineage, which says what each accepted interaction is made from."""
    if "linked_columns" not in profile:
        return []
    chosen = _chosen_fit_of(rows, fits, scores, boards)
    if chosen is None or chosen.row == BASELINE_ROW:
        return []
    if len(np.unique(_units_at(rows, scores.positions))) < 2:
        return []
    record = artifact_of(inputs.earlier[STEP_TWO],
                         artifact_id_of(LINKS_RECORD, profile["dataset"])).data
    sources = _sources_of(rows, setup, entries)
    node_of = nodes_of_predictors(profile, record)
    made_from = {}
    for name in chosen.predictors:
        # A source with no Node of its own is a column of the Target's dataset.
        made_from[name] = {node_of.get(source, profile["dataset"])
                           for source in _first_sources_of(name, sources)}
    order, graph = node_order_of(record["node_orders"], set().union(*made_from.values()))
    added = _columns_added_by_node(made_from, order)
    steps, problems = _scored_steps_of(chosen, list(added.values()), rows, scores, setup)
    measure = _measure_of(rows)
    # The table holds the measure's column name; the Report's sentences call it the median miss.
    scored_by = "the median miss (median_error)" if measure == "median_error" else measure
    table = pd.DataFrame({
        "dataset": list(added), "columns": [joined_as_list(names) for names in added.values()],
        "model": chosen.name, **_score_columns_of(steps, measure, rows.level),
        "order_set_by": graph or ORDERED_BY_TIME})
    return [ArtifactData(
        id=artifact_id_of(NODE_GAINS, rows.target), kind="table",
        title=f"What each Node adds in turn to the prediction of {rows.target}",
        caption=" ".join([
            f"{chosen.name} fitted on the Training part on the columns of the Nodes so far, at "
            "the same settings, one row for each Node in order, and scored on the Validation "
            f"part's complete rows by {scored_by}. A Node is one dataset. columns lists those "
            "it adds, with any that explore made from them, such as a feature. gain is how "
            "much better the score is than the one in the row above, above 0 where it is "
            f"better, with its {intervals.level_text(rows.level)} interval. The interval is "
            "paired: both rows' fits are scored on the same resamples of whole Units "
            f"({number_text(intervals.resamples_of(rows.level))} resamples, seed {SEED}). "
            "changes_predictions says \"no\" where the Node changed no Validation row's "
            "prediction, \"yes\" where it changed one, and nothing where there is no earlier "
            "score to compare with. "
            "order_set_by names what set the order: a Causal graph, or "
            f"{ORDERED_BY_TIME} for the order in which the values were known. The last row is "
            "the chosen model itself.", *problems]),
        n=len(scores.positions), data=table)]


def nodes_of_predictors(profile: dict[str, object], record: dict[str, object]
                        ) -> dict[str, str]:
    """The dataset each Predictor offered for the Target of `profile` is read from, and each
    summary the search may add, by the name it is read under, given the `record` of its
    dataset's links."""
    linked = {}
    for link in record["links"]:
        linked.update(dict.fromkeys([*link["columns"].values(), *link["summaries"]],
                                    link["dataset"]))
    offered = [*profile["predictors"], *profile["text_predictors"],
               *profile["place_predictors"],
               *chain.from_iterable(profile.get("summary_lists", {}).values())]
    return {name: linked.get(name, profile["dataset"]) for name in offered}


def _chosen_fit_of(rows: ModelRows, fits: list[FittedModel], scores: ModelScores,
                   boards: list[ArtifactData]) -> FittedModel | None:
    """The fit Validation chose: the first on the leaderboard. A Target of several classes has
    a leaderboard for each class, so its is the ranked model with the smallest log loss, which
    reads every class at once."""
    ranked = pd.concat([ranked_rows_of(board.data)["model"] for board in boards])
    if ranked.empty:
        return None
    name = ranked.iloc[0]
    if rows.target_type in CLASS_TYPES:
        table = scores.table[scores.table["model"].isin(ranked)]
        name = table.sort_values("log_loss", kind="stable")["model"].iloc[0]
    return {fit.name: fit for fit in fits}[name]


def _measure_of(rows: ModelRows) -> str:
    """The measure the steps are scored by: the leaderboard's leading one, or the log loss for
    a Target of several classes."""
    if rows.target_type in CLASS_TYPES:
        return "log_loss"
    return _leading_measure_of(rows)


def _sources_of(rows: ModelRows, setup: dict[str, object], entries: list[LineageEntry]
                ) -> dict[str, list[str]]:
    """The columns each column that explore made is made from: a feature, an interaction, or
    the indicator of a filled value."""
    sources = {fill.indicator: [fill.column] for fill in rows.fills}
    for feature in setup["features"]:
        sources.update(dict.fromkeys(feature["names"], list(feature["sources"])))
    accepted = setup.get("interaction_names", [])
    sources.update({entry.column: entry.raw_columns for entry in entries
                    if entry.column in accepted})
    return sources | setup["search"].get("interaction_sources", {})


def _columns_added_by_node(made_from: dict[str, set[str]], order: list[str]
                           ) -> dict[str, list[str]]:
    """The columns that each Node adds, by its dataset, in `order`, given the datasets each
    column is made from (`made_from`); a dataset that adds none has no entry. A column made
    from several Nodes' columns can be made only once all of them are known, so the last of
    them adds it."""
    added: dict[str, list[str]] = {dataset: [] for dataset in order}
    for name, datasets in made_from.items():
        added[max(datasets, key=order.index)].append(name)
    return {dataset: listed for dataset, listed in added.items() if listed}


def _first_sources_of(name: str, sources: dict[str, list[str]]) -> set[str]:
    """The columns explore read that `name` is made from, through any column made between
    them; `name` itself where it was read."""
    found = set()
    seen = {name}
    waiting = [name]
    while waiting:
        column = waiting.pop()
        made_from = [source for source in sources.get(column, []) if source not in seen]
        if not made_from:
            found.add(column)
        seen.update(made_from)
        waiting += made_from
    return found


def _scored_steps_of(chosen: FittedModel, added: list[list[str]], rows: ModelRows,
                     scores: ModelScores, setup: dict[str, object]
                     ) -> tuple[list[_ScoredStep | None], list[str]]:
    """The score of `chosen` on the columns of the first Node, the first two, and so on, given
    those each of them adds (`added`), with why for each step that has none. Each fit but the
    last is made here, and let go once the next is scored; the last is `chosen`, as it was
    scored."""
    steps: list[_ScoredStep | None] = []
    problems = []
    fit_before = None
    for count in range(1, len(added)):
        set_name = f"first {count_of(count, 'Node')}"
        listed = list(chain.from_iterable(added[:count]))
        step, fit, why = _scored_on(chosen, listed, set_name, rows, scores.positions, setup)
        steps.append(_compared_with(steps, fit_before, step, fit, rows, scores.positions))
        fit_before = fit
        if step is None:
            problems.append(f"On the {set_name}, the model has no score. {why}".strip())
    measure = _measure_of(rows)
    # A Target of several classes has a row for each class, with one log loss for them all.
    row = scores.table[scores.table["model"] == chosen.name].iloc[0]
    ends = [row[measure], row[f"{measure}_low"], row[f"{measure}_high"]]
    if measure == "auc":
        ends = [-ends[0], -ends[2], -ends[1]]
    loss, low, high = (float(end) for end in ends)
    last = _ScoredStep(loss=loss, low=low, high=high,
                       draws=scores.ranking_draws[chosen.name][:, 0])
    steps.append(_compared_with(steps, fit_before, last, chosen, rows, scores.positions))
    return steps, problems


def _compared_with(steps: list[_ScoredStep | None], fit_before: FittedModel | None,
                   step: _ScoredStep | None, fit: FittedModel | None, rows: ModelRows,
                   validation: np.ndarray) -> _ScoredStep | None:
    """`step`, the score of `fit`, with whether it predicts any Validation row, at
    `validation`, otherwise than the last of `steps`, the score of `fit_before`. The same
    predictions score the same on every resample, so the rows are predicted again only where
    the two scores do."""
    if step is None or not steps or steps[-1] is None:
        return step
    is_same = _are_alike(steps[-1].draws, step.draws) and _are_alike(
        predictions_of(fit_before, rows, validation), predictions_of(fit, rows, validation))
    return replace(step, changes_predictions=not is_same)


def _are_alike(before: np.ndarray, after: np.ndarray) -> bool:
    """Whether two arrays hold the same numbers, but for the rounding of the last digits."""
    return np.allclose(before, after, rtol=1e-9, atol=0.0, equal_nan=True)


def _scored_on(chosen: FittedModel, listed: list[str], set_name: str, rows: ModelRows,
               validation: np.ndarray, setup: dict[str, object]
               ) -> tuple[_ScoredStep | None, FittedModel | None, str]:
    """`chosen`'s kind of model at its own settings and class balance, fitted on the columns
    `listed`, named `set_name`, and scored on the Validation rows at `validation`, with the
    fit; None for both, with why, where it can't be."""
    settings = rows.settings.get(chosen.row, {})
    balance, straightened = "none", {}
    for candidate in setup["search"]["candidates"]:
        if candidate["name"] == chosen.name:
            settings, balance = candidate["settings"], candidate["class_balance"]
            rows = replace(rows, reduce_neighbours=candidate.get("reduced", False))
            straightened = {name: power
                            for name, power in candidate.get("straightened", {}).items()
                            if name in listed}
    fit, warnings = fitted_on_list(rows, chosen.row, set_name, listed, balance, settings,
                                   _part_positions_of(rows, TRAINING),
                                   straightened=straightened)
    if fit is None:
        return None, None, " ".join(warnings)
    draws: list[np.ndarray] = []
    found = _loss_of(rows, validation, [fit], draws=draws)
    if isinstance(found, ScoreRefusal):
        return None, None, found.reason
    if found is None:
        return None, None, "Its score on some resamples isn't a number."
    loss, (low, high) = found
    return _ScoredStep(loss=loss, low=low, high=high, draws=np.concatenate(draws)), fit, ""


def _score_columns_of(steps: list[_ScoredStep | None], measure: str, level: float
                      ) -> dict[str, object]:
    """The table's columns of each step's score by `measure` and its gain over the step
    before, each with its interval, and whether it changes any prediction; empty where a step
    has no score, or none before it."""
    by_step = []
    before = None
    for step in steps:
        score = (math.nan, math.nan, math.nan)
        gain = (math.nan, math.nan, math.nan)
        if step is not None:
            score = (step.loss, step.low, step.high)
            if measure == "auc":
                score = (-step.loss, -step.high, -step.low)
        if step is not None and before is not None:
            gain = (before.loss - step.loss,
                    *intervals.percentile_interval_of(before.draws - step.draws, level))
        changes = None
        if step is not None and step.changes_predictions is not None:
            changes = "yes" if step.changes_predictions else "no"
        by_step.append((*score, *gain, changes))
        before = step
    names = ("score", "score_low", "score_high", "gain", "gain_low", "gain_high",
             "changes_predictions")
    return {"measure": measure, **dict(zip(names, zip(*by_step, strict=True), strict=True))}
