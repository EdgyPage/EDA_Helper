"""The record of every Predictor offered for one Target: what each showed, whether or not the
chosen model reads it, so none leaves the Report without a reason.

`predictor_record_of` gives one row for each Predictor. The row answers three questions apart:

- How did it relate to the Target on its own? The test grid's and mutual information's answers.
- Did adding it to the others improve prediction? The gain between two lists of Predictors, and
  it is this Predictor's own only where nothing else changed between the two.
- Which fitted models relied on it? What each model's permutation importance showed.

A Predictor the chosen list leaves out also gets one class:

- "redundant": it showed a relation to the Target on its own, and a Predictor of the chosen
  list is associated with it at `NEAR_COPY` or more, either way.
- "interaction-only": it doesn't show a relation on its own, but does together with another
  Predictor, by the interaction test below.
- "noise": no relation was found, which doesn't mean there is none. It is neither of the above,
  adding it alone didn't show a gain, and no fitted model was shown to rely on it, alone or
  shuffled together with other Predictors. An interval that holds 0 doesn't show reliance: that
  reading is "uncertain" about one model, and the Predictor can still be noise.
- "uncertain": anything else. A measurement that is missing makes a Predictor uncertain, never
  noise, and the evidence says what was unavailable.

The second question changes one class: a Predictor whose addition alone improved the Validation
score, the gain's interval wholly above 0, is uncertain where it would have been noise.

The interaction test asks whether a pair tells more about the Target than its two Predictors do
apart, as when a part fails only where a hot oven meets a thin sheet or a cool one a thick
sheet (see the guide's "Interaction information"). Its measure is the interaction information,
I(y; X, Z) - I(y; X) - I(y; Z), where I is mutual information, with each number cut into
quarters of the Training rows. A Predictor's score is its largest over every partner Z, so the
search for a partner is part of what is tested. The shuffle test moves the Predictor alone, and
the Predictors left out are one Benjamini-Hochberg family. The largest value a Target allows is
the entropy of its bins, all there is to know about them, given beside each value as its scale.
More than `INTERACTION_ROWS` Training rows are read as a stated sample, whole Units kept
together.

A Predictor is read whole: a category is one Predictor, and the column that marks where a
Predictor's values were missing is read as part of that Predictor. No model is fitted here.

The interaction test shuffles each Predictor left out once for each copy, and those copies
serve every partner: one matrix product counts a block of copies against all of them. The
copies grow with the Predictors left out too, so its time grows up to the cube of the
Predictors, and with the rows only up to `INTERACTION_ROWS`: about two minutes, measured once,
for 40 of 50 Predictors left out at that many rows. Its memory is some 20 bytes for each
Predictor and row read, a stack of shuffles (`shuffle_test`), and one block of counts. The
search for a near-copy holds the chosen list's Training columns once, for every Predictor left
out.
"""

from __future__ import annotations

import math
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field
from functools import partial

import numpy as np
import pandas as pd
from scipy.sparse import csc_array
from scipy.special import xlogy
from scipy.stats import entropy

from .associations import association_matrix, kind_of, pearson
from .halving import stated_row_sample
from .intervals import benjamini_hochberg_adjusted, unit_codes_of
from .screens import Screen, predictor_column_of, training_positions_of
from .shuffle_test import (
    ALPHA,
    DEFAULT_COPIES,
    can_reach_alpha,
    copies_for_family,
    p_value,
    shuffled_statistics,
)
from .suite_models import CHANCE_TYPES, ModelRows, importances_without_rounding
from .text import number_text, p_value_text
from .wording import joined_as_list, level_words, sentence_start

NOISE = "noise"
REDUNDANT = "redundant"
INTERACTION_ONLY = "interaction-only"
UNCERTAIN = "uncertain"
# The association, either way, from which one Predictor is a near-copy of another.
NEAR_COPY = 0.8
# The equal-count bins the interaction test cuts a number into.
QUARTERS = 4
# The most Training rows the interaction test reads.
INTERACTION_ROWS = 20_000

RELIED_ON = "relied on"
NOT_RELIED_ON = "not relied on"
NOT_USED = "not used"
NOT_MEASURED = "not measured"

# The most bytes one block of shuffled copies takes, as 0/1 columns and as counts.
_COUNT_BYTES = 4 * 2**20
# Scores equal but for the order their parts were added in are ties, which a shuffle test
# counts, so each score is rounded here, far below any difference that matters.
_SCORE_DECIMALS = 12


