"""The leakage audit: Predictors that give their Target away, found before any model is fitted.

- `one_column_findings`: each Predictor, alone, fitted on the Training part and scored on the
  Validation part. A column that alone almost predicts the Target (an AUC over 0.95 for a
  yes/no Target, an R² over 0.9 for a measure) is too good to be true: one column rarely
  predicts so well unless it holds the Target, or was recorded with it or after it. An
  identifier "predicts" when its one-column skill against the baseline has an interval,
  resampling whole Units, that leaves out 0: each of its values carries what the Target was
  on its Training rows over to its Validation rows, so a model would learn the rows it names,
  not something that holds for new ones.
- `after_outcome_findings`: a date Predictor later than the outcome's time on any Training row
  was recorded after the outcome, and so was a Predictor whose named date is.
  `rows_known_before` counts the rows where a date shows that a value was known before it.
- `child_of_target_findings`: a Predictor that measures a child of the Target's Node in the
  drawn Causal graph, a Node an edge from the Target's Node leads into. A Node further down,
  such as a child's child, isn't checked.
- `possible_child_findings`: an offered Predictor whose relationships with the other
  Markov blanket members suggest it may be a child of the Target.

Each gives `Finding`s with the column, its Target, the problem and a sentence naming the
column and why. The Run plan proposes leaving out a column too good to be true or a possible
child, with a warning. It also proposes leaving out an identifier that predicts. A column
recorded after the outcome or a child of the Target in a drawn Causal graph is refused, but an
explore run only warns of a later date Predictor that `columns.known_times` doesn't name.

**The one-column fit.** A category, a yes/no column or an identifier predicts each row by the
mean Target of its value's Training rows; a number or a date, by the mean of its bin's, 20 bins
cut at every 5% quantile of its Training rows, so a curve is found, not only a straight line. A
value with no Training row predicts the Training rows' mean, the baseline; a row missing the
Target or the column is left out of the fit and the scores. The skill is 1 - (the fit's squared
misses / the baseline's squared misses) on the Validation rows: an R² measured on rows the fit
never saw, read for a yes/no Target on its 0 and 1 coding. Each column is read one at a time, so
memory holds a few copies of one column whatever the Predictors.

A free-text column is read only through its bag of words (`text_features.fit_bag_of_words`,
fitted on the Training rows): a least-squares line on its 0 or 1 term columns, fitted on the
Training rows. A too-good one names the terms most correlated with the Target on Training, each
past the bag's floor (`text_features.TERM_FLOOR_ROWS` rows of `TERM_FLOOR_UNITS` Units), and
never a text value itself.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from .cache import DATE_TYPES, MEASURE_TYPES, exact_quantiles, holds_only_dates
from .features import TEXT_TYPE, term_batches_of, term_cross_products_of
from .graph import CausalGraph, columns_of
from .graph_data import PartialCorrelation
from .intervals import estimates_with_unit_intervals_of, level_text, unit_codes_of
from .period_search import MISSING_DAY, days_of
from .suite_transforms import numbers_of
from .text import number_text
from .text_features import fit_bag_of_words
from .wording import count_of

TOO_GOOD = "too good to be true"
IDENTIFIER = "an identifier that predicts"
AFTER_OUTCOME = "recorded after the outcome"
CHILD_OF_TARGET = "a child of the Target"
POSSIBLE_CHILD = "a possible child of the Target"
# Past these, one column predicts its Target too well to be true.
MOST_AUC = 0.95
MOST_R_SQUARED = 0.9
# How many bins a number or a date is cut into for its one-column fit.
BINS = 20
# The seed of an identifier's Unit resamples.
SEED = 25
# The Target types the one-column checks score: a yes/no by its AUC, a measure by its R².
YES_NO_TYPE = "boolean"
# The type prepare gives an identifier.
IDENTIFIER_TYPE = "identifier"
# How many terms a too-good free-text column's finding names.
TERMS_NAMED = 5


@dataclass(frozen=True, kw_only=True)
class Finding:
    """One Predictor that may give its Target away, with the column, its Target, the
    problem and a sentence explaining the concern."""

    column: str
    target: str
    problem: str
    sentence: str
    source: str | None = None


@dataclass(frozen=True, kw_only=True)
class _Scored:
    """A one-column fit's Validation rows: each one's Target, its prediction, the baseline's
    and its Unit; and, for a free-text column, the terms most correlated with the Target,
    either way."""

    actual: np.ndarray
    predicted: np.ndarray
    baseline: float
    units: np.ndarray
    terms: tuple[str, ...] = ()


def one_column_findings(columns: Mapping[str, pd.Series], types: Mapping[str, str], *,
                        target: str, predictors: list[str], in_training: np.ndarray,
                        in_validation: np.ndarray, unit_codes: np.ndarray | None,
                        level: float = 0.95) -> list[Finding]:
    """The Predictors of `target` that, alone, predict it too well to be true, and the
    identifier Predictors that predict it, each fitted on the `in_training` rows and scored
    on the `in_validation` rows of `columns`, by each column's type in `types`.

    `types` holds the Clean dataset's column types (`run_plan.column_types_of` reads them):
    `"boolean"` a yes/no, `"numeric"` or `"integer"` a number, a date type a date,
    `"identifier"` an identifier, `"free text"` text read through its bag of words, and any
    other a category. `in_training` and
    `in_validation` mark the rows of the Split's Training and Validation parts, but for those
    it left out. `unit_codes` is each row's Unit as a code from the Unit
    key's column (-1 where the row's Unit key is missing, a Unit of its own), or None where
    the dataset has no Unit key, every row a Unit; an identifier's interval resamples them,
    at confidence `level`. A Target that is neither a yes/no nor a number (a measure) gives
    no finding."""
    target_type = types[target]
    if target_type != YES_NO_TYPE and target_type not in MEASURE_TYPES:
        return []
    actual = numbers_of(columns[target])
    units = _unit_keys_of(unit_codes, len(actual))
    findings = []
    for column in predictors:
        if types[column] == TEXT_TYPE:
            scored = _text_fit_of(columns[column], actual, in_training, in_validation, units)
        else:
            scored = _one_column_fit_of(columns[column], types[column], actual, in_training,
                                        in_validation, units)
        if scored is None:
            continue
        finding = _too_good_finding_of(scored, column, target, target_type)
        if finding is None and types[column] == IDENTIFIER_TYPE:
            finding = _identifier_finding_of(scored, column, target, level)
        if finding is not None:
            findings.append(finding)
    return findings


def after_outcome_findings(columns: Mapping[str, pd.Series], types: Mapping[str, str], *,
                           target: str, predictors: list[str], outcome_time_column: str,
                           in_training: np.ndarray,
                           named: Mapping[str, str | None] | None = None) -> list[Finding]:
    """The Predictors of `target` whose date is later than `outcome_time_column`, the time its
    outcome is recorded at, on any `in_training` row of `columns`: recorded after the outcome.
    `named` gives, by Predictor, the date column that says when its values were known, or None
    for one known before the outcome, which has no date to compare. A date Predictor not in
    `named` is its own date. A row missing either date is never later."""
    if named is None:
        named = {}
    outcome = columns[outcome_time_column].to_numpy()
    findings = []
    for column in predictors:
        known_at = named.get(column, column if types[column] in DATE_TYPES else None)
        if known_at in (None, outcome_time_column):
            continue
        later = (columns[known_at].to_numpy() > outcome) & in_training
        rows = int(later.sum())
        if rows == 0:
            continue
        opening, fix = f"{column} is later than", "check its dates in prepare."
        if known_at != column:
            opening = (f"The Run file says that {column} was known at {known_at}, which is "
                       "later than")
            fix = f"correct {known_at} if it isn't when {column} was known."
        sentence = (f"{opening} {outcome_time_column}, the time {target}'s "
                    f"outcome is recorded at, on {count_of(rows, 'Training row')}: a value "
                    f"recorded after the outcome can hold the outcome itself, so it may not "
                    f"predict {target} fairly. Remove {column} from {target}'s Predictors, or "
                    f"{fix}")
        findings.append(Finding(column=column, target=target, problem=AFTER_OUTCOME,
                                sentence=sentence))
    return findings


def rows_known_before(known_at: pd.Series, outcome_time: pd.Series, in_training: np.ndarray
                      ) -> int:
    """On how many `in_training` rows `known_at` is before `outcome_time`. A date with no hour
    is the end of its day, so one on the outcome's own day isn't shown to be before it."""
    known = known_at.to_numpy()
    if holds_only_dates(known):
        known = known + np.timedelta64(24 * 3600 - 1, "s")
    return int(np.count_nonzero((known < outcome_time.to_numpy()) & in_training))


def child_of_target_findings(graph: CausalGraph, *, target: str,
                             predictors: list[str]) -> list[Finding]:
    """The Predictors of `target` measured by a child of the Target's Node in `graph`: a Node
    an edge from the Target's Node leads into. Empty where no Node measures the Target."""
    target_nodes = [node.name for node in graph.nodes if target in columns_of(node)]
    if not target_nodes:
        return []
    children = [effect for cause, effect in graph.edges if cause == target_nodes[0]]
    findings = []
    for column in predictors:
        measuring = [node.name for node in graph.nodes
                     if node.name in children and column in columns_of(node)]
        if not measuring:
            continue
        sentence = (f"{column} measures the Node {measuring[0]}, which {graph.version} draws "
                    f"an edge into from {target}'s Node {target_nodes[0]}: as drawn, {target} "
                    f"moves {column}, so {column} can carry {target}'s own value into the "
                    f"fit. Remove {column} from {target}'s Predictors, or "
                    "redraw the graph if the edge is wrong.")
        findings.append(Finding(column=column, target=target, problem=CHILD_OF_TARGET,
                                sentence=sentence))
    return findings


