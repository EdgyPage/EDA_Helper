"""The Target gate, the check made on a Target before a search spends its budget on it: do the
Predictors help either of two simple models beat the baseline on Validation by more than they
do when the Training Target is shuffled?

The two models are a linear fit (least squares, one per class for a Target of classes, its
chances clipped to 0 to 1) and the mean Target of the nearest Training rows. Both read one
design, each column scaled to Training's spread. The baseline is Training's median, or its
share of each class. A number is scored by the median absolute error, and classes by the Brier
score summed over the classes. The statistic of the shuffle test (`shuffle_test.run`) is the
baseline's score less the better model's.

With a Unit key the check makes two shuffle tests of that one statistic: whole Units swapped,
which shows a relation between Units, then the rows shuffled inside each Unit, which shows one
within them. The first to pass settles it, so the second is drawn only where the first fails
or can't run. A Target is refused only where every test that could run failed.

Two simple models can miss what a richer one finds, so the models step lets a plain fit shown to
beat the baseline overrule a failed check. That compares fits already made. The check's own
scores and p-values stay as they were.

Each model is fitted once. A copy changes only the Training Target, so it reads the linear
fit's solved design and the table of nearest rows again and refits nothing. The copies are
scored a block at a time and the classes one at a time, so neither count grows the memory.

The check never reads the Confirmation part, and it says when it can't run.

k-nearest neighbours has the same check of its own, on the nearest rows alone in the space it
would read (`target_gate_of` with `neighbours_alone`), which refuses that one model for the
Target.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from functools import partial

import numpy as np
import scipy.linalg
from sklearn import config_context
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from . import shuffle_test
from .intervals import unit_codes_of
from .records import ArtifactData
from .suite_models import KNN_NEIGHBOURS, KNN_WORKING_MEGABYTES, NUMBER_TYPES
from .text import number_text, p_value_text
from .wording import count_of, joined_as_list, level_words, sentence_start

# A Target's gate as a run records it, a `TargetGate`'s fields, by the Target's name.
TARGET_GATE = "profile:target-gate"
# The measure a Target of numbers is scored in. Classes are scored by the Brier score.
NUMBER_MEASURE = "median absolute error"
# The measure the search ranks a class Target's models by, with what it means in plain words.
RANKING_MEASURE_MEANINGS = {
    "AUC": ("how often a yes gets a higher predicted chance than a no, where 0.5 is no better "
            "than guessing"),
    "log loss": "a penalty for giving the class that happened a low chance",
}
# What a plain fit is, as the Report's sentences say it.
_PLAIN_FIT_MEANING = "a model fitted before any search, at its usual settings"
# The most bytes one block of copies' shuffled Targets or predictions holds.
_BLOCK_BYTES = 16 * 2**20
# The share of the design's largest variance below which a direction is a repeat of others.
_REPEATED_DIRECTION = 1e-10
# The share of the Target's range (1 for classes) below which two copies' scores differ by
# rounding alone.
_SCORE_ROUNDING = 1e-10
# How a sentence ends on a kind of shuffle with too few orders for the check to pass.
_TOO_FEW_SHUFFLES = (f"fewer than {round(1 / shuffle_test.ALPHA)} different shuffles, too few "
                     f"for p to reach {number_text(shuffle_test.ALPHA, pastable=True)}.")


@dataclass(frozen=True, kw_only=True)
class TargetGate:
    """What the check found for one `target`: the `measure` its scores are in (lower is better),
    the Validation scores of the `baseline`, the `linear` fit (None where the check reads the
    nearest rows alone) and the nearest `neighbours`, how many of the `copies` (the shuffles)
    did `at_least_as_good` as the real rows, their `p`, and the `seed` they were drawn from.

    `by_unit` is whether the rows share Units. `at_least_as_good` and `p` are then for whole
    Units swapped. `at_least_as_good_within` and `p_within` are for as many shuffles of the
    rows inside each Unit, and are None where the swap of Units passed. Where a shuffle
    couldn't run, `why_not` or `why_not_within` says why, and its count and p are None. Where
    no shuffle could run, the scores are None too.

    The check read `training_rows` and `validation_rows`. Where the search has more, these are
    a sample of its `training_offered` and `validation_offered` rows, and `large_unit_count`
    counts the Units left out because each has more rows than the sample holds. `unit` is what
    a number Target is measured in, where the Run file says. `column_count` counts what the
    design holds: the Predictors as columns or, with `reads_components`, their principal
    components. `predictor_list` names the search's list it was made from, empty where that is
    every Predictor offered.

    `plain_fits` counts the plain fits compared with the baseline, 0 where this check didn't
    fail, each by an interval at `plain_fit_level`. `overruled_by` names the one that beat the
    baseline by most, empty where none was shown to. `overruled_gain` is its gain on every
    Validation row, with its paired interval from `overruled_low` to `overruled_high`. All three
    are in the measure the search ranks models by. `overruled_measure` names it, as a key of
    `RANKING_MEASURE_MEANINGS`, or is empty where it is the gate's own `measure`."""

    target: str
    measure: str
    copies: int
    seed: int
    training_rows: int
    validation_rows: int
    training_offered: int
    validation_offered: int
    column_count: int = 0
    reads_components: bool = False
    predictor_list: str = ""
    large_unit_count: int = 0
    by_unit: bool = False
    baseline: float | None = None
    linear: float | None = None
    neighbours: float | None = None
    at_least_as_good: int | None = None
    p: float | None = None
    why_not: str = ""
    at_least_as_good_within: int | None = None
    p_within: float | None = None
    why_not_within: str = ""
    unit: str = ""
    plain_fits: int = 0
    plain_fit_level: float = 0.95
    overruled_by: str = ""
    overruled_gain: float | None = None
    overruled_low: float | None = None
    overruled_high: float | None = None
    overruled_measure: str = ""

    @property
    def ran(self) -> bool:
        """Whether the check could run, by either kind of shuffle."""
        return self.p is not None or self.p_within is not None

    @property
    def refused(self) -> bool:
        """Whether the check ran, every p it gave is above alpha and no plain fit overruled
        it."""
        return self.ran and not self.overruled_by and all(
            p is None or p > shuffle_test.ALPHA for p in (self.p, self.p_within))

    @property
    def gain(self) -> float:
        """The baseline's score less the best model's, above 0 where a model is better."""
        return self.baseline - min(score for score in (self.linear, self.neighbours)
                                   if score is not None)

    @property
    def _threshold(self) -> str:
        """The p a relation must reach, as a sentence ends on it."""
        threshold = number_text(shuffle_test.ALPHA, pastable=True)
        if self.p is not None and self.p_within is not None:
            threshold += " for either kind of shuffle"
        return threshold

    @property
    def _evidence(self) -> str:
        """The rows, scores and shuffles behind the gate's decision."""
        in_unit = f" in {self.unit}" if self.unit else ""
        worse = (" A gain below 0 means a worse score than the baseline's."
                 if self.gain < 0 else "")
        brier_gloss = ("" if self.measure == NUMBER_MEASURE else
                       " The Brier score here is the squared miss of the predicted chances, "
                       "summed over the classes.")
        return " ".join(filter(None, [
            self._sample_sentences,
            f"The {self._measure_named}{in_unit} on Validation (lower is better, 0 is perfect) "
            f"was {number_text(self.baseline)} for the baseline (which uses no Predictor), "
            f"{number_text(self.linear)} for the linear fit and {number_text(self.neighbours)} "
            f"for the nearest-neighbour fit (which reads the {KNN_NEIGHBOURS} most similar "
            f"Training rows).{brier_gloss} The gain is the baseline's score less the better "
            f"fit's, here {number_text(self.gain)}.{worse}",
            self._shuffle_sentences]))

    @property
    def _measure_named(self) -> str:
        """The measure's name, with the leaderboard's words for it where they differ."""
        if self.measure == NUMBER_MEASURE:
            return f"{self.measure} (the median miss)"
        return self.measure

    @property
    def _sample_sentences(self) -> str:
        """Which rows the check read, empty where it read every one it was offered."""
        if (self.training_rows, self.validation_rows) == (self.training_offered,
                                                          self.validation_offered):
            return ""
        units_kept_whole = ""
        if self.by_unit:
            units_kept_whole = " The sample keeps each Unit's rows together."
        if self.large_unit_count:
            units_kept_whole = (
                " The sample keeps each Unit's rows together, so it leaves out "
                f"{count_of(self.large_unit_count, 'Unit')} with more rows than it can hold.")
        return (f"The check read a sample, {number_text(self.training_rows)} of the "
                f"{number_text(self.training_offered)} Training rows and "
                f"{number_text(self.validation_rows)} of the "
                f"{number_text(self.validation_offered)} Validation rows, to bound its time "
                f"and memory.{units_kept_whole}")

    @property
    def _shuffle_sentences(self) -> str:
        """How each kind of shuffle that ran did beside the real rows, and why one couldn't."""
        copies = number_text(self.copies)
        both = self.p is not None and self.p_within is not None
        shuffles = f"{copies} shuffles of the Training Target"
        if both:
            shuffles += f" that swap whole Units and {copies} shuffles inside each Unit"
        shuffle_sentences = ["To see what gains chance alone can give, it was measured again "
                             f"on {shuffles}, from seed {self.seed}."]
        if self.p is not None:
            these = ("Of these" if not self.by_unit else
                     f"Of {copies} that swapped whole Units (a Unit is, for example, one "
                     "customer's rows), to see whether the relation shows between Units")
            shuffle_sentences.append(
                f"{these}, {number_text(self.at_least_as_good)} did at least as well as the "
                f"real rows ({p_value_text(self.p)}, which counts the real rows as one more "
                "shuffle).")
        if self.p_within is not None:
            counted = ("counted the same way" if both else
                       "which counts the real rows as one more shuffle")
            shuffle_sentences.append(
                f"Of {copies} that shuffled the rows inside each Unit, to see whether the "
                f"relation shows within Units, {number_text(self.at_least_as_good_within)} did "
                f"at least as well as the real rows ({p_value_text(self.p_within)}, "
                f"{counted}).")
        why_not = self.why_not or self.why_not_within
        if why_not:
            shuffle_sentences.append(f"{why_not} The other kind of shuffle decides alone.")
        elif self.by_unit and not both:
            shuffle_sentences.append("The rows inside each Unit were not shuffled, since the "
                                     "swap of whole Units was enough to go ahead.")
        return " ".join(shuffle_sentences)

    @property
    def _chance_pass_text(self) -> str:
        """How often a Target with no relation passes, and that it is more often on rows that
        follow each other in time, as a sentence without its full stop."""
        whose_rows = "a Unit's rows" if self.by_unit else "the rows"
        return (f"{sentence_start(self._chance_rate)} with no relation to its Predictors "
                f"passes this check by chance, and more often where {whose_rows} follow each "
                "other in time")

    @property
    def _chance_rate(self) -> str:
        """The share of Targets with no relation that pass: alpha, or with a Unit key up to
        twice that where both kinds of shuffle could run."""
        both_can_run = self.by_unit and not self.why_not and not self.why_not_within
        tries = 2 if both_can_run else 1
        about = "up to about" if self.by_unit else "about"
        return f"{about} 1 Target in {round(1 / (tries * shuffle_test.ALPHA))}"

    @property
    def _overruled_sentences(self) -> str:
        """Which plain fit overruled the two simple models, and by how much."""
        measure = f"{self.measure} in {self.unit}" if self.unit else self.measure
        if self.overruled_measure:
            measure = (f"{self.overruled_measure} "
                       f"({RANKING_MEASURE_MEANINGS[self.overruled_measure]})")
        not_compared = (
            "" if not self.overruled_measure else
            f" The two simple models' gain, given next, is in the {self.measure} instead, so "
            "don't compare the two.")
        return (f"The search goes ahead for {self.target}. Two simple models did not show "
                f"clear predictive evidence on these rows, but a plain fit "
                f"({_PLAIN_FIT_MEANING}), {self.overruled_by}, was shown to beat the "
                "baseline, and that overrules them. A plain fit can also beat the baseline by "
                "chance, so this doesn't prove a relation. Its gain over the baseline on "
                f"Validation was {self.overruled_gain_text}, "
                f"all of the interval above 0.{self._level_sentence} The gain is in "
                f"{measure}, which the search ranks models by. A gain above 0 means a better "
                f"score than the baseline's.{not_compared}")

    @property
    def overruled_gain_text(self) -> str:
        """The gain over the baseline of the plain fit that overruled the check, with its
        interval."""
        return (f"{number_text(self.overruled_gain)} "
                f"({level_words(self.plain_fit_level, 'interval')} "
                f"{number_text(self.overruled_low)} to {number_text(self.overruled_high)})")

    @property
    def _level_sentence(self) -> str:
        """Why the plain fits' intervals have a higher level than the run's, empty where one
        fit was compared."""
        if self.plain_fits < 2:
            return ""
        return (f" That level allows for the {number_text(self.plain_fits)} plain fits "
                "compared, since each is another chance to pass by luck.")

    @property
    def _plain_fit_rows_sentence(self) -> str:
        """Which rows the plain fits read, empty where the check read no sample."""
        if not self._sample_sentences:
            return ""
        return (" Plain fits do not read the Target gate's sample: each is fitted on as many "
                "Training rows as its own settings allow, and scored on every Validation row.")

    @property
    def sentences(self) -> str:
        """The Target gate's decision and its evidence, as the Report and the Run summary say
        them. Where it is `refused`, the search stops for the Target."""
        if not self.ran:
            return " ".join(filter(None, [
                f"The Target gate could not check {self.target}.", self._sample_sentences,
                self.why_not, self.why_not_within,
                "The search goes ahead without this check."]))
        if self.overruled_by:
            return (f"{self._overruled_sentences} The two simple models' own evidence follows. "
                    f"{self._evidence}{self._plain_fit_rows_sentence} The two simple models "
                    "let the search go ahead by themselves only where p is at most "
                    f"{self._threshold}.")
        if self.refused:
            plain_fits = ("" if not self.plain_fits else
                          " No plain fit was shown to beat the baseline either "
                          f"({number_text(self.plain_fits)} compared; a plain fit is "
                          f"{_PLAIN_FIT_MEANING}). Where a model has more than one, its best "
                          "was read, and none had a "
                          f"{level_words(self.plain_fit_level, 'interval')} of its gain wholly "
                          f"above 0.{self._level_sentence}{self._plain_fit_rows_sentence}")
            return (f"The search stopped for {self.target}. Two simple models did not show "
                    f"clear predictive evidence on these rows. {self._evidence}{plain_fits} "
                    f"The search goes ahead only where p is at most {self._threshold}, or "
                    "where a plain fit is shown to beat the baseline. The Target still gets "
                    "its plain fits and any model `suite.pin` names. This check can miss a "
                    "weak relation, or one that neither simple model can use, above all where "
                    "only a pair of Predictors together moves the Target and the rows are few. "
                    "To search anyway, set `rounds` to `off` in the Run file's `suite`. That "
                    "skips this check for every Target in the run.")
        return (f"The search goes ahead for {self.target}. The better of two simple models "
                f"showed predictive evidence on these rows, a gain of "
                f"{number_text(self.gain)} over the baseline's score. {self._evidence} The "
                f"search goes ahead where p is at most {self._threshold}. "
                f"{self._chance_pass_text}.")

    @property
    def neighbour_refusal(self) -> str:
        """Why k-nearest neighbours' own check refuses that model for the Target, as its Model
        card and the leaderboard say it; empty where the model is kept."""
        if not self.refused:
            return ""
        how_well = "no better than chance often does"
        if self.gain < 0:
            how_well = "worse than the baseline"
        columns_read = count_of(
            self.column_count, "principal component" if self.reads_components else "column")
        if self.predictor_list:
            columns_read = f"{columns_read} of its {self.predictor_list} list"
        in_unit = f" in {self.unit}" if self.unit else ""
        not_auc = ""
        if self.measure != NUMBER_MEASURE:
            not_auc = (" That score judges the predicted chances themselves. AUC, which the "
                       "leaderboard uses, judges only the order they put the rows in.")
        return " ".join(filter(None, [
            f"The search refused k-nearest neighbours for {self.target}. It predicted the "
            f"Validation rows {how_well}. It read the {KNN_NEIGHBOURS} nearest Training rows "
            f"by the {columns_read}. Its {self._measure_named}{in_unit} was "
            f"{number_text(self.neighbours)}, against the baseline's "
            f"{number_text(self.baseline)} (lower is better).{not_auc}",
            self._sample_sentences, self._neighbour_shuffle_sentences,
            f"It is kept only where p is at most {self._threshold}. "
            f"{self._chance_pass_text}; "
            "that isn't the chance that this refusal misses a weak relation. To rank it, add "
            "`\"knn\": {}` to `suite.pin`. That skips its search and keeps its plain fit's "
            "choices."]))

    @property
    def _neighbour_shuffle_sentences(self) -> str:
        """How many shuffles did at least as well as k-nearest neighbours, by each kind that
        ran, and why the other couldn't."""
        counts = []
        for p, did_as_well, whose in (
                (self.p, self.at_least_as_good, " that swap whole Units" if self.by_unit
                 else ""),
                (self.p_within, self.at_least_as_good_within, " inside each Unit")):
            if p is not None:
                counts.append(f"of {number_text(self.copies)} shuffles of the Training "
                              f"Target{whose}, {number_text(did_as_well)} did at least "
                              f"as well ({p_value_text(p)})")
        return " ".join(filter(None, [
            f"{sentence_start(joined_as_list(counts))}, from seed {self.seed}.",
            self.why_not, self.why_not_within]))


