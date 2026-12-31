"""explore's rows and fits made again from what the models step saved: the later steps, the
curves and the prediction table read the same models without choosing any anew.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import bayesian_network, intervals, steps_explore_search
from .artifacts import artifact_id_of, artifact_of
from .branch import Branch
from .checkpoints import inner_part
from .clean_dataset import TRAINING
from .graph import read_causal_graph
from .model_cards import (
    feature_recipes_of, fitted_on_list, replay_rote_feature,
)
from .records import StepInputs, StepResult
from .refusals import Refused, refuse
from .segments import RowIndex, SegmentCondition
from .steps_explore import (
    MODELS_PROFILE, SEED, WITH_INTERACTIONS, _column_types_of, _opened_columns,
    _with_named_column,
)
from .steps_explore_features import _rote_inputs
from .steps_explore_interactions import (
    _kept_interaction_fits_again, _read_interaction_sources, _replayed_interactions,
)
from .steps_explore_model_rows import (
    FitCheckpoints, TargetFits, _ExploreNetwork, _explore_network_of,
    _fit_model_rows, _generated_model_names, _left_out_column_of, _model_columns_of,
    _model_rows_from, _network_columns_of, _network_comparison_rows, _part_positions_of,
    _saved_feature_names, _weight_column_name, _with_lists, _without_refusals,
)
from .suite_models import (
    QUANTILE_ROWS, FittedModel, ModelFits, ModelRows, fitting_rows_of, merged_fits,
    model_name_of, model_row, quantile_model_of,
)


def _replay_model_columns(study_folder: Path, profile: dict[str, object],
                          setup: dict[str, object], *, level: float
                          ) -> dict[str, pd.Series]:
    """Read the original columns, those of a category's own search marked as its models read
    them, and replay the feature settings saved by the models step."""
    profile = _with_named_column(profile, setup)
    columns = _model_columns_of(study_folder, profile, setup["predictor_sets"])
    category = setup.get("category")
    if category is not None:
        columns = Branch(target=str(profile["target"]), rows=is_in_category(
            study_folder, profile, category)).marked_columns_of(columns)
    summaries = setup.get("search", {}).get("summaries", [])
    if summaries:
        columns |= _opened_columns(study_folder, profile, summaries)
    made = feature_recipes_of(setup)
    if made:
        sources = []
        for feature in made:
            sources.extend(feature.sources)
        context = _rote_inputs(study_folder, profile, columns, sources)
        for feature in made:
            columns.update(replay_rote_feature(context, feature))
    named = setup.get("interactions", [])
    if named:
        _read_interaction_sources(study_folder, profile, columns, named)
        sets = {name: listed for name, listed in setup["predictor_sets"].items()
                if name != WITH_INTERACTIONS}
        saved = setup.get("features", [])
        unpooled = _saved_feature_names(saved, "quantile bins")
        plain = _model_rows_from(
            columns, profile, sets, level, setup["settings"], setup["fills"], seed=SEED,
            generated=_saved_feature_names(saved), unpooled=unpooled)
        replay = _replayed_interactions(columns, plain, named)
        missing = set(setup["interaction_names"]).difference(replay.columns)
        if missing:
            refuse(" ".join(["The fitted interactions could not be rebuilt.",
                             *replay.warnings]))
        columns.update(replay.columns)
    return columns


def is_in_category(study_folder: Path, profile: dict[str, object],
                   category: dict[str, object]) -> np.ndarray:
    """Whether each row of the Clean dataset is in the `category` of a models step's
    record."""
    index = RowIndex(study_folder / str(profile["dataset"]), None)
    rows = np.zeros(profile["rows"], dtype=bool)
    rows[index.rows_of([SegmentCondition(column=category["column"],
                                         levels=[category["level"]])])] = True
    return rows


def _plain_rows_again_of(study_folder: Path, profile: dict[str, object],
                         setup: dict[str, object], *, seed: int, level: float
                         ) -> tuple[ModelRows, dict[str, pd.Series]]:
    """The rows the plain fits read, before the search adds its lists, and their columns."""
    columns = _replay_model_columns(study_folder, profile, setup, level=level)
    unpooled = _saved_feature_names(setup.get("features", []), "quantile bins")
    rows = _model_rows_from(columns, profile, setup["predictor_sets"], level,
                            setup["settings"], setup["fills"], seed=seed,
                            generated=_generated_model_names(setup), unpooled=unpooled)
    return rows, columns


def _saved_network_of(study_folder: Path, profile: dict[str, object],
                      setup: dict[str, object], level: float,
                      reader: TargetFits | None = None) -> _ExploreNetwork:
    """Read the saved Target regression for the recorded graph. Fit the network again
    only if the step cannot recover a matching fit."""
    version = setup.get("causal_graph")
    if version is None:
        return _ExploreNetwork()
    if reader is not None and reader.saved.load is not None:
        try:
            rows = _network_curve_rows_of(study_folder, profile, setup, version,
                                          seed=SEED, level=level)
        except Refused:
            # Let the full network fit give its usual warning for an unavailable Node.
            pass
        else:
            read_back = reader.read(model_row(bayesian_network.MODEL), rows, "full")
            if read_back is not None and read_back[0] is not None:
                fit, messages = read_back
                return _ExploreNetwork(version=version, rows=rows, fit=fit.estimator,
                                       warnings=tuple(messages))
    types, *_ = _column_types_of(study_folder, profile["dataset"], [])
    graph = read_causal_graph(study_folder, version)
    return _explore_network_of(study_folder, profile, graph, types, level, setup["settings"])


def _model_rows_again_of(study_folder: Path, profile: dict[str, object],
                         setup: dict[str, object], *, seed: int, level: float,
                         model: str | None = None) -> ModelRows:
    """The rows and original Predictor sets and settings of a saved model."""
    if model == bayesian_network.MODEL:
        network = _saved_network_of(study_folder, profile, setup, level)
        if network.rows is None:
            refuse("The saved Causal graph's Target regression could not be fitted again.")
        return replace(network.rows, graph_regression=network.fit)
    rows, columns = _plain_rows_again_of(study_folder, profile, setup, seed=seed, level=level)
    return _searched_again(rows, columns, setup, reader=None)[0]


def _curve_rows_again_of(study_folder: Path, profile: dict[str, object],
                         setup: dict[str, object], *, seed: int, level: float,
                         model: str) -> ModelRows:
    """Replay the rows the models step used for curves without running a fit."""
    version = setup.get("causal_graph")
    if version is None:
        if model == bayesian_network.MODEL:
            refuse("The record of this fit does not name its Causal graph. "
                   "Restore the Data packet or use a new Explore run.")
        return _model_rows_again_of(study_folder, profile, setup, seed=seed, level=level)
    local = _network_curve_rows_of(study_folder, profile, setup, version,
                                  seed=seed, level=level)
    if model == bayesian_network.MODEL:
        return local
    rows = _model_rows_again_of(study_folder, profile, setup, seed=seed, level=level)
    compared = _network_comparison_rows(rows, local)
    if compared is None:
        refuse("The fitted models and the drawn graph have no shared Validation rows.")
    return compared


def _network_curve_rows_of(study_folder: Path, profile: dict[str, object],
                           setup: dict[str, object], version: str, *, seed: int,
                           level: float) -> ModelRows:
    """Rebuild only the graph Target and its direct parents' model rows."""
    types, *_ = _column_types_of(study_folder, profile["dataset"], [])
    graph = read_causal_graph(study_folder, version)
    target = profile["target"]
    parents = bayesian_network.parent_columns_of(graph).get(target)
    if parents is None or target not in types:
        refuse(f"Causal graph {version} has no measured column for {target!r}.")
    columns = _network_columns_of(study_folder, profile, [target, *parents], types)
    rows = bayesian_network.model_rows_for(
        columns, target, types[target], parents, seed=seed, level=level,
        unit_key=profile["unit_key"], left_out=_left_out_column_of(columns),
        weights=_weight_column_name(columns), settings=setup["settings"])
    return replace(rows, graph_version=version)


