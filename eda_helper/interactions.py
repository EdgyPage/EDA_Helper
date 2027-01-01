"""Screen Predictor pairs and fit their interaction features."""

from __future__ import annotations

from collections.abc import Collection, Container, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from hashlib import sha256
from itertools import combinations
import json
import math

import numpy as np
import pandas as pd
from scipy.special import expit

from . import intervals, streamed_fits
from .artifacts import id_name_of
from .cache import exact_quantiles, stated_sample
from .clean_dataset import PART_COLUMN, unit_numbers_in_text_order_of
from .records import LedgerEntry, Proposal, Sample
from .refusals import Refused, refuse
from .run_file import CENTERED_PRODUCT, COMBINED, FITTED_TREE_RULE
from .search_comparisons import interval_end_text
from .suite_models import EXPLANATORY_ROWS, NUMBER_TYPES, FittedModel, ModelRows, row_losses_of
from .suite_transforms import (all_positive_finite_of, combination_name_and_operation_of,
                               is_category_dtype, is_number_dtype, numbers_of, power_text_of,
                               ranked_training_levels_of, straightened_columns_of,
                               straightening_power_of, training_centers_of,
                               training_combination_values_of)
from .text import number_text
from .wording import joined_as_list

# The most Training rows screened for interactions.
SCREEN_ROWS = 200_000
# The most bins per Predictor in the pair screen.
SCREEN_BINS = 16
# The most individual category levels in the screen, before pooling the rest.
SCREEN_LEVELS = 15
# The most conditions in a RuleFit rule.
RULE_CONDITIONS = 2
# The number of strongest RuleFit rules that join the candidates.
STRONGEST_RULES = 10
# The default number of screened candidates made into features.
DEFAULT_INTERACTIONS = 10
# The wider candidate count the guided search may try as its allowance permits.
EXPANDED_INTERACTIONS = 25
# The most interactions a person can request.
MAX_INTERACTIONS = 50
# Making more than this many interaction features warns about memory.
INTERACTION_MEMORY_WARNING = 25
# The most separate category main effects before pooling the rest.
_MAIN_EFFECT_LEVELS = 50
# Allow for rounding when subtracting losses and summing signed gains.
_SCORE_ROUNDOFF = 32 * np.finfo(float).eps
# Enough to resolve 100 two-sided tests at the top of the usual confidence range.
MAX_VALIDATION_DRAWS = 200_000

# Backfitting makes four passes over the binned Predictors.
_BACKFIT_PASSES = 4
# The Lasso penalty is a share of the first penalty at which all coefficients are zero.
_RULE_PENALTY_SHARE = 0.01
_RULE_SWEEPS = 100
_RULE_TOLERANCE = 0.001
# Keep reusable packed indicators within 16 MiB, even when the fit has many trees.
_RULE_INDICATOR_CACHE_BYTES = 16 * 2**20

# The fewest Units of a level whose Validation rows hold more than one Predictor value for its
# slope's contrast to be read: a Unit-clustered interval needs that many clusters with a
# slope of their own.
SLOPE_CLUSTERS = 2

# The operations made from a skewed number column straightened too. A ratio isn't: it stays in
# its columns' own units.
_STRAIGHTENED_OPERATIONS = ("product", "slope by level", "deviation from group")

_TABLE_COLUMNS = ["first", "second", "conditions", "fast_score", "sources", "weight", "rank"]
_TEST_COLUMNS = ["rank", "first", "second", "conditions", "sources", "operation",
                 "name", "score", "training_n", "n", "units", "fitted_models", "resamples",
                 "gain", "interval_low",
                 "interval_high", "p_value", "adjusted_p_value", "kept", "note",
                 "slope_first_level", "slope_first", "slope_second_level", "slope_second",
                 "slope_contrast", "slope_contrast_low", "slope_contrast_high",
                 "slope_contrast_n"]


@dataclass(frozen=True, kw_only=True)
class RuleCondition:
    """One branch of an existing boosting tree, applied to the fitted model's input.

    A number goes left at or below the threshold. A category goes left if its prepared
    code is in `left_codes`. Missing and unfamiliar categories follow `missing_left`.
    `left` says whether this condition takes the left branch.
    """

    column: str
    left: bool
    missing_left: bool
    threshold: float | None = None
    left_codes: tuple[int, ...] = ()
    known_codes: tuple[int, ...] = ()


@dataclass(frozen=True, kw_only=True)
class InteractionCandidate:
    """A Predictor pair or one RuleFit rule, with the sources that offered it."""

    predictors: tuple[str, ...]
    sources: tuple[str, ...]
    fast_score: float | None
    weight: float = 0.0
    conditions: tuple[RuleCondition, ...] = ()


@dataclass(frozen=True, kw_only=True)
class InteractionScreen:
    """The Training sample, candidates kept for testing, and the screen's table.

    A rank orders every candidate by FAST score, then by tree or rule weight.
    Candidates with FAST scores come first.
    `kept` contains the highest-ranked candidates up to the caller's limit.
    """

    sample: Sample
    kept: tuple[InteractionCandidate, ...]
    table: pd.DataFrame
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True, kw_only=True)
class InteractionFeature:
    """One feature offered by a candidate, including any columns that belong together."""

    operation: str
    predictors: tuple[str, ...]
    change: dict[str, object]
    columns: dict[str, np.ndarray | pd.Categorical]


@dataclass(frozen=True, kw_only=True)
class SlopeContrast:
    """Two Validation slopes and the Unit-clustered interval for their signed difference."""

    first: str
    second: str
    first_slope: float
    second_slope: float
    difference: float
    interval: tuple[float, float]
    n: int



@dataclass(frozen=True, kw_only=True)
class _ValidationSlopes:
    """A test's Validation slope contrast, None where it has none, and the sentence saying
    why one is skipped for a thin level, "" where none is skipped so."""

    contrast: SlopeContrast | None = None
    skipped: str = ""


@dataclass(frozen=True, kw_only=True)
class InteractionTests:
    """The Validation table, its Test ledger rows, and the Proposals it supports, with why each
    skewed column that couldn't be straightened wasn't (`not_straightened`)."""

    table: pd.DataFrame
    ledger_entries: tuple[LedgerEntry, ...]
    proposals: tuple[Proposal, ...]
    slope_comparisons: dict[str, SlopeContrast]
    not_straightened: dict[str, str] = field(default_factory=dict)


class TrainingPowers:
    """The power that straightens each number column on the Training rows at `training`, a mask
    or positions (`suite_transforms.straightening_power_of`), worked out once a column however
    many pairs read it. `refused` says why each skewed column that no power could be fitted to
    has none."""

    def __init__(self, columns: Mapping[str, pd.Series], training: np.ndarray) -> None:
        self.columns, self.training = columns, training
        self.found: dict[str, dict[str, object] | None] = {}
        self.refused: dict[str, str] = {}

    def pair_powers_of(self, operation: str, names: tuple[str, ...]
                       ) -> dict[str, dict[str, object]]:
        """The power of each skewed number column among `names`, by name, as prepare writes
        one; none for an `operation` that isn't made of straightened columns."""
        powers = {}
        if operation not in _STRAIGHTENED_OPERATIONS:
            return powers
        for name in names:
            if not is_number_dtype(self.columns[name].dtype):
                continue
            if name not in self.found:
                values = numbers_of(self.columns[name])[self.training]
                try:
                    self.found[name] = straightening_power_of(values)
                except Refused as failure:
                    # The pair is still made from the column as it is.
                    self.found[name] = None
                    self.refused[name] = str(failure)
            power = self.found[name]
            if power is not None:
                powers[name] = {key: power[key] for key in ("transform", "lambda")}
        return powers


def interaction_features_of(
    columns: Mapping[str, pd.Series], candidate: InteractionCandidate, *,
    training_rows: np.ndarray, target: np.ndarray | None = None,
    units: np.ndarray | None = None, model_rows: ModelRows | None = None,
    reserved_names: Collection[str] = (), target_name: str | None = None,
    powers: TrainingPowers | None = None,
) -> tuple[InteractionFeature, ...]:
    """Make the candidate's features in row order, using only the indicated Training rows. A
    product, slope or deviation of a skewed number column comes twice: from the raw column,
    then from it straightened, whose `change["straightened"]` holds each column's power.

    Supply aligned Target values and the Split's Unit codes for high-cardinality category
    pairs. Supply the fitted model's prepared columns for rules that read prepared values.
    Pass names of other persisted Predictors to keep generated column names distinct, and
    `powers` to share what was learned of the columns between candidates.
    """
    features = []
    if powers is None:
        powers = TrainingPowers(columns, training_rows)
    occupied = set(columns) | set(reserved_names)
    if model_rows is not None:
        occupied.update(model_rows.predictors)
    for operation, predictors, straightened in _forms_of(columns, candidate, powers):
        change = _feature_change_of(operation, predictors, candidate,
                                    use_prepared_inputs=model_rows is not None,
                                    target_name=target_name, straightened=straightened)
        if operation == "rule" and model_rows is not None:
            _save_rule_category_levels(change["conditions"], model_rows)
        if change.get("center_on_training"):
            # The straightened columns are let go here: the values below make them again.
            change["centers"] = training_centers_of(
                straightened_columns_of(columns, straightened, training_rows), predictors,
                training_rows)
        values = _feature_values_of(columns, predictors, change, training_rows,
                                    target, units, model_rows)
        _avoid_column_collisions(occupied, change, values)
        occupied.update(values)
        features.append(InteractionFeature(
            operation=operation, predictors=predictors, change=change, columns=values))
    return tuple(feature for feature in features if feature.columns)