def stopped_searches_text(artifacts: Sequence[ArtifactData]) -> str:
    """The Targets whose search a gate among `artifacts` stopped, and where its evidence is,
    empty where none did."""
    gates = [TargetGate(**artifact.data) for artifact in artifacts
             if artifact.id.startswith(f"{TARGET_GATE}-")]
    stopped = [gate.target for gate in gates if gate.refused]
    if not stopped:
        return ""
    return (f"The search stopped for {joined_as_list(stopped)}. The Target gate found no clear "
            "predictive evidence on these rows. Model selection in the Report gives that "
            "evidence, and the Statistics guide's Target gate entry explains the check.")


def target_gate_of(target: str, target_type: str, *, training_design: np.ndarray,
                   training_values: np.ndarray, validation_design: np.ndarray,
                   validation_values: np.ndarray, seed: int,
                   units: np.ndarray | None = None, unit: str = "",
                   training_offered: int | None = None,
                   validation_offered: int | None = None, large_unit_count: int = 0,
                   neighbours_alone: bool = False,
                   reads_components: bool = False) -> TargetGate:
    """The Target gate's result for `target`. With `neighbours_alone` it is k-nearest
    neighbours' own check: no linear fit, and the nearest rows by the distances between the
    designs as they are, which are then the space that model reads. `target_type` is "numeric"
    or "integer" for a Target of numbers, and "boolean", "categorical" or "ordinal" for one of
    classes. `training_design` and `validation_design` hold the Predictors as numbers, with no
    cell missing, on any scale and without an intercept column. `training_values` and
    `validation_values` hold the Target's numbers, or each row's class. The copies, which are
    shuffles of the Training Target, are drawn from `seed` and the Target's name. Where `units`
    gives each Training row's Unit they swap whole Units, then, where that shows nothing,
    shuffle the rows inside each. `unit` is what a number Target is measured in. Where these
    rows are a sample, `training_offered` and `validation_offered` count the rows it was taken
    from, and `large_unit_count` the Units that hold more rows than it can, for the sentences.
    `reads_components` says the designs hold principal components, not columns."""
    is_number = target_type in NUMBER_TYPES
    measure = NUMBER_MEASURE if is_number else "Brier score"
    unit = unit if is_number else ""
    training_rows, validation_rows = len(training_design), len(validation_design)
    by_unit = units is not None and _is_by_unit(units)
    gate = TargetGate(
        target=target, measure=measure, copies=shuffle_test.DEFAULT_COPIES, seed=seed,
        training_rows=training_rows, validation_rows=validation_rows,
        training_offered=training_rows if training_offered is None else training_offered,
        validation_offered=(validation_rows if validation_offered is None
                            else validation_offered),
        column_count=training_design.shape[1], reads_components=reads_components,
        large_unit_count=large_unit_count, by_unit=by_unit, unit=unit)
    why_not = _why_not(training_design, training_values, validation_design)
    if why_not:
        return replace(gate, why_not=why_not)
    why_no_swap = "" if units is None else _why_no_swap(units)
    why_no_shuffle_within = _why_no_shuffle_within(training_values, units) if by_unit else ""
    gate = replace(gate, why_not=why_no_swap, why_not_within=why_no_shuffle_within)
    if why_no_swap and why_no_shuffle_within:
        return gate
    if neighbours_alone:
        models = _Models(nearest=_nearest_rows_of(training_design, validation_design))
    else:
        models = _both_models_of(training_design, validation_design)
    scoring = _scoring_of(models, training_values, validation_values, is_number=is_number)

    def gains_of(copies: np.ndarray) -> np.ndarray:
        scores = _scores_in_blocks(scoring.scores_of, copies, validation_rows)
        gains = scoring.baseline - scores.min(axis=0)
        # Two orders can give one score by sums in another order. Rounded, they tie.
        return np.round(gains / scoring.smallest_step) * scoring.smallest_step

    real_scores = scoring.scores_of(scoring.training[None])[:, 0]
    gate = replace(gate, baseline=scoring.baseline, neighbours=float(real_scores[0]))
    if not neighbours_alone:
        gate = replace(gate, linear=float(real_scores[1]))
    if not why_no_swap:
        swapped = shuffle_test.run(gains_of, scoring.training, seed=seed, name=target,
                                   units=units)
        gate = replace(gate, p=swapped.p, at_least_as_good=swapped.at_least_as_good)
        if swapped.kept or not by_unit:
            return gate
    if why_no_shuffle_within:
        return gate
    within = shuffle_test.run(gains_of, scoring.training, seed=seed, name=target, units=units,
                              within_units=True)
    return replace(gate, p_within=within.p, at_least_as_good_within=within.at_least_as_good)


