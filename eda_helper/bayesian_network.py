"""Fit the Nodes of a drawn Causal graph and predict under a stated change."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import suite_models
from .costs import StatedCost, method_cost_of
from .graph import CausalGraph, causal_graph_files, columns_of, parents_of, read_causal_graph
from .refusals import Refused, refuse

# The most Units sampled to answer a what-if question.
WHAT_IF_UNITS = 10_000
MODEL = suite_models.BAYESIAN_NETWORK_ROW


@dataclass(frozen=True, kw_only=True)
class NetworkFit:
    """The parent regression of each fitted column and its Training encoding."""

    fits: dict[str, suite_models.FittedModel]
    designs: dict[str, suite_models.ModelRows]
    warnings: list[str]
    sizes: dict[str, float]
    target_rows: suite_models.ModelRows | None


def graph_columns_of(graph: CausalGraph) -> list[str]:
    """The columns measured by the drawn Nodes, each named once."""
    columns = {}
    for node in graph.nodes:
        columns.update(dict.fromkeys(columns_of(node)))
    return list(columns)


def latest_graph_of(study_folder: Path, types: Mapping[str, str]) -> CausalGraph | None:
    """The latest drawn graph whose measured columns are all in the Clean dataset."""
    for path in reversed(causal_graph_files(study_folder)):
        try:
            graph = read_causal_graph(study_folder, path.stem)
        except Refused:
            continue
        if all(name in types for name in graph_columns_of(graph)):
            return graph
    return None


def parent_columns_of(graph: CausalGraph) -> dict[str, list[str]]:
    """Each measured column's Predictors, in the order of the Nodes and their columns."""
    parents = parents_of(graph)
    columns = {node.name: columns_of(node) for node in graph.nodes}
    order = {name: index for index, name in enumerate(columns)}
    found = {}
    for node in graph.nodes:
        predictors = {}
        for parent in sorted(parents[node.name], key=order.__getitem__):
            predictors.update(dict.fromkeys(columns[parent]))
        for name in columns[node.name]:
            if name in found:
                refuse(f"{graph.version} attaches {name!r} to more than one Node.")
            found[name] = list(predictors)
    return found


def fit_network(columns: Mapping[str, pd.Series], graph: CausalGraph, *,
                column_types: Mapping[str, str] | None = None, seed: int = 0,
                level: float = 0.95, unit_key: str | None = None,
                left_out: str | None = None, weights: str | None = None,
                settings: dict[str, object] | None = None, keep_rows_for: str | None = None
                ) -> NetworkFit:
    """Fit each column on its parents alone, releasing the work arrays before the next fit.

    The supplied types are the Clean dataset's types. Without them the Series dtypes supply
    the types. `keep_rows_for` keeps one column's model rows for scoring it in the suite.
    A column that cannot be fitted gives a warning and leaves the other fits available."""
    fits = {}
    designs = {}
    warnings = []
    target_rows = None
    operations = memory = 0.0
    types = column_types or {}
    settings = settings or {}
    for column, predictors in parent_columns_of(graph).items():
        try:
            if column not in columns:
                refuse(f"The Clean dataset has no column named {column!r}.")
            kind = types.get(column) or _type_of(columns[column])
            rows = model_rows_for(columns, column, kind, predictors, seed=seed, level=level,
                                  unit_key=unit_key, left_out=left_out, weights=weights,
                                  settings=settings)
        except Refused as failure:
            warnings.append(f"{graph.version} could not fit {column!r}. {failure}")
            continue
        row = suite_models.model_row(suite_models.EXPLANATORY_ROWS[kind])
        cost = _regression_cost(row.name, rows)
        operations += cost.operations
        memory += cost.memory_bytes
        fit, messages = suite_models.fit_with_warnings(row, rows, "full")
        warnings.extend(f"{graph.version}, {column!r}: {message}" for message in messages)
        if fit is not None:
            fits[column] = _compact_fit(fit, keep_sample=column == keep_rows_for)
            designs[column] = _compact_design(rows)
            if column == keep_rows_for:
                target_rows = rows
        del rows
    return NetworkFit(fits=fits, designs=designs, warnings=warnings, target_rows=target_rows,
                      sizes={"node_operations": operations, "node_memory_bytes": memory})