def _forms_of(columns: Mapping[str, pd.Series], candidate: InteractionCandidate,
              powers: TrainingPowers
              ) -> list[tuple[str, tuple[str, ...], dict[str, dict[str, object]]]]:
    """Each operation of the candidate with its columns, from the raw ones, then, where one is
    skewed, from those straightened by the powers given."""
    forms = []
    for operation, names in _operations_of(columns, candidate):
        forms.append((operation, names, {}))
        straightened = powers.pair_powers_of(operation, names)
        if straightened:
            forms.append((operation, names, straightened))
    return forms


def _operations_of(columns: Mapping[str, pd.Series], candidate: InteractionCandidate
                   ) -> list[tuple[str, tuple[str, ...]]]:
    names = candidate.predictors
    if candidate.conditions:
        return [("rule", names)]
    if len(names) != 2 or not all(_is_interaction_source(columns, name) for name in names):
        return []
    first, second = (is_number_dtype(columns[name].dtype) for name in names)
    if first and second:
        return [("product", names), ("ratio", names)]
    if first or second:
        if second:
            names = names[::-1]
        return [("slope by level", names), ("deviation from group", names)]
    return [(COMBINED, names)]


def _is_interaction_source(columns: Mapping[str, pd.Series], name: str) -> bool:
    if name not in columns:
        return False
    dtype = columns[name].dtype
    return is_number_dtype(dtype) or is_category_dtype(dtype)


def _feature_change_of(operation: str, predictors: tuple[str, ...],
                       candidate: InteractionCandidate, *,
                       use_prepared_inputs: bool, target_name: str | None,
                       straightened: dict[str, dict[str, object]]) -> dict[str, object]:
    conditions = [_condition_change_of(condition) for condition in candidate.conditions]
    preparation = use_prepared_inputs if operation == "rule" else None
    identity = [operation, predictors, conditions, preparation]
    if target_name is not None:
        identity.append(target_name)
    words = [*predictors, operation]
    if straightened:
        identity.append("straightened")
        words.append("straightened")
    serialized = json.dumps(identity, sort_keys=True)
    digest = sha256(serialized.encode("utf-8")).hexdigest()[:12]
    label = id_name_of("_".join(words))
    change = {"transform": "combination", "operation": operation,
              "name": f"{label}_{digest}", "columns": list(predictors)}
    if operation == "product":
        change["center_on_training"] = True
    elif operation == "ratio":
        change["positive_training"] = True
    elif operation == "rule":
        change["conditions"] = conditions
        change["use_prepared_inputs"] = use_prepared_inputs
    if straightened:
        change["straightened"] = straightened
    return change


def _condition_change_of(condition: RuleCondition) -> dict[str, object]:
    values = asdict(condition)
    if condition.threshold is not None:
        values["threshold"] = float(condition.threshold)
    values["left_codes"] = [int(code) for code in condition.left_codes]
    values["known_codes"] = [int(code) for code in condition.known_codes]
    return values


def _save_rule_category_levels(conditions: list[dict[str, object]], rows: ModelRows) -> None:
    """Record the labels behind the tree's prepared codes, in their fitted order."""
    for condition in conditions:
        if condition["known_codes"] and condition["column"] in rows.levels:
            condition["category_levels"] = list(rows.levels[condition["column"]])


def _avoid_column_collisions(
    occupied: set[str], change: dict[str, object],
    values: dict[str, np.ndarray | pd.Categorical],
) -> None:
    stem = str(change["name"])
    suffixes = {name: name[len(stem):] for name in values}
    new_stem = stem
    while any(new_stem + suffix in occupied for suffix in suffixes.values()):
        new_stem += "_interaction"
    if new_stem != stem:
        change["name"] = new_stem
        for name, suffix in suffixes.items():
            values[new_stem + suffix] = values.pop(name)


def _feature_values_of(
    columns: Mapping[str, pd.Series], predictors: tuple[str, ...], change: dict[str, object],
    training_rows: np.ndarray, target: np.ndarray | None, units: np.ndarray | None,
    model_rows: ModelRows | None,
) -> dict[str, np.ndarray | pd.Categorical]:
    name, operation = combination_name_and_operation_of(change)
    if operation in ("rule", FITTED_TREE_RULE):
        prepared = change.get("use_prepared_inputs", model_rows is not None)
        if not isinstance(prepared, bool):
            refuse("Give 'use_prepared_inputs' as true or false in the saved rule.")
        if prepared and model_rows is None:
            refuse("This rule needs the prepared Predictors the fitted tree used.")
        conditions = _rule_conditions_from_change(change)
        frozen = {condition["column"]: condition["category_levels"]
                  for condition in change["conditions"] if "category_levels" in condition}
        values = _rule_columns_of(columns, conditions, model_rows if prepared else None, frozen)
        return {name: rule_indicator_of(conditions, values).astype(float)}
    return training_combination_values_of(columns, list(predictors), change, training_rows,
                                          target=target, units=units)


def _rule_columns_of(columns: Mapping[str, pd.Series], conditions: tuple[RuleCondition, ...],
                     model_rows: ModelRows | None,
                     frozen: dict[str, list[str]]) -> dict[str, np.ndarray]:
    names = dict.fromkeys(condition.column for condition in conditions)
    prepared = {} if model_rows is None else model_rows.predictors
    values = {}
    for name in names:
        if name in prepared:
            held = prepared[name]
            if name in frozen:
                current = model_rows.levels.get(name, [])
                held = _saved_category_codes(held, current, frozen[name])
            values[name] = held
        elif model_rows is None and _is_interaction_source(columns, name):
            held = numbers_of(columns[name])
            if name in frozen and is_category_dtype(columns[name].dtype):
                current = ["False", "True"]
                if isinstance(columns[name].dtype, pd.CategoricalDtype):
                    current = [str(level) for level in columns[name].cat.categories]
                held = _saved_category_codes(held, current, frozen[name])
            values[name] = held
        else:
            refuse(f"The rule needs the prepared Predictor {name!r}. Give the same prepared "
                   "Predictors the tree used when it learned this rule.")
    return values


def _saved_category_codes(values: np.ndarray, current: list[str],
                          fitted: list[str]) -> np.ndarray:
    """Read today's prepared codes in the fitted tree's label order."""
    if current == fitted:
        return values
    lookup = {name: index for index, name in enumerate(fitted)}
    saved_codes = np.array([lookup.get(name, -1) for name in current], dtype=float)
    mapped = np.full(len(values), -1.0)
    present = np.isfinite(values) & (values >= 0) & (values < len(current))
    mapped[present] = saved_codes[values[present].astype(int)]
    return mapped


def _rule_conditions_from_change(change: dict[str, object]) -> tuple[RuleCondition, ...]:
    conditions = change.get("conditions")
    if not isinstance(conditions, list) or not 1 <= len(conditions) <= RULE_CONDITIONS:
        refuse("Give the saved rule's one or two conditions, copied from its Proposal.")
    return tuple(_condition_from_change(condition) for condition in conditions)


def _condition_from_change(change: object) -> RuleCondition:
    if not isinstance(change, dict):
        refuse("Each saved rule condition must give its Predictor and branch settings.")
    column = change.get("column")
    left = change.get("left")
    missing_left = change.get("missing_left")
    if not isinstance(column, str) or not column.strip():
        refuse("Give the Predictor name under 'column' in each saved rule condition.")
    if not isinstance(left, bool) or not isinstance(missing_left, bool):
        refuse(f"For rule Predictor {column!r}, give 'left' and 'missing_left' as "
               "true or false.")
    threshold = change.get("threshold")
    largest = float(np.finfo(float).max)
    if threshold is not None and (type(threshold) not in (float, int)
                                  or not -largest <= threshold <= largest):
        refuse(f"For rule Predictor {column!r}, give its finite numeric 'threshold'.")
    left_codes = _branch_codes_of(change.get("left_codes"), column)
    known_codes = _branch_codes_of(change.get("known_codes"), column)
    if not set(left_codes).issubset(known_codes):
        refuse(f"For rule Predictor {column!r}, every 'left_codes' value must be known.")
    if threshold is not None and (left_codes or known_codes):
        refuse(f"For rule Predictor {column!r}, keep either its threshold or its "
               "category codes.")
    if threshold is None and not known_codes:
        refuse(f"For rule Predictor {column!r}, give its threshold or known category codes.")
    return RuleCondition(column=column, left=left, missing_left=missing_left,
                         threshold=threshold, left_codes=left_codes, known_codes=known_codes)


def _branch_codes_of(codes: object, column: str) -> tuple[int, ...]:
    if (not isinstance(codes, list)
            or not all(type(code) is int and code >= 0 for code in codes)):
        refuse(f"For rule Predictor {column!r}, give 'left_codes' and 'known_codes' as lists "
               "of nonnegative whole numbers from the saved Proposal.")
    return tuple(codes)


def replay_interaction_of(
    columns: Mapping[str, pd.Series], proposal: Proposal, change: dict[str, object], *,
    training_rows: np.ndarray, target: np.ndarray | None = None,
    units: np.ndarray | None = None, model_rows: ModelRows | None = None,
) -> dict[str, np.ndarray | pd.Categorical]:
    """Rebuild tested columns from the saved change of an accepted Proposal and the same Split.

    Pass the Decision's accepted change and the original Training rows. For a rule that used
    prepared Predictor values, pass the corresponding model rows.
    """
    values = _feature_values_of(columns, tuple(proposal.columns), change, training_rows,
                                target, units, model_rows)
    for name in values:
        if name in columns or (model_rows is not None and name in model_rows.predictors):
            refuse(f"There is already a column named {name!r}. Rename the saved combination "
                   "before applying it.")
    return values