def _is_by_unit(units: np.ndarray) -> bool:
    """Whether the check goes by Unit on Training rows of these `units`. One row a Unit leaves
    nothing inside to shuffle, so those rows are read as without a key. No rows at all still
    count: every Unit was then too large for the sample, which the sentences say."""
    if len(units) == 0:
        return True
    return len(np.unique(units)) < len(units)


def _why_not(training_design: np.ndarray, training_values: np.ndarray,
             validation_design: np.ndarray) -> str:
    """The sentence saying why the check can't run on these rows, empty where it can."""
    rows, columns = training_design.shape
    if columns == 0:
        return "There is no Predictor to read."
    if rows < KNN_NEIGHBOURS:
        return (f"The nearest-neighbour fit averages {KNN_NEIGHBOURS} Training rows, and there "
                f"are {number_text(rows)}.")
    if len(validation_design) == 0:
        return "There are no Validation rows to score on."
    if (training_values == training_values[0]).all():
        return "Every Training row has the same value, so a shuffle changes nothing."
    return ""


def _why_no_swap(units: np.ndarray) -> str:
    """The sentence saying why whole `units` can't be swapped, empty where they can."""
    if shuffle_test.can_reach_alpha(units):
        return ""
    return ("Whole Units can't be swapped here: only Units with the same number of rows can "
            f"trade places, and these allow {_TOO_FEW_SHUFFLES}")


