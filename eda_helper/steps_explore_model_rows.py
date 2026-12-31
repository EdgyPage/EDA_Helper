"""The rows and fits explore's model steps share: the columns a Target's models read, its
`ModelRows` and the fits on them, each kept under its design so a later pass reads it back
(D13), the Bayesian network beside them, the rows two sets of models are scored on together,
one part's rows with their Units and weights, and the sentences on weights and filled values
the overall scores carry.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, replace
from functools import partial
from itertools import chain, compress
from pathlib import Path

import numpy as np
import pandas as pd

from . import bayesian_network, fit_numbers
from .augmentation import balanced_row_count_of
from .branch import Branch
from .checkpoints import ModelsCheckpoints
from .cache import read_column_index
from .clean_dataset import (LEFT_OUT_COLUMN, PART_COLUMN, PARTS, VALIDATION, open_clean_dataset,
                            unit_key_codes_column_of)
from .fit_numbers import DesignFingerprints
from .graph import CausalGraph
from .missing_data import filled_n_text
from .refusals import Refused
from .run_plan import BASELINE_ROW
from .steps_explore import SEED, _column_types_of, _every_predictor_in, _opened_columns
from .steps_prepare import WEIGHT_COLUMN
from .suite_models import (
    EXPLANATORY_ROWS, TRAINING, FittedModel, KeptFits, ModelFits, ModelRow, ModelRows,
    ModelScores, effective_settings_of, fit_with_warnings, fitted_models_of, model_row,
    model_rows_of, settings_of,
)
from .text import number_text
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


# --- Each fit kept under its design (D13) -----------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class FitCheckpoints:
    """Where explore's models step keeps each fit it makes, so the pass after its Decision,
    or a sitting after a stop, reads back each fit whose design is unchanged (D13): the run's
    folder, which holds each fit's record as a Models Checkpoint under its design, and the
    runner's `save` and `load` of a fit's file, so a kept fit lives on disk, not in memory.
    `save` writes a Target's fit and gives its file's hash; `load` gives the fit of a Target's
    model on a list of Predictors, by their names, from a file that still has that hash, or
    None, given the fit's number too, which its file is named by. Without a run folder nothing
    is kept. The later steps get only `load`, so a fit made there leaves the models step's files
    and Checkpoints untouched. `branch` is the label of the branch whose fits these are, "" for
    a Target's first."""

    run_folder: Path | None
    save: Callable[[str, FittedModel], str] | None = None
    load: Callable[[str, str, str, str, int | None], FittedModel | None] | None = None
    branch: str = ""

    def of_branch(self, branch: Branch) -> FitCheckpoints:
        """The same for the fits of `branch`, apart from every other branch's: two branches fit
        the same model on lists of the same name."""
        if not branch.label:
            return self
        save, load = (None if each is None else partial(each, branch=branch.label)
                      for each in (self.save, self.load))
        return replace(self, save=save, load=load, branch=branch.label)

    def scope_of(self, target: str) -> tuple[str, ...]:
        """What names the Checkpoints of these fits of `target`."""
        return ("fits", target, self.branch) if self.branch else ("fits", target)


def _fit_with_shared_sample(fit: FittedModel, rows: ModelRows) -> FittedModel:
    """Discard the file's copy of the Training positions only for an identical sample.
    A model may have drawn its own sample, even on the same design."""
    sample = fit.sample
    if sample is None:
        return fit
    for shared in (rows.sample, rows.quantile_sample):
        if (sample.population == shared.population and sample.size == shared.size
                and sample.method == shared.method and sample.seed == shared.seed
                and sample.rows.dtype == shared.rows.dtype
                and np.array_equal(sample.rows, shared.rows)):
            estimator = fit.estimator
            # A graph Target wraps its regression, which holds the same sample.
            if isinstance(estimator, FittedModel) and estimator.sample is sample:
                estimator = replace(estimator, sample=shared)
            return replace(fit, sample=shared, estimator=estimator)
    return fit