def possible_child_findings(*, target: str,
                            child_evidence: Mapping[str, tuple[PartialCorrelation,
                                                                PartialCorrelation]],
                            source: str,
                            column_sources: Mapping[str, str]) -> list[Finding]:
    """Describe possible leakage from the children suggested by the Training blanket."""
    findings = []
    for column, (before, adjusted) in child_evidence.items():
        name = column
        if column_sources[column] != source:
            name = f"{column} from {column_sources[column]}"
        sentence = (f"The Markov blanket search on Training in {source} flagged {name} as a "
                    f"possible child of {target}. "
                    f"{_possible_child_strengths(target, column, before, adjusted)} "
                    f"Check when {column} is recorded, because a value recorded after "
                    f"{target} can give the model information "
                    "it would only get after the outcome.")
        findings.append(Finding(column=column, target=target, problem=POSSIBLE_CHILD,
                                sentence=sentence, source=source))
    return findings


def _possible_child_strengths(target: str, column: str, before: PartialCorrelation,
                              adjusted: PartialCorrelation) -> str:
    """State the compared Training associations and the measured row and Unit counts."""
    other = before.second[0]
    counts = (f"{count_of(adjusted.rows, 'Training row')} from "
              f"{count_of(adjusted.units, 'Unit')}")
    if adjusted.units == adjusted.rows:
        return (f"The search used {counts}. The strength of the link between {other} and "
                f"{target} was below its search threshold before adjustment. With {column} "
                "held fixed, the strength reached the threshold for the adjusted link.")
    low = number_text(adjusted.low)
    high = number_text(before.high)
    return (f"The search used {counts}. Before adjustment, the upper end of the whole-Unit "
            f"interval for the link between {other} and {target} was {high}, below the "
            f"search threshold. After adjusting for {column}, the lower end was {low}, "
            "at or above the threshold for the adjusted link.")


