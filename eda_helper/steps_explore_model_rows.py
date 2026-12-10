"""The rows and fits explore's model steps share: the columns a Target's models read, its
`ModelRows` and the fits on them, the Bayesian network beside them, the rows two sets of
models are scored on together, and the weights sentence every overall score carries.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import bayesian_network
from .clean_dataset import LEFT_OUT_COLUMN, PART_COLUMN, PARTS, open_clean_dataset
from .graph import CausalGraph
from .refusals import Refused
from .run_plan import BASELINE_ROW
from .steps_explore import SEED, VALIDATION, _every_predictor_in, _opened_columns
from .steps_prepare import WEIGHT_COLUMN
from .suite_models import (
    FittedModel, ModelFits, ModelRows, fitted_models_of, model_row, model_rows_of, rows_for,
)
from .wording import joined_as_list


# What the models' scores captions, and explore's Report where the scores show, say where the
# Clean dataset carries the Split's stratum weights.
WEIGHTS_SENTENCE = (f"Every overall score is weighted by {WEIGHT_COLUMN}, each row's stratum's "
                    "share of all the data over its share in its part, so it estimates the mix "
                    "of strata in all the data; a Segment's score is not weighted.")


def _unvarying_sentence(columns: list[str]) -> str:
    """The Report's warning naming the model `columns` left out since each never varies on
    the Training rows the models read, such as a free-text part or a fill's indicator."""
    return ("Left out, since each never varies on the Training rows the models read and so "
            f"tells a model nothing: {joined_as_list(columns)}.")


def _model_columns_of(study_folder: Path, profile: dict[str, object],
                      sets: dict[str, list[str]]) -> dict[str, pd.Series]:
    """The columns the Target's models read from its Clean dataset: the Target, every
    Predictor of the lists `sets`, the part, the Split's left-out marks and weights where it
    has them, and the Unit key."""
    names = [profile["target"], *_every_predictor_in(sets), PART_COLUMN, LEFT_OUT_COLUMN,
             WEIGHT_COLUMN]
    if profile["unit_key"] is not None:
        names.append(profile["unit_key"])
    return _opened_columns(study_folder, profile, names)


def _left_out_column_of(columns: dict[str, pd.Series]) -> str | None:
    """The Split's column of rows to leave out (`split_left_out`), where `columns` hold it,
    or None."""
    if LEFT_OUT_COLUMN in columns:
        return LEFT_OUT_COLUMN
    return None


@dataclass(frozen=True, kw_only=True)
class _ExploreNetwork:
    """The selected graph's regression of the Target, the whole network's Node fits (without
    their rows) for the Bayesian network's Model card, and its fit work."""

    version: str | None = None
    fit: FittedModel | None = None
    network: bayesian_network.NetworkFit | None = None
    rows: ModelRows | None = None
    warnings: tuple[str, ...] = ()
    sizes: dict[str, float] = field(default_factory=dict)


def _explore_network_of(study_folder: Path, profile: dict[str, object], graph: CausalGraph,
                         types: dict[str, str], level: float,
                         settings: dict[str, object]) -> _ExploreNetwork:
    """Fit the selected graph from the same Clean dataset and Split as the Target's suite."""
    target = profile["target"]
    names = bayesian_network.graph_columns_of(graph)
    if target not in names:
        return _ExploreNetwork(warnings=(
            f"The Bayesian network was skipped for {target!r}. Causal graph {graph.version} "
            "has no Node that measures this Target.",))
    unit = profile["unit_key"]
    columns = _network_columns_of(study_folder, profile, names, types)
    try:
        network = bayesian_network.fit_network(
            columns, graph, column_types=types, seed=SEED, level=level, unit_key=unit,
            left_out=_left_out_column_of(columns), weights=_weight_column_name(columns),
            settings=settings, keep_rows_for=target)
    except Refused as failure:
        return _ExploreNetwork(warnings=(f"The Bayesian network was skipped. {failure}",))
    warnings = tuple(network.warnings)
    fit = network.fits.get(target)
    if fit is None:
        return _ExploreNetwork(warnings=warnings, sizes=network.sizes)
    # Only the Node fits are kept for the card: each Node's rows are let go.
    kept = replace(network, designs={}, target_rows=None, training_support={})
    return _ExploreNetwork(version=graph.version, fit=fit, network=kept,
                           rows=network.target_rows, warnings=warnings, sizes=network.sizes)


def _network_columns_of(study_folder: Path, profile: dict[str, object], names: list[str],
                        types: dict[str, str]) -> dict[str, pd.Series]:
    """Open the requested graph columns and the original Split and Unit key."""
    split = (PART_COLUMN, LEFT_OUT_COLUMN, WEIGHT_COLUMN, profile["unit_key"])
    held = [*names, *(name for name in split if name in types)]
    return open_clean_dataset(study_folder / profile["dataset"], list(dict.fromkeys(held)))


