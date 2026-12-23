"""The record of every Predictor offered for one Target: what each showed, whether or not the
chosen model reads it, so none leaves the Report without a reason.

`predictor_record_of` gives one row for each Predictor. The row answers three questions apart:

- How did it relate to the Target on its own? The test grid's and mutual information's answers.
- Did adding it to the others improve prediction? The gain between two lists of Predictors, and
  it is this Predictor's own only where nothing else changed between the two.
- Which fitted models relied on it? What each model's permutation importance showed.

A Predictor the chosen list leaves out also gets one class:

- "redundant": it relates to the Target on its own, and a Predictor of the chosen list is
  associated with it at `NEAR_COPY` or more, either way.
- "interaction-only": it doesn't show a relation on its own, but does together with another
  Predictor, by the interaction test below.
- "noise": neither, and no fitted model was shown to rely on it, alone or shuffled together with
  other Predictors. An interval that holds 0 doesn't show reliance.
- "uncertain": anything else. A measurement that is missing makes a Predictor uncertain, never
  noise, and the evidence says what was unavailable.

The second question's answer, the gain between two lists, doesn't change the class.

The interaction test asks whether a pair tells more about the Target than its two Predictors do
apart, as when a part fails only where a hot oven meets a thin sheet or a cool one a thick
sheet (see the guide's "Interaction information"). Its measure is the interaction information,
I(y; X, Z) - I(y; X) - I(y; Z), where I is mutual information, read on quartile bins of the
Training rows. A Predictor's score is its largest over every partner Z, so the search for a
partner is part of what is tested. The shuffle test moves the Predictor alone, and the
Predictors left out are one Benjamini-Hochberg family.

A Predictor is read whole: a category is one Predictor, and the column that marks where a
Predictor's values were missing is read as part of that Predictor. No model is fitted here.

The interaction test counts the Training rows once for each Predictor left out, partner and
copy. The copies grow with the Predictors left out too, so its time grows with the rows and up
to the cube of the Predictors. Its memory doesn't: beyond one or two bytes a row for each
Predictor's bins, it holds a block of copies at a time and one partner's counts.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import partial

import numpy as np
import pandas as pd
from scipy.special import xlogy

from .associations import association_matrix, pearson
from .intervals import benjamini_hochberg_adjusted, unit_codes_of
from .screens import Screen
from .shuffle_test import (
    ALPHA,
    can_reach_alpha,
    copies_for_family,
    p_value,
    shuffled_statistics,
)
from .suite_models import CHANCE_TYPES, TRAINING, ModelRows
from .text import number_text, p_value_text
from .wording import count_of, joined_as_list, level_words

NOISE = "noise"
REDUNDANT = "redundant"
INTERACTION_ONLY = "interaction-only"
UNCERTAIN = "uncertain"
# The association, either way, from which one Predictor is a near-copy of another.
NEAR_COPY = 0.8
# The equal-count bins the interaction test cuts a number into.
QUARTERS = 4

RELIED_ON = "relied on"
NOT_RELIED_ON = "not relied on"
NOT_USED = "not used"
NOT_MEASURED = "not measured"

# The most bytes of counts held at once.
_COUNT_BYTES = 16 * 2**20
# Scores equal but for the order their parts were added in are ties, which a shuffle test
# counts, so each score is rounded here, far below any difference that matters.
_SCORE_DECIMALS = 12


@dataclass(frozen=True, kw_only=True)
class ListComparison:
    """One `model` fitted on two lists of Predictors: the paired Validation `gain` of the list
    `after` over the list `before`, with its `interval` (NaN where it has none). `covers` names
    the Target's class the gain is of, or is None for the whole Target."""

    model: str
    before: tuple[str, ...]
    after: tuple[str, ...]
    gain: float
    interval: tuple[float, float]
    covers: str | None = None


@dataclass(frozen=True, kw_only=True)
class ModelReliance:
    """The `predictors` one fitted `model` read, and the table of its
    `understanding.permutation_importances_of`, or None where that was left out. `covers` names
    the Target's class it is of, or is None for the whole Target."""

    model: str
    predictors: tuple[str, ...]
    importances: pd.DataFrame | None
    covers: str | None = None