def _why_no_shuffle_within(training_values: np.ndarray, units: np.ndarray) -> str:
    """The sentence saying why the rows inside each of `units` can't be shuffled, empty where
    they can."""
    codes = unit_codes_of(units)
    _, first_rows = np.unique(codes, return_index=True)
    if (training_values == training_values[first_rows][codes]).all():
        return ("The rows inside each Unit can't be shuffled here: they all have the same "
                "Target value, so a shuffle changes nothing.")
    if not shuffle_test.can_reach_alpha(units, within_units=True):
        return ("The rows inside each Unit can't be shuffled here: the Units have so few rows "
                f"that they allow {_TOO_FEW_SHUFFLES}")
    return ""


@dataclass(frozen=True, kw_only=True)
class _Models:
    """The models' fixed parts, which no shuffle changes: for the neighbour fit, each
    Validation row's `nearest` Training rows; for the linear fit, the scaled Training design
    (`training`) and, for each Validation row, its `weights` on the design's products with a
    Target, both None where the check reads the nearest rows alone."""

    nearest: np.ndarray
    training: np.ndarray | None = None
    weights: np.ndarray | None = None

    def predictions(self, targets: np.ndarray, mean: float) -> list[np.ndarray]:
        """The neighbour fit's Validation predictions, then the linear fit's where there is
        one, each with one row for each of `targets`, which are shuffles of one Target and so
        share its `mean`."""
        predictions = [self.neighbours(targets)]
        if self.weights is not None:
            predictions.append(mean + ((targets - mean) @ self.training) @ self.weights)
        return predictions

    def neighbours(self, targets: np.ndarray) -> np.ndarray:
        """The neighbour fit's Validation predictions, one row for each of `targets`: a sum
        over one near row at a time, so no copy holds every near row's Target."""
        total = np.zeros((len(targets), len(self.nearest)))
        for near in self.nearest.T:
            total += targets[:, near]
        return total / self.nearest.shape[1]


