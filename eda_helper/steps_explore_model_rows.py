"""The rows and fits explore's model steps share: the columns a Target's models read, its
`ModelRows` and the fits on them, each kept under its design so a later pass reads it back
(D13), the Bayesian network beside them, the rows two sets of models are scored on together,
and the weights sentence every overall score carries.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import bayesian_network
from .checkpoints import ModelsCheckpoints, fingerprint_of, rows_fingerprint
from .cache import read_column_index
from .clean_dataset import (LEFT_OUT_COLUMN, PART_COLUMN, PARTS, VALIDATION, open_clean_dataset,
                            unit_key_codes_column_of)
from .graph import CausalGraph
from .paths import toolbox_version
from .records import Sample
from .refusals import Refused
from .run_plan import BASELINE_ROW
from .steps_explore import SEED, _every_predictor_in, _opened_columns
from .steps_prepare import WEIGHT_COLUMN
from .suite_models import (
    FittedModel, KeptFits, ModelFits, ModelRow, ModelRows, fitted_models_of, model_row,
    model_rows_of, settings_of,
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


# --- Each fit kept under its design (D13) -----------------------------------------------------


@dataclass(frozen=True, kw_only=True)
class FitCheckpoints:
    """Where explore's models step keeps each fit it makes, so the pass after its Decision,
    or a sitting after a stop, reads back each fit whose design is unchanged (D13): the run's
    folder, which holds each fit's record as a Models Checkpoint under its design, and the
    runner's `save` and `load` of a fit's file, so a kept fit lives on disk, not in memory.
    `save` writes a Target's fit and gives its file's hash; `load` gives the fit of a Target's
    model on a list of Predictors, by their names, from a file that still has that hash, or
    None. Without a run folder nothing is kept; without `save` and `load` no plain fit is."""

    run_folder: Path | None
    save: Callable[[str, FittedModel], str] | None = None
    load: Callable[[str, str, str, str], FittedModel | None] | None = None


class DesignFingerprints:
    """The fingerprints of fits' designs (`of`), each array's hash worked out once, however
    many fits on one Target read it."""

    def __init__(self) -> None:
        self._hashes: dict[int, tuple[np.ndarray, str]] = {}

    def of(self, rows: ModelRows, names: Sequence[str], fitted: Mapping[str, object]) -> str:
        """The fingerprint of what a fit on `rows` reads: the Target and its values, each
        row's part, Unit, fill marks and weight, the stated samples, the seed and confidence
        level, the causal graph's version, the Predictors `names` with each one's levels and
        values, the fills and generated columns among them, `fitted` (JSON values, such as
        the model and its settings) and the Toolbox's version. Two fits of one fingerprint
        are the same fit."""
        sections = {
            "target": [rows.target, rows.target_type, rows.classes, self._hash(rows.values)],
            "rows": [self._hash(rows.part), self._hash(rows.units), self._hash(rows.filled),
                     self._hash(rows.weights)],
            "samples": [self._sample(rows.sample), self._sample(rows.quantile_sample)],
            "seed": int(rows.seed), "level": float(rows.level),
            "fills": [[fill.column, fill.how, str(fill.value), fill.indicator]
                      for fill in rows.fills if fill.column in names],
            "generated": sorted(rows.generated.intersection(names)),
            "graph": rows.graph_version,
            "predictors": [[name, rows.levels.get(name), self._hash(rows.predictors[name])]
                           for name in names],
            "fitted": fitted}
        return fingerprint_of("fit", [], sections, toolbox_version(), earlier_fingerprint="")

    def _sample(self, sample: Sample) -> list[object]:
        """What tells `sample` apart: its rows' hash, its population and size, its method and
        seed."""
        return [self._hash(sample.rows), int(sample.population), int(sample.size),
                sample.method, int(sample.seed)]

    def _hash(self, array: np.ndarray | None) -> str | None:
        """`array`'s hash (`rows_fingerprint`), worked out once for each array, or None for
        none."""
        if array is None:
            return None
        held = self._hashes.get(id(array))
        if held is None or held[0] is not array:
            held = array, rows_fingerprint(array)
            self._hashes[id(array)] = held
        return held[1]


def kept_fits_of(saved: FitCheckpoints) -> KeptFits | None:
    """The plain fits' keeping in `saved` (`suite_models.KeptFits`): each fit's record, its
    file's hash (None where it failed) and its warnings, a Models Checkpoint under its design
    (`DesignFingerprints`), by its Target, model and list of Predictors; its fitted model, a
    file the runner keeps. None without a run folder or the runner's `save` and `load`."""
    if saved.run_folder is None or saved.save is None or saved.load is None:
        return None
    designs = DesignFingerprints()

    def checkpoints_and_design(row: ModelRow, rows: ModelRows,
                               set_name: str) -> tuple[ModelsCheckpoints, str]:
        design = designs.of(rows, rows.predictor_sets[set_name],
                            {"model": row.name, "settings": settings_of(rows, row.name)})
        kept = ModelsCheckpoints(run_folder=saved.run_folder, scope=("fits", rows.target))
        return kept, design

    def read(row: ModelRow, rows: ModelRows,
             set_name: str) -> tuple[FittedModel | None, list[str]] | None:
        kept, design = checkpoints_and_design(row, rows, set_name)
        record = kept.read((row.name, set_name), design)
        if record is None:
            return None
        if record["sha256"] is None:
            return None, list(record["warnings"])
        fit = saved.load(rows.target, row.name, set_name, str(record["sha256"]))
        return None if fit is None else (fit, list(record["warnings"]))

    def write(row: ModelRow, rows: ModelRows, set_name: str,
              made: tuple[FittedModel | None, list[str]]) -> None:
        kept, design = checkpoints_and_design(row, rows, set_name)
        fit, warnings = made
        sha256 = None if fit is None else saved.save(rows.target, fit)
        kept.write((row.name, set_name), design, {"sha256": sha256, "warnings": warnings})

    return KeptFits(read=read, write=write)


# The plain fits' keeping while explore's models step fits one Target (`fits_kept_by`), which
# `_fit_model_rows` hands `fitted_models_of`; None outside it, where every fit is made afresh.
_kept_fits: ContextVar[KeptFits | None] = ContextVar("kept_fits", default=None)


@contextmanager
def fits_kept_by(kept: KeptFits | None) -> Iterator[None]:
    """Keep the plain fits `_fit_model_rows` makes within the block in `kept`, and read back
    those it holds."""
    token = _kept_fits.set(kept)
    try:
        yield
    finally:
        _kept_fits.reset(token)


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
                    network: _ExploreNetwork | None, *, refused: frozenset[str] = frozenset()
                    ) -> tuple[ModelRows, ModelFits]:
    """Fit the selected rows with a single model suite and the optional graph fit, reading
    back each fit kept under its design within `fits_kept_by`."""
    named = [name for name in dict.fromkeys([*added, *(only or [])])
             if name != bayesian_network.MODEL]
    fits = fitted_models_of(rows, named, quantile_coefficients,
                            kept=None if only is None else {BASELINE_ROW, *named},
                            refused=refused, kept_fits=_kept_fits.get())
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