@dataclass(frozen=True, kw_only=True)
class RelianceReading:
    """Whether one fitted `model` relied on a Predictor: its `state`, "relied on", "not relied
    on", "uncertain" (the interval left it open), "not used" or "not measured", and the
    `sentence` that says so. `covers` is the model's `ModelReliance.covers`. `isolated` is False
    only where the model's score fell when the Predictor was shuffled together with others but
    wasn't shown to fall when it was shuffled alone, so its own part isn't known."""

    model: str
    covers: str | None
    state: str
    sentence: str
    isolated: bool = True


@dataclass(frozen=True, kw_only=True)
class PredictorRow:
    """What the record holds of one `predictor`.

    `in_pick` is whether the chosen list reads it. If not, `kind` is its class, one of the
    module docstring's four, `evidence` the sentences on why, and `partner` the Predictor it
    copies or matters together with. Where it is redundant, `correlation` is its association
    with `partner` by `correlation_measure`. `interaction_information`, `p_value` and
    `adjusted_p_value` are the interaction test's, None where it wasn't made. `association`,
    `contribution` and `reliance` answer the module's three questions."""

    predictor: str
    in_pick: bool
    kind: str | None
    evidence: str
    partner: str | None
    correlation: float | None
    correlation_measure: str
    interaction_information: float | None
    p_value: float | None
    adjusted_p_value: float | None
    association: str
    contribution: str
    reliance: tuple[RelianceReading, ...]


@dataclass(frozen=True, kw_only=True)
class PredictorRecord:
    """The record of one `target`: a row for each Predictor, in the order offered, the
    interaction test's number of `copies` (0 where no test was made), and the sentence on what
    each `shuffle` moved (empty where no test was made)."""

    target: str
    rows: tuple[PredictorRow, ...]
    copies: int
    shuffle: str


@dataclass(frozen=True, kw_only=True)
class _InteractionTest:
    """One Predictor's interaction test: the `partner` with the largest interaction
    `information`, and the test's p-values."""

    partner: str
    information: float
    p_value: float
    adjusted_p_value: float


@dataclass(frozen=True, kw_only=True)
class _InteractionTests:
    """The Target's interaction tests by Predictor, why each Predictor without one has none, the
    number of `copies`, and the sentence on what each shuffle moved."""

    copies: int = 0
    shuffle_sentence: str = ""
    by_predictor: dict[str, _InteractionTest] = field(default_factory=dict)
    why_not: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True, kw_only=True)
class _ScoreFall:
    """How far a model's score fell when a Predictor was shuffled, with its interval, and the
    `others` shuffled together with it."""

    amount: float
    low: float
    high: float
    others: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class _Classification:
    """The class of a Predictor the chosen list leaves out, with its evidence."""

    kind: str | None = None
    evidence: str = ""
    partner: str | None = None
    correlation: float | None = None
    correlation_measure: str = ""


def predictor_record_of(rows: ModelRows, *, offered: Sequence[str], pick: Sequence[str],
                        grid: Screen | None, mutual_information: Screen | None,
                        comparisons: Sequence[ListComparison] = (),
                        reliance: Sequence[ModelReliance] = ()) -> PredictorRecord:
    """The record of every Predictor `offered` for the Target of `rows`, `pick` being the
    chosen model's list, which the sentences call the chosen list. `grid` and
    `mutual_information` are what `screens.grid` and `screens.mutual_information` return, None
    where not run; `comparisons` the models fitted on two lists; and `reliance` what each fitted
    model's importance showed. The module's docstring sets out the classes and the test."""
    column_of = {fill.indicator: fill.column for fill in rows.fills}
    names = _whole_predictors_of(offered, column_of)
    picked = _whole_predictors_of(pick, column_of)
    left_out = [name for name in names if name not in picked]
    by_screen = {"the test grid": _adjusted_p_values_of(grid),
                 "mutual information": _adjusted_p_values_of(mutual_information)}
    tests = _interaction_tests_of(rows, left_out, names)
    record = []
    for name in names:
        adjusted_p_values = {screen: by_predictor.get(name)
                             for screen, by_predictor in by_screen.items()}
        readings = tuple(_reliance_reading_of(name, model, column_of, rows.level)
                         for model in reliance)
        classification = _Classification()
        if name not in picked:
            classification = _class_of(rows, name, picked, adjusted_p_values, readings,
                                       tests)
        test = tests.by_predictor.get(name)
        record.append(PredictorRow(
            predictor=name, in_pick=name in picked, kind=classification.kind,
            evidence=classification.evidence, partner=classification.partner,
            correlation=classification.correlation,
            correlation_measure=classification.correlation_measure,
            interaction_information=None if test is None else test.information,
            p_value=None if test is None else test.p_value,
            adjusted_p_value=None if test is None else test.adjusted_p_value,
            association=_association_sentence(adjusted_p_values),
            contribution=_contribution_sentences(name, comparisons, column_of, rows.level),
            reliance=readings))
    return PredictorRecord(target=rows.target, rows=tuple(record), copies=tests.copies,
                           shuffle=tests.shuffle_sentence)