@dataclass(frozen=True, kw_only=True)
class ListComparison:
    """One `model` fitted on two lists of Predictors: the paired Validation `gain` of the list
    `after` over the list `before`, with its `interval` (NaN where it has none). `covers` names
    the Target's class the gain is of, or is None for the whole Target. `names` are the two
    lists' own, `rote_features_left_out` whether the model's choices leave the rote features out
    of both, and `cycle` the search's pass that compared them, for a page to say."""

    model: str
    before: tuple[str, ...]
    after: tuple[str, ...]
    names: tuple[str, str]
    gain: float
    interval: tuple[float, float]
    covers: str | None = None
    rote_features_left_out: bool = False
    cycle: int = 1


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
    on", "uncertain" (the interval left it open, which isn't the class "uncertain" of a
    `PredictorRow`), "not used" or "not measured", and the `sentence` that says so. `covers` is
    the model's `ModelReliance.covers`. `isolated` is False only where the model's score fell
    when the Predictor was shuffled together with others but wasn't shown to fall when it was
    shuffled alone, so its own part isn't known."""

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
    copies or matters together with, None for the other two classes. Where it is redundant,
    `correlation` is its association with `partner` by `correlation_measure`.
    `interaction_information`, `p_value` and `adjusted_p_value` are the interaction test's,
    with the partner that gave the largest value, and None where it wasn't made. For noise,
    `evidence` names that partner. `association`, `contribution` and `reliance` answer the
    module's three questions."""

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
    interaction test's number of `copies` (0 where no test was made), the sentences on what
    each `shuffle` moved and which rows were read (empty where no test was made), and
    `most_information`, the largest interaction information this Target allows (None where no
    test was made)."""

    target: str
    rows: tuple[PredictorRow, ...]
    copies: int
    shuffle: str
    most_information: float | None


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
    number of `copies`, the sentences on what each shuffle moved, the largest interaction
    information the Target allows, and the sentence on the sample of rows read (empty where
    every row was read)."""

    copies: int = 0
    shuffle_sentence: str = ""
    most_information: float | None = None
    sample_words: str = ""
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
class _ScreenAnswer:
    """What one `screen`, named in words, gave a Predictor on its own: its `adjusted_p_value`,
    or None and `why_no_p_value`."""

    screen: str
    adjusted_p_value: float | None
    why_no_p_value: str


@dataclass(frozen=True, kw_only=True)
class _ListChange:
    """What having a Predictor did to one `model`'s Validation score: the `gain` of the list
    with it over the list without it, with its interval, and how many `other_changes` the two
    lists had. `compared` names the comparison as the Report does above the record."""

    model: str
    compared: str
    covers: str | None
    gain: float
    interval: tuple[float, float]
    other_changes: int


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
                        made_after_grid: Collection[str] = (),
                        comparisons: Sequence[ListComparison] = (),
                        reliance: Sequence[ModelReliance] = ()) -> PredictorRecord:
    """The record of every Predictor `offered` for the Target of `rows`, `pick` being the
    chosen model's list, which the sentences call the chosen list. `rows` is what
    `suite_models.model_rows_of` returns; `grid` and `mutual_information` are what
    `screens.grid` and `screens.mutual_information` return, None where not run;
    `made_after_grid` names the Predictors the grid never saw; `comparisons` the models fitted
    on two lists; and `reliance` what each fitted model's importance showed.
    The module's docstring sets out the classes and the test."""
    column_of = {fill.indicator: fill.column for fill in rows.fills}
    names = _whole_predictors_of(offered, column_of)
    picked = _whole_predictors_of(pick, column_of)
    left_out = [name for name in names if name not in picked]
    by_screen = {"the test grid": _adjusted_p_values_of(grid),
                 "mutual information": _adjusted_p_values_of(mutual_information)}
    why_no_p_value = {
        screen: "this run didn't make it for this Target" if found is None
        else "it gave no p-value for this Predictor"
        for screen, found in zip(by_screen, (grid, mutual_information), strict=True)}
    tests = _interaction_tests_of(rows, left_out, names)
    training = training_positions_of(rows)
    # Held once for every Predictor left out, None for one the models' rows don't hold.
    picked_columns = {}
    if left_out:
        picked_columns = {name: _column_or_none(rows, name, training) for name in picked}
    record = []
    for name in names:
        why_no_p_value_here = why_no_p_value
        if name in made_after_grid:
            why_no_p_value_here = why_no_p_value | {
                "the test grid": "this column was made after the test grid ran"}
        answers = [_ScreenAnswer(screen=screen, adjusted_p_value=by_predictor.get(name),
                                 why_no_p_value=why_no_p_value_here[screen])
                   for screen, by_predictor in by_screen.items()]
        readings = tuple(_reliance_reading_of(name, model, column_of, rows.level)
                         for model in reliance)
        changes = _list_changes_of(name, comparisons, column_of)
        classification = _Classification()
        if name not in picked:
            classification = _class_of(rows, name, picked_columns, answers, changes, readings,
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
            association=_association_sentence(answers),
            contribution=_contribution_sentences(changes, rows.level),
            reliance=readings))
    return PredictorRecord(target=rows.target, rows=tuple(record), copies=tests.copies,
                           shuffle=tests.shuffle_sentence,
                           most_information=tests.most_information)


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