def saved_interaction_of(proposal: dict[str, object]) -> dict[str, object]:
    """Give an accepted interaction its explicit Run-file operation and fitted parameters."""
    change = proposal["change"]
    operation = change["operation"]
    parameters = {"target": change["target"], "decision_id": proposal["id"]}
    if change.get("center_on_training"):
        operation = CENTERED_PRODUCT
        parameters["centers"] = change["centers"]
    if operation == "rule":
        operation = FITTED_TREE_RULE
        parameters["conditions"] = change["conditions"]
        parameters["use_prepared_inputs"] = change["use_prepared_inputs"]
    if change.get("positive_training"):
        parameters["positive_training"] = True
    if change.get("straightened"):
        parameters["straightened"] = change["straightened"]
    return {"name": change["name"], "operation": operation, "columns": proposal["columns"],
            "notes": proposal["evidence"], "parameters": parameters}


@dataclass(frozen=True, kw_only=True)
class _ValidationRows:
    values: np.ndarray
    positions: np.ndarray
    training: np.ndarray
    validation: np.ndarray
    units: np.ndarray
    weights: np.ndarray | None
    score_type: str
    source_training: np.ndarray
    source_values: np.ndarray
    source_units: np.ndarray


@dataclass(frozen=True, kw_only=True)
class _TestSettings:
    seed: int
    level: float
    draws: InteractionDrawPlan
    reserved_names: set[str]
    target: str
    powers: TrainingPowers


@dataclass(frozen=True, kw_only=True)
class InteractionDrawPlan:
    """Resampling work to budget before testing a family of candidates."""

    potential_tests: int
    draws_per_test: int
    note: str


@dataclass(frozen=True, kw_only=True)
class _FeatureTest:
    rank: int
    candidate: InteractionCandidate
    operation: str
    predictors: tuple[str, ...]
    change: dict[str, object]
    training_n: int
    n: int
    units: int
    fitted_models: int = 0
    resamples: int = 0
    gain: float | None = None
    interval: tuple[float, float] | None = None
    p_value: float | None = None
    note: str = ""
    slopes: SlopeContrast | None = None


@dataclass(frozen=True, kw_only=True)
class _FittedComparison:
    """Validation losses paired by row and the Training fit that produced them."""

    gains: np.ndarray
    fitted_models: int
    note: str = ""


def test_interactions_of(
    columns: Mapping[str, pd.Series], target: str, target_type: str,
    candidates: Sequence[InteractionCandidate], *, seed: int, level: float,
    artifact_id: str, unit_key: str | None = None, units: np.ndarray | None = None,
    training_eligible: np.ndarray | None = None, validation_eligible: np.ndarray | None = None,
    model_rows: ModelRows | None = None, weights: np.ndarray | None = None,
    reserved_names: Collection[str] = (),
    draw_allowance: int = MAX_VALIDATION_DRAWS,
) -> InteractionTests:
    """Compare each feature beside its main effects with the main effects alone.

    Candidates arrive in screen rank order. Both fits use the same eligible Training rows
    and both scores use the same eligible Validation rows with all the needed values.
    The test pairs the losses within each Unit resample and adjusts over the whole list.
    Supply aligned Split Unit codes when available, and prepared model rows for tree rules.
    Pass the Split's aligned stratum weights to weigh the two scores and every resample.
    When omitted, use the Unit codes and weights from the prepared model rows if available.
    `draw_allowance` limits draws per comparison. A limit too small for the requested
    confidence or the smallest family p-value cutoff is recorded in the comparison.
    """
    if model_rows is not None:
        if units is None:
            units = model_rows.units
        if weights is None:
            weights = model_rows.weights
    rows = _validation_rows_of(columns, target, target_type, unit_key, units, weights,
                               training_eligible, validation_eligible)
    occupied = set(columns) | set(reserved_names)
    if model_rows is not None:
        occupied.update(model_rows.predictors)
    powers = TrainingPowers(columns, rows.positions[rows.training])
    draws = validation_interaction_draws_of(
        columns, candidates, training_positions=rows.positions[rows.training],
        level=level, draw_allowance=draw_allowance, powers=powers)
    if not draws.draws_per_test and draws.note:
        skipped = [_untested_candidate(rank, candidate, draws.note)
                   for rank, candidate in enumerate(candidates, start=1)]
        return _interaction_tests(skipped, target, rows.score_type, artifact_id, level,
                                  model_rows, weighted=weights is not None)
    settings = _TestSettings(seed=seed, level=level, draws=draws, reserved_names=occupied,
                             target=target, powers=powers)
    tested = []
    last_names = ()
    for rank, candidate in enumerate(candidates, start=1):
        names = candidate.predictors
        if rank == 1 or names != last_names:
            observed = {name: columns[name] for name in names if name in columns}
            scored = {name: values.iloc[rows.positions] for name, values in observed.items()}
            main, levels = _model_columns_of(scored, rows.training)
            last_names = names
        prepared = model_rows if candidate.conditions else None
        tested.extend(_candidate_tests_of(rank, candidate, observed, rows, main, levels,
                                          settings, prepared))
    tests = _interaction_tests(tested, target, rows.score_type, artifact_id, level, model_rows,
                               weighted=weights is not None)
    return replace(tests, not_straightened=powers.refused)


def _validation_rows_of(
    columns: Mapping[str, pd.Series], target: str, target_type: str, unit_key: str | None,
    units: np.ndarray | None, weights: np.ndarray | None, training_eligible: np.ndarray | None,
    validation_eligible: np.ndarray | None,
) -> _ValidationRows:
    parts = columns[PART_COLUMN]
    training = parts.eq("training").to_numpy(dtype=bool, na_value=False)
    validation = parts.eq("validation").to_numpy(dtype=bool, na_value=False)
    if training_eligible is not None:
        training = training & training_eligible
    if validation_eligible is not None:
        validation = validation & validation_eligible
    positions = np.flatnonzero(training | validation)
    target_rows = columns[target].iloc[positions]
    values, binary = _target_values_of(target_rows)
    score_type = "boolean" if binary else target_type
    if score_type == "boolean" and values is not None and not binary:
        binary = np.isin(values[np.isfinite(values)], [0, 1]).all()
    if values is None or (not binary and score_type not in NUMBER_TYPES):
        score_type = ""
        values = np.full(len(positions), np.nan)
    if weights is not None and np.shape(weights) != (len(parts),):
        refuse("Give one Split stratum weight per row, in the same order as the columns.")
    row_weights = None if weights is None else np.asarray(weights)[positions]
    if units is None and unit_key is not None:
        units = _units_from_key(columns[unit_key])
    source_units = interaction_units_of(len(parts), units)
    source_values = np.full(len(parts), np.nan)
    source_values[positions] = values
    training = training & np.isfinite(source_values)
    return _ValidationRows(values=values, positions=positions, training=training[positions],
                           validation=validation[positions], units=source_units[positions],
                           weights=row_weights, score_type=score_type, source_training=training,
                           source_units=source_units, source_values=source_values)


def interaction_units_of(rows: int, units: np.ndarray | None) -> np.ndarray:
    """Use the same canonical Split Units or one Unit per row for fitting and replay."""
    return np.arange(rows) if units is None else units


def _units_from_key(key: pd.Series) -> np.ndarray:
    """Each row's Unit as a whole number from 0, the Units numbered in the sorted order of
    the key's text, and each row whose key is missing a Unit of its own after them."""
    present = key.notna().to_numpy()
    codes = intervals.unit_codes_of(unit_numbers_in_text_order_of(key)[present])
    row_units = np.empty(len(key), dtype=np.intp)
    row_units[present] = codes
    row_units[~present] = int(codes.max(initial=-1)) + 1 + np.arange((~present).sum())
    return row_units


def validation_interaction_draws_of(
    columns: Mapping[str, pd.Series], candidates: Sequence[InteractionCandidate], *,
    training_positions: np.ndarray, level: float, draw_allowance: int = MAX_VALIDATION_DRAWS,
    powers: TrainingPowers | None = None,
) -> InteractionDrawPlan:
    """Budget the draws per comparison using only possible comparisons and Training rows."""
    if type(draw_allowance) is not int or draw_allowance < 0:
        refuse("Give the interaction draw allowance as a nonnegative whole number.")
    if not 0 < level < 1:
        refuse("Give the interaction confidence level as a number between zero and one.")
    if powers is None:
        powers = TrainingPowers(columns, training_positions)
    potential_tests = _potential_tests_of(columns, candidates, training_positions, powers)
    if not potential_tests:
        return InteractionDrawPlan(potential_tests=0, draws_per_test=0, note="")
    cutoff = intervals.significance_level_of(level)
    nominal = intervals.resamples_of(level)
    ceiling = min(draw_allowance, MAX_VALIDATION_DRAWS)
    if ceiling < nominal:
        note = "The draw allowance is too small for the requested confidence interval."
        return InteractionDrawPlan(potential_tests=potential_tests, draws_per_test=0, note=note)
    if not cutoff:
        note = "The confidence is too close to 100% to resolve the adjusted p-value cutoff."
        return InteractionDrawPlan(potential_tests=potential_tests, draws_per_test=0, note=note)
    if 2 * potential_tests > ceiling * cutoff:
        note = "The draw allowance gives insufficient resolution at the smallest family cutoff."
        return InteractionDrawPlan(potential_tests=potential_tests, draws_per_test=ceiling,
                                   note=note)
    needed = max(nominal, math.ceil(2 * potential_tests / cutoff))
    return InteractionDrawPlan(potential_tests=potential_tests, draws_per_test=needed, note="")


