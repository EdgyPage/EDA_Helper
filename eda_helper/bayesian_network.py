"""Fit the Nodes of a drawn Causal graph and predict under a stated change."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

import numpy as np
import pandas as pd

from . import suite_models
from .costs import StatedCost, method_cost_of
from .fit_numbers import GRAPH_NODE
from .graph import CausalGraph, causal_graph_files, columns_of, parents_of, read_causal_graph
from .intervals import estimate_with_unit_interval_of, estimates_with_unit_intervals_of
from .refusals import Refused, refuse
from .split import TRAINING
from .text import number_text

# The most Units sampled to answer a what-if question.
WHAT_IF_UNITS = 10_000
MODEL = suite_models.BAYESIAN_NETWORK_ROW


@dataclass(frozen=True, kw_only=True)
class _TrainingSupport:
    """A column's Training range or classes, and its number of eligible Units."""

    units: int
    kind: str = ""
    bounds: tuple[float, float] | None = None
    classes: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class NetworkFit:
    """The parent regression of each fitted column and its Training encoding."""

    fits: dict[str, suite_models.FittedModel]
    designs: dict[str, suite_models.ModelRows]
    warnings: list[str]
    sizes: dict[str, float]
    target_rows: suite_models.ModelRows | None
    training_support: dict[str, _TrainingSupport] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class ScenarioSample:
    """The eligible Training Unit count and the seeded simulation size."""

    population: int
    size: int
    method: str
    seed: int


@dataclass(frozen=True, kw_only=True)
class WhatIf:
    """One scenario's mean or class rates and intervals from resampling simulated Units."""

    mean: float | None = None
    interval: tuple[float, float] | None = None
    class_rates: dict[str, tuple[float, float, float]] = field(default_factory=dict)
    warning: str = ""
    sample: ScenarioSample | None = None
    sizes: dict[str, float] = field(default_factory=dict)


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
    support = {}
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
            if kind not in suite_models.EXPLANATORY_ROWS:
                refuse(f"A Bayesian network cannot fit a {kind} column.")
            required = (suite_models.PART_COLUMN, unit_key, left_out)
            if all(name is None or name in columns for name in required):
                support[column] = _training_support_of(
                    columns, column, kind, unit_key, left_out)
            rows = model_rows_for(columns, column, kind, predictors, seed=seed, level=level,
                                  unit_key=unit_key, left_out=left_out, weights=weights,
                                  settings=settings)
        except Refused as failure:
            warnings.append(f"{graph.version} could not fit {column!r}. {failure}")
            continue
        row = suite_models.model_row(suite_models.EXPLANATORY_ROWS[kind])
        training = rows.part == TRAINING
        units = (int(training.sum()) if rows.units is None
                 else len(np.unique(rows.units[training])))
        del training
        support[column] = replace(support[column], units=units)
        cost = _regression_cost(row.name, rows)
        operations += cost.operations
        memory += cost.memory_bytes
        fit, messages = suite_models.fit_with_warnings(row, rows, "full",
                                                       purpose=GRAPH_NODE)
        warnings.extend(f"{graph.version}, {column!r}: {message}" for message in messages)
        if fit is not None:
            fits[column] = _compact_fit(fit, keep_sample=column == keep_rows_for)
            designs[column] = _compact_design(rows)
            if column == keep_rows_for:
                target_rows = rows
        del rows
    return NetworkFit(fits=fits, designs=designs, warnings=warnings, target_rows=target_rows,
                      training_support=support,
                      sizes={"node_operations": operations, "node_memory_bytes": memory})


def _training_support_of(columns: Mapping[str, pd.Series], column: str, kind: str,
                         unit_key: str | None, left_out: str | None) -> _TrainingSupport:
    """Keep the column's observed Training range or classes before checking its parents."""
    training = suite_models.fill_training_rows_of(columns, column, unit_key=unit_key,
                                                  left_out=left_out)
    values, classes = suite_models.target_numbers_of(columns[column][training], kind)
    if len(values) == 0:
        return _TrainingSupport(units=0)
    if classes:
        observed = tuple(classes[int(code)] for code in np.unique(values))
        return _TrainingSupport(units=0, kind=kind, classes=observed)
    return _TrainingSupport(units=0, kind=kind,
                            bounds=(float(values.min()), float(values.max())))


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
    return _predictions_for(fit, design, columns, np.arange(row_count))


