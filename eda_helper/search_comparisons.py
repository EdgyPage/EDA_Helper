"""How the search says which of two Validation-scored options it took, and why: a Predictor list
beside every Predictor, a model's skewed columns straightened beside its columns as they are, or
its numbers with a flag where each is zero beside its numbers alone.
"""

from __future__ import annotations

from math import isfinite

from .records import StageComparison
from .suite_models import ScoreRefusal, scoring_note
from .text import MINUS, TINY_NUMBER, number_text

# The Predictor list the plain fit reads, which the search keeps unless another is shown better.
EVERY_PREDICTOR = "full"
# The largest share of a loss that a computer's rounding of a sum makes.
ROUNDING_SHARE = 1e-9
# k-nearest neighbours, the model that compares its Predictor lists with its own scores, and its
# list of every Predictor read through the principal components of their design.
NEIGHBOUR_MODEL = "knn"
REDUCED_LIST = "reduced"
# The two preparations of a model's number columns: as they are, which a model that scales then
# scales by mean and spread, and which the search keeps unless the other is shown better; and
# each skewed one straightened first.
AS_IS = "as_is"
STRAIGHTENED = "straightened"
# The two options of the zero flags: the numbers alone, which the search keeps unless the other
# is shown better; and a flag beside each number column with enough zeros.
NO_FLAGS = "off"
WITH_FLAGS = "on"

# How much a second fit lowers the first one's Validation loss, with the paired interval; the
# refusal, or None, where the two can't be compared.
PairedGain = tuple[float, tuple[float, float]] | ScoreRefusal | None


def list_comparison_of(chosen_for: str, alternative: str, gain: PairedGain,
                       losses: dict[str, float], measure: str,
                       fitted: dict[str, str] | None = None) -> StageComparison:
    """The comparison of every Predictor with the list `alternative` for `chosen_for`, a
    stand-in, kNN or a Family, its gain and interval None where `gain`, what pairing the two
    gave, has no usable interval. `losses` is each scored list's Validation loss, in
    `measure`. For a Family, `fitted` names the model whose fit has that loss, by list."""
    why = scoring_note(gain.reason) if isinstance(gain, ScoreRefusal) else ""
    if EVERY_PREDICTOR not in losses:
        why = " The full list has no Validation score."
    difference, interval = _usable_gain_of(gain)
    return StageComparison(
        stand_in=chosen_for, current=EVERY_PREDICTOR, alternative=alternative,
        gain=difference, interval=interval,
        reason=_list_reason(chosen_for, alternative, difference, interval, why, losses, measure,
                            fitted))


def kept_full_reason(family: str, *, tried_another: bool) -> str:
    """Why a Family kept the full list where the search compared no two of its fits:
    `tried_another` says whether a model of its was fitted on another list."""
    why = ("no fit of its models on another list had a smaller Validation loss"
           if tried_another else
           "the search had no scored fit of its models on another list to compare it with")
    return f"The {family} Family kept the full list (every Predictor): {why}."


def _usable_gain_of(gain: PairedGain
                    ) -> tuple[float | None, tuple[float, float] | None]:
    """The gain and its interval that pairing two fits gave, both None where not finite."""
    if not isinstance(gain, tuple) or not all(map(isfinite, (gain[0], *gain[1]))):
        return None, None
    return float(gain[0]), (float(gain[1][0]), float(gain[1][1]))


def preparation_comparison_of(model: str, alternative: str, gain: PairedGain,
                              losses: dict[str, float], measure: str) -> StageComparison:
    """The comparison of `model` on its number columns as they are with it on the skewed ones
    straightened, `alternative`; the rest are `list_comparison_of`'s."""
    difference, interval = _usable_gain_of(gain)
    if interval is None:
        why = scoring_note(gain.reason) if isinstance(gain, ScoreRefusal) else ""
        if AS_IS not in losses:
            why = f" The {AS_IS} preparation has no Validation score."
        reason = (f"{model} has no paired Validation interval to compare its number columns as "
                  f"they are ({AS_IS}) with its skewed ones straightened first "
                  f"({alternative}).{why} So the search kept {AS_IS}.")
    else:
        measured = _measured_text_of(difference, _without_rounding(interval, losses[AS_IS]),
                                     measure,
                                     f"{number_text(losses[alternative])}",
                                     f"{number_text(losses[AS_IS])}")
        if interval[0] > 0:
            reason = (f"For {model}, {alternative} (each skewed number column straightened "
                      f"first) was shown better than {AS_IS} (every number column as it is) "
                      f"on these Validation rows. {measured}, wholly above 0. So the search "
                      "took it.")
        else:
            reason = (f"For {model}, {alternative} (each skewed number column straightened "
                      "first) has the smaller loss but was not shown better than "
                      f"{AS_IS} (every number column as it is). {measured}, not wholly "
                      f"above 0. So the search kept {AS_IS}.")
    return StageComparison(stand_in=model, current=AS_IS, alternative=alternative,
                           gain=difference, interval=interval, reason=reason)