def _rows_and_fits_again_of(inputs: StepInputs, profile: dict[str, object],
                            saved: FitCheckpoints | None = None) -> tuple[ModelRows, ModelFits]:
    """The Target's rows and models from the models step's lists of Predictors and settings.
    Read back each fit the runner can verify, fitting the others again or rebuilding a
    quantile model from its coefficients. The fits are one line inside the calling step's
    piece, and each plain fit one more (`fitted_models_of`)."""
    models_result = inputs.earlier["models"]
    setup = artifact_of(models_result, artifact_id_of(MODELS_PROFILE, profile["target"])).data
    level = intervals.confidence_of(inputs.run_file)
    rows, columns = _plain_rows_again_of(inputs.study_folder, profile, setup, seed=SEED,
                                         level=level)
    quantile_coefficients = _quantile_coefficients_of(
        models_result, profile["target"], setup["predictor_sets"])
    if saved is None:
        saved = FitCheckpoints(run_folder=None)
    reader = TargetFits(replace(saved, save=None))
    with inner_part(rows.target, reader.progress, 1, 1):
        network = _saved_network_of(inputs.study_folder, profile, setup, level, reader)
        return _fitted_again(rows, columns, setup, quantile_coefficients, network, reader)


def _fitted_again(rows: ModelRows, columns: dict[str, pd.Series], setup: dict[str, object],
                  quantile_coefficients: dict[str, pd.DataFrame], network: _ExploreNetwork,
                  reader: TargetFits
                  ) -> tuple[ModelRows, ModelFits]:
    """Recover the models step's fits on `rows` from their designs and files, fitting
    them again or using `quantile_coefficients` when a check fails."""
    left_out = _left_out_of(setup)
    # Set aside the interaction list until the eligible plain fits are ready. The lists are
    # the rows' own, which carry each fill's indicator where it varies, as the fits read.
    sets = rows.predictor_sets
    plain = {name: listed for name, listed in sets.items() if name != WITH_INTERACTIONS}
    plain_rows, fits = _fit_model_rows(replace(rows, predictor_sets=plain), setup["added"],
                                       setup["only"], quantile_coefficients, network, reader,
                                       refused=frozenset(left_out))
    rows = replace(plain_rows, predictor_sets=sets)
    augmented = _kept_interaction_fits_again(rows, setup, quantile_coefficients, reader)
    fits = merged_fits(fits, augmented)
    rows, searched = _searched_again(rows, columns, setup, reader=reader)
    fits = replace(fits, fits=[*fits.fits, *searched])
    return rows, _without_refusals(fits, left_out)