def _potential_tests_of(columns: Mapping[str, pd.Series],
                        candidates: Sequence[InteractionCandidate],
                        training_positions: np.ndarray, powers: TrainingPowers) -> int:
    """Count possible comparisons before fitting, reading ratio eligibility once per column."""
    positive = {}
    count = 0
    for candidate in candidates:
        for operation, names, _ in _forms_of(columns, candidate, powers):
            if operation != "ratio":
                count += 1
                continue
            for name in names:
                if name not in positive:
                    values = numbers_of(columns[name].iloc[training_positions])
                    positive[name] = all_positive_finite_of(values)
            if all(positive[name] for name in names):
                count += 1
    return count


def _model_columns_of(
    columns: Mapping[str, pd.Series | np.ndarray | pd.Categorical], training: np.ndarray,
) -> tuple[dict[str, np.ndarray], dict[str, list[str]]]:
    predictors = {}
    levels_by_name = {}
    for name, value in columns.items():
        series = value if isinstance(value, pd.Series) else pd.Series(value, copy=False)
        if isinstance(series.dtype, pd.CategoricalDtype):
            codes, levels = pd.factorize(series, sort=True)
            kept_codes = ranked_training_levels_of(codes, len(levels), training)
            kept_codes = kept_codes[:_MAIN_EFFECT_LEVELS]
            mapping = np.full(len(levels) + 1, len(kept_codes), dtype=np.int8)
            mapping[kept_codes] = np.arange(len(kept_codes))
            mapping[-1] = -1
            predictors[name] = mapping[codes]
            levels_by_name[name] = [str(levels[code]) for code in kept_codes] + ["Other"]
        elif is_number_dtype(series.dtype) or is_category_dtype(series.dtype):
            predictors[name] = numbers_of(series)
    return predictors, levels_by_name


def _candidate_tests_of(
    rank: int, candidate: InteractionCandidate, columns: dict[str, pd.Series],
    rows: _ValidationRows, main: dict[str, np.ndarray], levels: dict[str, list[str]],
    settings: _TestSettings, model_rows: ModelRows | None,
) -> list[_FeatureTest]:
    try:
        features = interaction_features_of(
            columns, candidate, training_rows=rows.source_training,
            target=rows.source_values, units=rows.source_units, model_rows=model_rows,
            reserved_names=settings.reserved_names, target_name=settings.target,
            powers=settings.powers)
    except Refused as error:
        return [_untested_candidate(rank, candidate, str(error))]
    if not features:
        note = "No interaction feature was made from these columns."
        return [_untested_candidate(rank, candidate, note)]
    if model_rows is not None:
        prepared = _sampled_rule_predictors_of(model_rows, set(candidate.predictors),
                                               rows.positions)
        main = main | prepared
        levels = {name: labels for name, labels in levels.items() if name not in prepared}
        levels = levels | {name: model_rows.levels[name]
                           for name in prepared if name in model_rows.levels}
    if not all(name in main for name in candidate.predictors):
        note = "The comparison needs all of the candidate's main-effect Predictors."
        return [_untested_candidate(rank, candidate, note)]
    tested = []
    for feature in features:
        sampled = {name: values[rows.positions] for name, values in feature.columns.items()}
        group = columns.get(feature.predictors[-1])
        tested.append(_test_feature(rank, candidate, replace(feature, columns=sampled),
                                    rows, main, levels, settings, group))
    return tested


def _untested_candidate(rank: int, candidate: InteractionCandidate, note: str) -> _FeatureTest:
    return _FeatureTest(rank=rank, candidate=candidate, operation="",
                        predictors=candidate.predictors, change={}, training_n=0, n=0,
                        units=0, note=note)


def _test_feature(
    rank: int, candidate: InteractionCandidate, feature: InteractionFeature,
    rows: _ValidationRows, main: dict[str, np.ndarray], main_levels: dict[str, list[str]],
    settings: _TestSettings, group: pd.Series | None,
) -> _FeatureTest:
    extra, extra_levels = _model_columns_of(feature.columns, rows.training)
    predictors = main | extra
    levels = main_levels | extra_levels
    complete = _complete_cases_of(rows.values, predictors, levels)
    training = rows.training & complete
    validation = rows.validation & complete
    evidence = _FeatureTest(rank=rank, candidate=candidate, operation=feature.operation,
                            predictors=feature.predictors, change=feature.change,
                            training_n=int(training.sum()), n=int(validation.sum()), units=0)
    if not rows.score_type:
        return replace(evidence, note="The test needs a number, count or yes/no Target.")
    if not evidence.training_n or not evidence.n:
        return replace(evidence, note="The fits need complete rows in Training and Validation.")
    try:
        weights = _positive_validation_weights(rows.weights, validation)
    except Refused as error:
        return replace(evidence, note=str(error))
    unit_codes = intervals.unit_codes_of(rows.units[validation])
    unit_count = int(unit_codes.max(initial=-1)) + 1
    evidence = replace(evidence, n=len(unit_codes), units=unit_count)
    if unit_count < 2:
        note = "The interval needs at least two Validation Units with positive weight."
        return replace(evidence, note=note)
    return _fit_test_of(evidence, rows, predictors, levels, main, training, validation,
                        unit_codes, settings, weights, group)


def _fit_test_of(
    evidence: _FeatureTest, rows: _ValidationRows, predictors: dict[str, np.ndarray],
    levels: dict[str, list[str]], main: dict[str, np.ndarray], training: np.ndarray,
    validation: np.ndarray, unit_codes: np.ndarray, settings: _TestSettings,
    weights: np.ndarray | None, group: pd.Series | None,
) -> _FeatureTest:
    try:
        fit = _row_gains_of(rows, predictors, levels, main, training, validation)
    except (Refused, np.linalg.LinAlgError) as error:
        return replace(evidence, note=f"The model comparison could not be fitted. {error}")
    if not fit.fitted_models:
        return replace(evidence, note=fit.note)
    evidence = replace(evidence, fitted_models=fit.fitted_models)
    if not np.isfinite(fit.gains).all():
        return replace(evidence, note="The fits need finite predictions and Validation losses.")
    gain, interval, p_value = _paired_gain_of(fit.gains, unit_codes, evidence.units,
                                             settings, weights)
    slopes = _validation_slopes_of(evidence, rows, predictors, validation, group,
                                   settings.level)
    form = "Made from straightened columns." if evidence.change.get("straightened") else ""
    note = " ".join(part for part in (form, fit.note, settings.draws.note, slopes.skipped)
                    if part)
    return replace(evidence, gain=gain, interval=interval, p_value=p_value, note=note,
                   slopes=slopes.contrast, resamples=settings.draws.draws_per_test)


def _validation_slopes_of(
    test: _FeatureTest, rows: _ValidationRows, predictors: dict[str, np.ndarray],
    validation: np.ndarray, group: pd.Series | None, level: float,
) -> _ValidationSlopes:
    """Compare Training-selected levels on Validation alone, with whole-Unit inference,
    or say why a contrast is skipped where a level has fewer than `SLOPE_CLUSTERS` Units whose
    rows hold more than one Predictor value, which leaves its slope no clustered spread to
    read. A slope of a straightened column is in no unit to compare, so only the raw column's
    form gives a contrast."""
    if (test.operation != "slope by level" or group is None or test.change.get("straightened")
            or EXPLANATORY_ROWS[rows.score_type] != "ols"):
        return _ValidationSlopes()
    codes, labels = pd.factorize(group, sort=True)
    chosen = ranked_training_levels_of(codes, len(labels), rows.source_training)[:2]
    if len(chosen) < 2:
        return _ValidationSlopes()
    observed = codes[rows.positions]
    used = validation & np.isin(observed, chosen)
    units = rows.units[used]
    first = observed[used] == chosen[0]
    x = predictors[test.predictors[0]][used]
    scale = np.max(np.abs(x), initial=0)
    skipped = _thin_level_sentence(x, units, first, [str(labels[code]) for code in chosen],
                                   test.predictors[0])
    if skipped or not scale or not np.isfinite(scale):
        return _ValidationSlopes(skipped=skipped)
    x = x / scale
    x = x - np.median(x)
    design = {"predictor": x, "first level": first.astype(float),
              "slope contrast": x * first}
    try:
        fit = streamed_fits.ols_fit(rows.values[used], design, standard_errors="clustered",
                                    clusters=units, level=level)
    except (Refused, np.linalg.LinAlgError):
        return _ValidationSlopes()
    with np.errstate(over="ignore", invalid="ignore"):
        low, high = (float(bound / scale) for bound in
                     (fit.interval_low[-1], fit.interval_high[-1]))
        second, difference = (float(value / scale) for value in
                              (fit.coefficients[1], fit.coefficients[-1]))
    first_slope = second + difference
    if not all(math.isfinite(item) for item in (low, high, first_slope, second, difference)):
        return _ValidationSlopes()
    return _ValidationSlopes(contrast=SlopeContrast(
        first=str(labels[chosen[0]]), second=str(labels[chosen[1]]), first_slope=first_slope,
        second_slope=second, difference=difference, interval=(low, high), n=fit.rows_used))