class TargetFits:
    """Keep or read one Target's fits under their designs. Each array is hashed once across
    all the fits. A later step has only the runner's loader, and counts only verified reads."""

    def __init__(self, saved: FitCheckpoints) -> None:
        self.saved = saved
        self.designs = DesignFingerprints()
        self.count = 0

    def _checkpoints_and_design(self, row: ModelRow, rows: ModelRows, set_name: str,
                                candidate: dict[str, object] | None
                                ) -> tuple[ModelsCheckpoints, str]:
        """The Target's Checkpoints and the design, including a search candidate's choices."""
        if candidate is not None:
            rows = replace(rows, settings={row.name: candidate["settings"]})
        model = row.name
        if model == bayesian_network.MODEL:
            model = EXPLANATORY_ROWS[rows.target_type]
        count = rows.sample.population
        if candidate is not None and candidate["class_balance"] != "none":
            count = balanced_row_count_of(rows.values[rows.part == TRAINING],
                                          candidate["class_balance"])
        settings = settings_of(rows, model)
        effective = effective_settings_of(rows, model, count)
        # A previously uncapped fit under this request must miss. Keep the design
        # unchanged for a fit that already used the requested column count.
        if effective.get("components") != settings.get("components"):
            settings = effective
        fitted = {"model": row.name, "settings": settings}
        if candidate is not None:
            fitted["class_balance"] = candidate["class_balance"]
            if candidate.get("straightened"):
                fitted["straightened"] = candidate["straightened"]
        kept = ModelsCheckpoints(run_folder=self.saved.run_folder,
                                 scope=self.saved.scope_of(rows.target))
        return kept, self.designs.of(rows, rows.predictor_sets[set_name], fitted)

    def read(self, row: ModelRow, rows: ModelRows, set_name: str, *,
             candidate: dict[str, object] | None = None
             ) -> tuple[FittedModel | None, list[str]] | None:
        """Read the fit and its warnings if the model inputs and saved file match the
        Checkpoint. Return `(None, warnings)` for a recorded failure. Return None
        if the Checkpoint or file is missing, unreadable or no longer matches."""
        if self.saved.run_folder is None or self.saved.load is None:
            return None
        kept, design = self._checkpoints_and_design(row, rows, set_name, candidate)
        record = kept.read((row.name, set_name), design, quiet=self.saved.save is None)
        # One saved before fits had numbers is made again where they have.
        if (record is None or "sha256" not in record
                or (record.get("number") is None and fit_numbers.are_numbered())):
            return None
        number = record.get("number")
        messages = record.get("warnings")
        sha256 = record["sha256"]
        if (not isinstance(messages, list) or not all(isinstance(s, str) for s in messages)
                or (sha256 is not None and not isinstance(sha256, str))):
            return None
        fit = None
        if sha256 is not None:
            fit = self.saved.load(rows.target, row.name, set_name, sha256, number)
            if fit is None:
                return None
        if number is not None:
            fit_numbers.count_begun([number])
        if fit is None:
            return None, messages
        # The models step needs the very object the runner recorded for its final write.
        if self.saved.save is None:
            fit = _fit_with_shared_sample(fit, rows)
        self.count += 1
        return fit, messages

    def write(self, row: ModelRow, rows: ModelRows, set_name: str,
              made: tuple[FittedModel | None, list[str]], *,
              candidate: dict[str, object] | None = None) -> None:
        """Save the fit once and keep its file's hash and warnings in a Models Checkpoint."""
        if self.saved.run_folder is None or self.saved.save is None:
            return
        kept, design = self._checkpoints_and_design(row, rows, set_name, candidate)
        fit, warnings = made
        sha256 = None if fit is None else self.saved.save(rows.target, fit)
        kept.write((row.name, set_name), design, {
            "sha256": sha256, "warnings": warnings,
            "number": fit_numbers.latest_number() if fit is None else fit.number})

    def progress(self) -> str:
        """The name of the Progress line as the last fit ends."""
        return ("every model fitted again only if needed, using Training rows "
                f"({number_text(self.count)} read back across all models), part")