def _association_sentence(answers: list[_ScreenAnswer]) -> str:
    """Whether each screen related the Predictor to the Target, or why it has no result."""
    findings = []
    for answer in answers:
        adjusted = answer.adjusted_p_value
        if adjusted is None:
            findings.append(f"the result of {answer.screen} was unavailable "
                            f"({answer.why_no_p_value})")
            continue
        verdict = "showed a relation" if adjusted <= ALPHA else "didn't show a relation"
        findings.append(f"{answer.screen} {verdict} (adjusted {p_value_text(adjusted)})")
    return f"This Predictor on its own, for the whole Target: {joined_as_list(findings)}."


# Whether adding it improved prediction


def _list_changes_of(name: str, comparisons: Sequence[ListComparison],
                     column_of: dict[str, str]) -> list[_ListChange]:
    """The comparisons that added or removed `name`, each told as the gain from having it."""
    changes = []
    for comparison in comparisons:
        before = set(_whole_predictors_of(comparison.before, column_of))
        after = set(_whole_predictors_of(comparison.after, column_of))
        changed = before ^ after
        if name not in changed:
            continue
        gain, interval = comparison.gain, comparison.interval
        if name in before:
            gain, interval = -gain, (-interval[1], -interval[0])
        current, alternative = comparison.names
        changes.append(_ListChange(
            model=comparison.model, covers=comparison.covers, gain=gain, interval=interval,
            other_changes=len(changed) - 1,
            compared=f"cycle {comparison.cycle}, {comparison.model}: {alternative} compared "
                     f"with {current}"))
    return changes