def _whole_predictors_of(names: Sequence[str], column_of: dict[str, str]) -> list[str]:
    """`names` once each in their order, a missing indicator read as its Predictor."""
    return list(dict.fromkeys(column_of.get(name, name) for name in names))


def _covered_text(covers: str | None) -> str:
    """What a measure is of, in words."""
    if covers is None:
        return "the whole Target"
    return f"the class {covers}"


def _amount_text(amount: float, interval: tuple[float, float], level: float) -> str:
    """An amount with its interval, such as "0.4 (95% interval 0.2 to 0.6)"."""
    low, high = interval
    if math.isnan(low) or math.isnan(high):
        return f"{number_text(amount)} (its interval was unavailable)"
    return (f"{number_text(amount)} ({level_words(level, 'interval')} {number_text(low)} to "
            f"{number_text(high)})")


# How it related to the Target on its own


def _adjusted_p_values_of(screen: Screen | None) -> dict[str, float]:
    """The adjusted p-value `screen` gave each Predictor it could judge."""
    if screen is None:
        return {}
    return screen.evidence.set_index("predictor")["adjusted p-value"].dropna().to_dict()


def _association_sentence(adjusted_p_values: dict[str, float | None]) -> str:
    """Whether each screen related the Predictor to the Target, from its adjusted p-value, None
    where the screen has none."""
    findings = []
    for screen, adjusted in adjusted_p_values.items():
        if adjusted is None:
            findings.append(f"the result of {screen} was unavailable")
            continue
        verdict = "showed a relation" if adjusted <= ALPHA else "didn't show a relation"
        findings.append(f"{screen} {verdict} (adjusted {p_value_text(adjusted)})")
    return f"With it read on its own, for the whole Target, {joined_as_list(findings)}."


# Whether adding it improved prediction


def _contribution_sentences(name: str, comparisons: Sequence[ListComparison],
                            column_of: dict[str, str], level: float) -> str:
    """What the comparisons that added or removed `name` showed: those where it alone changed,
    or, with none, those of whole lists. Each is told as the gain from having it."""
    alone = []
    with_others = []
    for comparison in comparisons:
        before = set(_whole_predictors_of(comparison.before, column_of))
        after = set(_whole_predictors_of(comparison.after, column_of))
        changed = before ^ after
        if name not in changed:
            continue
        gain, interval = comparison.gain, comparison.interval
        if name in before:
            gain, interval = -gain, (-interval[1], -interval[0])
        outcome = _outcome_text(gain, interval, level)
        covered = _covered_text(comparison.covers)
        if len(changed) == 1:
            alone.append(f"In {comparison.model}, for {covered}, adding it to the same other "
                         f"Predictors {outcome}.")
        else:
            with_others.append(
                f"In {comparison.model}, for {covered}, using the list with this Predictor "
                f"instead of the list without it {outcome}. The two lists also differed in "
                f"{count_of(len(changed) - 1, 'other Predictor')}, so its own part was not "
                "isolated.")
    if alone:
        return " ".join(alone)
    if with_others:
        return " ".join(with_others)
    return ("Its contribution beyond the other Predictors was unavailable: no comparison added "
            "or removed it.")