def _both_models_of(training_design: np.ndarray, validation_design: np.ndarray) -> _Models:
    """The two models' fixed parts: one solve and one search for the nearest rows."""
    scaler = StandardScaler().fit(training_design)
    training = scaler.transform(training_design)
    validation = scaler.transform(validation_design)
    # Solved through the columns' products, which stay small as the rows grow. A repeated or
    # constant column adds a direction with no variance, which is left out.
    solved = scipy.linalg.pinvh(training.T @ training, rtol=_REPEATED_DIRECTION)
    return _Models(training=training, weights=solved @ validation.T,
                   nearest=_nearest_rows_of(training, validation))


def _nearest_rows_of(training: np.ndarray, validation: np.ndarray) -> np.ndarray:
    """Each `validation` row's nearest `training` rows, by one search."""
    with config_context(working_memory=KNN_WORKING_MEGABYTES):
        return NearestNeighbors(n_neighbors=KNN_NEIGHBOURS).fit(training).kneighbors(
            validation, return_distance=False)


@dataclass(frozen=True, kw_only=True)
class _Scoring:
    """How one Target is scored: its `training` values as the copies hold them (numbers, or
    class codes), the `baseline`'s score, the `smallest_step` below which two scores differ by
    rounding alone, and `scores_of`, which scores each model on copies of those values."""

    training: np.ndarray
    baseline: float
    smallest_step: float
    scores_of: Callable[[np.ndarray], np.ndarray]