def _contribution_sentences(changes: list[_ListChange], level: float) -> str:
    """What `changes` showed of a Predictor: those where it alone changed, or, with none, the
    name of each comparison of whole lists, whose gain isn't this Predictor's own."""
    alone = [f"In {change.model}, for {_covered_text(change.covers)}, adding it to the same "
             f"other Predictors {_outcome_text(change.gain, change.interval, level)}."
             for change in changes if change.other_changes == 0]
    if alone:
        return " ".join(alone)
    if changes:
        return ("Its own part was not isolated: each comparison of two lists that added or "
                "removed it changed other Predictors too "
                f"({'; '.join(change.compared for change in changes)}).")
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
        lacks = " with an interval" if model.importances is not None else ""
        return reading(NOT_MEASURED, f"{model.model} read this Predictor, but how far the "
                                     f"model relied on it for {covered} was not "
                                     f"measured{lacks}.")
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
    shuffled with other Predictors, each 0 where it is only rounding
    (`importances_without_rounding`)."""
    own = []
    joint = []
    if importances is None:
        return own, joint
    for row in importances_without_rounding(importances).to_dict("records"):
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


def _class_of(rows: ModelRows, name: str, picked_columns: dict[str, pd.Series | None],
              answers: list[_ScreenAnswer], changes: list[_ListChange],
              readings: tuple[RelianceReading, ...], tests: _InteractionTests
              ) -> _Classification:
    """The class of `name`, which the chosen list, `picked_columns`, leaves out."""
    relations = [f"{answer.screen} at adjusted {p_value_text(answer.adjusted_p_value)}"
                 for answer in answers if answer.adjusted_p_value is not None
                 and answer.adjusted_p_value <= ALPHA]
    if relations:
        return _class_beside_the_picked(rows, name, picked_columns, joined_as_list(relations))
    unavailable = [f"the result of {answer.screen} ({answer.why_no_p_value})"
                   for answer in answers if answer.adjusted_p_value is None]
    test = tests.by_predictor.get(name)
    interaction = _interaction_found(test, tests)
    if interaction and not unavailable:
        return _Classification(
            kind=INTERACTION_ONLY, partner=test.partner,
            evidence=("It didn't show a relation to the Target on its own. "
                      f"{sentence_start(interaction)}.{tests.sample_words}"))
    if test is None:
        unavailable.append(f"the interaction test ({tests.why_not[name]})")
    unmeasured = [reading.model for reading in readings if reading.state == NOT_MEASURED]
    if unmeasured:
        unavailable.append(f"a measure of how far {joined_as_list(unmeasured)} "
                           "relied on it")
    if not readings:
        unavailable.append("any fitted model's importance, since no model was kept to measure")
    against_noise = _evidence_against_noise(changes, readings, rows.level)
    if interaction or against_noise or unavailable:
        sample_words = "" if test is None else tests.sample_words
        evidence = _uncertain_evidence(interaction, against_noise, unavailable)
        return _Classification(kind=UNCERTAIN, evidence=f"{evidence}{sample_words}")
    evidence = ("No relation was found, which doesn't mean there is none. It didn't show a "
                "relation to the Target on its own, or together with another Predictor (its "
                f"best partner was {test.partner}: {_interaction_text(test, tests)}), and no "
                f"fitted model was shown to rely on it.{tests.sample_words}")
    left_open = [reading.model for reading in readings if reading.state == UNCERTAIN]
    if left_open:
        evidence = (f"{evidence} For {joined_as_list(left_open)}, the interval of how far "
                    "the score fell when this Predictor was shuffled holds 0, which doesn't "
                    "show reliance and doesn't rule it out.")
    if any(change.other_changes and change.interval[0] > 0 for change in changes):
        evidence = (f"{evidence} A list with it scored better than a list without it. That "
                    "gain doesn't count here, since the two lists differed in other Predictors "
                    "too and any of them could have made it.")
    return _Classification(kind=NOISE, evidence=evidence)


def _uncertain_evidence(interaction: str, against_noise: list[str], unavailable: list[str]
                        ) -> str:
    """Why a Predictor with no relation shown on its own fits no other class: the `interaction`
    it showed, the findings `against_noise` and the evidence `unavailable`."""
    reasons = [*against_noise]
    if interaction:
        opening = ("It isn't classed as interaction-only, since whether it also relates to the "
                   "Target on its own is uncertain.")
        reasons.insert(0, f"{sentence_start(interaction)}.")
    elif against_noise:
        opening = ("It wasn't shown to relate to the Target on its own. It isn't classed as "
                   "noise either, since a model's result speaks against that.")
    else:
        opening = ("No check that ran showed a relation. Calling it noise needs every check "
                   "to have run, and one or more didn't.")
    if unavailable:
        reasons.append(f"Some evidence was unavailable: {joined_as_list(unavailable)}.")
    return " ".join([opening, *reasons])


def _evidence_against_noise(changes: list[_ListChange], readings: tuple[RelianceReading, ...],
                            level: float) -> list[str]:
    """Each finding, as sentences, that keeps a Predictor with no relation shown from being
    noise."""
    improved = [f"{change.model} by {_amount_text(change.gain, change.interval, level)}"
                for change in changes if change.other_changes == 0 and change.interval[0] > 0]
    evidence = []
    if improved:
        evidence.append("Adding it alone improved the Validation score of "
                        f"{joined_as_list(improved)}.")
        if any(reading.state in (NOT_RELIED_ON, UNCERTAIN) for reading in readings):
            evidence.append("That gain and a model's reliance can differ: the gain compares "
                            "two fits, one without it, while reliance shuffles it in one fit, "
                            "which can lean on other Predictors instead.")
    evidence += [reading.sentence for reading in readings if reading.state == RELIED_ON]
    shared = [reading.sentence for reading in readings if not reading.isolated]
    if shared:
        evidence += [*shared, "That suggests the model leaned on at least one of the "
                              "Predictors shuffled together, which may be this one."]
    return evidence


def _interaction_found(test: _InteractionTest | None, tests: _InteractionTests) -> str:
    """The interaction a `test` showed, in words, or empty where it showed none or wasn't
    made."""
    if test is None or test.adjusted_p_value > ALPHA:
        return ""
    return (f"together with the Predictor {test.partner}, it showed more about the Target than "
            "the sum of what each shows alone, at an adjusted p-value of "
            f"{number_text(ALPHA)} or less: {_interaction_text(test, tests)}")


def _interaction_text(test: _InteractionTest, tests: _InteractionTests) -> str:
    """A test's p-values, and its value beside the largest the Target allows."""
    return (f"{p_value_text(test.p_value)} and adjusted {p_value_text(test.adjusted_p_value)} "
            f"for interaction information {number_text(test.information)}, where the largest "
            f"possible for this Target is {number_text(tests.most_information)}")