def flags_comparison_of(model: str, alternative: str, gain: PairedGain,
                        losses: dict[str, float], measure: str) -> StageComparison:
    """The comparison of `model` on its numbers alone with it on a flag beside each that says
    where it is zero, `alternative`; the rest are `list_comparison_of`'s."""
    difference, interval = _usable_gain_of(gain)
    with_flags = f"{alternative} (a flag beside each number column that says where it is zero)"
    if interval is None:
        why = scoring_note(gain.reason) if isinstance(gain, ScoreRefusal) else ""
        if NO_FLAGS not in losses:
            why = f" {NO_FLAGS} has no Validation score."
        reason = (f"{model} has no paired Validation interval to compare {with_flags} with "
                  f"{NO_FLAGS} (the numbers alone).{why} So the search kept {NO_FLAGS}.")
    else:
        measured = _measured_text_of(
            difference, _without_rounding(interval, losses[NO_FLAGS]), measure,
            number_text(losses[alternative]), number_text(losses[NO_FLAGS]))
        shown, ending = ("has the smaller loss but was not shown better",
                         f"not wholly above 0. So the search kept {NO_FLAGS}.")
        if interval[0] > 0:
            shown, ending = "was shown better", "wholly above 0. So the search took it."
        reason = (f"For {model}, {with_flags} {shown} than {NO_FLAGS} (the numbers alone) on "
                  f"these Validation rows. {measured}, {ending}")
    return StageComparison(stand_in=model, current=NO_FLAGS, alternative=alternative,
                           gain=difference, interval=interval, reason=reason)


def kept_no_flags_reason(model: str) -> str:
    """Why `model` reads its numbers alone where the search compared no two of its options."""
    return (f"For {model}, a flag beside each number column that says where it is zero had no "
            f"smaller Validation loss than the numbers alone, so the search kept {NO_FLAGS}.")


def kept_as_is_reason(model: str, losses: dict[str, float]) -> str:
    """Why `model` kept its number columns as they are where the search compared no two of its
    preparations, with the Validation loss of each where `losses` has both."""
    reason = (f"For {model}, {STRAIGHTENED} (each skewed number column straightened first) had "
              f"no smaller Validation loss than {AS_IS} (every number column as it is), so the "
              f"search kept {AS_IS}.")
    if not {AS_IS, STRAIGHTENED} <= losses.keys():
        return reason
    return (f"{reason} The losses were {number_text(losses[AS_IS])} for {AS_IS} and "
            f"{number_text(losses[STRAIGHTENED])} for {STRAIGHTENED}.")


def _without_rounding(interval: tuple[float, float], loss: float) -> tuple[float, float]:
    """The `interval` of the difference between two fits' losses, one of them `loss`: 0 to 0
    where it holds 0 and both ends are only the rounding of a computer's sums."""
    if interval[0] <= 0 and max(map(abs, interval)) <= ROUNDING_SHARE * abs(loss):
        return 0.0, 0.0
    return interval


def _measured_text_of(gain: float, interval: tuple[float, float], measure: str, lower: str,
                      higher: str) -> str:
    """How much lower one fit's loss, `lower`, was than another's, `higher`, with the paired
    interval, as sentences whose last is left open."""
    if interval == (0.0, 0.0):
        return (f"Its Validation loss (the {measure}) was the same on these rows, {lower} "
                f"against {higher}, but for rounding. The paired Validation interval for the "
                "difference is 0 to 0")
    return (f"Its Validation loss (the {measure}) was {number_text(gain)} lower on these "
            f"rows, {lower} against {higher}. The paired Validation interval for that "
            f"difference is from {interval_end_text(interval[0])} to "
            f"{interval_end_text(interval[1])}")


def _list_reason(chosen_for: str, alternative: str, gain: float | None,
                 interval: tuple[float, float] | None, why: str,
                 losses: dict[str, float], measure: str,
                 fitted: dict[str, str] | None) -> str:
    """Which Predictor list was taken for `chosen_for` and why; `why` says what stopped the
    comparison, where something did. The rest are `list_comparison_of`'s."""
    # kNN's comparison and a Family's come after the predictors stage, so they name the search.
    decider = "predictors stage"
    if fitted is not None or chosen_for == NEIGHBOUR_MODEL:
        decider = "search"
    whose, made_by = chosen_for, {}
    if fitted is not None:
        whose = f"the {chosen_for} Family"
        made_by = {option: f" ({model}'s fit)" for option, model in fitted.items()}
    components = (" (the principal components of every Predictor)"
                  if alternative == REDUCED_LIST else "")
    if interval is None:
        opening = whose if fitted is None else f"The {chosen_for} Family"
        return (f"{opening} has no paired Validation interval to compare the full list "
                f"(every Predictor) with the {alternative} list{components}, which has the "
                f"smallest loss{made_by.get(alternative, '')}.{why} The {decider} took the "
                f"{alternative} list on its loss alone.")
    measured = _measured_text_of(
        gain, _without_rounding(interval, losses[EVERY_PREDICTOR]), measure,
        f"{number_text(losses[alternative])}{made_by.get(alternative, '')}",
        f"{number_text(losses[EVERY_PREDICTOR])}{made_by.get(EVERY_PREDICTOR, '')}")
    if fitted is not None and fitted[EVERY_PREDICTOR] != fitted[alternative]:
        measured = (f"These are fits of two different models, and {fitted[alternative]} on the "
                    f"{alternative} list scored lower on these rows, so the difference isn't "
                    f"the list's alone. {measured}")
    if interval[0] > 0:
        return (f"For {whose}, the {alternative} list{components} was shown better than the "
                f"full list (every Predictor) on these Validation rows. {measured}, wholly "
                f"above 0. So the {decider} took it.")
    return (f"For {whose}, the {alternative} list{components} has the smallest loss but was "
            f"not shown better than the full list (every Predictor). {measured}, not wholly "
            f"above 0. So the {decider} kept the full list.")


def interval_end_text(end: float) -> str:
    """An end of a comparison's interval, its digits kept where it is close to 0: the choice
    rests on its side of 0."""
    if abs(end) < TINY_NUMBER:
        return number_text(end, pastable=True).replace("-", MINUS)
    return number_text(end)