def _thin_level_sentence(x: np.ndarray, units: np.ndarray, first: np.ndarray,
                         names: list[str], predictor: str) -> str:
    """Why a slope contrast of the two levels `names` (`first` marking the first's rows) is
    skipped: one has fewer than `SLOPE_CLUSTERS` Units whose rows hold more than one value of
    `predictor`, `x`; "" where neither has."""
    for member, name in zip((first, ~first), names, strict=True):
        varying = pd.Series(x[member]).groupby(units[member]).nunique()
        if int((varying > 1).sum()) < SLOPE_CLUSTERS:
            return (f"No slope contrast: on Validation, fewer than "
                    f"{number_text(SLOPE_CLUSTERS)} Units in the level '{name}' hold more than "
                    f"one value of {predictor}, so its slope's interval, which treats each "
                    "Unit's rows as one group, can't be read.")
    return ""


def _positive_validation_weights(weights: np.ndarray | None,
                                 validation: np.ndarray) -> np.ndarray | None:
    """Keep rows with positive score weight and return their aligned weights."""
    if weights is None:
        return None
    try:
        used = np.asarray(weights[validation], dtype=float)
    except (TypeError, ValueError):
        refuse("Give the Split's Validation weights as numbers.")
    intervals.check_weights(used, len(used))
    positive = used > 0
    validation[validation] = positive
    used = used[positive]
    # Common scaling prevents overflow in each resample's sum without changing the score.
    used /= used.max()
    if not np.all(used > 0):
        refuse("The Validation weights differ too much to estimate a finite weighted score.")
    return used


def _complete_cases_of(values: np.ndarray, predictors: dict[str, np.ndarray],
                       levels: dict[str, list[str]]) -> np.ndarray:
    complete = np.isfinite(values)
    for name, predictor in predictors.items():
        if name in levels:
            complete &= predictor >= 0
        else:
            complete &= np.isfinite(predictor)
    return complete


def _row_gains_of(
    rows: _ValidationRows, predictors: dict[str, np.ndarray], levels: dict[str, list[str]],
    main: dict[str, np.ndarray], training: np.ndarray, validation: np.ndarray,
) -> _FittedComparison:
    training_columns = {name: values[training] for name, values in predictors.items()}
    training_target = rows.values[training]
    main_width = 1 + sum(len(levels[name]) - 1 if name in levels else 1 for name in main)
    width = main_width + sum(len(levels[name]) - 1 if name in levels else 1
                             for name in predictors if name not in main)
    chunk_rows = streamed_fits._chunk_rows_of(width, None)
    triangle, _, _ = streamed_fits._least_squares_triangle(
        training_target, training_columns, levels, None, chunk_rows)
    if not np.isfinite(triangle).all():
        refuse("The Training values are too large for a finite model fit.")
    design = triangle[:, :-1]
    basis = _independent_terms_of(design)
    main_basis = basis[basis < main_width]
    if len(basis) == len(main_basis):
        return _FittedComparison(
            gains=np.zeros(int(validation.sum())), fitted_models=0,
            note="The feature adds no separate term to the Training model.")
    if len(training_target) <= len(basis):
        refuse("There are too few complete Training rows for the model's terms.")
    model = EXPLANATORY_ROWS[rows.score_type]
    if model == "ols":
        coefficients = _ols_coefficients_of(design, triangle[:, -1], basis, main_basis)
    else:
        coefficients = _glm_coefficients_of(model.title(), training_columns, training_target,
                                            levels, basis, main_basis, width)
    validation_target = rows.values[validation]
    validation_columns = {name: values[validation] for name, values in predictors.items()}
    gains = _predicted_gains_of(validation_target, validation_columns, levels, coefficients,
                                rows.score_type, model)
    return _FittedComparison(gains=gains, fitted_models=2)


def _independent_terms_of(design: np.ndarray) -> np.ndarray:
    """Keep independent terms in design order, using the same tolerance as the model suite."""
    vectors = np.zeros_like(design)
    selected = []
    for term in range(design.shape[1]):
        column = design[:, term]
        scale = np.max(np.abs(column))
        if not scale:
            continue
        remainder = column / scale
        remainder /= np.linalg.norm(remainder)
        prior = vectors[:, :len(selected)]
        # Reorthogonalize when a term is almost a linear combination of earlier terms.
        remainder -= prior @ (prior.T @ remainder)
        remainder -= prior @ (prior.T @ remainder)
        length = np.linalg.norm(remainder)
        if length > streamed_fits.COLLINEAR_SHARE:
            vectors[:, len(selected)] = remainder / length
            selected.append(term)
    return np.asarray(selected, dtype=np.intp)


def _ols_coefficients_of(design: np.ndarray, target: np.ndarray, basis: np.ndarray,
                         main_basis: np.ndarray) -> np.ndarray:
    coefficients = np.zeros((design.shape[1], 2))
    for index, terms in enumerate((main_basis, basis)):
        independent = design[:, terms]
        scale = np.max(np.abs(independent), axis=0)
        solution = np.linalg.lstsq(independent / scale, target, rcond=None)[0]
        coefficients[terms, index] = solution / scale
    return coefficients


def _glm_coefficients_of(
    family: str, predictors: dict[str, np.ndarray], target: np.ndarray,
    levels: dict[str, list[str]], basis: np.ndarray, main_basis: np.ndarray, width: int,
) -> np.ndarray:
    coefficients = np.zeros((width, 2))
    for index, terms in enumerate((main_basis, basis)):
        columns, retained_levels = _predictors_in_basis(predictors, levels, terms)
        chunk_rows = streamed_fits._chunk_rows_of(len(terms), None)
        names = streamed_fits._terms_in(columns, retained_levels)
        fitted, _, _ = streamed_fits._irls_solution(
            family, target, columns, retained_levels, None, chunk_rows, names, selected=None)
        coefficients[terms, index] = fitted
    return coefficients


def _predictors_in_basis(
    predictors: dict[str, np.ndarray], levels: dict[str, list[str]], terms: np.ndarray,
) -> tuple[dict[str, np.ndarray], dict[str, list[str]]]:
    columns = {}
    retained = {}
    offset = 1
    for name, values in predictors.items():
        if name in levels:
            labels = levels[name]
            width = len(labels) - 1
            chosen = terms[(terms >= offset) & (terms < offset + width)] - offset + 1
            if len(chosen):
                mapping = np.zeros(len(labels), dtype=np.intp)
                mapping[chosen] = np.arange(1, len(chosen) + 1)
                columns[name] = mapping[values]
                retained[name] = [labels[0], *(labels[code] for code in chosen)]
            offset += width
        else:
            if offset in terms:
                columns[name] = values
            offset += 1
    return columns, retained


def _predicted_gains_of(
    actual: np.ndarray, predictors: dict[str, np.ndarray], levels: dict[str, list[str]],
    coefficients: np.ndarray, score_type: str, model: str,
) -> np.ndarray:
    gains = np.empty(len(actual))
    first = 0
    for design in streamed_fits.design_chunks(actual, predictors, levels=levels):
        stop = first + len(design)
        predictions = np.einsum("ij,jk->ik", design, coefficients)
        if model == "logit":
            predictions = expit(predictions)
        elif model == "poisson":
            with np.errstate(over="ignore"):
                predictions = np.exp(predictions)
        observed = actual[first:stop]
        plain = row_losses_of(observed, predictions[:, 0], score_type)
        interaction = row_losses_of(observed, predictions[:, 1], score_type)
        difference = plain - interaction
        # The fits can differ by floating-point rounding even when they predict the same value.
        scale = np.maximum(np.max(np.abs(predictions), axis=1), np.abs(observed))
        scale = np.maximum(scale, np.maximum(plain, interaction))
        rounding = _SCORE_ROUNDOFF * scale
        negligible = np.isfinite(difference) & (np.abs(difference) <= rounding)
        difference[negligible] = 0.0
        gains[first:stop] = difference
        first = stop
    return gains


def _paired_gain_of(gains: np.ndarray, unit_codes: np.ndarray, unit_count: int,
                    settings: _TestSettings,
                    weights: np.ndarray | None) -> tuple[float, tuple[float, float], float]:
    scale = max(abs(float(gains.min())), abs(float(gains.max())))
    # A draw can pick the largest Unit more than once.
    if scale > np.finfo(float).max / (len(gains) * unit_count):
        gains = gains / scale
    else:
        scale = 1.0
    sums, totals = _unit_gains_of(gains, unit_codes, unit_count, weights)
    point = float(sums.sum() / totals.sum())
    draws = settings.draws.draws_per_test
    nonpositive = 0
    nonnegative = 0

    def resampled_gains(draws: np.ndarray) -> dict[str, np.ndarray]:
        return {"gain": (draws @ sums) / (draws @ totals)}

    def count_tails(batch: dict[str, np.ndarray]) -> None:
        nonlocal nonpositive, nonnegative
        nonpositive += int(np.count_nonzero(batch["gain"] <= 0))
        nonnegative += int(np.count_nonzero(batch["gain"] >= 0))

    low, high = intervals.unit_resampled_intervals_of(
        resampled_gains, np.arange(unit_count), settings.seed, settings.level,
        observe=count_tails, resamples=draws)["gain"]
    p_value = min(1.0, 2 * (min(nonpositive, nonnegative) + 1) / (draws + 1))
    return point * scale, (low * scale, high * scale), p_value