def _column_or_none(rows: ModelRows, name: str, training: np.ndarray) -> pd.Series | None:
    """The Predictor `name` on the `training` rows, or None where `rows` doesn't hold it."""
    if name not in rows.predictors:
        return None
    return predictor_column_of(rows, name, training)


def _class_beside_the_picked(rows: ModelRows, name: str,
                             picked_columns: dict[str, pd.Series | None], relations_text: str
                             ) -> _Classification:
    """The class of `name`, which showed a relation to the Target on its own, as
    `relations_text` lists: redundant where the chosen list, `picked_columns`, holds a near-copy
    of it, or else uncertain."""
    related = f"It showed a relation to the Target on its own ({relations_text})"
    unexplained = f"{related}, but why the chosen list does without it is uncertain"
    column = _column_or_none(rows, name, training_positions_of(rows))
    closest, measure, association = None, "", 0.0
    unmeasured = []
    for other, other_column in picked_columns.items():
        if column is None or other_column is None:
            unmeasured.append(other)
            continue
        pair_measure, pair_association = _association_between(column, other_column, rows.seed)
        if math.isnan(pair_association):
            unmeasured.append(other)
        elif closest is None or abs(pair_association) > abs(association):
            closest, measure, association = other, pair_measure, pair_association
    if closest is None:
        evidence = f"{unexplained}: the list holds no Predictor to compare it with."
    elif abs(association) >= NEAR_COPY:
        return _Classification(
            kind=REDUNDANT, partner=closest, correlation=association,
            correlation_measure=measure,
            evidence=(f"{related}, and the chosen list holds a near-copy of it, {closest}: "
                      f"{measure} = {number_text(association)}, where {number_text(NEAR_COPY)} "
                      "or more, either way, counts as a near-copy."))
    else:
        evidence = (f"{unexplained}: the list holds no near-copy of it. The closest is "
                    f"{closest}: {measure} = {number_text(association)}, where "
                    f"{number_text(NEAR_COPY)} or more, either way, counts as a near-copy.")
    if unmeasured:
        evidence = (f"{evidence} Its association with {joined_as_list(unmeasured)} was "
                    "unavailable.")
    return _Classification(kind=UNCERTAIN, evidence=evidence)


def _association_between(first: pd.Series, second: pd.Series, seed: int) -> tuple[str, float]:
    """The association of two Predictors' columns, with its measure's name: Pearson
    r for two numbers, or else the measure `associations` gives their types. NaN where it can't
    be taken."""
    if not kind_of(first) == kind_of(second) == "number":
        pair = association_matrix({first.name: first, second.name: second}, seed, None).iloc[0]
        return pair["measure"], float(pair["estimate"])
    # The matrix would also rank both columns, for a Spearman's rho that isn't read here.
    pair = pearson(first, second, None)
    return pair.measure, pair.estimate


# The interaction test


def _interaction_tests_of(rows: ModelRows, left_out: list[str], offered: list[str]
                          ) -> _InteractionTests:
    """The interaction test of each of `left_out` with every other Predictor `offered`."""
    training, units, sample_words = _rows_read_of(rows)
    if len(training) == 0:
        reason = (f"every Unit has more than the {number_text(INTERACTION_ROWS)} Training rows "
                  "it can read")
        return _InteractionTests(why_not=dict.fromkeys(left_out, reason))
    target = _quarter_bins_of(rows.values[training], rows.target_type in CHANCE_TYPES)
    bins = {name: _quarter_bins_of(rows.predictors[name][training], name in rows.levels)
            for name in offered if name in rows.predictors}
    within_units = units is not None and not can_reach_alpha(units,
                                                             ALPHA / max(1, len(left_out)))
    why_not = {}
    for name in left_out:
        reason = _why_not_tested(name, bins, target)
        if not reason and within_units:
            reason = _why_not_shuffled_inside_units(bins[name], units, ALPHA / len(left_out))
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
    shuffle_sentence = _shuffle_sentence(copies, units, within_units, rows.seed)
    if sample_words:
        kept_whole = "" if units is None else ", with whole Units kept together"
        shuffle_sentence = (f"{shuffle_sentence}{sample_words} It was drawn from the same "
                            f"seed{kept_whole}.")
    return _InteractionTests(copies=copies, by_predictor=tests, why_not=why_not,
                             shuffle_sentence=shuffle_sentence, sample_words=sample_words,
                             most_information=float(entropy(np.bincount(target))))