def model_rows_for(columns: Mapping[str, pd.Series], target: str, kind: str,
                   predictors: list[str], **options: object) -> suite_models.ModelRows:
    """Use the Model library's row preparation, with an intercept-only design at a root."""
    sets = {"full": predictors} if predictors else {}
    rows = suite_models.model_rows_of(columns, target, kind, sets, **options)
    return replace(rows, predictor_sets={"full": predictors})


def _type_of(column: pd.Series) -> str:
    """The Toolbox type implied by a Series' dtype."""
    dtype = column.dtype
    if isinstance(dtype, pd.CategoricalDtype):
        if pd.api.types.is_bool_dtype(dtype.categories.dtype):
            return "boolean"
        return "ordinal" if dtype.ordered else "categorical"
    if pd.api.types.is_bool_dtype(dtype):
        return "boolean"
    if pd.api.types.is_integer_dtype(dtype):
        return "integer"
    if pd.api.types.is_numeric_dtype(dtype):
        return "numeric"
    return "categorical"


def _regression_cost(model: str, rows: suite_models.ModelRows) -> StatedCost:
    """The summed network cost uses the Training size and design of this regression."""
    names = rows.predictor_sets["full"]
    sizes = {"n": len(rows.part), "n_tr": rows.sample.population, "m": rows.sample.size,
             "p": len(names), "q": len(suite_models._terms_of(rows, names)),
             "K": max(1, len(rows.classes))}
    return method_cost_of(model, sizes)


def _compact_fit(fit: suite_models.FittedModel, *, keep_sample: bool
                 ) -> suite_models.FittedModel:
    """Release the sampled training design but keep its coefficients and sample description."""
    if fit.row in ("multinomial_logit", "ordered_logit"):
        fit.estimator.remove_data()
        if fit.row == "multinomial_logit":
            # This array of class indicators is not marked as training data by statsmodels.
            fit.estimator.model.wendog = None
        if not keep_sample:
            fit = replace(fit, sample=replace(fit.sample, rows=np.empty(0, dtype=int)))
    return fit


def _compact_design(rows: suite_models.ModelRows) -> suite_models.ModelRows:
    """Keep the design metadata, with no array whose size grows with the number of rows."""
    empty = np.empty(0)
    return replace(rows, values=empty, predictors={}, part=empty, units=None, weights=None,
                   filled=empty, sample=replace(rows.sample, rows=empty),
                   quantile_sample=replace(rows.quantile_sample, rows=empty))


def network_predictions_of(network: NetworkFit, target: str,
                           columns: Mapping[str, pd.Series]) -> np.ndarray:
    """Predict from the observed values of the Target's direct parents."""
    fit = network.fits[target]
    design = network.designs[target]
    values = {name: _prediction_values(name, columns[name], design) for name in fit.predictors}
    row_count = 0
    if fit.predictors:
        row_count = len(columns[fit.predictors[0]])
    elif columns:
        row_count = len(next(iter(columns.values())))
    if row_count == 0:
        shape = (0, len(design.classes)) if design.classes else 0
        if design.target_type == "boolean":
            shape = 0
        return np.empty(shape)
    return suite_models.predictions_of(fit, replace(design, predictors=values),
                                       np.arange(row_count))


def _prediction_values(name: str, series: pd.Series, design: suite_models.ModelRows
                       ) -> np.ndarray:
    """Encode a parent using the categories and pooled levels seen during Training."""
    if name not in design.levels:
        return series.to_numpy()
    levels = design.levels[name]
    values = series.astype("string").fillna(suite_models.MISSING_LEVEL)
    pooled = design.pooled.loc[design.pooled["predictor"] == name, "level"]
    if len(pooled):
        values = values.mask(values.isin(pooled), levels[-1])
    return pd.Categorical(values, categories=levels).codes