def _unit_gains_of(gains: np.ndarray, unit_codes: np.ndarray, unit_count: int,
                   weights: np.ndarray | None) -> tuple[np.ndarray, np.ndarray]:
    counts = np.bincount(unit_codes, minlength=unit_count)
    totals = counts
    if weights is not None:
        gains = gains * weights
        totals = np.bincount(unit_codes, weights=weights, minlength=unit_count)
    sums = np.bincount(unit_codes, weights=gains, minlength=unit_count)
    magnitudes = np.bincount(unit_codes, weights=np.abs(gains), minlength=unit_count)
    # A Unit can contain offsetting row gains. Do not infer a sign from their roundoff.
    sums[np.abs(sums) <= _SCORE_ROUNDOFF * counts * magnitudes] = 0.0
    return sums, totals


def _interaction_tests(tests: list[_FeatureTest], target: str, score_type: str,
                       artifact_id: str, level: float,
                       model_rows: ModelRows | None, *, weighted: bool) -> InteractionTests:
    adjusted = iter(intervals.benjamini_hochberg_adjusted(
        [test.p_value for test in tests if test.p_value is not None]))
    table = []
    ledger_entries = []
    proposals = []
    slope_comparisons = {}
    levels = model_rows.levels if model_rows is not None else {}
    score = "mean absolute miss" if score_type in NUMBER_TYPES else "log loss"
    if not score_type:
        score = ""
    elif weighted:
        score = f"weighted {score}"
    # Each raw form by its candidate and operation, and whether it is proposed. A candidate's
    # raw form is tested before its straightened one.
    raw_forms = {}
    for test in tests:
        p_value = next(adjusted) if test.p_value is not None else None
        keep = (p_value is not None and p_value <= intervals.significance_level_of(level)
                and test.gain > 0 and test.interval[0] > 0)
        beside_raw = ""
        if test.change.get("straightened"):
            raw, raw_is_proposed = raw_forms[test.rank, test.operation]
            beside_raw = _beside_raw_text(raw, score, level, is_proposed=raw_is_proposed)
        else:
            raw_forms[test.rank, test.operation] = (test, keep)
        table.append(_test_row_of(test, score, p_value, keep, levels))
        if test.operation:
            note = f"{test.change.get('name', test.operation)}. {test.note}".strip()
            if test.slopes is not None:
                slope_comparisons[note] = test.slopes
            ledger_entries.append(LedgerEntry(
                method="Interaction features", target=target, columns=list(test.predictors),
                family="exploratory", shown=test.gain is not None, n=test.n, estimate=test.gain,
                interval=test.interval, p_value=test.p_value, adjusted_p_value=p_value,
                artifact_id=artifact_id, note=note))
        if keep:
            proposals.append(_proposal_of(test, target, artifact_id, score, level, beside_raw))
    return InteractionTests(table=pd.DataFrame(table, columns=_TEST_COLUMNS),
                            ledger_entries=tuple(ledger_entries), proposals=tuple(proposals),
                            slope_comparisons=slope_comparisons)


def _test_row_of(test: _FeatureTest, score: str, adjusted: float | None, keep: bool,
                 levels: Mapping[str, list[str]]) -> tuple[object, ...]:
    candidate = test.candidate
    first = candidate.predictors[0] if candidate.predictors else ""
    second = candidate.predictors[1] if len(candidate.predictors) > 1 else ""
    conditions = tuple(_condition_text(condition, levels) for condition in candidate.conditions)
    low, high = test.interval if test.interval is not None else (None, None)
    slopes = test.slopes
    contrast = (slopes.first, slopes.first_slope, slopes.second, slopes.second_slope,
                slopes.difference, *slopes.interval, slopes.n) if slopes else (None,) * 8
    return (test.rank, first, second, conditions, candidate.sources, test.operation,
            test.change.get("name"), score, test.training_n, test.n, test.units,
            test.fitted_models, test.resamples, test.gain,
            low, high, test.p_value, adjusted, keep, test.note, *contrast)


def _beside_raw_text(raw: _FeatureTest, score: str, level: float, *, is_proposed: bool) -> str:
    """What the Proposal of a pair made from straightened columns says of the `raw` one, the
    same pair made from the columns as they are, and whether to accept one or both."""
    if raw.interval is None:
        return (" The same pair made from the columns as they are could not be tested, so "
                "nothing shows which form is better.")
    moved = "lowered" if raw.gain >= 0 else "raised"
    did = (f" The same pair made from the columns as they are {moved} it by "
           f"{interval_end_text(abs(raw.gain))} on the same rows "
           f"({intervals.level_text(level)} paired interval for the drop "
           f"{interval_end_text(raw.interval[0])} to {interval_end_text(raw.interval[1])})")
    if not is_proposed:
        return f"{did}, and didn't pass, so there is only this form to accept."
    return (f"{did}, and is proposed too, as {raw.change['name']}. Accept one of the two, not "
            "both: they say nearly the same thing, so a straight-line model can't tell their "
            f"effects apart. The one that lowered the {score} more is the one to start with, "
            "though the two weren't compared with each other, so a small difference may be "
            "chance.")


def _proposal_of(test: _FeatureTest, target: str, artifact_id: str, score: str,
                 level: float, beside_raw: str) -> Proposal:
    """The Proposal to add a pair that passed its test. `beside_raw` is `_beside_raw_text`'s
    for one made from straightened columns, else empty."""
    low, high = test.interval
    predictors = ", ".join(test.predictors)
    operation = interaction_operation_of(test.operation)
    straightened = ""
    if test.change.get("straightened"):
        powers = [f"{name} {power_text_of(power)}"
                  for name, power in test.change["straightened"].items()]
        straightened = f" (straightened first: {joined_as_list(powers)})"
    evidence = (f"Candidate {test.rank} in the Training screen used {operation} with "
                f"{predictors}{straightened} and lowered "
                f"{score} by {interval_end_text(test.gain)} on "
                f"{number_text(test.n)} Validation rows across {number_text(test.units)} Units "
                f"({intervals.level_text(level)} paired interval {interval_end_text(low)} "
                f"to {interval_end_text(high)}).{beside_raw}")
    proposal_id = f"interaction:{id_name_of(target)}-{test.change['name']}"
    return Proposal(id=proposal_id, step="models",
                    columns=list(test.predictors), change=test.change, evidence=evidence,
                    artifact_ids=[artifact_id])


def interaction_operation_of(operation: str) -> str:
    """Name the fitted recipe as it is saved in the Run file."""
    return {"product": CENTERED_PRODUCT, "rule": FITTED_TREE_RULE}.get(operation, operation)


def screen_of(columns: Mapping[str, pd.Series], target: str, predictors: Sequence[str], *,
              fits: Sequence[FittedModel] = (), seed: int, keep: int,
              model_rows: ModelRows | None = None,
              training_eligible: np.ndarray | None = None) -> InteractionScreen:
    """Screen Predictor pairs and rules on the same stated Training sample.

    If there is a Split column, only Training rows with a Target are eligible. Without a
    Split column, the caller supplies Training rows alone. `training_eligible` is a boolean
    mask in column row order, false for rows the Split leaves out of fitting and scoring.
    The screen still reads eligible rows with missing Predictor values. For rules using
    prepared inputs, pass the `model_rows` used by the fitted trees, aligned with `columns`.

    Every pair is ranked, whether or not either Predictor relates to the Target on its own.
    `keep=10` sends up to ten ranked candidates forward.
    """
    warnings = []
    training = np.ones(len(columns[target]), dtype=bool)
    if PART_COLUMN in columns:
        training &= (columns[PART_COLUMN] == "training").to_numpy(dtype=bool, na_value=False)
    if training_eligible is not None:
        training &= training_eligible
    positions = np.flatnonzero(training)
    values, is_binary = _target_values_of(columns[target].iloc[positions])
    if values is None:
        warnings.append("The interaction screen needs a number or two-class Target.")
        return _screen_result(stated_sample(0, SCREEN_ROWS, seed), [], keep, warnings)
    present = np.isfinite(values)
    positions = positions[present]
    values = values[present]
    sample = stated_sample(len(positions), SCREEN_ROWS, seed)
    if sample.size == 0:
        warnings.append("The interaction screen has no Training rows with a Target.")
        return _screen_result(sample, [], keep, warnings)
    positions = positions[sample.rows]
    target_sample = values[sample.rows]
    bins = {name: _bins_of(columns[name].iloc[positions]) for name in dict.fromkeys(predictors)}
    residuals = _residuals_of(target_sample, bins, is_binary)
    tree_pairs, paths = _tree_findings_of(fits, model_rows, warnings)
    pairs = _screened_pairs_of(bins, residuals, tree_pairs)
    scores = {pair.predictors: pair.fast_score for pair in pairs}
    rules = _strongest_rules_of(paths, columns, model_rows, positions, target_sample,
                                scores, warnings)
    return _screen_result(sample, pairs + rules, keep, warnings, model_rows)


def _target_values_of(series: pd.Series) -> tuple[np.ndarray | None, bool]:
    if isinstance(series.dtype, pd.CategoricalDtype):
        if len(series.cat.categories) != 2:
            return None, False
        return numbers_of(series), True
    if is_number_dtype(series.dtype):
        return numbers_of(series), False
    if pd.api.types.is_bool_dtype(series.dtype):
        return numbers_of(series), True
    return None, False


def _bins_of(series: pd.Series) -> np.ndarray:
    if is_number_dtype(series.dtype):
        return _number_bins_of(numbers_of(series))
    return _category_bins_of(series)