# --- The one-column fit ---------------------------------------------------------------------


def _unit_keys_of(unit_codes: np.ndarray | None, rows: int) -> np.ndarray:
    """Each row's Unit key, for `intervals.unit_codes_of` to make the Unit codes from: its Unit
    code, or a key of its own past every code where it has none (-1), or with no Unit key at
    all."""
    own = rows + np.arange(rows)
    if unit_codes is None:
        return own
    return np.where(unit_codes >= 0, unit_codes, own)


def _one_column_fit_of(series: pd.Series, column_type: str, actual: np.ndarray,
                       in_training: np.ndarray, in_validation: np.ndarray,
                       units: np.ndarray) -> _Scored | None:
    """The column's one-column fit on the Training rows, scored on the Validation rows; None
    where either has no row holding both the column and the Target."""
    codes = _codes_of(series, column_type, in_training)
    usable = (codes >= 0) & ~np.isnan(actual)
    fit = usable & in_training
    scored = usable & in_validation
    if not fit.any() or not scored.any():
        return None
    levels = int(codes.max()) + 1
    sums = np.bincount(codes[fit], weights=actual[fit], minlength=levels)
    counts = np.bincount(codes[fit], minlength=levels)
    baseline = float(actual[fit].mean())
    means = np.full(levels, baseline)
    seen = counts > 0
    means[seen] = sums[seen] / counts[seen]
    return _Scored(actual=actual[scored], predicted=means[codes[scored]], baseline=baseline,
                   units=units[scored])