def _predictions_for(fit: suite_models.FittedModel, design: suite_models.ModelRows,
                     columns: Mapping[str, pd.Series], positions: np.ndarray) -> np.ndarray:
    """Use the saved Training design for the supplied parent values."""
    values = {name: _prediction_values(name, columns[name], design) for name in fit.predictors}
    return suite_models.predictions_of(fit, replace(design, predictors=values), positions)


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
    return pd.Index(levels).get_indexer(values)


def what_if_of(network: NetworkFit, graph: CausalGraph, target: str, *,
               node: str, value: float | str, seed: int = 0, level: float = 0.95) -> WhatIf:
    """Estimate a Target's mean or class rates when every Unit gets one Node setting.

    The Node must measure one column, and Training must support the setting. Draw each
    other column from its fitted regression on the parent values just drawn. Resample
    the simulated Units with the graph and fitted regressions held fixed.
    """
    try:
        column = _intervention_column(graph, node)
        setting = _training_setting(network, column, value)
        order = _required_columns(graph, target, column)
        if target not in network.fits:
            refuse(f"The scenario needs a fitted regression for {target!r}.")
        _check_simulation_fits(network, order, column)
        population = network.training_support.get(target, _TrainingSupport(units=0)).units
        if population < 2:
            refuse("The scenario needs at least two eligible Training Units for the Target.")
        sample = ScenarioSample(population=population, size=min(population, WHAT_IF_UNITS),
                                method="simulated Units", seed=seed)
        draw_seed, interval_seed = np.random.SeedSequence(seed).spawn(2)
        rng = np.random.default_rng(draw_seed)
        observed, sizes = _draw_target(
            network, order, target, column, setting, sample.size, rng)
    except Refused as failure:
        return WhatIf(warning=str(failure))
    resample_seed = int(interval_seed.generate_state(1)[0])
    return _what_if_estimate(network.designs[target], observed, sample, sizes, resample_seed,
                             level)


def _intervention_column(graph: CausalGraph, node: str) -> str:
    """The single measured column to which this Node's setting refers."""
    for entry in graph.nodes:
        if entry.name == node:
            measured = columns_of(entry)
            if len(measured) == 1 and entry.can_be_measured:
                return measured[0]
            refuse(f"The Node {node!r} needs exactly one measured column for a single setting.")
    refuse(f"The drawn graph has no Node named {node!r}.")


def _training_setting(network: NetworkFit, column: str, value: float | str
                      ) -> float | str | bool:
    """Read a setting in its fitted column's type and refuse values outside Training."""
    support = network.training_support.get(column)
    if support is None or (support.bounds is None and not support.classes):
        refuse(f"Training has no usable values for {column!r}.")
    if support.bounds is not None:
        low, high = support.bounds
        if isinstance(value, str) or not low <= value <= high:
            refuse(f"{column!r} must be set within its Training range of "
                   f"{number_text(low)} to {number_text(high)}.")
        if support.kind == "integer" and not float(value).is_integer():
            refuse(f"{column!r} needs a whole-number setting in its Training range.")
        return float(value)
    if support.kind == "boolean":
        if value in (0, "no") and "no" in support.classes:
            return False
        if value in (1, "yes") and "yes" in support.classes:
            return True
        refuse(f"Training did not see the yes/no setting {value!r} in {column!r}.")
    if isinstance(value, str) and value in support.classes:
        return value
    refuse(f"Training did not see the level {value!r} in {column!r}.")


def _required_columns(graph: CausalGraph, target: str, column: str) -> dict[str, list[str]]:
    """Follow arrows to the Target after cutting incoming arrows to the setting."""
    parents = parent_columns_of(graph)
    if target not in parents:
        refuse(f"The drawn graph does not measure the Target {target!r}.")
    parents[column] = []
    needed = set()
    pending = [target]
    while pending:
        name = pending.pop()
        if name not in needed:
            needed.add(name)
            pending.extend(parents[name])
    _check_unmeasured_parents(graph, needed, column)
    order = TopologicalSorter()
    for name in parents:
        if name in needed:
            order.add(name)
    for name in parents:
        if name in needed:
            order.add(name, *parents[name])
    try:
        return {name: parents[name] for name in order.static_order()}
    except CycleError:
        refuse("The scenario needs its Target and parent arrows to have no cycle.")