def _number_bins_of(values: np.ndarray) -> np.ndarray:
    present = np.isfinite(values)
    bins = np.full(len(values), SCREEN_BINS - 1, dtype=np.uint8)
    if not present.any():
        return bins
    bin_count = SCREEN_BINS - int(not present.all())
    observed = values[present]
    probabilities = [cut / bin_count for cut in range(1, bin_count)]
    edges = np.unique(exact_quantiles(observed, probabilities))
    edges = edges[edges < observed.max()]
    bins[present] = np.searchsorted(edges, observed, side="left")
    return bins


def _category_bins_of(series: pd.Series) -> np.ndarray:
    codes, _ = pd.factorize(series, sort=isinstance(series.dtype, pd.CategoricalDtype))
    present = codes >= 0
    bins = np.full(len(codes), SCREEN_BINS - 1, dtype=np.uint8)
    counts = np.bincount(codes[present])
    available = SCREEN_BINS - int(not present.all())
    if len(counts) <= min(available, SCREEN_LEVELS):
        bins[present] = codes[present]
        return bins
    named_count = min(SCREEN_LEVELS, available - 1)
    named = np.sort(np.argsort(-counts, kind="stable")[:named_count])
    mapping = np.full(len(counts), named_count, dtype=np.uint8)
    mapping[named] = np.arange(named_count, dtype=np.uint8)
    bins[present] = mapping[codes[present]]
    return bins


def _residuals_of(target: np.ndarray, bins: dict[str, np.ndarray],
                  is_binary: bool) -> np.ndarray:
    """Backfit one mean per bin, holding the other Predictors' current means steady."""
    residuals = target - target.mean()
    effects = np.zeros((len(bins), SCREEN_BINS))
    counts = [np.bincount(codes, minlength=SCREEN_BINS).clip(min=1) for codes in bins.values()]
    for _ in range(_BACKFIT_PASSES):
        for index, codes in enumerate(bins.values()):
            residuals += effects[index, codes]
            sums = np.bincount(codes, weights=residuals, minlength=SCREEN_BINS)
            effects[index] = sums / counts[index]
            residuals -= effects[index, codes]
    if is_binary:
        chances = np.clip(target - residuals, 0, 1)
        residuals = target - chances
    return residuals


def missed_by_each_alone_of(target: np.ndarray, predictors: Mapping[str, np.ndarray],
                            categories: Container[str], *, is_binary: bool) -> np.ndarray:
    """What the Target's numbers `target` (0 and 1 where `is_binary`) differ from the sum of
    what each of the `predictors` says of them alone, in ranges of a number and by the levels of
    `categories`: what only several together can say, and noise."""
    bins = {name: _category_bins_of(pd.Series(values)) if name in categories
            else _number_bins_of(np.asarray(values, dtype=np.float64))
            for name, values in predictors.items()}
    return _residuals_of(target, bins, is_binary)


def _fast_score_of(first: np.ndarray, second: np.ndarray, residuals: np.ndarray) -> float:
    """The best reduction in squared residuals from fitting four quadrant means."""
    cells = first * SCREEN_BINS + second
    shape = (SCREEN_BINS, SCREEN_BINS)
    counts = np.bincount(cells, minlength=SCREEN_BINS ** 2).reshape(shape)
    sums = np.bincount(cells, weights=residuals, minlength=SCREEN_BINS ** 2).reshape(shape)
    quadrant_counts = _quadrants_of(counts)
    top_left, top_right, bottom_left, _ = quadrant_counts
    size = len(residuals)
    top = top_left + top_right
    left = top_left + bottom_left
    valid = (top > 0) & (top < size) & (left > 0) & (left < size)
    if not valid.any():
        return 0.0
    quadrant_sums = _quadrants_of(sums)
    reductions = (quadrant_sums ** 2 / quadrant_counts.clip(min=1)).sum(axis=0)
    uncut = sums.sum() ** 2 / size
    return max(0.0, float(reductions[valid].max() - uncut))


def _quadrants_of(grid: np.ndarray) -> np.ndarray:
    """The four quadrant totals at each possible cut, from two cumulative sums."""
    prefix = grid.cumsum(axis=0).cumsum(axis=1)
    top_left = prefix[:-1, :-1]
    top_right = prefix[:-1, -1:] - top_left
    bottom_left = prefix[-1:, :-1] - top_left
    bottom_right = prefix[-1, -1] - top_left - top_right - bottom_left
    return np.stack((top_left, top_right, bottom_left, bottom_right))


def _screened_pairs_of(
    bins: dict[str, np.ndarray], residuals: np.ndarray,
    tree_pairs: dict[tuple[str, str], dict[str, float]],
) -> list[InteractionCandidate]:
    screened = []
    for pair in combinations(sorted(bins), 2):
        first, second = pair
        score = _fast_score_of(bins[first], bins[second], residuals)
        weights = tree_pairs.get(pair, {})
        screened.append(InteractionCandidate(
            predictors=pair, sources=("FAST", *weights), fast_score=score,
            weight=sum(weights.values())))
    for pair in sorted(tree_pairs):
        if pair[0] in bins and pair[1] in bins:
            continue
        weights = tree_pairs[pair]
        screened.append(InteractionCandidate(
            predictors=pair, sources=tuple(weights), fast_score=None,
            weight=sum(weights.values())))
    return screened


def _rank_sort_key(candidate: InteractionCandidate) -> tuple[bool, float, float]:
    score = candidate.fast_score
    return score is None, -(score if score is not None else 0.0), -candidate.weight


def _screen_result(sample: Sample, screened: list[InteractionCandidate], keep: int,
                   warnings: list[str], model_rows: ModelRows | None = None
                   ) -> InteractionScreen:
    ranked = sorted(screened, key=_rank_sort_key)
    ranks = {id(candidate): rank for rank, candidate in enumerate(ranked, start=1)}
    levels_by_name = model_rows.levels if model_rows is not None else {}
    rows = []
    for candidate in screened:
        first = candidate.predictors[0]
        second = candidate.predictors[1] if len(candidate.predictors) > 1 else ""
        conditions = tuple(_condition_text(condition, levels_by_name)
                           for condition in candidate.conditions)
        rows.append((first, second, conditions, candidate.fast_score,
                     candidate.sources, candidate.weight, ranks[id(candidate)]))
    table = pd.DataFrame(rows, columns=_TABLE_COLUMNS)
    return InteractionScreen(sample=sample, kept=tuple(ranked[:max(0, keep)]),
                             table=table, warnings=tuple(warnings))


def _condition_text(condition: RuleCondition, levels_by_name: Mapping[str, list[str]]) -> str:
    column = condition.column
    if condition.threshold is None:
        left_codes = set(condition.left_codes)
        codes = [code for code in condition.known_codes
                 if (code in left_codes) == condition.left]
        if column in levels_by_name:
            levels = levels_by_name[column]
            members = ", ".join(str(levels[code]) for code in codes)
        else:
            members = ", ".join(str(code) for code in codes)
            column = f"{column}'s prepared code"
        text = f"{column} is in {{{members}}}"
        if condition.left == condition.missing_left:
            text += f", or {column} is missing or unfamiliar to the tree"
        return text
    relation = "at most" if condition.left else "above"
    text = f"{column} is {relation} {number_text(condition.threshold, pastable=True)}"
    if condition.left == condition.missing_left:
        text += f", or {column} is missing in the fitted input"
    return text


def _tree_findings_of(
    fits: Sequence[FittedModel], model_rows: ModelRows | None, warnings: list[str],
) -> tuple[dict[tuple[str, str], dict[str, float]], list[tuple[RuleCondition, ...]]]:
    pairs: dict[tuple[str, str], dict[str, float]] = {}
    paths: dict[frozenset[RuleCondition], tuple[RuleCondition, ...]] = {}
    seen = set()
    for fit in fits:
        estimator = fit.estimator
        if id(estimator) in seen:
            continue
        seen.add(id(estimator))
        if fit.row == "shallow_tree":
            _add_shallow_pairs(pairs, fit)
        elif fit.row == "gradient_boosting":
            _add_boosted_findings(pairs, paths, fit, model_rows, warnings)
    return pairs, list(paths.values())


def _add_shallow_pairs(pairs: dict[tuple[str, str], dict[str, float]],
                       fit: FittedModel) -> None:
    nodes = fit.estimator.tree.tree_
    left, right = nodes.children_left, nodes.children_right
    weighted_impurity = nodes.impurity * nodes.weighted_n_node_samples
    gains = weighted_impurity - weighted_impurity[left] - weighted_impurity[right]
    for pair in fit.split_pairs:
        pairs.setdefault(pair, {}).setdefault("shallow tree", 0.0)
    _add_pairs_from_nodes(pairs, "shallow tree", fit.predictors, nodes.feature, left, right,
                          gains, direct_pairs=set(fit.split_pairs))


def _add_pairs_from_nodes(
    pairs: dict[tuple[str, str], dict[str, float]], source: str, names: Sequence[str],
    features: np.ndarray, left: np.ndarray, right: np.ndarray, gains: np.ndarray,
    *, direct_pairs: set[tuple[str, str]] | None = None,
) -> None:
    pending: list[tuple[int, tuple[str, ...]]] = [(0, ())]
    while pending:
        node, ancestors = pending.pop()
        if features[node] < 0:
            continue
        name = names[features[node]]
        gain = max(0.0, float(gains[node]))
        for ancestor in dict.fromkeys(ancestors):
            if ancestor == name:
                continue
            first, second = sorted((ancestor, name))
            pair = (first, second)
            if direct_pairs is None or pair in direct_pairs:
                weights = pairs.setdefault(pair, {})
                weights[source] = weights.get(source, 0.0) + gain
        next_ancestors = (name,) if direct_pairs is not None else (*ancestors, name)
        pending.append((left[node], next_ancestors))
        pending.append((right[node], next_ancestors))