def _model_columns_of(study_folder: Path, profile: dict[str, object],
                      sets: dict[str, list[str]]) -> dict[str, pd.Series]:
    """The columns the Target's models read from its Clean dataset: the Target, every
    Predictor of the lists `sets`, the part, the Split's left-out marks and weights where it
    has them, and the Unit key, as numbers (`unit_key_codes_column_of`) and in its place
    among the Clean dataset's columns."""
    names = [profile["target"], *_every_predictor_in(sets), PART_COLUMN, LEFT_OUT_COLUMN,
             WEIGHT_COLUMN]
    unit = profile["unit_key"]
    columns = _opened_columns(study_folder, profile, [name for name in names if name != unit])
    if unit is None:
        return columns
    # The key keeps the place it had when opened with the rest, so a reader that walks the
    # columns in turn meets them in the order it did, and no output moves.
    folder = study_folder / profile["dataset"]
    held = [entry["name"] for entry in read_column_index(folder)["columns"]]
    ahead = set(held[:held.index(unit)])
    return ({name: values for name, values in columns.items() if name in ahead}
            | {unit: unit_key_codes_column_of(folder, unit)}
            | {name: values for name, values in columns.items() if name not in ahead})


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
                         types: dict[str, str], level: float, settings: dict[str, object],
                         branch: Branch | None = None) -> _ExploreNetwork:
    """Fit the selected graph from the same Clean dataset and Split as the Target's suite, on
    the rows of `branch` where it is given. A branch that may not read every column of the
    graph has no fit of it."""
    target = profile["target"]
    names = bayesian_network.graph_columns_of(graph)
    if target not in names:
        return _ExploreNetwork(warnings=(
            f"The Bayesian network was skipped for {target!r}. Causal graph {graph.version} "
            "has no Node that measures this Target.",))
    unit = profile["unit_key"]
    columns = _network_columns_of(study_folder, profile, names, types)
    if branch is not None:
        barred = [name for name in names if not branch.may_read(name)]
        if barred:
            return _ExploreNetwork(warnings=(
                f"The Bayesian network was skipped for {target!r}. Causal graph "
                f"{graph.version} has columns this search may not read: "
                f"{joined_as_list(barred)}.",))
        columns = branch.marked_columns_of(columns)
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
    # The regression was fitted with the graph, and its warnings are the network's.
    fit, _ = fit_with_warnings(model_row(bayesian_network.MODEL),
                               replace(local, graph_regression=network.fit), "full")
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
                    network: _ExploreNetwork | None, records: TargetFits, *,
                    refused: frozenset[str] = frozenset()
                    ) -> tuple[ModelRows, ModelFits]:
    """Fit the selected rows with a single model suite and the optional graph fit, reading
    back each fit kept under its design in `records`."""
    named = [name for name in dict.fromkeys([*added, *(only or [])])
             if name != bayesian_network.MODEL]
    fits = fitted_models_of(rows, named, quantile_coefficients,
                            kept=None if only is None else {BASELINE_ROW, *named},
                            refused=refused, kept_fits=KeptFits(read=records.read,
                                                              write=records.write))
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


def _filled_n_sentence_of(rows: ModelRows, scores: ModelScores) -> str:
    """The scores' captions' sentence on their n, where any row they read holds a filled
    value: "The scores read n = 1,200 rows (80 with a filled value)."; empty where none
    does."""
    filled = int(rows.filled[scores.positions].sum())
    if filled == 0:
        return ""
    return f"The scores read {filled_n_text(len(scores.positions), filled)}."


def _part_positions_of(rows: ModelRows, part: str) -> np.ndarray:
    """The positions of the rows of `part` (`clean_dataset.PARTS`) the models read."""
    return np.flatnonzero(rows.part == PARTS.index(part))


def _units_at(rows: ModelRows, positions: np.ndarray) -> np.ndarray:
    """Each row's Unit at `positions`, each row its own where there is no Unit key."""
    return positions if rows.units is None else rows.units[positions]