def _check_unmeasured_parents(graph: CausalGraph, needed: set[str], setting: str) -> None:
    """Refuse if a needed regression would silently omit an unmeasured parent."""
    parents = parents_of(graph)
    measured = set()
    required = set()
    for node in graph.nodes:
        columns = columns_of(node)
        if node.can_be_measured and columns:
            measured.add(node.name)
        if any(column in needed and column != setting for column in columns):
            required.update(parents[node.name])
    missing = sorted(required - measured)
    if missing:
        refuse(f"The scenario needs measured values for its parent Node {missing[0]!r}.")


def _check_simulation_fits(network: NetworkFit, order: dict[str, list[str]],
                           column: str) -> None:
    """Every needed column other than the one set has a fitted regression."""
    for name in order:
        if name != column and name not in network.fits:
            refuse(f"The scenario needs a fitted regression for {name!r}.")


def _draw_target(network: NetworkFit, order: dict[str, list[str]], target: str, column: str,
                 setting: float | str | bool, units: int, rng: np.random.Generator
                 ) -> tuple[np.ndarray, dict[str, float]]:
    """Draw parents before their children and discard their values after their last use."""
    remaining: Counter[str] = Counter()
    for parents in order.values():
        remaining.update(parents)
    live: dict[str, pd.Series] = {}
    peak = 0
    operations = 0
    positions = np.arange(units)
    for name, parents in order.items():
        if name == column:
            dtype = object if isinstance(setting, str) else None
            result = np.full(units, setting, dtype=dtype)
            operations += 1
            working_columns = 3
        else:
            fit, design = network.fits[name], network.designs[name]
            terms = len(suite_models._terms_of(design, fit.predictors))
            classes = max(1, len(design.classes))
            # Count equivalent Unit-length columns for encoding and design construction,
            # prediction probabilities, and categorical draws, including row positions.
            working_columns = len(fit.predictors) + 2 * terms + 4 * classes + 8
            with np.errstate(over="ignore", invalid="ignore"):
                predictions = _predictions_for(fit, design, live, positions)
            result = _sample_column(fit, design, predictions, rng)
            operations += terms * classes
            del predictions
        peak = max(peak, len(live) + working_columns)
        live[name] = pd.Series(result, name=name)
        for parent in parents:
            remaining[parent] -= 1
            if remaining[parent] == 0:
                del live[parent]
    return live[target].to_numpy(), {
        "m_what_if": units, "what_if_draw_operations": operations, "what_if_live_columns": peak}


def _sample_column(fit: suite_models.FittedModel, design: suite_models.ModelRows,
                   predictions: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """One simulated value per Unit, drawn on the regression's Target scale."""
    if not np.isfinite(predictions).all():
        refuse(f"The scenario gave unusable predictions for {design.target!r}.")
    if fit.row == "ols":
        scale = np.sqrt(fit.estimator.dispersion)
        return rng.normal(predictions, scale)
    if fit.row == "poisson":
        try:
            return rng.poisson(predictions).astype(float)
        except ValueError:
            refuse(f"The scenario gave unusable count predictions for {design.target!r}.")
    if fit.row == "logit":
        return rng.random(len(predictions)) < predictions
    cumulative = np.cumsum(predictions, axis=1)
    draws = rng.random(len(predictions)) * cumulative[:, -1]
    codes = np.sum(cumulative <= draws[:, None], axis=1)
    codes = np.minimum(codes, len(design.classes) - 1)
    return np.asarray(design.classes, dtype=object)[codes]


def _what_if_estimate(design: suite_models.ModelRows, values: np.ndarray,
                      sample: ScenarioSample, sizes: dict[str, float], seed: int,
                      level: float) -> WhatIf:
    """Summarize a mean, yes rate or rates for the Target's named classes."""
    simulated_units = np.arange(sample.size)
    if design.target_type in suite_models.CLASS_TYPES:
        def rates(counts: np.ndarray) -> dict[str, np.ndarray]:
            return {label: counts[:, values == label].sum(axis=1) / sample.size
                    for label in design.classes}

        measured = estimates_with_unit_intervals_of(rates, simulated_units, seed, level)
        return WhatIf(class_rates=measured, sample=sample, sizes=sizes)
    mean, low, high = estimate_with_unit_interval_of(
        values, simulated_units, np.mean, seed, level)
    return WhatIf(mean=float(mean), interval=(low, high), sample=sample, sizes=sizes)