def _add_boosted_findings(
    pairs: dict[tuple[str, str], dict[str, float]],
    paths: dict[frozenset[RuleCondition], tuple[RuleCondition, ...]],
    fit: FittedModel, model_rows: ModelRows | None, warnings: list[str],
) -> None:
    estimator = fit.estimator
    names, codebooks = _boosting_inputs_of(fit)
    use_categories = model_rows is not None
    if codebooks and not use_categories:
        warning = "Pass the fitted model rows to screen rules with category conditions."
        if warning not in warnings:
            warnings.append(warning)
    for iteration in estimator._predictors:
        for tree in iteration:
            nodes = tree.nodes
            features = np.where(nodes["is_leaf"], -1, nodes["feature_idx"])
            _add_pairs_from_nodes(pairs, "gradient boosting", names, features, nodes["left"],
                                  nodes["right"], nodes["gain"])
            _add_boosted_paths(paths, nodes, tree.raw_left_cat_bitsets, names,
                               codebooks if use_categories else {})


def _boosting_inputs_of(fit: FittedModel) -> tuple[list[str], dict[str, tuple[int, ...]]]:
    """Decode sklearn's fitted input order and category encoder.

    Histogram boosting places the ordinal-encoded categories first. Its tree bitsets use
    the encoder's output codes, which can omit some of the model input's prepared codes.
    """
    estimator = fit.estimator
    mask = estimator.is_categorical_
    if mask is None or not mask.any():
        return fit.predictors, {}
    categorical = [name for name, is_category in zip(fit.predictors, mask, strict=True)
                   if is_category]
    numeric = [name for name, is_category in zip(fit.predictors, mask, strict=True)
               if not is_category]
    encoder = estimator._preprocessor.named_transformers_["encoder"]
    codebooks = {}
    for name, codes in zip(categorical, encoder.categories_, strict=True):
        codebooks[name] = tuple(int(code) for code in codes)
    return categorical + numeric, codebooks


def _add_boosted_paths(
    paths: dict[frozenset[RuleCondition], tuple[RuleCondition, ...]],
    nodes: np.ndarray, bitsets: np.ndarray, names: list[str],
    codebooks: dict[str, tuple[int, ...]],
) -> None:
    pending: list[tuple[int, tuple[RuleCondition, ...]]] = [(0, ())]
    while pending:
        index, path = pending.pop()
        if path:
            paths.setdefault(frozenset(path), path)
        node = nodes[index]
        if node["is_leaf"] or len(path) == RULE_CONDITIONS:
            continue
        column = names[node["feature_idx"]]
        if node["is_categorical"] and column not in codebooks:
            continue
        left, right = _split_conditions_of(bitsets, node, column, codebooks)
        pending.append((node["right"], (*path, right)))
        pending.append((node["left"], (*path, left)))


def _split_conditions_of(bitsets: np.ndarray, node: np.void, column: str,
                         codebooks: dict[str, tuple[int, ...]]
                         ) -> tuple[RuleCondition, RuleCondition]:
    missing_left = bool(node["missing_go_to_left"])
    if not node["is_categorical"]:
        threshold = float(node["num_threshold"])
        return (RuleCondition(column=column, left=True, missing_left=missing_left,
                              threshold=threshold),
                RuleCondition(column=column, left=False, missing_left=missing_left,
                              threshold=threshold))
    known_codes = codebooks[column]
    bits = bitsets[node["bitset_idx"]]
    left_codes = tuple(code for index, code in enumerate(known_codes)
                       if int(bits[index // 32]) & (1 << (index % 32)))
    return (RuleCondition(column=column, left=True, missing_left=missing_left,
                          left_codes=left_codes, known_codes=known_codes),
            RuleCondition(column=column, left=False, missing_left=missing_left,
                          left_codes=left_codes, known_codes=known_codes))


def rule_indicator_of(conditions: Sequence[RuleCondition],
                      predictors: Mapping[str, np.ndarray]) -> np.ndarray:
    """Whether each row follows a fitted rule, using the fit's prepared Predictor columns."""
    indicator = np.ones(len(predictors[conditions[0].column]), dtype=bool)
    for condition in conditions:
        values = predictors[condition.column]
        if condition.threshold is None:
            left = np.isin(values, condition.left_codes)
            missing = (values < 0) | ~np.isin(values, condition.known_codes)
        else:
            values = values.astype(np.float64, copy=False)
            left = values <= condition.threshold
            missing = np.isnan(values)
        left[missing] = condition.missing_left
        indicator &= left if condition.left else ~left
    return indicator


@dataclass(frozen=True, kw_only=True)
class _RuleFitInput:
    """A rule's Lasso statistics and its packed indicator if it fits in the cache."""

    conditions: tuple[RuleCondition, ...]
    bits: np.ndarray | None
    share: float
    variance: float
    covariance: float


def _strongest_rules_of(
    paths: Sequence[tuple[RuleCondition, ...]], columns: Mapping[str, pd.Series],
    model_rows: ModelRows | None, positions: np.ndarray, target: np.ndarray,
    scores: Mapping[tuple[str, ...], float | None], warnings: list[str],
) -> list[InteractionCandidate]:
    if not paths:
        return []
    names = set()
    for path in paths:
        names.update(condition.column for condition in path)
    if model_rows is None:
        predictors = {name: numbers_of(columns[name].iloc[positions])
                      for name in names if name in columns}
    else:
        predictors = _sampled_rule_predictors_of(model_rows, names, positions)
    centered = target - target.mean()
    rules = _rule_fit_inputs_of(paths, predictors, centered, _RULE_INDICATOR_CACHE_BYTES)
    if not rules:
        return []
    coefficients, converged = _rule_coefficients_of(rules, predictors, centered)
    if not converged:
        warnings.append("The rule fit reached its iteration limit. Rule ranks may change.")
    candidates = []
    for rule, coefficient in zip(rules, coefficients, strict=True):
        if coefficient == 0:
            continue
        names = tuple(sorted({condition.column for condition in rule.conditions}))
        strength = abs(float(coefficient)) * np.sqrt(rule.variance)
        candidates.append(InteractionCandidate(predictors=names, sources=("RuleFit",),
                                               fast_score=scores.get(names), weight=strength,
                                               conditions=rule.conditions))
    return sorted(candidates, key=lambda candidate: -candidate.weight)[:STRONGEST_RULES]


def _sampled_rule_predictors_of(rows: ModelRows, names: set[str],
                                positions: np.ndarray) -> dict[str, np.ndarray]:
    """The fitted predictors on the screen's sample, with numeric values at fit precision."""
    predictors = {}
    for name in names.intersection(rows.predictors):
        values = rows.predictors[name][positions]
        if name not in rows.levels:
            values = values.astype(np.float64, copy=False)
        predictors[name] = values
    return predictors


def _rule_fit_inputs_of(
    paths: Sequence[tuple[RuleCondition, ...]], predictors: Mapping[str, np.ndarray],
    centered: np.ndarray, cache_bytes: int,
) -> list[_RuleFitInput]:
    """Read each rule once and cache only as many indicators as the byte budget fits."""
    packed_bytes = (len(centered) + 7) // 8
    cached = 0
    rules = []
    for path in paths:
        if any(condition.column not in predictors for condition in path):
            continue
        indicator = rule_indicator_of(path, predictors)
        share = float(indicator.mean())
        if 0 < share < 1:
            covariance = float(np.sum(centered, where=indicator) / len(centered))
            bits = None
            if cached + packed_bytes <= cache_bytes:
                bits = np.packbits(indicator)
                cached += bits.nbytes
            rules.append(_RuleFitInput(conditions=path, bits=bits, share=share,
                                       variance=share * (1 - share), covariance=covariance))
    return rules


def _rule_coefficients_of(rules: list[_RuleFitInput], predictors: Mapping[str, np.ndarray],
                          centered: np.ndarray,
                           ) -> tuple[np.ndarray, bool]:
    """Fit squared loss plus an L1 penalty by updating one rule coefficient at a time."""
    penalty = _RULE_PENALTY_SHARE * max(abs(rule.covariance) for rule in rules)
    coefficients = np.zeros(len(rules))
    if penalty == 0:
        return coefficients, True
    residuals = centered.copy()
    size = len(centered)
    for _ in range(_RULE_SWEEPS):
        largest_change = 0.0
        residual_sum = residuals.sum()
        for index, rule in enumerate(rules):
            if rule.bits is None:
                indicator = rule_indicator_of(rule.conditions, predictors)
            else:
                indicator = np.unpackbits(rule.bits, count=size).view(bool)
            covariance = (np.sum(residuals, where=indicator) - rule.share * residual_sum) / size
            partial_covariance = covariance + coefficients[index] * rule.variance
            active = max(abs(partial_covariance) - penalty, 0.0)
            coefficient = np.copysign(active / rule.variance, partial_covariance)
            change = coefficient - coefficients[index]
            if change:
                residuals += change * rule.share
                np.subtract(residuals, change, out=residuals, where=indicator)
                coefficients[index] = coefficient
                largest_change = max(largest_change, abs(change))
        if largest_change <= _RULE_TOLERANCE * np.abs(coefficients).max():
            return coefficients, True
    return coefficients, False