def _outcome_text(gain: float, interval: tuple[float, float], level: float) -> str:
    """What a gain did to the Validation score, by which side of 0 its interval lies."""
    low, high = interval
    if low > 0:
        return f"improved the Validation score by {_amount_text(gain, interval, level)}"
    if high < 0:
        worse = _amount_text(-gain, (-high, -low), level)
        return f"made the Validation score worse by {worse}"
    return ("left open whether the Validation score improved: the gain was "
            f"{_amount_text(gain, interval, level)}")


# Which fitted models relied on it


def _reliance_reading_of(name: str, model: ModelReliance, column_of: dict[str, str],
                         level: float) -> RelianceReading:
    """Whether `model` relied on `name`, from its importance table. A fall in the score measured
    only when `name` was shuffled with other Predictors isn't its own."""
    covered = _covered_text(model.covers)

    def reading(state: str, sentence: str, isolated: bool = True) -> RelianceReading:
        return RelianceReading(model=model.model, covers=model.covers, state=state,
                               sentence=sentence, isolated=isolated)

    if name not in _whole_predictors_of(model.predictors, column_of):
        return reading(NOT_USED, f"{model.model} did not use it for {covered}.")
    own, joint = _falls_of(name, model.importances, column_of)
    if not own or any(math.isnan(fall.low) for fall in own):
        return reading(NOT_MEASURED, f"{model.model} read it, but how far it relied on it for "
                                     f"{covered} was not measured with an interval.")
    # A Predictor with a missing indicator has two falls; relying on either counts.
    largest = max(own, key=lambda fall: fall.low)
    amount = _amount_text(largest.amount, (largest.low, largest.high), level)
    if largest.low > 0:
        return reading(RELIED_ON, f"{model.model} relied on it for {covered}: its score fell "
                                  f"by {amount} when this Predictor was shuffled.")
    shown_together = [fall for fall in joint if fall.low > 0]
    if shown_together:
        cluster = shown_together[0]
        joint_amount = _amount_text(cluster.amount, (cluster.low, cluster.high), level)
        return reading(UNCERTAIN, f"Whether {model.model} relied on it for {covered} is "
                                  f"uncertain: its score fell by {joint_amount} when it was "
                                  f"shuffled together with {joined_as_list(cluster.others)}, "
                                  "so its own part was not isolated.", isolated=False)
    if all(fall.high <= 0 for fall in own):
        return reading(NOT_RELIED_ON, f"{model.model} read it but didn't rely on it for "
                                      f"{covered}: the fall in its score when this Predictor "
                                      f"was shuffled was {amount}, where a fall below 0 is a "
                                      "rise.")
    return reading(UNCERTAIN, f"Whether {model.model} relied on it for {covered} is uncertain: "
                              "the fall in its score when this Predictor was shuffled was "
                              f"{amount}, and the interval holds 0.")


def _falls_of(name: str, importances: pd.DataFrame | None, column_of: dict[str, str]
              ) -> tuple[list[_ScoreFall], list[_ScoreFall]]:
    """The falls of an importance table where `name` was shuffled alone, and those where it was
    shuffled with other Predictors."""
    own = []
    joint = []
    if importances is None:
        return own, joint
    for row in importances.to_dict("records"):
        shuffled = _whole_predictors_of(row["predictors"], column_of)
        if name not in shuffled:
            continue
        others = tuple(other for other in shuffled if other != name)
        fall = _ScoreFall(amount=row["importance"], low=row["interval_low"],
                          high=row["interval_high"], others=others)
        if others:
            joint.append(fall)
        else:
            own.append(fall)
    return own, joint


# The class of a Predictor left out