@dataclass(frozen=True, kw_only=True)
class ComparisonRows:
    """Where to compare models that were trained on different rows: the `positions` in one part
    that every model can predict, in order, and each one's Unit (`units`). `excluded` has
    a line for each other row: its `row`; its `reason`, by the names `ModelRows.counts` uses;
    and `models`, those that can't read it."""

    positions: np.ndarray
    units: np.ndarray
    excluded: pd.DataFrame


def comparison_rows_of(competitors: Mapping[str, ModelRows], inside: np.ndarray,
                       columns: Mapping[str, pd.Series], part: str) -> ComparisonRows:
    """The rows of `part` (`clean_dataset.PARTS`), among the positions `inside`, that each of
    `competitors` can predict. Each competitor's own rows must hold `inside`, as an all-rows
    model's and an ancestor's hold a specialist's. `columns` are the Clean dataset's as
    opened, not as a branch marks them: a row its Split left out is "marked_left_out", even
    where it misses a value too, and any other row that a model can't read is
    "incomplete"."""
    in_part = np.asarray(columns[PART_COLUMN].array.codes)[inside] == PARTS.index(part)
    rows = inside[in_part]
    unread = np.column_stack([each.part[rows] < 0 for each in competitors.values()])
    is_excluded = unread.any(axis=1)
    positions = rows[~is_excluded]
    excluded = rows[is_excluded]
    marked = np.zeros(len(excluded), dtype=bool)
    if LEFT_OUT_COLUMN in columns:
        marked = columns[LEFT_OUT_COLUMN].iloc[excluded].isin([True]).to_numpy()
    # Rows lacked by the same competitors share one tuple of names, made once.
    patterns, pattern_of_row = np.unique(unread[is_excluded], axis=0, return_inverse=True)
    lacking = pd.Series([tuple(compress(competitors, lacks)) for lacks in patterns],
                        dtype=object)
    return ComparisonRows(
        positions=positions, units=_units_at(next(iter(competitors.values())), positions),
        excluded=pd.DataFrame({
            "row": excluded, "reason": np.where(marked, "marked_left_out", "incomplete"),
            "models": lacking.to_numpy()[pattern_of_row.reshape(-1)]}))


def _weights_at(rows: ModelRows, positions: np.ndarray) -> np.ndarray | None:
    """Each row's stratum weight at `positions`, or None where the rows carry none."""
    return None if rows.weights is None else rows.weights[positions]


def _without_refusals(fits: ModelFits, refusals: dict[str, str]) -> ModelFits:
    """Keep only fits usable on Validation, also when later steps replay them."""
    if not refusals:
        return fits
    return replace(fits, fits=[fit for fit in fits.fits if fit.name not in refusals])


def _with_lists(rows: ModelRows, setup: dict[str, object]) -> ModelRows:
    """`rows` with each searched candidate's list of Predictors beside the plain fit's."""
    return replace(rows, predictor_sets={**rows.predictor_sets,
                                         **setup["search"]["lists"]})


def _columns_read_by(names: Iterable[str], sources: dict[str, list[str]]) -> set[str]:
    """The columns a fit on the list `names` reads, each interaction read as the ones it is
    made from (`sources`)."""
    return set(chain.from_iterable(sources.get(name, [name]) for name in names))


def _named_network_of(study_folder: Path, profile: dict[str, object], added: list[str],
                       chosen: list[str] | None, level: float, settings: dict[str, object],
                       branch: Branch | None = None) -> _ExploreNetwork:
    """Choose a graph only when the Run file names the Bayesian network, and fit it for
    `branch` where it is given (`_explore_network_of`)."""
    if bayesian_network.MODEL not in (*added, *(chosen or [])):
        return _ExploreNetwork()
    types, *_ = _column_types_of(study_folder, profile["dataset"], [])
    graph = bayesian_network.latest_graph_of(study_folder, types)
    if graph is None:
        return _ExploreNetwork(warnings=(
            f"The Bayesian network was skipped for {profile['target']!r}. The Study has no "
            "drawn Causal graph with all its columns in this Clean dataset.",))
    return _explore_network_of(study_folder, profile, graph, types, level, settings, branch)