def _scoring_of(models: _Models, training_values: np.ndarray, validation_values: np.ndarray,
                *, is_number: bool) -> _Scoring:
    """How the Target is scored on these Validation rows, as numbers or as classes."""
    if is_number:
        training = np.asarray(training_values, dtype=float)
        truth = np.asarray(validation_values, dtype=float)
        baseline = float(np.median(np.abs(truth - np.median(training))))
        smallest_step = _SCORE_ROUNDING * float(np.ptp(training))
        return _Scoring(training=training, baseline=baseline, smallest_step=smallest_step,
                        scores_of=partial(_median_absolute_errors, models, truth=truth))
    classes, codes = np.unique(np.concatenate([training_values, validation_values]),
                               return_inverse=True)
    training, truth = codes[:len(training_values)], codes[len(training_values):]
    shares = np.bincount(training, minlength=len(classes)) / len(training)
    # The Brier score of the same chances on every row: each row's own class misses by 1 less
    # its share, and every other class by its share.
    baseline = float(np.mean(1 - 2 * shares[truth]) + (shares ** 2).sum())
    return _Scoring(training=training, baseline=baseline, smallest_step=_SCORE_ROUNDING,
                    scores_of=partial(_brier_scores, models, truth=truth, shares=shares))


def _scores_in_blocks(scores_of: Callable[[np.ndarray], np.ndarray], copies: np.ndarray,
                      validation_rows: int) -> np.ndarray:
    """`scores_of` every one of `copies`, as many at a time as `_BLOCK_BYTES` holds."""
    bytes_each = np.dtype(float).itemsize * max(copies.shape[1], validation_rows)
    per_block = max(1, _BLOCK_BYTES // bytes_each)
    return np.concatenate([scores_of(copies[first:first + per_block])
                           for first in range(0, len(copies), per_block)], axis=1)


def _median_absolute_errors(models: _Models, copies: np.ndarray, truth: np.ndarray
                            ) -> np.ndarray:
    """Each of the `models`' row of median absolute errors, one column for each of
    `copies`."""
    mean = float(copies[0].mean())
    return np.stack([np.median(np.abs(truth - predicted), axis=1)
                     for predicted in models.predictions(copies, mean)])


def _brier_scores(models: _Models, copies: np.ndarray, truth: np.ndarray,
                  shares: np.ndarray) -> np.ndarray:
    """Each of the `models`' row of Brier scores, one column for each of `copies` (class
    codes), summed over the classes, whose Training `shares` are given."""
    scores_by_class = []
    for code, share in enumerate(shares):
        is_class = (copies == code).astype(float)
        came = truth == code
        scores_by_class.append([((came - chances.clip(0, 1)) ** 2).mean(axis=1)
                                for chances in models.predictions(is_class, share)])
    return np.sum(scores_by_class, axis=0)