def _class_of(rows: ModelRows, name: str, picked: list[str],
              adjusted_p_values: dict[str, float | None],
              readings: tuple[RelianceReading, ...], tests: _InteractionTests
              ) -> _Classification:
    """The class of `name`, which the chosen list `picked` leaves out."""
    if any(adjusted is not None and adjusted <= ALPHA
           for adjusted in adjusted_p_values.values()):
        return _class_beside_the_picked(rows, name, picked)
    unavailable = [f"the result of {screen}" for screen, adjusted in adjusted_p_values.items()
                   if adjusted is None]
    test = tests.by_predictor.get(name)
    if test is not None and test.adjusted_p_value <= ALPHA and not unavailable:
        return _Classification(
            kind=INTERACTION_ONLY, partner=test.partner,
            evidence=(f"It didn't show a relation with the Target on its own. Together with "
                      f"the Predictor {test.partner}, it tells more about the Target than the "
                      f"two do apart: "
                      f"{_interaction_text(test)}, where an adjusted p-value of "
                      f"{number_text(ALPHA)} or less counts as shown."))
    if test is None:
        unavailable.append(f"the interaction test ({tests.why_not[name]})")
    unmeasured = [reading.model for reading in readings if reading.state == NOT_MEASURED]
    if unmeasured:
        unavailable.append(f"a measure of how far {joined_as_list(unmeasured)} "
                           "relied on it")
    if not readings:
        unavailable.append("any fitted model's importance")
    relied = [reading.model for reading in readings if reading.state == RELIED_ON]
    evidence = []
    if relied:
        evidence.append(f"It isn't classed as noise, since {joined_as_list(relied)} relied on "
                        "it.")
    not_isolated = [reading.model for reading in readings if not reading.isolated]
    if not_isolated:
        evidence.append("It isn't classed as noise, since the score of "
                        f"{joined_as_list(not_isolated)} fell when it was shuffled together "
                        "with other Predictors, so its own part was not isolated.")
    if unavailable:
        evidence.append("Its class is uncertain, since some evidence was unavailable: "
                        f"{joined_as_list(unavailable)}.")
    if evidence:
        return _Classification(kind=UNCERTAIN, evidence=" ".join(evidence))
    return _Classification(kind=NOISE, evidence=(
        "It didn't show a relation with the Target on its own, or together with another "
        f"Predictor (its largest was with {test.partner}: {_interaction_text(test)}), and no "
        "fitted model was shown to rely on it."))


def _interaction_text(test: _InteractionTest) -> str:
    return (f"interaction information {number_text(test.information)}, "
            f"{p_value_text(test.p_value)}, adjusted {p_value_text(test.adjusted_p_value)}")


def _class_beside_the_picked(rows: ModelRows, name: str, picked: list[str]) -> _Classification:
    """The class of `name`, which relates to the Target on its own: redundant where the chosen
    list `picked` holds a near-copy of it, or else uncertain."""
    related = "It relates to the Target on its own"
    training = np.flatnonzero(rows.part == TRAINING)
    closest, measure, association = None, "", 0.0
    unmeasured = []
    for other in picked:
        if name not in rows.predictors or other not in rows.predictors:
            unmeasured.append(other)
            continue
        pair_measure, pair_association = _association_between(rows, training, name, other)
        if math.isnan(pair_association):
            unmeasured.append(other)
        elif closest is None or abs(pair_association) > abs(association):
            closest, measure, association = other, pair_measure, pair_association
    if closest is None:
        evidence = f"{related}, and the chosen list holds no Predictor to compare it with."
    elif abs(association) >= NEAR_COPY:
        return _Classification(
            kind=REDUNDANT, partner=closest, correlation=association,
            correlation_measure=measure,
            evidence=(f"{related}, and the chosen list holds a near-copy of it, {closest}: "
                      f"{measure} = {number_text(association)}, where {number_text(NEAR_COPY)} "
                      "or more, either way, counts as a near-copy."))
    else:
        evidence = (f"{related}, and the chosen list does without it but holds no near-copy of "
                    f"it. The closest is {closest}: {measure} = {number_text(association)}, "
                    f"where {number_text(NEAR_COPY)} or more, either way, counts as a "
                    "near-copy.")
    if unmeasured:
        evidence = (f"{evidence} Its association with {joined_as_list(unmeasured)} was "
                    "unavailable.")
    return _Classification(kind=UNCERTAIN, evidence=evidence)