def _with_network_fit(rows: ModelRows, fits: ModelFits,
                      network: _ExploreNetwork) -> tuple[ModelRows, ModelFits]:
    """Score all candidates on rows the Target's graph regression can predict too."""
    warnings = [*fits.warnings, *network.warnings]
    local = network.rows
    if local is None:
        return rows, replace(fits, warnings=warnings)
    local = replace(local, graph_version=network.version)
    compared = _network_comparison_rows(rows, local)
    if compared is None:
        warnings.append(f"The Bayesian network was skipped for {rows.target!r}. It shares "
                        "no complete rows with the other models in Validation.")
        return rows, replace(fits, warnings=warnings)
    fit = model_row(bayesian_network.MODEL).fit(replace(local, graph_regression=network.fit),
                                               "full")
    return compared, ModelFits(fits=[*fits.fits, fit], warnings=warnings)


def _network_comparison_rows(rows: ModelRows, local: ModelRows) -> ModelRows | None:
    """Give ordinary fits their original design on rows that both designs can predict."""
    compared = _shared_scoring_rows(rows, local, VALIDATION)
    if compared is None:
        return None
    return replace(compared, graph_rows=local, predictors=local.predictors | rows.predictors,
                   levels=local.levels | rows.levels)


def _shared_scoring_rows(rows: ModelRows, local: ModelRows, split: str) -> ModelRows | None:
    """Restrict one scoring part to rows both models can predict."""
    in_part = rows.part == PARTS.index(split)
    if not np.any(in_part & (local.part >= 0)):
        return None
    excluded = in_part & (local.part < 0)
    removed = int(np.count_nonzero(excluded))
    if removed == 0:
        return rows
    counts = rows.counts.copy()
    row = counts["part"] == split
    counts.loc[row, "complete"] -= removed
    counts.loc[row, ["left_out", "incomplete"]] += removed
    return replace(rows, part=np.where(excluded, -1, rows.part), counts=counts)


def _fit_model_rows(rows: ModelRows, added: list[str], only: list[str] | None,
                    quantile_coefficients: dict[str, pd.DataFrame] | None,
                    network: _ExploreNetwork | None) -> tuple[ModelRows, ModelFits]:
    """Fit the selected rows with a single model suite and the optional graph fit."""
    named = [name for name in dict.fromkeys([*added, *(only or [])])
             if name != bayesian_network.MODEL]
    fits = fitted_models_of(rows, named, quantile_coefficients)
    if only is not None:
        fits = _kept_fits(fits, {BASELINE_ROW, *named}, rows.target_type)
    if network is not None:
        return _with_network_fit(rows, fits, network)
    return rows, fits


def _model_rows_from(columns: dict[str, pd.Series], profile: dict[str, object],
                     sets: dict[str, list[str]], level: float, settings: dict[str, object],
                     fills: dict[str, str], *, seed: int,
                     generated: frozenset[str] = frozenset(),
                     unpooled: frozenset[str] = frozenset()) -> ModelRows:
    """Build the same model rows for the original fit and a later exact refit."""
    left_out_column = _left_out_column_of(columns)
    return model_rows_of(columns, profile["target"], profile["target_type"], sets,
                         unit_key=profile["unit_key"], seed=seed, level=level,
                         left_out=left_out_column, weights=_weight_column_name(columns),
                         settings=settings,
                         fills=fills, generated=generated, unpooled=unpooled)


def _weight_column_name(columns: dict[str, pd.Series]) -> str | None:
    """The name of the Split's weight column where it is present."""
    return WEIGHT_COLUMN if WEIGHT_COLUMN in columns else None


def _saved_feature_names(saved: list[dict[str, object]],
                         kind: str | None = None) -> frozenset[str]:
    """The generated design columns of a saved models step."""
    names = set()
    for feature in saved:
        if kind is None or feature["kind"] == kind:
            names.update(feature["names"])
    return frozenset(names)


def _generated_model_names(setup: dict[str, object]) -> frozenset[str]:
    """The generated Predictors in both the catalog and the interaction variant."""
    return _saved_feature_names(setup.get("features", [])).union(
        setup.get("interaction_names", []))


def _kept_fits(fits: ModelFits, kept: set[str], target_type: str) -> ModelFits:
    """`fits` with only the models of the rows `kept`, and only the warnings of those: an
    always-run model outside them was fitted and is dropped with its warnings, each of which
    opens with its title."""
    dropped = tuple(f"{row.title} on the " for row in rows_for(target_type)
                    if row.name not in kept)
    return ModelFits(fits=[fit for fit in fits.fits if fit.row in kept],
                     warnings=[warning for warning in fits.warnings
                               if not warning.startswith(dropped)])


def _weight_column_of(rows: ModelRows) -> str | None:
    """The column of weights the models' overall scores read, the Split's stratum weights,
    or None where the rows carry none."""
    if rows.weights is None:
        return None
    return WEIGHT_COLUMN


def _weights_sentence_of(rows: ModelRows) -> str:
    """The scores' captions' sentence on the Split's stratum weights, where the rows carry
    them; empty where they don't."""
    if rows.weights is None:
        return ""
    return WEIGHTS_SENTENCE
