"""Check a winning model's lead on predictions already made on held-out rows."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from functools import partial

import numpy as np
import pandas as pd

from .intervals import (
    WEIGHT_CELLS,
    estimates_with_unit_intervals_of,
    unit_codes_of,
    unit_resampled_intervals_of,
)
from .rules import RULES
from .segments import ranking_rule_of
from .suite_models import NUMBER_TYPES, prediction_ranking_of, ranking_keys_of, row_losses_of
from .text import percent_text
from .wording import count_of, joined_as_list


LEAD_COLUMNS = ("group", "bin", "rows", "lead", "low", "high", "share")
STABILITY_COLUMNS = ("part", "model", "share")


@dataclass(frozen=True, kw_only=True)
class PartPredictions:
    """Scored row arrays on one Split part, with its Unit keys and Split weights."""

    actual: np.ndarray
    predictions: dict[str, np.ndarray]
    units: np.ndarray
    weights: np.ndarray | None = None
    ranking_draws: dict[str, np.ndarray] | None = None


@dataclass(frozen=True, kw_only=True)
class WarningFacts:
    """Observed values the Report compares with the current warning limits."""

    winner: str
    runner_up: str
    confirmation_winner: str
    validation_share: float | None
    confirmation_share: float | None
    rows: int
    target_type: str
    # Keyed by every model the checks rank, the same models on both parts.
    distinct_predictions: dict[str, int]


@dataclass(frozen=True, kw_only=True)
class WinnerChecks:
    """The lead in each bin, first-place shares, and facts for Report warnings."""

    lead: pd.DataFrame
    stability: pd.DataFrame
    facts: WarningFacts


@dataclass(frozen=True, kw_only=True)
class _BinLoss:
    """One bin's weighted error differences and weights, summed by Unit."""

    group: str
    label: str
    rows: int
    unit_codes: np.ndarray
    loss: np.ndarray
    weight: np.ndarray


def checks_of(validation: PartPredictions, confirmation: PartPredictions, *,
              target_type: str, winner: str, runner_up: str,
              groups: Iterator[tuple[str, str, np.ndarray]], level: float, seed: int,
              confirmation_winner: str = "") -> WinnerChecks:
    """Check ranking and row loss on the same seeded whole-Unit draws as scoring.

    Stability uses the leaderboard measures for numbers and yes/no, and whole-Target log
    loss for several classes. A negative lead by bin means the winner errs less there.
    """
    first = _first_shares_of(validation, target_type, seed, level)
    later = _first_shares_of(confirmation, target_type, seed, level)
    if not winner or (not runner_up and len(first) > 1):
        ordered = _observed_order_of(validation, target_type)
        winner = winner or ordered[0]
        other_models = [name for name in ordered if name != winner]
        if not runner_up and other_models:
            runner_up = other_models[0]
    places = []
    for part, shares in (("validation", first), ("confirmation", later)):
        places.extend((part, name, share) for name, share in shares.items())
    stability = pd.DataFrame(places, columns=STABILITY_COLUMNS)
    lead = _lead_table_of(confirmation, target_type, winner, runner_up, groups, seed, level)
    lead = lead.assign(winner=winner, runner_up=runner_up)
    distinct = {name: _distinct_of(values) for name, values in confirmation.predictions.items()}
    later_winner = confirmation_winner or _observed_order_of(confirmation, target_type)[0]
    facts = WarningFacts(
        winner=winner, runner_up=runner_up, confirmation_winner=later_winner,
        validation_share=_finite_share(first[winner]),
        confirmation_share=_finite_share(later[winner]),
        rows=len(confirmation.actual), target_type=target_type, distinct_predictions=distinct)
    return WinnerChecks(lead=lead, stability=stability, facts=facts)


def _finite_share(share: float) -> float | None:
    """A first-place share as a JSON number, with unavailable draws recorded as null."""
    return float(share) if np.isfinite(share) else None