def _association_between(rows: ModelRows, training: np.ndarray, first: str, second: str
                         ) -> tuple[str, float]:
    """The association of two Predictors on the Training rows, with its measure's name: Pearson
    r for two numbers, or else the measure `associations` gives their types. NaN where it can't
    be taken."""
    columns = {}
    for name in (first, second):
        values = rows.predictors[name][training]
        if name in rows.levels:
            values = pd.Categorical.from_codes(values, rows.levels[name])
        columns[name] = pd.Series(values, name=name)
    if first in rows.levels or second in rows.levels:
        pair = association_matrix(columns, rows.seed, None).iloc[0]
        return pair["measure"], float(pair["estimate"])
    # The matrix would also rank both columns, for a Spearman's rho that isn't read here.
    pair = pearson(columns[first], columns[second], None)
    return pair.measure, pair.estimate


# The interaction test


def _interaction_tests_of(rows: ModelRows, left_out: list[str], offered: list[str]
                          ) -> _InteractionTests:
    """The interaction test of each of `left_out` with every other Predictor `offered`."""
    training = np.flatnonzero(rows.part == TRAINING)
    target = _quarter_bins_of(rows.values[training], rows.target_type in CHANCE_TYPES)
    bins = {name: _quarter_bins_of(rows.predictors[name][training], name in rows.levels)
            for name in offered if name in rows.predictors}
    units = _shared_units_of(rows, training)
    within_units = units is not None and not can_reach_alpha(units,
                                                             ALPHA / max(1, len(left_out)))
    why_not = {}
    for name in left_out:
        reason = _why_not_tested(name, bins, target)
        if not reason and within_units:
            reason = _why_not_within(bins[name], units, ALPHA / len(left_out))
        if reason:
            why_not[name] = reason
    tested = [name for name in left_out if name not in why_not]
    if not tested:
        return _InteractionTests(why_not=why_not)
    copies = copies_for_family(len(tested))
    best_pairs = []
    for name in tested:
        partners = {other: codes for other, codes in bins.items() if other != name}
        # As 8-byte numbers, which is what a shuffle's row order takes, so that the shuffle
        # test's bound on a block of copies holds for the orders it draws as well.
        own = bins[name].astype(np.int64)
        informations = _interaction_informations_of(own[None], partners, target)[0]
        best = int(informations.argmax())
        shuffled = shuffled_statistics(
            partial(_largest_informations_of, partners, target), own, seed=rows.seed,
            name=f"interaction of {name} for {rows.target}", copies=copies, units=units,
            within_units=within_units)
        information = float(informations[best])
        best_pairs.append((list(partners)[best], information,
                           p_value(information, shuffled)))
    adjusted = benjamini_hochberg_adjusted([p for _, _, p in best_pairs])
    tests = {name: _InteractionTest(partner=partner, information=information, p_value=p,
                                    adjusted_p_value=float(adjusted_p))
             for name, (partner, information, p), adjusted_p
             in zip(tested, best_pairs, adjusted, strict=True)}
    return _InteractionTests(copies=copies, by_predictor=tests, why_not=why_not,
                             shuffle_sentence=_shuffle_sentence(copies, units, within_units,
                                                                rows.seed))


def _shared_units_of(rows: ModelRows, training: np.ndarray) -> np.ndarray | None:
    """Each Training row's Unit, or None where no two rows share one."""
    if rows.units is None:
        return None
    units = unit_codes_of(rows.units[training])
    if units.max(initial=-1) + 1 == len(units):
        return None
    return units


def _why_not_tested(name: str, bins: dict[str, np.ndarray], target: np.ndarray) -> str:
    """Why `name` can't have an interaction test, whatever is shuffled, or empty."""
    if name not in bins:
        return "the models' rows don't hold this Predictor"
    if len(bins) == 1:
        return "there is no other Predictor to pair it with"
    if bins[name].max(initial=0) == 0:
        return "it has only one value on the Training rows"
    if target.max(initial=0) == 0:
        return "the Target has only one value on the Training rows"
    return ""