def _left_out_of(setup: dict[str, object]) -> dict[str, str]:
    """Why the later steps leave each fit out, by its name, from the models step's `setup`:
    the search refused it or couldn't score it, or its rounds ruled it out."""
    return setup.get("refusals", {}) | setup.get("ruled_out", {})


def _quantile_coefficients_of(models_result: StepResult, target: str,
                              sets: dict[str, list[str]]) -> dict[str, pd.DataFrame]:
    """Each quantile model's coefficients table that the models step made for `target`, by model
    name, on each list of Predictors `sets`; a model whose fit failed made none."""
    tables = {}
    for set_name in sets:
        for row in QUANTILE_ROWS:
            name = model_name_of(row, set_name)
            found = artifact_of(models_result,
                                artifact_id_of("table:coefficients", target, name),
                                missing_ok=True)
            if found is not None:
                tables[name] = found.data
    return tables


def _searched_again(rows: ModelRows, columns: dict[str, pd.Series], setup: dict[str, object],
                    *, reader: TargetFits | None) -> tuple[ModelRows, list[FittedModel]]:
    """Rebuild the search's rows with what each move added, and its lists. With a reader, also
    recover each searched fit, using its saved settings and class balance or quantile
    coefficients where the fit file is unavailable."""
    saved = setup.get("search", {})
    if not saved.get("candidates"):
        return rows, []
    for move in steps_explore_search.MOVES:
        rows = move.replay(rows, columns, saved)
    rows = _with_lists(rows, setup)
    if reader is None:
        return rows, []
    training = None
    fitted = []
    left_out = _left_out_of(setup)
    for item in saved["candidates"]:
        if item["name"] in left_out:
            continue
        read_back = reader.read(model_row(item["model"]), rows, item["set"], candidate=item)
        if read_back is not None and read_back[0] is not None:
            fitted.append(read_back[0])
            continue
        if training is None:
            training = _part_positions_of(rows, TRAINING)
        if "coefficients" in item:
            fitting = fitting_rows_of(replace(rows, settings={**rows.settings,
                                                              item["model"]: item["settings"]}),
                                      training)
            table = pd.DataFrame({"class": "", **item["coefficients"]})
            rebuilt = quantile_model_of(item["model"], fitting, item["set"], table)
            fitted.append(replace(rebuilt, straightened=item.get("straightened")))
            continue
        fitting = replace(rows, reduce_neighbours=item.get("reduced", False))
        again, _ = fitted_on_list(fitting, item["model"], item["set"],
                                  rows.predictor_sets[item["set"]], item["class_balance"],
                                  item["settings"], training,
                                  straightened=item.get("straightened"))
        if again is not None:
            fitted.append(again)
    return rows, fitted