def _text_fit_of(series: pd.Series, actual: np.ndarray, in_training: np.ndarray,
                 in_validation: np.ndarray, units: np.ndarray) -> _Scored | None:
    """A free-text column's fit on its Training rows' bag of words, scored on the Validation
    rows, with the terms most correlated with the Target on Training; None where no term
    passes the bag's floor or either part has no row with the Target."""
    text = series.astype(object)
    known = ~np.isnan(actual)
    fit, scored = known & in_training, known & in_validation
    if not fit.any() or not scored.any():
        return None
    bag = fit_bag_of_words(text, units, np.flatnonzero(fit))
    if not bag.terms:
        return None
    # The cross products of [ones, terms, Target]: the design's own (X'X), the design times
    # the Target (X'y) and the Target's sum of squares (y'y).
    with_target = term_cross_products_of(bag, text, np.flatnonzero(fit), actual)
    design, design_target = with_target[:-1, :-1], with_target[:-1, -1]
    coefficients = np.linalg.lstsq(design, design_target, rcond=None)[0]
    predicted = np.concatenate([
        coefficients[0] + terms @ coefficients[1:]
        for _, terms in term_batches_of(bag, text, np.flatnonzero(scored))])
    return _Scored(actual=actual[scored], predicted=predicted,
                   baseline=float(actual[fit].mean()), units=units[scored],
                   terms=_terms_named(bag.terms, design, design_target,
                                      float(with_target[-1, -1])))


def _terms_named(terms: tuple[str, ...], design: np.ndarray, design_target: np.ndarray,
                 squares: float) -> tuple[str, ...]:
    """The terms most correlated with the Target on Training, at most `TERMS_NAMED`, a tie
    by name, from the fit's sums: `design` (the design's cross products, its first column
    the ones), `design_target` (the design times the Target) and `squares` (the Target's sum
    of squares)."""
    rows, held, target_sum = design[0, 0], design[0, 1:], design_target[0]
    with np.errstate(divide="ignore", invalid="ignore"):
        spreads = (rows * held - held ** 2) * (rows * squares - target_sum ** 2)
        correlation = (rows * design_target[1:] - held * target_sum) / np.sqrt(spreads)
    named = np.flatnonzero(np.isfinite(correlation))
    order = np.lexsort((np.asarray(terms)[named], -np.abs(correlation[named])))
    return tuple(terms[index] for index in named[order][:TERMS_NAMED])


def _codes_of(series: pd.Series, column_type: str, in_training: np.ndarray) -> np.ndarray:
    """Each row's value of the column as a code from 0, -1 where missing: a number's or a
    date's bin, cut at its Training rows' quantiles; any other column's level."""
    if column_type in MEASURE_TYPES or column_type in DATE_TYPES:
        numbers = _numbers_of(series, column_type)
        quantiles = exact_quantiles(numbers[in_training], list(np.linspace(0, 1, BINS + 1)))
        edges = np.unique([edge for edge in quantiles[1:-1] if not math.isnan(edge)])
        bins = np.searchsorted(edges, numbers, side="right")
        return np.where(np.isnan(numbers), -1, bins)
    if isinstance(series.dtype, pd.CategoricalDtype):
        return np.asarray(series.array.codes, dtype=np.int64)
    return pd.factorize(series, use_na_sentinel=True)[0].astype(np.int64)