def _why_not_within(bins: np.ndarray, units: np.ndarray, alpha: float) -> str:
    """Why a Predictor's `bins` can't be shuffled inside each of `units` either, where too few
    whole Units can trade places, or empty."""
    no_swap = "too few Units have the same number of rows to trade places"
    _, first_rows = np.unique(units, return_index=True)
    if (bins == bins[first_rows][units]).all():
        return f"{no_swap}, and this Predictor doesn't vary inside a Unit"
    if not can_reach_alpha(units, alpha, within_units=True):
        return f"{no_swap}, and each Unit has too few rows to shuffle inside it"
    return ""


def _shuffle_sentence(copies: int, units: np.ndarray | None, within_units: bool,
                      seed: int) -> str:
    """What the interaction tests' shuffles moved."""
    moved = "single rows traded its values"
    if within_units:
        moved = ("its values were shuffled over the rows inside each Unit, since too few Units "
                 "have the same number of rows to trade places,")
    elif units is not None:
        moved = "whole Units traded its values"
    return (f"In each Predictor's interaction test, {moved} {number_text(copies)} times from "
            f"seed {seed}, with the Target and every other Predictor kept as they are.")


def _quarter_bins_of(values: np.ndarray, is_category: bool) -> np.ndarray:
    """Each value's bin, numbered from 0: a category's level, a number of at most `QUARTERS`
    distinct values by its value, or else the quarter of the rows its place in order falls in.
    Equal values share the bin their middle place falls in, so a number that is mostly one value
    still sets its other values apart. (`screens` deals equal values to both sides of an edge
    at random, which would split one value's rows between two bins of a pair's table.)"""
    distinct, codes, counts = np.unique(values, return_inverse=True, return_counts=True)
    if not is_category and len(distinct) > QUARTERS:
        middle_places = np.cumsum(counts) - counts / 2
        codes = (middle_places * QUARTERS / len(values)).astype(np.int64)[codes]
    # The smallest whole-number type that holds them, since every Predictor's are held at once.
    return codes.astype(np.min_scalar_type(codes.max(initial=0)))


def _largest_informations_of(partners: dict[str, np.ndarray], target: np.ndarray,
                             copies: np.ndarray) -> np.ndarray:
    """The largest interaction information of each of `copies` over every partner."""
    return _interaction_informations_of(copies, partners, target).max(axis=1)


def _interaction_informations_of(copies: np.ndarray, partners: dict[str, np.ndarray],
                                 target: np.ndarray) -> np.ndarray:
    """The interaction information, in nats, of each of `copies` of a Predictor's bins, one a
    row, with each of `partners` (the columns) about the `target`'s bins."""
    height = int(copies.max()) + 1
    target_width = int(target.max()) + 1
    informations = np.empty((len(copies), len(partners)))
    for column, partner in enumerate(partners.values()):
        shape = (height, int(partner.max()) + 1, target_width)
        cells = math.prod(shape)
        partner_and_target = partner.astype(np.int64) * target_width + target
        copies_at_once = max(1, _COUNT_BYTES // (8 * cells))
        for first in range(0, len(copies), copies_at_once):
            block = copies[first:first + copies_at_once]
            counts = np.stack([
                np.bincount(copy * (cells // height) + partner_and_target, minlength=cells)
                for copy in block])
            informations[first:first + len(block), column] = _information_beyond_each_of(
                counts.reshape(len(block), *shape))
    return informations


def _information_beyond_each_of(counts: np.ndarray) -> np.ndarray:
    """The interaction information in each table of `counts`, whose axes are the copy, the
    Predictor's bin, its partner's and the Target's. Written out in counts, the three mutual
    informations of the module's docstring come to a sum of n log n over the cells of the table
    and of each of its totals, added or taken away in turn."""
    def total(*summed_over: int) -> np.ndarray:
        totals = counts.sum(axis=summed_over)
        return xlogy(totals, totals).reshape(len(counts), -1).sum(axis=1)

    pairs = total(1) + total(2) + total(3)
    singles = total(2, 3) + total(1, 3) + total(1, 2)
    size = counts[0].sum()
    information = (total() - pairs + singles - xlogy(size, size)) / size
    return np.round(information, _SCORE_DECIMALS)