def _rows_read_of(rows: ModelRows) -> tuple[np.ndarray, np.ndarray | None, str]:
    """The positions of the Training rows the interaction test reads, each one's Unit
    (`_shared_units_of`), and the sentence on their sample, empty where every row is read."""
    training = training_positions_of(rows)
    units = _shared_units_of(rows, training)
    read = stated_row_sample(training, INTERACTION_ROWS, None if units is None else rows.units,
                             rows.seed)
    if len(read) == len(training):
        return training, units, ""
    sentence = (f" The interaction test read a sample of {number_text(len(read))} of the "
                f"{number_text(len(training))} Training rows.")
    return read, _shared_units_of(rows, read), sentence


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
        return "it has only one value on the Training rows read"
    if target.max(initial=0) == 0:
        return "the Target has only one value on the Training rows read"
    return ""


def _why_not_shuffled_inside_units(bins: np.ndarray, units: np.ndarray, alpha: float) -> str:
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
            f"seed {seed}, with the Target and every other Predictor kept as they are. The "
            f"number of times is at least {DEFAULT_COPIES}, and higher where many Predictors "
            "are tested.")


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
    row, with each of `partners` (the columns) about the `target`'s bins.

    Written out in counts, the three mutual informations of the module's docstring come to a sum
    of n log n over the cells of the table of the two Predictors and the Target, and of each of
    its totals, added or taken away in turn. One matrix product counts every cell of a block of
    copies: the rows of each partner's bin and Target's bin together, as a sparse 0/1 matrix, by
    the rows of each copy's bins."""
    size = len(target)
    height = int(copies.max()) + 1
    width = int(target.max()) + 1
    bin_counts = np.array([int(partner.max()) + 1 for partner in partners.values()])
    # Where each partner's bins start, among the bins of all of them.
    starts = np.cumsum(bin_counts) - bin_counts
    cells = np.stack([
        (start + partner.astype(np.int32)) * width + target
        for start, partner in zip(starts, partners.values(), strict=True)], axis=1)
    cell_count = int(bin_counts.sum()) * width
    # 4-byte numbers count exactly far past the rows the test reads.
    in_cell = csc_array((np.ones(cells.size, dtype=np.float32), cells.ravel(),
                         np.arange(size + 1) * len(partners)), shape=(cell_count, size))
    without_copies = in_cell.sum(axis=1, dtype=np.float64).reshape(-1, width)
    by_partner_bin = (_n_log_n(without_copies.sum(axis=1))
                      - _n_log_n(without_copies).sum(axis=1))
    of_target = _n_log_n(np.bincount(target)).sum() - _n_log_n(size)
    one_bin = np.eye(height, dtype=np.float32)
    copies_at_once = max(1, _COUNT_BYTES // (height * (4 * size + 16 * cell_count)))
    informations = np.empty((len(copies), len(partners)))
    for first in range(0, len(copies), copies_at_once):
        block = copies[first:first + copies_at_once]
        in_copys_bin = one_bin[block.T].reshape(size, -1)
        counts = (in_cell @ in_copys_bin).astype(np.float64).reshape(-1, width, len(block),
                                                                     height)
        by_bin = (_n_log_n(counts).sum(axis=(1, 3)) - _n_log_n(counts.sum(axis=1)).sum(axis=2)
                  + by_partner_bin[:, None])
        # Any one partner's bins add up to the copy's own table with the Target.
        own = counts[:bin_counts[0]].sum(axis=0)
        of_copy = _n_log_n(own.sum(axis=0)).sum(axis=1) - _n_log_n(own).sum(axis=(0, 2))
        sums = np.add.reduceat(by_bin, starts, axis=0) + of_copy + of_target
        informations[first:first + len(block)] = sums.T / size
    return np.round(informations, _SCORE_DECIMALS)


def _n_log_n(counts: np.ndarray | int) -> np.ndarray:
    return xlogy(counts, counts)