def _numbers_of(series: pd.Series, column_type: str) -> np.ndarray:
    """A number column's values, or a date's day numbers, NaN where missing."""
    if column_type in DATE_TYPES:
        days = days_of(series, str(series.name))
        return np.where(days == MISSING_DAY, np.nan, days.astype(np.float64))
    return np.asarray(series.to_numpy(), dtype=np.float64)


def _skill_of(scored: _Scored) -> float:
    """1 less the fit's squared misses over the baseline's: the R² on the Validation rows."""
    baseline_misses = float(((scored.actual - scored.baseline) ** 2).sum())
    if baseline_misses == 0:
        return math.nan
    return 1 - float(((scored.actual - scored.predicted) ** 2).sum()) / baseline_misses


def _auc_of(scored: _Scored) -> float:
    """The share of yes-and-no pairs of Validation rows whose predictions put the yes higher,
    a tie counting half; NaN without both."""
    is_yes = scored.actual == 1
    yes = int(is_yes.sum())
    no = len(is_yes) - yes
    if yes == 0 or no == 0:
        return math.nan
    ranks = stats.rankdata(scored.predicted)
    return float((ranks[is_yes].sum() - yes * (yes + 1) / 2) / (yes * no))


def _too_good_finding_of(scored: _Scored, column: str, target: str,
                         target_type: str) -> Finding | None:
    """The finding on a column that alone predicts its Target too well to be true, naming
    the terms behind a free-text column's fit, or None."""
    alone = f"{column} alone predicts {target}"
    if target_type == YES_NO_TYPE:
        auc = _auc_of(scored)
        if math.isnan(auc) or auc <= MOST_AUC:
            return None
        measured = (f"{alone} with an AUC of {number_text(round(auc, 3))} on the Validation "
                    f"part, over {number_text(MOST_AUC)}")
    else:
        r_squared = _skill_of(scored)
        if math.isnan(r_squared) or r_squared <= MOST_R_SQUARED:
            return None
        measured = (f"{alone} with an R² of {number_text(round(r_squared, 3))} on the "
                    f"Validation part, over {number_text(MOST_R_SQUARED)}")
    sentence = (f"{measured}, fitted on the Training part alone. One column rarely predicts "
                f"so well unless it holds {target} itself, or was recorded with it or after "
                "it, so a model fitted on it may be scored on the answer.")
    if scored.terms:
        sentence += (f" The words of {column} most correlated with {target}, either way, "
                     "on the Training part: "
                     f"{', '.join(scored.terms)}. Check whether they were written after "
                     "the outcome.")
    return Finding(column=column, target=target, problem=TOO_GOOD, sentence=sentence)


def _identifier_finding_of(scored: _Scored, column: str, target: str,
                           level: float) -> Finding | None:
    """The finding on an identifier whose one-column skill against the baseline has a
    Unit-resampled interval that leaves out 0, or None."""
    unit_codes = unit_codes_of(scored.units)
    fit_misses = np.bincount(unit_codes, weights=(scored.actual - scored.predicted) ** 2)
    baseline_misses = np.bincount(unit_codes, weights=(scored.actual - scored.baseline) ** 2)

    def skill_of(unit_counts: np.ndarray) -> dict[str, np.ndarray]:
        with np.errstate(invalid="ignore", divide="ignore"):
            return {"skill": 1 - (unit_counts @ fit_misses) / (unit_counts @ baseline_misses)}

    skill, low, high = estimates_with_unit_intervals_of(skill_of, scored.units, SEED,
                                                        level)["skill"]
    if math.isnan(low) or low <= 0:
        return None
    sentence = (f"{column}, an identifier, predicts {target} on the Validation part from what "
                f"{target} was on each of its values' Training rows: its one-column skill, "
                f"the share of the baseline's squared misses it cuts, is "
                f"{number_text(round(skill, 3))} ({level_text(level)} interval "
                f"{number_text(round(low, 3))} to {number_text(round(high, 3))}, resampling "
                "whole Units), above 0. An identifier names rows or Units, so a model fitted "
                "on it learns those, not something that holds for new ones.")
    return Finding(column=column, target=target, problem=IDENTIFIER, sentence=sentence)