def _weighted_units_of(codes: np.ndarray, values: np.ndarray,
                       weights: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Each Unit's weighted losses and total weights."""
    return np.bincount(codes, weights=values * weights), np.bincount(codes, weights=weights)


def _weights_of(part: PartPredictions) -> np.ndarray:
    """Each scored row's Split weight, or one when the Split gave no weights."""
    if part.weights is None:
        return np.ones(len(part.actual))
    return part.weights


def _observed_order_of(part: PartPredictions, target_type: str) -> list[str]:
    """Order the models on the observed rows when no leaderboard winner is supplied."""
    units = int(unit_codes_of(part.units).max()) + 1
    all_units = np.ones((1, units), dtype=np.int32)
    keys = {}
    for name, predicted in part.predictions.items():
        statistics = prediction_ranking_of(part.actual, predicted, part.units, target_type,
                                           part.weights)
        measured = ranking_keys_of(statistics(all_units), target_type)[0]
        keys[name] = tuple(np.where(np.isfinite(measured), measured, np.inf))
    return sorted(keys, key=keys.get)


def _first_shares_of(part: PartPredictions, target_type: str, seed: int,
                     level: float) -> dict[str, float]:
    """Each model's first-place share among usable draws, sharing exact ties evenly."""
    names = list(part.predictions)
    stored = part.ranking_draws or {}
    if not set(names) <= stored.keys() and int(unit_codes_of(part.units).max()) == 0:
        return dict.fromkeys(names, np.nan)
    keys = np.stack([stored[name] if name in stored else
                     _replayed_ranking_of(part, name, target_type, seed, level)
                     for name in names], axis=1)
    finite = np.isfinite(keys)
    usable = finite.any(axis=(1, 2))
    if not usable.any():
        return dict.fromkeys(names, np.nan)
    first, second = np.where(finite[usable], keys[usable], np.inf).transpose(2, 0, 1)
    leaders = first == first.min(axis=1, keepdims=True)
    second = np.where(leaders, second, np.inf)
    winners = leaders & (second == second.min(axis=1, keepdims=True))
    shares = (winners / winners.sum(axis=1, keepdims=True)).mean(axis=0)
    return dict(zip(names, shares))


def _replayed_ranking_of(part: PartPredictions, name: str, target_type: str, seed: int,
                         level: float) -> np.ndarray:
    """Replay scoring only when an older checkpoint lacks ranking keys."""
    statistics = prediction_ranking_of(part.actual, part.predictions[name], part.units,
                                      target_type, part.weights)
    batches = []

    def keep_keys(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        batches.append(ranking_keys_of(statistics(unit_counts), target_type))
        return {}

    unit_resampled_intervals_of(keep_keys, part.units, seed, level)
    return np.concatenate(batches)


def _lead_table_of(part: PartPredictions, target_type: str, winner: str, runner_up: str,
                   groups: Iterator[tuple[str, str, np.ndarray]], seed: int,
                   level: float) -> pd.DataFrame:
    """The mean difference in each bin on Confirmation and its share of the whole lead."""
    if winner == runner_up or not {winner, runner_up} <= part.predictions.keys():
        return pd.DataFrame(columns=LEAD_COLUMNS)
    difference = row_losses_of(part.actual, part.predictions[winner], target_type)
    difference -= row_losses_of(part.actual, part.predictions[runner_up], target_type)
    weights = _weights_of(part)
    total = float(difference @ weights)
    codes = unit_codes_of(part.units)
    rows = []
    for bins in _bin_batches_of(groups, codes, difference, weights):
        statistics = partial(_bin_estimates_of, bins)
        intervals = estimates_with_unit_intervals_of(statistics, part.units, seed, level)
        for index, item in enumerate(bins):
            estimate, low, high = intervals[str(index)]
            share = np.nan
            if total < 0:
                share = float(item.loss.sum()) / total
            rows.append((item.group, item.label, item.rows, estimate, low, high, share))
    return pd.DataFrame(rows, columns=LEAD_COLUMNS)


def _bin_batches_of(members: Iterator[tuple[str, str, np.ndarray]], codes: np.ndarray,
                    difference: np.ndarray, weights: np.ndarray) -> Iterator[list[_BinLoss]]:
    """Bound the Unit sums kept at once, even when many bins overlap."""
    most = max(len(codes), WEIGHT_CELLS)
    collective_size = 0
    bins = []
    for group, name, positions in members:
        size = len(positions)
        if size == 0:
            continue
        if collective_size + size > most:
            yield bins
            bins = []
            collective_size = 0
        bins.append(_bin_loss_of(group, name, positions, codes, difference, weights))
        collective_size += size
    if bins:
        yield bins


def _bin_loss_of(group: str, name: str, positions: np.ndarray, codes: np.ndarray,
                 difference: np.ndarray, weights: np.ndarray) -> _BinLoss:
    """The loss sums and weights for the Units represented in one bin."""
    units, local = np.unique(codes[positions], return_inverse=True)
    loss, weight = _weighted_units_of(local, difference[positions], weights[positions])
    return _BinLoss(group=group, label=name, rows=len(positions),
                    unit_codes=units, loss=loss, weight=weight)


def _bin_estimates_of(bins: list[_BinLoss], unit_counts: np.ndarray) -> dict[str, np.ndarray]:
    """The average error difference within each bin on this batch of Unit draws."""
    found = {}
    for index, item in enumerate(bins):
        counts = unit_counts[:, item.unit_codes].astype(float)
        weight = counts @ item.weight
        average = np.full(len(counts), np.nan)
        np.divide(counts @ item.loss, weight, out=average, where=weight > 0)
        found[str(index)] = average
    return found


def _distinct_of(predicted: np.ndarray) -> int:
    """Count distinct predictions or distinct vectors of class chances."""
    return len(np.unique(predicted, axis=0))


# How a warning opens where first place isn't shown, by whether another model came first.
SEVERAL_AS_GOOD = "Several models are about equally good here"
OTHERS_AS_GOOD = "Other models did as well or better here"


def warnings_of(facts: WarningFacts, lead: pd.DataFrame, suite: dict[str, object]) -> list[str]:
    """The warnings due under the current Run file limits, using saved observations."""
    limits = RULES["run_file"]["later_keys"]["section_keys"]["suite"] | suite
    threshold = limits["winner_min_first_share"]
    winner = facts.winner
    later_winner = facts.confirmation_winner
    criterion = ("the leaderboard" if facts.target_type in (*NUMBER_TYPES, "boolean")
                 else "log loss")
    warnings = []
    for part, share in (("Validation", facts.validation_share),
                        ("Confirmation", facts.confirmation_share)):
        if share is not None and share < threshold:
            others = SEVERAL_AS_GOOD
            if part == "Confirmation" and winner != later_winner:
                others = OTHERS_AS_GOOD
            warnings.append(f"{others}: {winner}, the one picked, came first by {criterion} in "
                            f"only {percent_text(share)} of the Unit resamples on the {part} "
                            "part, so this doesn't show that it is the best. The Run file's "
                            f"suite.winner_min_first_share asks for {percent_text(threshold)}.")
    if winner != later_winner:
        warnings.append(_overturn_of(facts))
    small = lead["rows"] < limits["winner_small_bin_share"] * facts.rows
    concentrated = lead[small & (lead["share"] > limits["winner_max_lead_share"])]
    if not concentrated.empty:
        bin_row = concentrated.loc[concentrated["share"].idxmax()]
        percent = percent_text(bin_row["share"])
        warnings.append(f"{bin_row['group']} {bin_row['bin']} accounts for {percent} of "
                        f"{winner}'s lead over {facts.runner_up} by mean row loss "
                        "on the Confirmation part.")
    if facts.target_type in NUMBER_TYPES:
        warnings.extend(f"{name} gives only {count_of(count, 'distinct prediction')} on the "
                        "Confirmation part."
                        for name, count in facts.distinct_predictions.items()
                        if count < limits["winner_min_distinct"])
    return warnings


def _overturn_of(facts: WarningFacts) -> str:
    """Which model comes first on each part, by what, and among which models: never one
    scored on Confirmation only as a Segment's best."""
    if facts.target_type in (*NUMBER_TYPES, "boolean"):
        rule = ranking_rule_of(facts.target_type == "boolean")
    else:
        rule = "the smallest log loss across all classes"
    ranked = joined_as_list(list(facts.distinct_predictions))
    return (f"{facts.winner} comes first on the Validation part and "
            f"{facts.confirmation_winner} on the Confirmation part, by {rule}, among {ranked}. "
            "A model scored on the Confirmation part for another reason, such as a Segment's "
            "best, is not ranked here; the compared_for_first column of the Confirmation "
            "Topic's table of chosen models marks those that are. The winner stays the one "
            "chosen on the Validation part.")
